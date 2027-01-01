#!/usr/bin/env python3
"""Rebuild index.html from AtGames' package feed."""
import datetime, html, json, os, re, time, unicodedata, urllib.error, urllib.request

FEED = "https://retro-api.atgames.net/api/store/v2/lu_apps/packages"

# The feed marks these unreleased, so they are added by hand.
REMOVED = ["Williams™ Pinball: World Cup Soccer", "MY LITTLE PONY Pinball"]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "table-list", "Accept": "application/json"})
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

    def natural(text):
        return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", text.lower())]

    def row(k):
        name = html.escape(rows[k])
        gone = k in removed
        note = "<small>No longer available (Removed Due To Licensing)</small>" if gone else ""
        cls = ' class="gone"' if gone else ""
        return f'<li{cls} data-s="{name}"><b>{name}</b>{note}</li>'

    def tile(name):
        label, colors = next(((s, c) for s, pattern, c in SERIES if re.search(pattern, name)), ("Pinball pack", "#4b5b78,#2b3448"))
        a, b = colors.split(",")
        tables = contents.get(name, [])
        head = f'<em aria-hidden="true">{label[0]}</em><span><b>{html.escape(name)}</b><small>{label}</small></span>'
        if tables:
            head = (f'<details><summary>{head.replace("</small>", f", {len(tables)} tables</small>")}</summary>'
                    f'<ul>{"".join(f"<li>{html.escape(t)}</li>" for t in tables)}</ul></details>')
        search = html.escape("|".join([name, *tables]))
        return f'<li data-s="{search}" style="--a:{a}">{head}</li>'

    letters = {}
    for k in sorted(set(rows) - packs, key=lambda k: natural(rows[k])):
        first = rows[k][0].upper()
        letters.setdefault(first if first.isalpha() else "#", []).append(row(k))

    def group(label, items):
        return f'<div class="group"><h3>{label}</h3><ul>{"".join(items)}</ul></div>'

    # Checked by hand against AtGames' pack descriptions; a pack missing here shows without its tables.
    with open("packs.json", encoding="utf-8") as f:
        contents = json.load(f)
    order = [s for s, _, _ in SERIES]
    def by_series(k):
        return next((i for i, (_, p, _) in enumerate(SERIES) if re.search(p, rows[k])), len(order)), natural(rows[k])

    singles = len(rows) - len(packs)
    body = (f'<section id="packs"><h2>Packs <span>{len(packs)}</span></h2><div class="group"><ul class="tiles">'
            + "".join(tile(rows[k]) for k in sorted(packs, key=by_series)) + "</ul></div></section>"
            f'<section id="singles"><h2>Single tables <span>{singles}</span></h2>'
            + "".join(group(letter, items) for letter, items in letters.items()) + "</section>")

    today = datetime.date.today()
    page = TEMPLATE.replace("{{BODY}}", body).replace("{{SINGLES}}", str(singles)).replace("{{PACKS}}", str(len(packs))).replace("{{DATE}}", f"{today:%B} {today.day}, {today.year}")
    # A new date alone is not a change, so "as of" stays the day the list last changed.
    dateless = lambda text: re.sub(r"as of \w+ \d+, \d{4}", "", text)
    if os.path.exists("index.html") and dateless(open("index.html", encoding="utf-8").read()) == dateless(page):
        print("No change.")
        return
    open("index.html", "w", encoding="utf-8").write(page)
    print(f"{len(packs)} packs, {singles} singles")


# Pack tiles are colored and ordered by series.
SERIES = [
    ("Williams", r"Williams", "#b3262e,#6d1220"),
    ("Legends 4K", r"Legends 4K", "#1f5fc4,#14306b"),
    ("Gottlieb", r"Gottlieb", "#a4620d,#5e3406"),
    ("TAITO", r"TAITO", "#c2410c,#7a1f0b"),
    ("Natural History", r"Natural History", "#1d7a52,#0d442f"),
    ("Dr. Seuss", r"Seuss", "#0f7c94,#0a4456"),
    ("Licensed", r"Universal|Jurassic|DreamWorks|South Park|Star Trek|Tomb Raider|Godzilla|Gearbox", "#6b3fb5,#35206b"),
]


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Legends 4KP Table List</title>
<meta name="description" content="Pinball tables and packs released for the AtGames Legends 4KP.">
<meta property="og:type" content="website">
<meta property="og:title" content="Legends 4KP Table List">
<meta property="og:description" content="Pinball tables and packs released for the AtGames Legends 4KP.">
<meta property="og:url" content="https://bla1ze.github.io/atgames-4kp-tables/">
<meta property="og:image" content="https://bla1ze.github.io/atgames-4kp-tables/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Legends 4KP Table List">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@600;800&display=swap">
<style>
:root{color-scheme:dark;--card:rgb(255 255 255/.09);--rim:rgb(255 255 255/.18);--muted:#c3cbdd}
*{box-sizing:border-box}
body{margin:0;background:#0c0e14;color:#fff;font:600 15px/1.4 Inter,system-ui,sans-serif}
body::before{content:"";position:fixed;inset:-80px;z-index:-1;filter:blur(70px);background:
 radial-gradient(40% 38% at 12% 8%,#3f6fd1,transparent 70%),
 radial-gradient(36% 40% at 90% 22%,#8a4fd0,transparent 70%),
 radial-gradient(45% 40% at 70% 92%,#c2466e,transparent 70%),
 radial-gradient(40% 40% at 8% 80%,#17807f,transparent 70%),
 linear-gradient(#1e2230,#0a0c12)}
.wrap{max-width:1120px;margin:auto;padding:0 24px}
header{padding:56px 0 20px}
h1{margin:0;font-weight:800;font-size:clamp(2.1rem,5.5vw,3.4rem);line-height:1.1;letter-spacing:-.025em}
header p{margin:10px 0 0;color:var(--muted)}
header strong{color:#fff}
.bar{position:sticky;top:0;z-index:2;padding:12px 0}
input{width:100%;font:inherit;padding:14px 22px;border:1px solid var(--rim);border-radius:99px;background:rgb(30 34 48/.55);backdrop-filter:blur(24px) saturate(1.4);-webkit-backdrop-filter:blur(24px) saturate(1.4);color:#fff;box-shadow:0 10px 30px rgb(0 0 0/.3)}
input::placeholder{color:var(--muted)}
input:focus-visible{outline:2px solid #fff;outline-offset:2px}
main{padding-bottom:40px;min-height:60vh}
h2{font-weight:800;font-size:1.5rem;letter-spacing:-.015em;margin:36px 0 14px}
h2 span{margin-left:8px;color:var(--muted);font-weight:600;font-size:1rem}
h3{font-weight:800;font-size:1.05rem;margin:24px 0 10px;padding-left:4px;color:var(--muted)}
ul{list-style:none;margin:0;padding:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
li{background:var(--card);border:1px solid var(--rim);border-radius:18px;padding:16px 18px;display:flex;flex-direction:column;gap:10px}
li b{font-weight:600;font-size:1rem}
.tiles{align-items:start}
.tiles>li{padding:14px;min-height:80px;justify-content:center}
.tiles>li:not(:has(details)),summary{display:flex;flex-direction:row;align-items:center;gap:14px}
summary{cursor:pointer;list-style:none}
summary::-webkit-details-marker{display:none}
summary::after{content:"";flex:none;margin-left:auto;width:7px;height:7px;border:solid currentColor;border-width:0 2px 2px 0;rotate:45deg;opacity:.7}
details[open] summary::after{rotate:225deg}
summary:focus-visible{outline:2px solid currentColor;outline-offset:4px;border-radius:8px}
details ul{display:block;margin-top:12px;border-top:1px solid rgb(127 127 127/.35);padding-top:6px}
details li{display:block;background:none;border:0;border-radius:0;padding:3px 0;font-size:.875rem}
.tiles em{flex:none;width:46px;height:46px;border-radius:13px;display:grid;place-items:center;font:800 1.25rem Inter,sans-serif;background:color-mix(in srgb,var(--a) 70%,transparent);border:1px solid var(--rim)}
.tiles span{display:flex;flex-direction:column;gap:2px;min-width:0}
.tiles small{color:var(--muted);font-size:.8rem}
li.gone{background:rgb(0 0 0/.22);border-style:dashed}
li.gone b{color:var(--muted)}
li.gone small{color:#ff8a96;font-size:.8rem}
@media (hover:hover){
 li:not(.gone):not(details li):hover{background:rgb(255 255 255/.9);color:#121418;box-shadow:0 0 28px rgb(255 255 255/.25)}
 .tiles li:hover em{background:var(--a);color:#fff}
 .tiles li:hover small{color:#4a5060}
}
li[hidden],.group[hidden],section[hidden]{display:none}
#none{color:var(--muted);margin-top:32px}
footer{border-top:1px solid var(--rim);background:rgb(0 0 0/.25);padding:24px 0 48px;color:var(--muted);font-size:.85rem}
</style>
</head>
<body>
<header>
<div class="wrap">
<h1>Legends 4KP Table List</h1>
<p><strong>{{SINGLES}} single tables</strong> and <strong>{{PACKS}} packs</strong> in AtGames' package feed, as of {{DATE}}.</p>
</div>
</header>
<div class="bar"><div class="wrap"><input id="q" type="search" placeholder="Search tables and packs" aria-label="Search tables and packs"></div></div>
<main class="wrap">
{{BODY}}
<p id="none" hidden>No tables match your search.</p>
</main>
<footer><div class="wrap">Unofficial fan list, not affiliated with AtGames. Built-in tables may be missing.</div></footer>
<script>
const q = document.getElementById("q"), none = document.getElementById("none");
const norm = t => t.normalize("NFKD").toLowerCase().replace(/[^a-z0-9|]/g, "");
q.addEventListener("input", () => {
  const want = norm(q.value);
  let total = 0;
  for (const section of document.querySelectorAll("section")) {
    let n = 0;
    for (const group of section.querySelectorAll(".group")) {
      let g = 0;
      for (const li of group.querySelectorAll(":scope > ul > li")) {
        li.hidden = !norm(li.dataset.s).includes(want);
        // Open a pack when the match is one of its tables rather than its name.
        const details = li.querySelector("details");
        if (details) {
          const [name, ...tables] = norm(li.dataset.s).split("|");
          details.open = !!want && !name.includes(want) && tables.some(t => t.includes(want));
        }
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
});
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
