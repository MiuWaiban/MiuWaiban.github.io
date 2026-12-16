#!/usr/bin/env python3
"""造物工坊图册：枚举 daily-picture 与 daily-art 的图片，生成按月分组的静态画廊页。"""
import html, json, os, re, urllib.request
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
RAW = "https://raw.githubusercontent.com/MiuWaiban"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

LABELS = {"nasa": "NASA 天文图", "bing": "Bing 壁纸", "cloud": "卫星云图", "art": "程序画"}

def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "User-Agent": "miuwaiban-gallery/1.0", "Accept": "application/vnd.github+json",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def tree_paths(repo):
    d = api(f"/repos/MiuWaiban/{repo}/git/trees/main?recursive=1")
    return [x["path"] for x in d.get("tree", []) if x["type"] == "blob"]

def collect():
    items = []  # (date, kind, url)
    for p in tree_paths("daily-picture"):
        m = re.match(r"pictures/(\d{4}-\d{2}-\d{2})-(nasa|bing|cloud)\.jpg$", p)
        if m:
            items.append((m.group(1), m.group(2), f"{RAW}/daily-picture/main/{p}"))
    for p in tree_paths("daily-art"):
        m = re.match(r"art/\d{4}/\d{2}/(\d{4}-\d{2}-\d{2})\.jpg$", p)
        if m:
            items.append((m.group(1), "art", f"{RAW}/daily-art/main/{p}"))
    items.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return items

CSS = """
:root{--bg:#ffffff;--fg:#1f2328;--sub:#656d76;--card:#f6f8fa;--border:#d1d9e0;--accent:#1a7f37}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--fg:#e6edf3;--sub:#8b949e;--card:#161b22;--border:#30363d;--accent:#3fb950}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
main{max-width:1080px;margin:0 auto;padding:28px 18px 48px}
h1{font-size:26px;margin:0 0 6px}
.sub{color:var(--sub);font-size:14px;margin:0 0 8px}
h2{font-size:18px;margin:34px 0 14px;border-bottom:1px solid var(--border);padding-bottom:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}
figure{margin:0;background:var(--card);border:1px solid var(--border);border-radius:8px;overflow:hidden}
figure a{display:block}
figure img{width:100%;height:180px;object-fit:cover;display:block}
figcaption{padding:8px 10px;font-size:13px;color:var(--sub);display:flex;justify-content:space-between;align-items:center}
.tag{color:var(--accent);border:1px solid var(--accent);border-radius:999px;padding:1px 8px;font-size:12px}
footer{margin-top:44px;color:var(--sub);font-size:13px;border-top:1px solid var(--border);padding-top:14px}
a{color:var(--accent);text-decoration:none}
"""

def main():
    items = collect()
    now = datetime.now(CST)
    months = {}
    for date, kind, url in items:
        months.setdefault(date[:7], []).append((date, kind, url))

    parts = [
        "<!DOCTYPE html>",
        '<html lang="zh-CN"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>造物工坊图册</title>",
        f"<style>{CSS}</style></head><body><main>",
        "<h1>造物工坊图册</h1>",
        f'<p class="sub">每日一图与每日程序画的合集，共 {len(items)} 张 · 点击图片查看原图 · <a href="https://github.com/MiuWaiban">造物工坊主页</a></p>',
    ]
    for month in sorted(months, reverse=True):
        parts.append(f"<h2>{month}</h2>")
        parts.append('<div class="grid">')
        for date, kind, url in months[month]:
            label = LABELS[kind]
            parts.append(
                f'<figure><a href="{html.escape(url)}" target="_blank" rel="noopener">'
                f'<img src="{html.escape(url)}" alt="{label} {date}" loading="lazy"></a>'
                f'<figcaption><span>{date}</span><span class="tag">{label}</span></figcaption></figure>'
            )
        parts.append("</div>")
    parts.append(
        f"<footer>图片来源：NASA 每日天文图、Bing 每日壁纸、向日葵气象卫星云图与程序生成画。"
        f"本页每日自动更新，最近生成于 {now:%Y-%m-%d %H:%M}（北京时间）。</footer>"
    )
    parts.append("</main></body></html>")
    open("index.html", "w", encoding="utf-8").write("\n".join(parts) + "\n")
    print(f"gallery built: {len(items)} images, {len(months)} months")

if __name__ == "__main__":
    main()
