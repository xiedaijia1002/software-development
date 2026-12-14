#!/usr/bin/env python3
"""把 Gitee 上的发行版列表和登记表做成同域快照，供网页版商店兜底。

背景：网页版商店直接 fetch gitee.com 的 API，一旦被限流、DNS 抽风或跨域拦截，
整页就停在「读不到 Gitee 上的发行版」。把数据快照到 docs/data/ 后，页面在
Gitee 失败时会自动退回同域文件，照样能逛、能下载、能在线玩。

用法（仓库根目录）：
    python3 tools/snapshot.py
发版后跑一次，和 tools/sync_play.py 一起。
"""
import base64
import json
import os
import urllib.request

REPO = "xie-daijia/software-development"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "data")


def token():
    p = os.path.expanduser("~/.gitee_token")
    if not os.path.exists(p):
        raise SystemExit("缺少 ~/.gitee_token")
    return open(p).read().strip()


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "baibaoxia"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    tk = token()
    os.makedirs(OUT, exist_ok=True)

    raw = get(f"https://gitee.com/api/v5/repos/{REPO}/releases?per_page=100&access_token={tk}")
    slim = []
    for r in raw:
        slim.append({
            "tag_name": r.get("tag_name"),
            "name": r.get("name"),
            "body": r.get("body") or "",
            "prerelease": r.get("prerelease", False),
            "assets": [
                {"name": a.get("name"), "size": a.get("size"),
                 "browser_download_url": a.get("browser_download_url")}
                for a in (r.get("assets") or [])
            ],
        })
    with open(os.path.join(OUT, "releases.json"), "w", encoding="utf-8") as f:
        json.dump(slim, f, ensure_ascii=False, separators=(",", ":"))

    reg = get(f"https://gitee.com/api/v5/repos/{REPO}/contents/update/apps.json?access_token={tk}")
    text = base64.b64decode(reg["content"]).decode("utf-8")
    json.loads(text)  # 校验
    with open(os.path.join(OUT, "apps.json"), "w", encoding="utf-8") as f:
        f.write(text)

    print("快照完成：%d 个发行版 → docs/data/releases.json，登记表 → docs/data/apps.json" % len(slim))


if __name__ == "__main__":
    main()