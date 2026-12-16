#!/usr/bin/env python3
"""造物工坊图册：枚举全部图片仓，生成按月分组、可按分类筛选的静态画廊页。"""
import html, json, os, re, urllib.request
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
RAW = "https://raw.githubusercontent.com/MiuWaiban"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

# 分类：图册 / 地图 / 天文 / 谜题 / 知识
# 每条来源：(仓库, 路径正则(捕获组1=日期, 组2=子类型或空), {子类型: (标签, 分类)} 或固定 (标签, 分类))
SOURCES = [
    ("daily-picture", r"pictures/(\d{4}-\d{2}-\d{2})-(nasa|bing|cloud)\.jpg$",
     {"nasa": ("NASA 天文图", "图册"), "bing": ("Bing 壁纸", "图册"), "cloud": ("卫星云图", "图册")}),
    ("daily-picture", r"cloud-anim/(\d{4}-\d{2}-\d{2})\.gif$", ("云图动画", "地图")),
    ("daily-art", r"art/\d{4}/\d{2}/(\d{4}-\d{2}-\d{2})\.(?:jpg|png|gif)$", ("程序画", "图册")),
    ("daily-art", r"wallpapers/(\d{4}-\d{2})-desktop\.jpg$", ("月历壁纸", "图册")),
    ("solar-term", r"cards/(\d{4}-\d{2}-\d{2})\.png$", ("节气卡", "知识")),
    ("daily-map-projection", r"maps/\d{4}/\d{2}/(\d{4}-\d{2}-\d{2})\.(?:jpg|png)$", ("地图投影", "地图")),
    ("daily-terrain", r"terrain/\d{4}/\d{2}/(\d{4}-\d{2}-\d{2})\.(?:jpg|png)$", ("地形山水", "地图")),
    ("quake-world", r"maps/(\d{4}-\d{2}-\d{2})\.(?:png|jpg)$", ("强震地图", "地图")),
    ("daily-sky", r"sky/\d{4}/\d{2}/(\d{4}-\d{2}-\d{2})\.(?:png|jpg)$", ("当晚星图", "天文")),
    ("daily-sky", r"moon/(\d{4}-\d{2}-\d{2})\.(?:png|jpg)$", ("月相图", "天文")),
    ("daily-puzzle", r"puzzles/\d{4}/\d{2}/(\d{4}-\d{2}-\d{2})\.(?:png|jpg)$", ("每日谜题", "谜题")),
]
CATEGORIES = ["图册", "地图", "天文", "谜题", "知识"]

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
    items = []  # (date, label, category, url)
    for repo, pattern, mapping in SOURCES:
        rx = re.compile(pattern)
        for p in tree_paths(repo):
            m = rx.match(p)
            if not m:
                continue
            if isinstance(mapping, dict):
                label, cat = mapping[m.group(2)]
            else:
                label, cat = mapping
            items.append((m.group(1), label, cat, f"{RAW}/{repo}/main/{p}"))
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
.filters{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0 4px}
.filters button{background:var(--card);color:var(--fg);border:1px solid var(--border);border-radius:999px;padding:5px 16px;font-size:14px;cursor:pointer}
.filters button.active{background:var(--accent);border-color:var(--accent);color:#ffffff}
h2{font-size:18px;margin:34px 0 14px;border-bottom:1px solid var(--border);padding-bottom:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}
figure{margin:0;background:var(--card);border:1px solid var(--border);border-radius:8px;overflow:hidden}
figure a{display:block}
figure img{width:100%;height:180px;object-fit:cover;display:block}
figcaption{padding:8px 10px;font-size:13px;color:var(--sub);display:flex;justify-content:space-between;align-items:center}
.tag{color:var(--accent);border:1px solid var(--accent);border-radius:999px;padding:1px 8px;font-size:12px}
.hidden{display:none}
footer{margin-top:44px;color:var(--sub);font-size:13px;border-top:1px solid var(--border);padding-top:14px}
a{color:var(--accent);text-decoration:none}
"""

JS = """
<script>
document.querySelectorAll('.filters button').forEach(function(btn){
  btn.addEventListener('click', function(){
    document.querySelectorAll('.filters button').forEach(function(b){ b.classList.remove('active'); });
    btn.classList.add('active');
    var f = btn.getAttribute('data-filter');
    document.querySelectorAll('figure[data-cat]').forEach(function(fig){
      fig.classList.toggle('hidden', f !== '全部' && fig.getAttribute('data-cat') !== f);
    });
    document.querySelectorAll('section.month').forEach(function(sec){
      var any = sec.querySelector('figure[data-cat]:not(.hidden)');
      sec.classList.toggle('hidden', !any);
    });
  });
});
</script>
"""

def main():
    items = collect()
    now = datetime.now(CST)
    months = {}
    for date, label, cat, url in items:
        months.setdefault(date[:7], []).append((date, label, cat, url))
    counts = {c: sum(1 for it in items if it[2] == c) for c in CATEGORIES}

    parts = [
        "<!DOCTYPE html>",
        '<html lang="zh-CN"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>造物工坊图册</title>",
        f"<style>{CSS}</style></head><body><main>",
        "<h1>造物工坊图册</h1>",
        f'<p class="sub">造物工坊全部图片的合集，共 {len(items)} 张 · 点击图片查看原图 · <a href="https://github.com/MiuWaiban">造物工坊主页</a></p>',
        '<div class="filters">',
        f'<button class="active" data-filter="全部">全部 {len(items)}</button>',
    ]
    for c in CATEGORIES:
        parts.append(f'<button data-filter="{c}">{c} {counts[c]}</button>')
    parts.append("</div>")

    for month in sorted(months, reverse=True):
        parts.append(f'<section class="month"><h2>{month}</h2>')
        parts.append('<div class="grid">')
        for date, label, cat, url in months[month]:
            parts.append(
                f'<figure data-cat="{cat}"><a href="{html.escape(url)}" target="_blank" rel="noopener">'
                f'<img src="{html.escape(url)}" alt="{label} {date}" loading="lazy"></a>'
                f'<figcaption><span>{date}</span><span class="tag">{label}</span></figcaption></figure>'
            )
        parts.append("</div></section>")
    parts.append(
        f"<footer>图片来源：NASA 每日天文图、Bing 每日壁纸、向日葵气象卫星云图与云图动画、程序画、月历壁纸、节气卡、地图投影、地形山水、"
        f"全球强震地图、星图、月相图与每日谜题（谜题答案在谜题仓库内）。"
        f"本页每日自动更新，最近生成于 {now:%Y-%m-%d %H:%M}（北京时间）。</footer>"
    )
    parts.append(JS)
    parts.append("</main></body></html>")
    open("index.html", "w", encoding="utf-8").write("\n".join(parts) + "\n")
    print(f"gallery built: {len(items)} images, {len(months)} months, counts={counts}")

if __name__ == "__main__":
    main()
