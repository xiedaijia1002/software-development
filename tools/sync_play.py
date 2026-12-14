#!/usr/bin/env python3
"""把每个发行版里的单文件网页（.dat / .html）同步到 docs/play/，供 GitHub Pages 在线玩。

原因：release 附件被 GitHub 强制 Content-Disposition: attachment，链接点开只会下载。
放到 Pages 上才能直接在浏览器里打开。

用法（在仓库根目录）：
    python3 tools/sync_play.py            # 需要 ~/.github_token
发完新版跑一次，commit + push，Pages 自动重建。
"""
import json
import os
import sys
import urllib.request

REPO = "xiedaijia1002/software-development"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "play")


def token():
    p = os.path.expanduser("~/.github_token")
    if not os.path.exists(p):
        sys.exit("缺少 ~/.github_token")
    return open(p).read().strip()


def api(url, tk):
    req = urllib.request.Request(url, headers={"Authorization": "token " + tk, "User-Agent": "ghbrowser"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    tk = token()
    os.makedirs(OUT, exist_ok=True)
    releases = api(f"https://api.github.com/repos/{REPO}/releases?per_page=100", tk)
    added = skipped = 0
    for rel in releases:
        if rel["tag_name"].lower().endswith("-test"):
            continue
        # 商店自己的网页版就是 Pages 根目录，不需要往 play/ 里放副本
        if rel["tag_name"].lower().startswith("store-v"):
            continue
        for a in rel.get("assets", []):
            name = a["name"]
            if not name.lower().endswith((".dat", ".html", ".htm")):
                continue
            dst = os.path.join(OUT, name.rsplit(".", 1)[0] + ".html")
            if os.path.exists(dst) and os.path.getsize(dst) == a["size"]:
                skipped += 1
                continue
            req = urllib.request.Request(a["browser_download_url"], headers={"User-Agent": "ghbrowser"})
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
            with open(dst, "wb") as f:
                f.write(data)
            print(f"+ {os.path.basename(dst):24} {len(data)//1024} KB")
            added += 1
    print(f"完成：新增/更新 {added} 个，已是最新 {skipped} 个 → {OUT}")


if __name__ == "__main__":
    main()