#!/usr/bin/env python3
"""Rebuild index.html from AtGames' package feed, looking up new packs on atgames.us."""
import datetime, html, json, re, time, unicodedata, urllib.error, urllib.request

FEED = "https://retro-api.atgames.net/api/store/v2/lu_apps/packages"
SHOP = "https://www.atgames.us/products.json?limit=250&page={}"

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


def tables_in(description):
    """The tables a store description lists, or [] unless the list is unmistakable.

    A wrong list is worse than none, so the names must sit under a "Tables included" style
    heading and their number must match the count the description states.
    """
    text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"(?i)<(br|/p|/li|/h\d|/div|/tr)[^>]*>", "\n", description or "")))
    lines = [" ".join(line.split()) for line in text.split("\n")]
    lines = [line for line in lines if line]
    stated = re.search(r"\b(\d{1,2}) (?:[\w'.™®-]+ ){0,4}?tables\b", " ".join(lines))
    heading = re.compile(r"(?i)^(tables included|in this pack|.{0,40}pinball pack \d+ includes):?$")
    start = next((i for i, line in enumerate(lines) if heading.match(line)), None)
    if not stated or start is None:
        return []
    names = []
    for line in lines[start + 1:]:
        if len(line) > 60 or line in names or "©" in line or re.match(r"(Game Code|Created|Content|Images|You can|Start)", line):
            break
        names.append(line)
    return names if len(names) == int(stated[1]) else []


def look_up(names):
    """Find the tables of packs that packs.json does not have yet."""
    wanted = {key(name): name for name in names}
    found = {}
    for page in range(1, 10):
        products = get(SHOP.format(page))["products"]
        for p in products:
            handle = p["handle"]
            if not re.search(r"l4k|lk4|4k-only|4k-pinball-only", handle):
                continue
            number = re.match(r"zaccaria-pinball-pack-(\d+)", handle)
            k = key(f"Legends 4K Pinball Pack {number[1]}" if number else p["title"])
            if k in wanted and (tables := tables_in(p["body_html"])):
                found[wanted[k]] = tables
        if len(products) < 250:
            break
    return found


def pack_contents(names):
    """packs.json, topped up from the store when a pack is missing from it."""
    with open("packs.json", encoding="utf-8") as f:
        stored = json.load(f)
    have = {key(name) for name in stored}
    missing = [name for name in names if key(name) not in have]
    if missing:
        try:
            found = look_up(missing)
        except Exception as e:  # The list itself must still update when the store is unreachable.
            print(f"::warning::Could not read the store: {e}")
            found = {}
        if found:
            stored.update(found)
            with open("packs.json", "w", encoding="utf-8") as f:
                json.dump(stored, f, ensure_ascii=False, indent=1)
            print("Added tables for:", ", ".join(found))
        for name in missing:
            if name not in found:
                print(f"::warning::Tables not listed yet, add to packs.json: {name}")
    return {key(name): tables for name, tables in stored.items()}


def main():
    rows, packs = releases()
    removed = {key(name) for name in REMOVED}
    for name in REMOVED:
        rows[key(name)] = name
    if len(rows) < 100:
        raise SystemExit("The feed returned too little data; index.html was left alone.")

    def natural(name):
        return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name.lower())]

    def series(name):
        return next((label for label, pattern in SERIES if re.search(pattern, name)), "Other")

    pack_names = sorted((rows[k] for k in packs), key=natural)
    contents = pack_contents(pack_names)
    # "(upcoming)" comes off a pack's table once the feed lists it as released.
    released = set(rows) - packs - removed

    def tables(name):
        return [t.removesuffix(" (upcoming)") if key(t) in released else t for t in contents.get(key(name), [])]

    data = {
        "packs": [{"n": n, "s": series(n), "t": tables(n)} for n in pack_names],
        "singles": [{"n": rows[k], "x": k in removed}
                    for k in sorted(set(rows) - packs, key=lambda k: natural(rows[k]))],
    }
    singles = len(data["singles"])
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

    today = datetime.date.today()
    page = TEMPLATE.replace("{{DATE}}", f"{today:%B} {today.day}, {today.year}").replace("{{DATA}}", blob)
    open("index.html", "w", encoding="utf-8").write(page)
    print(f"{len(packs)} packs, {singles} singles")


# Series shown on each pack card.
SERIES = [
    ("Williams", r"Williams"),
    ("Legends 4K", r"Legends 4K"),
    ("Gottlieb", r"Gottlieb"),
    ("TAITO", r"TAITO"),
    ("Natural History", r"Natural History"),
    ("Dr. Seuss", r"Seuss"),
    ("Licensed", r"Universal|Jurassic|DreamWorks|South Park|Star Trek|Tomb Raider|Godzilla|Gearbox"),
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
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Space+Grotesk:wght@500&display=swap">
<style>
:root{color-scheme:dark;--ink:#f1ede4;--bg:#0e0e0e;--muted:#9c978d;--rule:#2b2b2b;--orange:#ff5a1f}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:500 16px/1.4 "Space Grotesk",system-ui,sans-serif}
.wrap{max-width:1040px;margin-inline:auto;padding-inline:24px}
header{padding-block:56px 32px;text-align:center}
h1{margin:0;font:400 clamp(40px,9vw,96px)/.95 "Archivo Black",sans-serif;text-transform:uppercase;letter-spacing:-.03em;text-wrap:balance}
header p{margin:20px 0 0;color:var(--muted)}
.tools{display:flex;flex-wrap:wrap;border-block:3px solid var(--ink)}
input,button{font:inherit;color:inherit;background:none;border:0}
input{flex:1;min-width:220px;padding:16px 0;font-size:20px}
button{cursor:pointer;border-left:3px solid var(--rule);padding:14px 24px;text-transform:uppercase}
button i{font-style:normal;margin-left:8px;opacity:.65}
button[aria-pressed=true]{background:var(--orange);color:var(--bg)}
:focus-visible{outline:3px solid var(--orange);outline-offset:2px}
main{min-height:60vh;padding-bottom:56px}
ol,ul{list-style:none;margin:0;padding:0}
.packs{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr));align-items:start;border-left:3px solid var(--rule)}
.card{border-right:3px solid var(--rule);border-bottom:3px solid var(--rule)}
.head{display:flex;flex-direction:column;gap:6px;padding:20px;min-height:190px}
summary{cursor:pointer;list-style:none}
summary::-webkit-details-marker{display:none}
summary:hover,details[open]{background:#181818}
.head b{font:400 21px/1.15 "Archivo Black",sans-serif;text-transform:uppercase;font-weight:400}
.series{color:var(--muted);text-transform:uppercase}
.foot{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;margin-top:auto;padding-top:12px}
.count{display:flex;align-items:baseline;gap:8px;color:var(--orange)}
.count strong{font:400 34px/1 "Archivo Black",sans-serif}
.count span{text-transform:uppercase}
.hint{border:2px solid var(--ink);padding:6px 12px;font-size:14px;text-transform:uppercase;white-space:nowrap}
.hint::after{content:"Show tables +"}
summary:hover .hint{background:var(--orange);border-color:var(--orange);color:var(--bg)}
details[open] .hint::after{content:"Hide tables −"}
details ul{padding:0 20px 18px}
details li{border-top:1px solid var(--rule);padding:6px 0}
.singles{columns:3 280px;column-gap:32px;counter-reset:n;padding-top:12px}
.singles li{counter-increment:n;position:relative;break-inside:avoid;border-bottom:1px solid var(--rule);padding:10px 0 10px 48px}
.singles li::before{content:counter(n,decimal-leading-zero);position:absolute;left:0;color:var(--orange)}
.singles b{font-weight:500}
.singles em{display:block;font-style:normal;font-size:13px;color:var(--orange)}
.singles .gone b{color:var(--muted)}
.none{padding-top:32px;color:var(--muted)}
@media (max-width:600px){
input{flex-basis:100%;border-bottom:3px solid var(--rule)}
button{flex:1;border-left:0}
button+button{border-left:3px solid var(--rule)}
}
footer{border-top:3px solid var(--ink);padding-block:24px 48px;color:var(--muted);font-size:14px;text-align:center}
</style>
</head>
<body>
<header class="wrap">
<h1>Legends 4KP Table List</h1>
<p>Pinball releases in AtGames' package feed. Last checked {{DATE}}.</p>
</header>
<div class="wrap">
<div class="tools">
<input id="q" type="search" placeholder="Search tables and packs" aria-label="Search tables and packs">
<button data-tab="packs">Packs<i></i></button>
<button data-tab="singles">Single tables<i></i></button>
</div>
</div>
<main class="wrap" id="out"></main>
<footer class="wrap">Unofficial fan list, not affiliated with AtGames. Built-in tables may be missing.</footer>
<script>
const DATA = {{DATA}};
const $ = s => document.querySelector(s);
const norm = t => t.normalize("NFKD").toLowerCase().replace(/[^a-z0-9]/g, "");
const esc = t => t.replace(/&/g, "&amp;").replace(/</g, "&lt;");
let tab = "packs";

function card(p, q) {
  const head = `<b>${esc(p.n)}</b><span class="series">${esc(p.s)}</span>`;
  if (!p.t.length) return `<div class="card"><div class="head">${head}<span class="foot">Tables not listed yet</span></div></div>`;
  // Open a pack when the search matched one of its tables rather than its name.
  const open = q && !norm(p.n).includes(q) ? " open" : "";
  return `<details class="card"${open}><summary class="head">${head}<span class="foot">` +
    `<span class="count"><strong>${p.t.length}</strong><span>tables</span></span><span class="hint"></span></span></summary>` +
    `<ul>${p.t.map(t => `<li>${esc(t)}</li>`).join("")}</ul></details>`;
}

function render() {
  const q = norm($("#q").value);
  const hit = {
    packs: DATA.packs.filter(p => [p.n, ...p.t].some(v => norm(v).includes(q))),
    singles: DATA.singles.filter(s => norm(s.n).includes(q))
  };
  for (const b of document.querySelectorAll("[data-tab]")) {
    b.setAttribute("aria-pressed", b.dataset.tab === tab);
    b.querySelector("i").textContent = hit[b.dataset.tab].length;
  }
  const list = hit[tab];
  $("#out").innerHTML = !list.length ? '<p class="none">Nothing matches on this tab. Try the other one or a shorter search.</p>'
    : tab === "packs" ? `<div class="packs">${list.map(p => card(p, q)).join("")}</div>`
    : `<ol class="singles">${list.map(s => `<li${s.x ? ' class="gone"' : ""}><b>${esc(s.n)}</b>` +
        `${s.x ? "<em>No longer available (Removed Due To Licensing)</em>" : ""}</li>`).join("")}</ol>`;
}

$("#q").addEventListener("input", render);
for (const b of document.querySelectorAll("[data-tab]")) b.addEventListener("click", () => { tab = b.dataset.tab; render(); });
render();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
