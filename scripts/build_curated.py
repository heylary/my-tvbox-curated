#!/usr/bin/env python3
"""Curated TVBox / FongMi TV aggregator with automatic dead-source & live-stream pruning.

Uses Python 3 standard library only (runs on Windows locally and on GitHub Actions Ubuntu).
Outputs:
  dist/tv.json    - Clean, deduplicated TVBox config (~13 curated 4K/HD sites + live TV)
  dist/live.txt   - Live-tested CCTV & Weishi playlist (dead streams automatically pruned)
  dist/STATUS.md  - Human-readable health check report
"""

import argparse
import concurrent.futures
import datetime
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UA_TVBOX = "okhttp/3.15"
UA_LIVE = "Mozilla/5.0 (Linux; Android 9; MiTV-MFTP0) AppleWebKit/537.36"

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

# Upstream configs (with fallbacks)
WEX_URLS = [
    "http://tvbox.xn--4kq62z5rby2qupq9ub.top/",
    "https://9280.kstore.space/newwex.json",
    "https://9280.kstore.vip/newwex.json",
]
FTY_URLS = [
    "https://qist.wyfc.qzz.io/fty.json",
    "https://g.33445500.xyz/https://raw.githubusercontent.com/qist/tvbox/refs/heads/master/jsm.json",
]

# Extra reliable public live playlists (in addition to whatever upstream configs provide)
EXTRA_LIVE_SOURCES = [
    ("Kimentanm", "https://raw.githubusercontent.com/Kimentanm/aptv/master/m3u/iptv.m3u", UA_LIVE),
    ("Supprise", "https://raw.githubusercontent.com/Supprise0901/TVBox_live/main/live.txt", UA_LIVE),
    ("YueChan", "https://raw.githubusercontent.com/YueChan/Live/main/APTV.m3u", UA_LIVE),
]

# Ordered curated 4K netdisk sites to pick from Wang Erxiao (match by substring in site name)
CURATED_WEX_4K = [
    ("玩偶", "玩偶 | 4K"),
    ("花卷", "花卷 | 4K"),
    ("木偶", "木偶 | 4K"),
    ("观影", "观影 | 4K"),
    ("原盘", "原盘 | 4K"),
    ("盘库", "盘库 | 4K"),
    ("虎斑", "虎斑 | 4K"),
]

# Ordered curated 1080P direct-stream backup sites to pick from FTY (no login needed)
CURATED_FTY_HD = [
    ("光影", "光影 | 高清直连"),
    ("厂长", "厂长 | 高清直连"),
    ("立播", "立播 | 高清直连"),
]

# Canonical CCTV channels (ordered)
CCTV_ORDER = [
    "CCTV-1", "CCTV-2", "CCTV-3", "CCTV-4", "CCTV-5", "CCTV-5+",
    "CCTV-6", "CCTV-7", "CCTV-8", "CCTV-9", "CCTV-10", "CCTV-11",
    "CCTV-12", "CCTV-13", "CCTV-14", "CCTV-15", "CCTV-16", "CCTV-17",
    "CCTV-4K",
]

# Canonical Weishi channels (ordered)
WEISHI_LIST = [
    "湖南卫视", "浙江卫视", "江苏卫视", "东方卫视", "北京卫视",
    "深圳卫视", "广东卫视", "安徽卫视", "山东卫视", "黑龙江卫视",
    "四川卫视", "湖北卫视", "辽宁卫视", "天津卫视", "重庆卫视",
    "河南卫视", "河北卫视", "东南卫视", "江西卫视", "吉林卫视",
    "贵州卫视", "云南卫视", "陕西卫视", "山西卫视", "广西卫视",
    "海南卫视", "凤凰中文", "凤凰资讯",
]


def http_get(url, ua=UA_TVBOX, timeout=8, max_bytes=None):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        code = getattr(resp, "status", 200)
        ctype = (resp.headers.get("Content-Type") or "").lower()
        data = resp.read(max_bytes) if max_bytes else resp.read()
        return code, ctype, data


def parse_tvbox_json(text):
    # Strip single-line // comments outside strings (common in TVBox configs)
    cleaned = []
    for line in text.splitlines():
        if line.lstrip().startswith("//"):
            continue
        cleaned.append(line)
    return json.loads("\n".join(cleaned))


def fetch_first_working_json(urls, label):
    for url in urls:
        try:
            code, _, raw = http_get(url, ua=UA_TVBOX, timeout=10)
            if code == 200 and len(raw) > 200:
                data = parse_tvbox_json(raw.decode("utf-8", "ignore"))
                if isinstance(data, dict) and data.get("sites"):
                    print(f"[OK] {label}: {url} ({len(data['sites'])} sites)")
                    return url, data
        except Exception as e:
            print(f"[WARN] {label} failed ({url}): {e}")
    return None, None


def resolve_jar(base_url, spider_val):
    if not spider_val:
        return ""
    parts = spider_val.split(";")
    jar_url = urllib.parse.urljoin(base_url, parts[0].strip())
    parts[0] = jar_url
    return ";".join(parts)


def check_jar_alive(spider_val):
    if not spider_val:
        return False
    jar_url = spider_val.split(";")[0].strip()
    try:
        code, _, data = http_get(jar_url, ua=UA_TVBOX, timeout=10, max_bytes=2048)
        ok = (200 <= code < 400) and len(data) >= 512
        print(f"  [JAR {'OK' if ok else 'DEAD'}] {jar_url[:90]} (HTTP {code}, {len(data)}B)")
        return ok
    except Exception as e:
        print(f"  [JAR DEAD] {jar_url[:90]} ({e})")
        return False


def extract_ext_urls(ext):
    urls = []
    if isinstance(ext, str):
        for m in re.findall(r"https?://[^\s\"'<>]+", ext):
            urls.append(m)
    elif isinstance(ext, dict):
        for k in ("url", "host", "site", "api"):
            v = ext.get(k)
            if isinstance(v, str) and v.startswith(("http://", "https://")):
                urls.append(v)
    return urls


def probe_site(site):
    """Return (site, True/False, reason). Sites without external ext URLs pass via upstream jar sync."""
    urls = extract_ext_urls(site.get("ext"))
    if not urls:
        return site, True, "jar-managed"
    for u in urls:
        try:
            code, _, _ = http_get(u, ua=UA_TVBOX, timeout=5, max_bytes=512)
            if 200 <= code < 400:
                return site, True, f"HTTP {code}"
        except urllib.error.HTTPError as he:
            # Some API endpoints return 403/405 to GET without params while still alive
            if he.code in (401, 403, 405):
                return site, True, f"HTTP {he.code}"
        except Exception:
            pass
    return site, False, "ext unreachable"


def pick_site(sites, keyword):
    for s in sites:
        name = s.get("name") or ""
        if keyword in name:
            return dict(s)
    return None


def canonical_channel(raw_name):
    """Map raw channel names to ('央视', 'CCTV-X') or ('卫视', 'XX卫视'), else None."""
    name = raw_name.strip().upper()
    name = name.replace(" ", "").replace("高清", "").replace("超清", "").replace("HD", "").replace("FHD", "")
    # CCTV matching
    m = re.search(r"CCTV[-_]?(\d+\+?|\d+K)", name)
    if m:
        tag = f"CCTV-{m.group(1)}"
        if tag in CCTV_ORDER:
            return ("央视", tag)
    if "CCTV4K" in name or "中央4K" in name:
        return ("央视", "CCTV-4K")
    # Weishi matching
    clean_cn = raw_name.strip()
    for ws in WEISHI_LIST:
        short = ws.replace("卫视", "")
        if ws in clean_cn or (ws.endswith("卫视") and f"{short}卫视" in clean_cn):
            return ("卫视", ws)
        if ws == "凤凰中文" and ("凤凰中文" in clean_cn or "凤凰卫视中文" in clean_cn):
            return ("卫视", "凤凰中文")
        if ws == "凤凰资讯" and ("凤凰资讯" in clean_cn or "凤凰卫视资讯" in clean_cn):
            return ("卫视", "凤凰资讯")
    return None


def parse_live_playlist(text):
    """Parse both M3U and TVBox TXT live formats into list of (name, url)."""
    entries = []
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    cur_name = None
    for line in lines:
        if line.startswith("#EXTINF"):
            cur_name = line.split(",")[-1].strip()
        elif line.startswith("#"):
            continue
        elif "," in line and not line.startswith(("http://", "https://")):
            parts = line.split(",", 1)
            cname, curl = parts[0].strip(), parts[1].strip()
            if curl == "#genre#" or not curl.startswith(("http://", "https://")):
                continue
            for u in curl.split("#"):
                u = u.strip()
                if u.startswith(("http://", "https://")):
                    entries.append((cname, u))
        elif line.startswith(("http://", "https://")) and cur_name:
            entries.append((cur_name, line))
            cur_name = None
    return entries


def is_ipv6_url(url):
    return bool(re.search(r"https?://\[[0-9a-fA-F:]+\]", url))


def probe_stream(item, timeout=4.0):
    """Test whether a live stream URL responds quickly with valid HLS/video bytes."""
    group, ch, url, ua = item
    t0 = time.monotonic()
    try:
        code, ctype, head = http_get(url, ua=ua, timeout=timeout, max_bytes=1024)
        ms = int((time.monotonic() - t0) * 1000)
        if not (200 <= code < 400) or len(head) < 16:
            return None
        # Reject HTML error pages / Captchas
        head_low = head[:256].lower()
        if b"<html" in head_low or b"<!doctype html" in head_low:
            return None
        # Accept HLS manifests (#EXTM3U), MPEG-TS (0x47 sync), FLV, MP4, or binary video/stream content-types
        is_hls = head.lstrip().startswith(b"#EXTM3U")
        is_ts = head[:1] == b"G"  # 0x47 TS sync byte
        is_flv = head.startswith(b"FLV")
        is_media_ct = any(k in ctype for k in ("mpegurl", "video/", "octet-stream", "mp2t", "vnd.apple"))
        if is_hls or is_ts or is_flv or is_media_ct:
            return (group, ch, url, ms)
    except Exception:
        pass
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="dist", help="Output directory (default: dist)")
    ap.add_argument("--max-per-channel", type=int, default=3, help="Max fastest backup URLs per live channel")
    ap.add_argument("--max-probe-per-channel", type=int, default=8, help="Max candidate URLs to probe per channel")
    ap.add_argument("--include-ipv6", action="store_true", help="Include IPv6-only live stream URLs")
    ap.add_argument("--live-ref", default="./live.txt", help="Live playlist URL/path written into tv.json")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    now_str = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S +08:00")

    print(f"=== Curated TVBox Build @ {now_str} ===")

    wex_url, wex_data = fetch_first_working_json(WEX_URLS, "王二小4K")
    fty_url, fty_data = fetch_first_working_json(FTY_URLS, "饭太硬")

    if not wex_data and not fty_data:
        print("[FATAL] Both primary and secondary upstreams failed!", file=sys.stderr)
        sys.exit(1)

    wex_spider = resolve_jar(wex_url, wex_data.get("spider", "")) if wex_data else ""
    fty_spider = resolve_jar(fty_url, fty_data.get("spider", "")) if fty_data else ""
    wex_jar_ok = check_jar_alive(wex_spider) if wex_spider else False
    fty_jar_ok = check_jar_alive(fty_spider) if fty_spider else False

    curated_sites = []
    pruned_sites = []
    seen_keys = set()

    def add_candidate(site, new_name, per_site_jar=None):
        if not site:
            return
        k = site.get("key") or new_name
        if k in seen_keys:
            return
        seen_keys.add(k)
        site["name"] = new_name
        # Resolve relative ext if needed
        if per_site_jar:
            site["jar"] = per_site_jar
        else:
            site.pop("jar", None)
        curated_sites.append(site)

    # 1. Pick curated 4K Quark netdisk sites from Wang Erxiao (top-level spider)
    if wex_data and wex_jar_ok:
        wex_sites = wex_data.get("sites", [])
        for kw, label in CURATED_WEX_4K:
            s = pick_site(wex_sites, kw)
            add_candidate(s, label)

    # 2. Pick curated 1080P direct-stream backup sites from FTY (per-site jar)
    if fty_data and fty_jar_ok:
        fty_sites = fty_data.get("sites", [])
        for kw, label in CURATED_FTY_HD:
            s = pick_site(fty_sites, kw)
            add_candidate(s, label, per_site_jar=fty_spider)

    # 3. Keep 王二小 我的网盘 & 配置中心 at the bottom so Quark Cookie is always 1 click away
    if wex_data and wex_jar_ok:
        wex_sites = wex_data.get("sites", [])
        add_candidate(pick_site(wex_sites, "我的┃网盘") or pick_site(wex_sites, "网盘"), "我的网盘")
        add_candidate(pick_site(wex_sites, "配置┃中心") or pick_site(wex_sites, "配置"), "配置中心")

    # Actively probe any site that has external ext URLs
    live_sites = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for site, ok, reason in ex.map(probe_site, curated_sites):
            if ok:
                live_sites.append(site)
                print(f"  [SITE OK]   {site['name']} ({reason})")
            else:
                pruned_sites.append((site["name"], reason))
                print(f"  [SITE DROP] {site['name']} ({reason})")

    # 4. Collect & health-check CCTV + Weishi live channels
    print("\n=== Probing Live TV Streams (CCTV + Weishi) ===")
    raw_live_sources = []
    for data, base in ((wex_data, wex_url), (fty_data, fty_url)):
        if not data:
            continue
        for l in data.get("lives", []):
            lu = l.get("url")
            if isinstance(lu, str) and lu.startswith(("http://", "https://")):
                # skip Douyu/Huya/YY game streams
                if any(x in (l.get("name") or "") for x in ("虎牙", "斗鱼", "YY")):
                    continue
                raw_live_sources.append((l.get("name") or "upstream", lu, l.get("ua") or UA_LIVE))
    raw_live_sources.extend(EXTRA_LIVE_SOURCES)

    candidates_by_ch = {}  # (group, ch) -> list of (url, ua)
    seen_stream_urls = set()
    for sname, surl, sua in raw_live_sources:
        try:
            code, _, raw = http_get(surl, ua=sua, timeout=8)
            if code != 200 or len(raw) < 100:
                continue
            entries = parse_live_playlist(raw.decode("utf-8", "ignore"))
            matched = 0
            for ename, eurl in entries:
                if not args.include_ipv6 and is_ipv6_url(eurl):
                    continue
                if eurl in seen_stream_urls:
                    continue
                canon = canonical_channel(ename)
                if not canon:
                    continue
                lst = candidates_by_ch.setdefault(canon, [])
                if len(lst) < args.max_probe_per_channel:
                    seen_stream_urls.add(eurl)
                    lst.append((eurl, sua))
                    matched += 1
            print(f"  [LIVE SRC] {sname}: parsed {len(entries)} lines, kept {matched} candidates")
        except Exception as e:
            print(f"  [LIVE SRC WARN] {sname} ({surl[:60]}): {e}")

    probe_jobs = []
    for (group, ch), urls in candidates_by_ch.items():
        for u, ua in urls:
            probe_jobs.append((group, ch, u, ua))

    print(f"  Probing {len(probe_jobs)} candidate streams across {len(candidates_by_ch)} channels...")
    working_by_ch = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex:
        for res in ex.map(probe_stream, probe_jobs):
            if res:
                group, ch, u, ms = res
                working_by_ch.setdefault((group, ch), []).append((ms, u))

    # Write dist/live.txt (TVBox genre format, sorted by canonical order & latency)
    live_lines = []
    total_live_channels = 0
    total_live_streams = 0

    for group, order_list in (("央视", CCTV_ORDER), ("卫视", WEISHI_LIST)):
        group_rows = []
        for ch in order_list:
            streams = working_by_ch.get((group, ch))
            if not streams:
                continue
            streams.sort(key=lambda x: x[0])
            top = streams[: args.max_per_channel]
            total_live_channels += 1
            total_live_streams += len(top)
            for _, u in top:
                group_rows.append(f"{ch},{u}")
        if group_rows:
            live_lines.append(f"{group}高清,#genre#")
            live_lines.extend(group_rows)
            live_lines.append("")

    live_txt_path = os.path.join(args.out_dir, "live.txt")
    # Safety guard: if running on an overseas runner (e.g. GitHub Actions US IP) where China IPTV relays
    # geo-block probes and <5 channels pass, keep existing live.txt rather than wiping working channels.
    if total_live_channels >= 5 or not os.path.exists(live_txt_path):
        with open(live_txt_path, "w", encoding="utf-8") as f:
            f.write("\n".join(live_lines).strip() + "\n")
    else:
        print(f"  [LIVE GUARD] Only {total_live_channels} channels responded from this runner; keeping existing {live_txt_path}.")
        total_live_channels = sum(1 for l in open(live_txt_path, encoding="utf-8") if l.strip() and not l.endswith("#genre#\n") and "," in l)

    # Build final curated tv.json
    top_spider = wex_spider if wex_jar_ok else fty_spider
    lives_cfg = []
    if total_live_channels > 0:
        lives_cfg.append({
            "name": "精选测活直播(央视/卫视)",
            "type": 0,
            "url": args.live_ref,
            "playerType": 2,
            "epg": "http://epg.51zmt.top:8000/api/diyp/?ch={name}&date={date}",
        })
    # Keep Wang Erxiao's upstream live as a fallback group just in case
    if wex_data:
        for l in wex_data.get("lives", [])[:1]:
            if l.get("url"):
                lives_cfg.append(l)

    tv_json = {
        "spider": top_spider,
        "wallpaper": "https://www.loliapi.com/acg/",
        "sites": live_sites,
        "lives": lives_cfg,
        "parses": (wex_data or fty_data).get("parses", []),
        "flags": (wex_data or fty_data).get("flags", []),
        "doh": [
            {"name": "AliDNS", "url": "https://dns.alidns.com/dns-query", "ips": ["223.5.5.5", "223.6.6.6"]},
            {"name": "Tencent", "url": "https://doh.pub/dns-query", "ips": ["119.29.29.29"]},
        ],
    }

    tv_json_path = os.path.join(args.out_dir, "tv.json")
    with open(tv_json_path, "w", encoding="utf-8") as f:
        json.dump(tv_json, f, ensure_ascii=False, indent=2)

    # Write STATUS.md
    status_lines = [
        "# 精选 4K 聚合源状态报告",
        "",
        f"- **最后更新时间**：{now_str}",
        f"- **点播精选站点**：{len(live_sites)} 个（淘汰失效：{len(pruned_sites)} 个）",
        f"- **直播测活频道**：{total_live_channels} 个频道 / {total_live_streams} 条实测可用 IPv4 线路（共检测 {len(probe_jobs)} 条候选流）",
        "",
        "## 当前保留的点播站点",
        "",
    ]
    for idx, s in enumerate(live_sites, 1):
        status_lines.append(f"{idx}. **{s['name']}** (`{s.get('api', '')}`)")
    if pruned_sites:
        status_lines.extend(["", "## 本次自动剔除的失效站点", ""])
        for n, r in pruned_sites:
            status_lines.append(f"- {n}（{r}）")
    status_lines.extend(["", "## 实测可用直播频道（按延迟排序）", ""])
    for group, order_list in (("央视", CCTV_ORDER), ("卫视", WEISHI_LIST)):
        ok_chs = []
        for ch in order_list:
            if (group, ch) in working_by_ch:
                best_ms = min(ms for ms, _ in working_by_ch[(group, ch)])
                ok_chs.append(f"{ch} ({best_ms}ms)")
        status_lines.append(f"- **{group}（{len(ok_chs)} 个）**：{', '.join(ok_chs) if ok_chs else '暂无可用 IPv4 流'}")

    status_path = os.path.join(args.out_dir, "STATUS.md")
    with open(status_path, "w", encoding="utf-8") as f:
        f.write("\n".join(status_lines) + "\n")

    print(f"\n[DONE] Wrote {tv_json_path} ({len(live_sites)} sites), {live_txt_path} ({total_live_channels} channels / {total_live_streams} streams), {status_path}")


if __name__ == "__main__":
    main()
