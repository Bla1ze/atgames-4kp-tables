#!/usr/bin/env python3
"""Rebuild index.html from AtGames' package feed."""
import datetime, html, json, re, time, unicodedata, urllib.error, urllib.request

FEED = "https://pinballtables.pages.dev/api/packages"

# The feed marks these unreleased, so they are added by hand.
REMOVED = ["Williams™ Pinball: World Cup Soccer", "MY LITTLE PONY Pinball"]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 table-list"})
    for wait in (15, 45, 90, None):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or wait is None:
                raise
            time.sleep(wait)


def clean(name):
    return re.sub(r"\s+(HDP|4K)$", "", re.sub(r"\s+", " ", name).strip())


def key(name):
    """Reduce a name to a comparable form, so duplicates merge."""
    s = re.sub(r"<[^>]+>|\([^)]*\)|[™®©]", " ", name)
    s = unicodedata.normalize("NFKD", s).lower().replace("’", "").replace("'", "")
    s = re.sub(r"\b(preorder|legends (single|mini)( premium)? pack|single pack)\b", " ", s)
    s = re.sub(r"^\s*(zaccaria|williams)\b", " ", s)
    s = re.sub(r"legends\s+4k\s+pinball\s+pack", "pinball pack", s)
    s = re.sub(r"\b(4k|hdp|pinball|the|table)\b|\bvs\.", lambda m: "vs" if m[0] == "vs." else " ", s)
    return "".join(re.findall(r"[a-z0-9+]", s))


def releases():
    rows, packs = {}, set()
    for x in get(FEED)["packages"]:
        if str(x["models"]) != "3588" or not x["released"]:
            continue
        name = clean(x.get("displayName") or x["name"])
        if "Coming Soon" in name:
            continue
        if name == "Pinball Primal Carnage Retro":
            name = "Primal Carnage Retro"
        k = key(name)
        rows.setdefault(k, name)
        if "mini_pack" in x["package"] or re.search(r"\b(pack|volume|bundle|tables)\b", name, re.I):
            packs.add(k)
    return rows, packs


def main():
    rows, packs = releases()
    removed = {key(name) for name in REMOVED}
    for name in REMOVED:
        rows[key(name)] = name
    if len(rows) < 100:
        raise SystemExit("The feed returned too little data; index.html was left alone.")

    def natural(k):
        return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", rows[k].lower())]

    def item(k):
        name = html.escape(rows[k])
        if k in removed:
            return f'<li class="gone">{name}<small>No longer available (Removed Due To Licensing)</small></li>'
        return f'<li class="lit">{name}</li>'

    def section(ident, title, keys, by_letter):
        groups = {}
        for k in sorted(keys, key=natural):
            first = rows[k][0].upper()
            groups.setdefault((first if first.isalpha() else "#") if by_letter else "", []).append(item(k))
        out = "".join(
            '<div class="group">' + (f"<h3>{g}</h3>" if g else "") + f'<ul>{"".join(v)}</ul></div>'
            for g, v in groups.items())
        cls = "letters" if by_letter else "packs"
        return f'<section id="{ident}"><h2>{title} <span></span></h2><div class="{cls}">{out}</div></section>'

    def reels(n):
        return f'<span class="reels" aria-hidden="true">{"".join(f"<i>{d}</i>" for d in str(n))}</span><span class="sr">{n}</span>'

    body = section("packs", "Multi-table packs", packs, False) + section("singles", "Single titles", set(rows) - packs, True)
    today = datetime.date.today()
    page = TEMPLATE.replace("{{BODY}}", body).replace("{{SINGLES}}", reels(len(rows) - len(packs))).replace("{{PACKS}}", reels(len(packs))).replace("{{DATE}}", f"{today:%B} {today.day}, {today.year}")
    open("index.html", "w", encoding="utf-8").write(page)
    print(f"{len(packs)} packs, {len(rows) - len(packs)} singles")


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Legends 4KP Table List</title>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:wght@400;500;700&family=Shrikhand&display=swap">
<style>
:root{color-scheme:dark;--glass:#17245c;--deep:#0d1540;--ink:#f3f5ff;--dim:#a9b3e0;--lamp:#ffc62e;--red:#ff5d52;--teal:#3fd0bd;--rule:#2d3b7d}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--glass);color:var(--ink);font:500 17px/1.4 "Barlow Semi Condensed",system-ui,sans-serif}
.wrap{max-width:1120px;margin:auto;padding:0 24px}
header{position:relative;overflow:hidden;background:var(--deep);text-align:center;padding:64px 0 44px;border-bottom:6px solid var(--lamp);box-shadow:0 12px 0 var(--red)}
header::before{content:"";position:absolute;left:50%;top:100%;width:2400px;height:2400px;translate:-50% -50%;background:repeating-conic-gradient(#1b2a6b 0 5deg,transparent 5deg 10deg)}
header .wrap{position:relative}
h1{text-wrap:balance;font:400 clamp(2.6rem,8vw,5.4rem)/1.05 Shrikhand,Georgia,serif;margin:0;color:var(--lamp);text-shadow:3px 3px 0 var(--red),6px 6px 0 #05092a}
header p{margin:18px auto 0;max-width:34em;font-size:1.2rem}
.score{display:flex;justify-content:center;gap:40px;flex-wrap:wrap;margin-top:30px}
.score div{display:flex;flex-direction:column;align-items:center;gap:8px}
.reels{display:flex;gap:4px;padding:7px;background:#05092a;border:2px solid var(--lamp);border-radius:10px}
.reels i{font:700 2.4rem/1 "Barlow Semi Condensed",sans-serif;width:1.35em;padding:.2em 0;border-radius:4px;color:#141414;background:linear-gradient(#8d8a80,#fffdf4 35% 65%,#8d8a80)}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.bar{position:sticky;top:0;z-index:2;background:var(--deep);border-bottom:1px solid var(--rule);margin-top:12px}
.bar .wrap{display:flex;gap:12px 20px;flex-wrap:wrap;align-items:center;padding-block:12px}
input[type=search]{flex:1;min-width:220px;font:inherit;padding:9px 16px;border:2px solid var(--rule);border-radius:99px;background:#05092a;color:inherit}
fieldset{border:0;margin:0;padding:0;display:flex;gap:6px;flex-wrap:wrap}
fieldset label{cursor:pointer;padding:6px 14px 6px 10px;border:2px solid var(--rule);border-radius:99px;display:flex;align-items:center;gap:8px}
fieldset label:has(:checked){border-color:var(--lamp);background:#222f70}
fieldset label:has(:focus-visible),input[type=search]:focus-visible,a:focus-visible{outline:3px solid var(--teal);outline-offset:2px}
fieldset input{position:absolute;opacity:0;pointer-events:none}
fieldset label::before,li::before{content:"";width:13px;height:13px;border-radius:50%;border:2px solid #56639f;flex:none}
li.lit::before{border-color:#fff0b8;background:var(--lamp);box-shadow:0 0 9px 1px #ffc62e99}
.f-gone::before,li.gone::before{border-color:#ffb3ad;background:var(--red)}
.f-all::before{display:none}
nav{display:flex;gap:18px}
nav a{color:var(--teal);font-weight:700}
main{padding-top:8px;min-height:60vh}
section{scroll-margin-top:130px}
h2{font:400 2rem/1.2 Shrikhand,Georgia,serif;margin:40px 0 18px}
h2 span{font:500 1.1rem "Barlow Semi Condensed",sans-serif;color:var(--dim)}
.packs ul{columns:3 280px;column-gap:36px}
.letters{columns:3 280px;column-gap:36px}
.group h3{font:400 2.1rem/1 Shrikhand,Georgia,serif;color:var(--teal);margin:0 0 4px;padding:14px 0 6px;border-bottom:3px solid var(--teal);break-after:avoid}
ul{list-style:none;margin:0;padding:0}
li{display:flex;flex-wrap:wrap;align-items:baseline;column-gap:11px;padding:7px 2px;border-bottom:1px solid var(--rule);break-inside:avoid}
li::before{translate:0 1px}
li.gone{color:var(--dim)}
li.gone small{flex-basis:100%;padding-left:24px;color:var(--red);font-size:.9rem}
li[hidden],.group[hidden],section[hidden]{display:none}
#none{margin:48px 0;font-size:1.2rem}
footer{margin-top:56px;padding-block:28px 48px;color:var(--dim);font-size:.95rem;border-top:6px solid var(--red)}
footer p{max-width:44em;margin:6px 0}
@media (max-width:600px){header{padding-top:40px}.bar{position:static}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
</style>
</head>
<body>
<header>
<div class="wrap">
<h1>Legends 4KP Table List</h1>
<p>Every pinball release in AtGames' package feed for the Legends 4KP, as of {{DATE}}.</p>
<div class="score">
<div>{{SINGLES}} single titles</div>
<div>{{PACKS}} multi-table packs</div>
</div>
</div>
</header>
<div class="bar">
<div class="wrap">
<input id="q" type="search" placeholder="Search tables and packs" aria-label="Search tables and packs">
<fieldset aria-label="Show">
<label class="f-all"><input type="radio" name="f" value="" checked>All</label>
<label class="f-gone"><input type="radio" name="f" value="gone">Removed</label>
</fieldset>
<nav><a href="#packs">Packs</a><a href="#singles">Singles</a></nav>
</div>
</div>
<main class="wrap">
{{BODY}}
<p id="none" hidden>No tables match. Try a shorter search or choose All.</p>
</main>
<footer>
<div class="wrap">
<p>A red lamp means the table is no longer available.</p>
<p>Unofficial fan list, not affiliated with AtGames. Pack contents are not listed, and built-in tables may be missing.</p>
</div>
</footer>
<script>
const q = document.getElementById("q"), none = document.getElementById("none");
const norm = t => t.normalize("NFKD").toLowerCase().replace(/[^a-z0-9]/g, "");
function filter() {
  const want = document.querySelector("[name=f]:checked").value;
  let total = 0;
  for (const section of document.querySelectorAll("section")) {
    let n = 0;
    for (const group of section.querySelectorAll(".group")) {
      let g = 0;
      for (const li of group.querySelectorAll("li")) {
        li.hidden = !norm(li.firstChild.textContent).includes(norm(q.value)) || (want && !li.classList.contains(want));
        if (!li.hidden) g++;
      }
      group.hidden = !g;
      n += g;
    }
    section.querySelector("h2 span").textContent = n;
    section.hidden = !n;
    total += n;
  }
  none.hidden = total > 0;
}
document.addEventListener("input", filter);
filter();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
