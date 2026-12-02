#!/usr/bin/env python3
"""『6駅先の職業』60職 → 70職へ index.html を直接パッチする（patch-60.py の方式を踏襲）。
入力: jobs-70-new.json（新規10職のJOBS/EDGES/REASON）、imgs-70.json（職ID→画像ファイルパス）
出力: index-70.html（検証用。検証後に index.html へ上書きする）
※スコア関連（HUBS/RARES は固定リスト）には一切触らない。
"""
import base64
import io
import json
import re
from PIL import Image

GAME = "/home/hatch/workspace/occupation-game"
ORDER = ["jieitai", "kisha", "uchuu", "soccer", "mangaka",
         "kishou", "bengoshi", "programmer", "seiyuu", "kagakusha"]
RUBY70 = {"jieitai": "じえいたいいん", "kisha": "しんぶんきしゃ", "uchuu": "うちゅうひこうし",
          "soccer": "プロサッカーせんしゅ", "mangaka": "まんがか", "kishou": "きしょうよほうし",
          "bengoshi": "べんごし", "seiyuu": "せいゆう", "kagakusha": "かがくしゃ"}

new = json.load(open(f"{GAME}/jobs-70-new.json", encoding="utf-8"))
imgs = json.load(open(f"{GAME}/imgs-70.json", encoding="utf-8"))
assert set(imgs.keys()) == set(ORDER), f"imgs keys mismatch: {set(imgs.keys()) ^ set(ORDER)}"
assert set(new["jobs"].keys()) == set(ORDER)
assert len(new["edges"]) == 28, len(new["edges"])
assert len(new["reasons"]) == 28, len(new["reasons"])

def b64(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((680, 680))
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=80)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()

html = open(f"{GAME}/index.html", encoding="utf-8").read()
orig_len = len(html)

# --- 1. IMG JSON: 最後のキー cleaning の直後に10件追加 ---
img_parts = []
for k in ORDER:
    data = b64(imgs[k])
    print(f"img {k}: {imgs[k]} -> {len(data)//1024} KB")
    img_parts.append(f', "{k}": "{data}"')
m = re.search(r'("cleaning": "data:image/webp;base64,[A-Za-z0-9+/=]+)"', html)
assert m, "cleaning IMG entry not found"
html = html[:m.end()] + "".join(img_parts) + html[m.end():]

# --- 2. JOBS: cleaning 行の直後に10件追加 ---
def esc(s):
    return s.replace("'", "\\'")
job_lines = []
for k in ORDER:
    j = new["jobs"][k]
    mo = ",".join(f"'{esc(x)}'" for x in j["motto"])
    job_lines.append(f"{k}: {{ name:'{esc(j['name'])}', desc:'{esc(j['desc'])}', pop:'{esc(j['pop'])}', motto:[{mo}]}}")
anchor = ("cleaning: { name:'クリーニング店', desc:'服の汚れを落としてきれいにする店。制服もスーツも、ここでよみがえる。', "
          "pop:'全国に約10万人 ― 約1,200人に1人', motto:['汚れ落とし','服がよみがえる','まちの店']}")
assert anchor in html, "cleaning JOBS anchor not found"
html = html.replace(anchor, anchor + ",\n" + ",\n".join(job_lines), 1)

# --- 3. RUBY: cleaning エントリの直後に9件追加（programmer はカタカナのみのため無し） ---
ruby_str = ", ".join(f"{k}:'{v}'" for k, v in RUBY70.items())
anchor_rb = "cleaning:'クリーニングてん' };"
assert html.count(anchor_rb) == 1, "RUBY anchor not found"
html = html.replace(anchor_rb, "cleaning:'クリーニングてん', " + ruby_str + " };", 1)

# --- 4. EDGES: 最終行 ['cleaning','wedding'] の直後に28本追加 ---
edge_str = ",".join(f"['{a}','{b}']" for a, b in new["edges"])
anchor_e = "['cleaning','wedding']\n];"
assert anchor_e in html, "EDGES anchor not found"
html = html.replace(anchor_e, "['cleaning','wedding'],\n" + edge_str + "\n];", 1)

# --- 5. REASON: 最終エントリの直後に28件追加 ---
reason_str = ", ".join(f"'{k}':'{v}'" for k, v in new["reasons"].items())
anchor_r = "'shiyakusho|sougiya':'死亡届の手続き'\n};"
assert anchor_r in html, "REASON anchor not found"
html = html.replace(anchor_r, "'shiyakusho|sougiya':'死亡届の手続き', " + reason_str + "\n};", 1)

# --- 6. 表記: 60 → 70 ---
assert html.count("職業60・5ゲーム勝負") == 1
html = html.replace("職業60・5ゲーム勝負", "職業70・5ゲーム勝負")
assert html.count("登場する60の職業") == 1
html = html.replace("登場する60の職業", "登場する70の職業")

# --- 7. 静的セクションの職業一覧に10件追加（ギャラリーページへのリンク付き） ---
items = "".join(
    f'<li><a href="https://tklabo-caremane.github.io/gallery/{k}.html">{new["jobs"][k]["name"]}</a>'
    f'：{new["jobs"][k]["desc"]}（{new["jobs"][k]["pop"]}）</li>'
    for k in ORDER)
anchor_s = "</ul></details>"
assert html.count(anchor_s) == 1, f"static list anchor count: {html.count(anchor_s)}"
html = html.replace(anchor_s, items + "</ul></details>", 1)

out = f"{GAME}/index-70.html"
open(out, "w", encoding="utf-8").write(html)
print(f"saved {out}: {orig_len//1024} KB -> {len(html)//1024} KB")
