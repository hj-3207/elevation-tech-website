"""
Idaho data for the Draw Odds pages (stage 1: download; --assemble: build the page data).

Idaho Fish and Game (IDFG) runs controlled hunts as a pure random draw: no preference or bonus
points. Deer, elk, pronghorn, bear and turkey applicants list a 1st and a 2nd choice; 2nd
choices only draw tags the 1st choices left. Moose, bighorn sheep and mountain goat work the
same way. A second drawing (July or August) gives out tags nobody claimed ("Draw 2").

Everything comes from IDFG's Hunt Planner (https://idfg.idaho.gov/ifwis/huntplanner/):
  - api/1.1/odds/?biggame=<id>&yr=<year>&draw=<1|2>   JSON, one row per controlled hunt:
        1st/2nd-choice applicants and tags drawn, residents' and nonresidents' 1st-choice
        applicants and tags.
  - api/1.1/list/?game=<id>&start=..&end=..            JSON, one row per hunt and season window:
        season kind ("Controlled Hunt Antlered"), antlered/antlerless, weapon, open/close, area.
  - stats/?season=controlled&game=<name>&yr=<year>     HTML table: hunters, harvest, success
        per controlled hunt number.
IDFG reuses hunt numbers for different hunts from year to year (elk 2026 was area 46-2 in
2017-2022 and area 11's hunt 2001 is new numbering), so earlier draws are matched by area, kind,
weapon and season dates, not by number.

The JSON is small, so the raw downloads are kept in the repo:
    data/draw-odds/raw/idaho_odds_<game>_<year>_<draw>.json
    data/draw-odds/raw/idaho_list_<game>_<year>.json
    data/draw-odds/raw/idaho_harvest_<name>_<year>.json   (the stats table, parsed)

Run:
    python -P tools/draw-odds/build_idaho.py             # download what's missing
    python -P tools/draw-odds/build_idaho.py --refresh   # re-download the draw year
    python -P tools/draw-odds/build_idaho.py --assemble  # data/draw-odds/id-2026.json + preview page
See tools/draw-odds/CLAUDE.md (Idaho).
"""
import html as htmllib, json, re, sys, time, urllib.request
from pathlib import Path

TOOL = Path(__file__).resolve().parent
ROOT = TOOL.parent.parent
RAW = ROOT / "data" / "draw-odds" / "raw"

BASE = "https://idfg.idaho.gov/ifwis/huntplanner/"
ODDS_PAGE = BASE + "odds/"
YEARS = range(2022, 2027)          # rolling 5 draws, like the other states
DRAW_YEAR = 2026
HARVEST_YEAR = 2025
UA = {"User-Agent": "Mozilla/5.0 (draw-odds builder)"}

# key, label, short, icon, odds big-game ids, hunt-list game ids, harvest-table names, code letter.
# The odds API and the hunt list number species differently (bighorn sheep: odds 7 Rocky Mountain
# and 28 California, list 119 for both). The list has no bear or turkey hunts, and no moose,
# sheep or goat hunts for 2026 yet (their 2025 & 2026 brochure sets both years alike).
SPECIES = [
    ("deer", "Deer (antlered and either-sex)", "Deer", "img/drawodds-deer.png", [1], [1], ["deer"], "D"),
    ("elk", "Elk (antlered and either-sex)", "Elk", "img/drawodds-elk.png", [2], [2], ["elk"], "E"),
    ("pronghorn", "Pronghorn (bucks and either-sex)", "Pronghorn", "img/drawodds-pronghorn.png", [3], [3], ["pronghorn"], "A"),
    ("moose", "Moose (antlered)", "Moose", "img/drawodds-moose.png", [6], [6], ["moose"], "M"),
    ("sheep", "Bighorn Sheep (rams)", "Bighorn Sheep", "img/drawodds-bighorn.png", [7, 28], [119],
     ["rocky%20mountain%20sheep", "california%20sheep"], "S"),
    ("goat", "Mountain Goat", "Mtn Goat", "img/drawodds-goat.png", [8], [8], ["goat"], "G"),
    ("bear", "Black Bear", "Bear", "img/drawodds-bear.png", [4], [], ["bear"], "B"),
    ("turkey", "Turkey", "Turkey", "img/drawodds-turkey.png", [27], [], [], "T"),
]
PDF_DIR = Path(r"C:\Users\hayden.j\OneDrive\Documents\Hunting\DrawOddsData\idaho")
MSG_PDF = "seasons-rules-moose-sheep-goat-2025-26.pdf"
MSG_URL = "https://idfg.idaho.gov/sites/default/files/seasons-rules-moose-sheep-goat-2025-26.pdf"
BG_URL = "https://idfg.idaho.gov/sites/default/files/seasons-rules-big-game-2026.pdf"
UP_URL = "https://idfg.idaho.gov/sites/default/files/seasons-rules-upland-game-2026-2027.pdf"

# Bear and turkey controlled hunts of the 2026 draws, typed from IDFG's booklets (the hunt list has
# neither): Big Game 2026 Seasons & Rules p72 (bear; the spring 2026 hunts are in the
# 2025 booklet p74, the same areas, tags and dates as the 2027 listing) and Upland Game, Turkey & Furbearer 2026 & 2027 p24-25.
# Youth-only hunts (bear 8504, turkey 9001, 9002, 9011, 9012) are left out, like everywhere else.
# number: (season name, kind, [(open, close)] as MM-DD, notes)
BEAR_TURKEY = {
    "bear": {
        8001: ("Spring", "Spring bear", [("04-01", "05-22")], ["Bait prohibited", "Hound-hunter permit to use dogs"]),
        8002: ("Spring", "Spring bear", [("04-01", "05-22")], ["Bait prohibited", "Dogs prohibited"]),
        8501: ("Fall", "Fall bear", [("09-15", "10-09")], ["Bait prohibited", "Hound-hunter permit to use dogs",
                                                           "Grizzly bears may be encountered"]),
        8502: ("Fall", "Fall bear", [("09-01", "10-31")], ["Dogs prohibited Sep 15–30 and Oct 10–31",
                                                           "Hound-hunter permit to use dogs"]),
        8503: ("Fall", "Fall bear", [("09-01", "10-31")], ["Bait prohibited", "Dogs prohibited Sep 15 – Oct 31",
                                                           "Motorized hunting rule applies"]),
    },
    "turkey": {
        9003: ("Spring", "Male or bearded", [("04-15", "05-25")], ["Access is limited"]),
        9004: ("Spring", "Male or bearded", [("04-15", "04-30")], ["Access is limited"]),
        9005: ("Spring", "Male or bearded", [("05-01", "05-25")], ["Access is limited"]),
        9006: ("Spring", "Male or bearded", [("04-15", "05-25")], []),
        9007: ("Spring", "Male or bearded", [("04-15", "05-25")], []),
        9008: ("Spring", "Male or bearded", [("04-15", "05-25")], []),
        9009: ("Spring", "Male or bearded", [("04-15", "04-30")], []),
        9010: ("Spring", "Male or bearded", [("05-01", "05-25")], []),
        9013: ("Fall", "Either sex", [("10-10", "12-31")], []),
        9014: ("Fall", "Either sex", [("08-30", "12-31")], ["Access is limited"]),
        9015: ("Fall", "Either sex", [("09-15", "10-09")], []),
        9016: ("Fall", "Either sex", [("10-10", "12-31")], []),
    },
}
# Hunt-list season kinds kept (the owner's call, 2026-12-13: antlered and either-sex hunts only;
# no antlerless, extra antlerless, youth-only or outfitter-allocated hunts).
KEEP_SEASONS = {"Antlered", "Either Sex", "Archery", "Muzzleloader", "Short Range", "Short-Range", "Extra Antlered", "Ram"}
DROP_ORNAMENTS = {"Antlerless", "Doe or Fawn"}
# Unlimited hunts: the hunt list gives 99999 or 999999 permits (the 21 in 2026 match the booklet's
# exactly). The odds data's "PermitAvailable" for them is just the tags drawn. Typed from Big Game
# 2026 Seasons & Rules: the ones that are 1st choice only, and the nonresident tag limits.
UNLIMITED = 99999
FIRST_ONLY = {1018, 1057, 1082, 4027, 4028, 4029, 4031, 4032, 4034, 4035, 4036, 4037, 4040}
NR_LIMIT = {1012: 13, 1017: 13, 1018: 51, 1057: 240, 1080: 59}
# Access warnings in the booklets' notes column (Big Game 2026 p21-65; moose booklet). The other
# notes there (motorized hunting rule, disease testing, short-range-only corners) aren't carried.
ACCESS = {1004: "Very limited access because of private property.", 1005: "Very limited access because of private property.",
          1006: "Very limited access because of few roads and private property.", 1029: "Very limited access.",
          1069: "Very limited access because of few roads.", 2023: "Very limited access.",
          2110: "Very limited access because of few roads and private property.",
          2111: "Access is extremely limited; most elk are on private property.", 2113: "Very limited access.",
          3069: "Limited access.", 4003: "Limited access.", 4006: "Very limited access; most pronghorn are on private land."}
# Areas the draw odds name differently from the booklet and hunt list, which agree with each other.
BOOK_AREA = {1074: "41-1", 9007: "54-1", 9008: "60-1"}
WTYPE = {"Any Weapon": "Any weapon", "Archery": "Archery", "Muzzleloader": "Muzzleloader",
         "Short-Range Weapons": "Short-range weapons"}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"  ! {e}; retrying in {10 * (i + 1)} s", file=sys.stderr)
            time.sleep(10 * (i + 1))


def get_json(url):
    d = json.loads(get(url).decode("utf-8"))
    if "No hunts were returned" in (d.get("msg") or ""):
        return {"rows": []}          # e.g. no second drawing for moose that year
    if d.get("response") not in (None, "success"):
        raise SystemExit(f"IDFG said {d.get('msg')!r} for {url}")
    return d


def harvest_table(name, year):
    """IDFG's controlled-hunt harvest table -> [{hunt, method, area, hunters, harvest, success,
    days, antlered, antlerless, spike, six}] (numbers as ints, blanks as None)."""
    h = get(f"{BASE}stats/?season=controlled&game={name}&yr={year}").decode("utf-8", "replace")
    out, head = [], None
    for tr in re.findall(r"<tr.*?</tr>", h, flags=re.S):
        cells = [htmllib.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, flags=re.S)]
        if cells and cells[0] == "Hunt#":
            head = cells
            continue
        if not head or len(cells) != len(head) or not cells[0].isdigit():
            continue
        row = dict(zip(head, cells))
        num = lambda k: int(row[k].replace(",", "")) if row.get(k, "").replace(",", "").isdigit() else None
        out.append({"hunt": int(row["Hunt#"]), "method": row.get("TakeMethod", ""), "area": row.get("Area", ""),
                    "hunters": num("Hunters"), "harvest": num("Harvest"), "success": num("Success%"),
                    "days": num("Days"), "antlered": num("Antlered"), "antlerless": num("Antlerless"),
                    "spike": num("%Spike"), "six": num("%6+Pts")})
    return out


def download(refresh=False):
    RAW.mkdir(parents=True, exist_ok=True)
    n = 0
    for key, label, short, icon, games, lists, hnames, letter in SPECIES:
        for y in YEARS:
            fresh = refresh and y == DRAW_YEAR
            for g in games:
                for draw in (1, 2):
                    f = RAW / f"idaho_odds_{g}_{y}_{draw}.json"
                    if fresh or not f.exists():
                        d = get_json(f"{BASE}api/1.1/odds/?biggame={g}&yr={y}&draw={draw}")
                        f.write_text(json.dumps(d["rows"], separators=(",", ":")), encoding="utf-8"); n += 1
            for g in lists:
                f = RAW / f"idaho_list_{g}_{y}.json"
                if fresh or not f.exists():
                    # Hunts of the license year: the list filters on season dates, not on a year,
                    # and fall hunts run into the next winter.
                    d = get_json(f"{BASE}api/1.1/list/?game={g}&start={y}-1-1&end={y + 1}-6-30&limit=5000&offset=0")
                    f.write_text(json.dumps(d["rows"], separators=(",", ":")), encoding="utf-8"); n += 1
            if hnames and y == HARVEST_YEAR:
                f = RAW / f"idaho_harvest_{key}_{y}.json"
                if refresh or not f.exists():
                    rows = [r for hn in hnames for r in harvest_table(hn, y)]
                    f.write_text(json.dumps(rows, separators=(",", ":")), encoding="utf-8"); n += 1
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    for url in (MSG_URL, BG_URL, UP_URL):
        f = PDF_DIR / url.rsplit("/", 1)[1]
        if not f.exists():
            f.write_bytes(get(url)); n += 1
    print(f"  downloaded {n} files into {RAW.relative_to(ROOT)} and {PDF_DIR}")


# ---------------------------------------------------------------------------------------------
# assemble
# ---------------------------------------------------------------------------------------------
def load(name):
    f = RAW / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


def norm_area(a):
    return re.sub(r"[\s*]", "", str(a or "")).upper()


def unit_of(area, key):
    """The unit a hunt area belongs to, for the page's grouping: 46-2 -> 46, 19A -> 19A,
    sheep late hunts 37AL -> 37A, 28-1L -> 28."""
    a = norm_area(area)
    if key == "sheep":
        a = re.sub(r"L$", "", a)
    m = re.match(r"^\d+[A-Z]?", a)
    return m.group() if m else a


def mmdd(s):
    """IDFG list dates "8/30/25" -> "08-30"."""
    m, d, _ = s.split("/")
    return f"{int(m):02d}-{int(d):02d}"


def iso(year, md, open_md=None):
    """MM-DD in the license year; a close date before its open date is in the next year."""
    y = year + (1 if open_md and md < open_md else 0)
    return f"{y}-{md}"


def msg_brochure():
    """{number: (area, tags, [(open, close)], antlerless)} from the 2025 & 2026 moose, sheep and
    goat brochure (both years have the same hunts). Sheep tables run in two columns, so hunts are
    found anywhere on a line."""
    import pdfplumber
    mon = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    out, antlerless = {}, False
    with pdfplumber.open(PDF_DIR / MSG_PDF) as pdf:
        text = "\n".join(pg.extract_text() or "" for pg in pdf.pages)
    text = re.sub(rf"({mon} \d+) -\n({mon} \d+)", r"\1 - \2", text)
    M = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
    md = lambda s: f"{M[s[:3]]:02d}-{int(s.split()[1]):02d}"
    for ln in text.splitlines():
        if "Moose Controlled Hunts" in ln:
            antlerless = "Antlerless" in ln
        # "Aug 30 -Nov 12" (goat 6005) is printed without one of the spaces.
        for m in re.finditer(rf"\b([356789]\d{{3}}) (\S+?) (\d+) ({mon} \d+) ?- ?({mon} \d+)", ln):
            n = int(m.group(1))
            # "20A*a": * marks a hunt area that isn't a whole unit, a a wilderness hunt.
            area = norm_area(re.sub(r"\*.*$", "", m.group(2)))
            out.setdefault(n, (area, int(m.group(3)), [(md(m.group(4)), md(m.group(5)))], antlerless and 3000 <= n < 4000))
    return out


def hunt_meta(key, lists, y, msg=None):
    """{number: {season, ornament, method, area, windows [(open, close) MM-DD], kept}} for one
    species and license year, from the hunt list (several rows per hunt when it has several season
    windows), the moose/sheep/goat brochure (2026) or the typed bear and turkey tables."""
    out = {}
    if key in BEAR_TURKEY:
        if y == DRAW_YEAR:
            for n, (season, kind, wins, notes) in BEAR_TURKEY[key].items():
                out[n] = {"season": season, "ornament": kind, "method": "Any Weapon", "area": None,
                          "windows": wins, "kept": True, "notes": notes}
        return out
    rows = [r for g in lists for r in load(f"idaho_list_{g}_{y}.json")]
    if not rows and y == DRAW_YEAR and key in ("moose", "sheep", "goat"):
        # Not in the hunt list yet: the 2025 rows, which the 2025 & 2026 brochure says carry over.
        prev = hunt_meta(key, lists, y - 1)
        for n, b in (msg or {}).items():
            if (key == "moose") != (3000 <= n < 4000) or (key == "goat") != (6000 <= n < 7000):
                continue
            if key == "sheep" and not (5000 <= n < 6000 or 7000 <= n < 8000):
                continue
            p = prev.get(n)
            out[n] = {"season": p["season"] if p else ("Antlerless" if b[3] else "Antlered"),
                      "ornament": p["ornament"] if p else "", "method": p["method"] if p else "Any Weapon",
                      "area": b[0], "windows": b[2], "kept": not b[3] and (p["kept"] if p else True),
                      "from": "brochure", "prevAreaSame": bool(p and norm_area(p["area"]) == b[0]),
                      "prevWindows": p["windows"] if p else None}
        return out
    for r in rows:
        if not r["season"].startswith("Controlled Hunt") or not str(r.get("number", "")).isdigit():
            continue
        n = int(r["number"])
        season = r["season"].replace("Controlled Hunt", "").strip()
        e = out.setdefault(n, {"season": season, "ornament": r["ornament"], "method": r["method"],
                               "area": r["area"], "windows": [], "kept": False,
                               "permits": r.get("permits"),
                               "game": r.get("game"), "by": {}})
        w = (mmdd(r["open"]), mmdd(r["close"]))
        if w not in e["windows"]:
            e["windows"].append(w)
        e["by"][w] = (r["method"], r["ornament"])
        # One antlered or either-sex window is enough (elk 2145: either sex, then antlerless).
        if season in KEEP_SEASONS and r["ornament"] not in DROP_ORNAMENTS:
            e["kept"], e["season"], e["ornament"] = True, season, r["ornament"]
        # Windows with different weapons (deer 1056: archery, then any weapon): filed under the
        # widest one; each window's own weapon is labelled (window_label).
        if r["method"] == "Any Weapon":
            e["method"] = "Any Weapon"
    for e in out.values():
        # In season order: a January window comes after December.
        e["windows"].sort(key=lambda w: day_of_year(w[0]))
    return out


def odds_rows(games, y, draw=1):
    return {r["CHunt"]: r for g in games for r in load(f"idaho_odds_{g}_{y}_{draw}.json")}


def kind_label(key, m):
    s, o = m["season"], m["ornament"]
    if key in ("bear", "turkey"):
        return o
    if key == "sheep":
        return "Rams"
    if key == "goat":
        return "Either sex"
    if key == "moose":
        return "Antlered"
    if o in ("Antlerless or Antlered",):
        k = "Either sex"
    elif o == "Bucks Only":
        k = "Bucks"
    elif o in ("Antlered", ""):
        k = "Antlered"
    else:
        k = o
    if s == "Extra Antlered":
        k += " (extra tag)"
    return k


def season_class(key, n, m):
    """What makes two years' hunts in one area the same hunt, besides dates."""
    if key in ("bear", "turkey"):
        spring = (n < 8500) if key == "bear" else bool(m and m["season"] == "Spring")
        return ("spring" if spring else "fall",)
    return (kind_label(key, m), m["method"]) if m else None


def window_label(m, i, w):
    """A season window's label: what's different about it when a hunt's windows differ."""
    by = m.get("by") or {}
    if len({v[0] for v in by.values()}) > 1:
        return {"Archery": "Archery only", "Any Weapon": "Any weapon"}.get(by[w][0], by[w][0] + " only")
    if len({v[1] for v in by.values()}) > 1:
        return {"Antlerless or Antlered": "Either sex", "Antlerless": "Antlerless only"}.get(by[w][1], by[w][1])
    return "Season" if len(m["windows"]) == 1 else f"Window {i + 1}"


def day_of_year(md):
    mo, d = map(int, md.split("-"))
    # Seasons run from August into the next year: count Jan-Jul after December.
    return (mo + (12 if mo < 8 else 0)) * 31 + d


def areas_overlap(a, b):
    """Same hunt area, allowing for an area being redrawn: 51 ~ 51-1, 19A ~ 19A,20A.
    Not 46-1 ~ 46-2: those are different hunts."""
    return any(x == y or x.startswith(y + "-") or y.startswith(x + "-")
               for x in a.split(",") for y in b.split(","))


def match_history(key, n, area, cls, wins, prev_odds, prev_meta, taken):
    """The number of the same hunt in an earlier year, or None: same number and area (and kind,
    where known); else the same area and kind with the closest opening day."""
    r = prev_odds.get(n)
    pm = prev_meta.get(n)
    if r and n not in taken and (not pm or pm["kept"]) and (not pm or not cls or season_class(key, n, pm) == cls):
        pa = norm_area(r["CHuntArea"])
        # The same number may keep its hunt while the area is redrawn: 51 -> 51-1, 19A -> 19A,20A.
        # The odds data can misname an area that the hunt list names right (deer 1085: 29-2 in the
        # 2025 odds, 29-1 in the 2025 hunt list and booklet, same dates and tags): either will do.
        same_area = areas_overlap(pa, area) or bool(pm and pm.get("area") and areas_overlap(norm_area(pm["area"]), area))
        # ... but two hunts in one area can swap numbers (sheep 37, 2024 vs 2026): the opening
        # day must still be close where both years' dates are known.
        near = not (pm and pm["windows"] and wins) or \
            abs(day_of_year(pm["windows"][0][0]) - day_of_year(wins[0][0])) <= 10
        if same_area and near:
            return n
    cands = []
    for pn, pr in prev_odds.items():
        if not areas_overlap(norm_area(pr["CHuntArea"]), area) or pn in taken:
            continue
        m = prev_meta.get(pn)
        if key == "turkey":
            # No season metadata for earlier turkey hunts, and spring and fall hunts share areas
            # and swap numbers between years: only an exact number-and-area match is trusted.
            continue
        if key == "bear":
            # Bear spring hunts are numbered 8001-8499, fall hunts 8501 and up.
            if ("spring" if pn < 8500 else "fall",) != cls:
                continue
            cands.append((0, pn))
            continue
        # Never an outfitter or youth hunt; they share areas and dates with the public ones.
        if not m or not m["kept"] or season_class(key, pn, m) != cls:
            continue
        d = abs(day_of_year(m["windows"][0][0]) - day_of_year(wins[0][0])) if m["windows"] and wins else 99
        if d > 23:
            continue                        # another season altogether (elk 2139: October vs November)
        cands.append((d, pn))
    if not cands:
        return None
    cands.sort()
    return cands[0][1]


def pool_rows(r):
    """IDFG odds row -> ({R, N} rows, {R, N} quota). One row per pool, at 0 points: 1st-choice
    applicants and the tags they drew. Quota = the tags that pool drew in the 1st-choice draw
    (IDFG has no separate resident and nonresident quotas: nonresidents may draw up to 10% of a
    tags; one at most in small hunts: 19 tags or fewer for big game, 10 for moose, sheep and goat)."""
    rows, quota = {}, {}
    for res, a, p in (("R", r["ResApp"], r["ResPermit"]), ("N", r["NonResApp"], r["NonResPermit"])):
        rows[res] = [[0, a, p, 0]] if a else []
        quota[res] = [p, 0, p]
    return rows, quota


def hunt_notes(key, n, m, kind):
    notes = []
    if key == "moose":
        # Moose, sheep & goat booklet p39-40: Super Hunt, second-drawing and leftover tags are open
        # to past harvesters, and the waiting period doesn't apply to them.
        notes.append(["Once in a lifetime", "No one may take more than one antlered moose in Idaho in a lifetime, and anyone drawn"
                      " for moose waits two years before applying again. Super Hunt, second-drawing and leftover tags are exempt"
                      " from both. Check IDFG's rules."])
    elif key == "sheep":
        notes.append(["Once in a lifetime", "No one may take more than one Rocky Mountain and one California bighorn in Idaho in a"
                      " lifetime. Anyone drawn for either waits two years before applying for sheep again. Second-drawing and"
                      " leftover tags are exempt from both. Check IDFG's rules."])
    elif key == "goat":
        notes.append(["Once in a lifetime", "No one who has taken a mountain goat in Idaho since 1977 may apply for one again, and"
                      " anyone drawn who doesn't fill the tag waits two years. Second-drawing and leftover tags are exempt from"
                      " both. Check IDFG's rules."])
    if (m or {}).get("permits") and m["permits"] >= UNLIMITED:
        cap = NR_LIMIT.get(n)
        notes.append(["Unlimited", "No limit on tags: an eligible hunter who applies in the first application period draws one"
                      + (f", except that nonresidents are limited to {cap} tags" if cap else "") + "."
                      + (" 1st choice only." if n in FIRST_ONLY else "")])
    if (m or {}).get("game") == "White-tailed Deer":
        notes.append(["Whitetail only", "White-tailed deer only, not mule deer."])
    if len({v[0] for v in (m or {}).get("by", {}).values()}) > 1:
        notes.append(["Weapon varies", "The weapon depends on the season window: see the season dates."])
    if len({v[1] for v in (m or {}).get("by", {}).values()}) > 1:
        notes.append(["Sex varies", "Either sex in one season window, antlerless only in another: see the season dates."])
    if n in ACCESS:
        notes.append(["Limited access", ACCESS[n]])
    if "extra tag" in kind:
        notes.append(["Extra tag", "An extra antlered tag, on top of a hunter's regular deer tag. Check IDFG's rules for who may apply."])
    for t in (m or {}).get("notes", []):
        notes.append(["Limited access" if t == "Access is limited" else "Note", t])
    return notes


def assemble(year=DRAW_YEAR):
    hist_years = [y for y in YEARS if y < year]
    msg = msg_brochure()
    species = []
    for key, label, short, icon, games, lists, hnames, letter in SPECIES:
        meta = {y: hunt_meta(key, lists, y, msg) for y in YEARS}
        odds = {y: odds_rows(games, y) for y in YEARS}
        odds2 = {y: odds_rows(games, y, 2) for y in YEARS}
        harvest = {r["hunt"]: r for r in load(f"idaho_harvest_{key}_{HARVEST_YEAR}.json")}
        hunts, unmatched, mismatch = [], 0, []
        taken = {y: set() for y in hist_years}
        for n, r in sorted(odds[year].items()):
            m = meta[year].get(n)
            if not m or not m["kept"]:
                continue
            area = norm_area(r["CHuntArea"])
            if m.get("from") == "brochure" and m["area"] and m["area"] != area:
                mismatch.append((n, area, m["area"]))
            kind = kind_label(key, m)
            cls = season_class(key, n, m)
            wins = m["windows"]
            rows, quota = pool_rows(r)
            h = {"code": f"{letter}-{n}", "unit": f"Unit {unit_of(area, key)}", "units": "",
                 "weapon": f"Area {BOOK_AREA.get(n, area)} · {kind}", "area": BOOK_AREA.get(n, area), "huntNo": n,
                 "seasons": [[m["season"] if key in BEAR_TURKEY else window_label(m, i, (a, b)),
                              iso(year, a), iso(year, b, a)] for i, (a, b) in enumerate(wins)],
                 "wtype": WTYPE.get(m["method"], m["method"]), "notes": hunt_notes(key, n, m, kind),
                 "map": "", "quota": quota, "rows": rows,
                 "second": {"apps": r["ApplChoice2"], "drew": r["SuccChoice2"],
                            "left": max(0, r["PermitAvailable"] - r["SuccChoice1"]), "tags": r["PermitAvailable"]}}
            if (m.get("permits") or 0) >= UNLIMITED:
                h["unlimited"] = 1
                if n in FIRST_ONLY:
                    del h["second"]
            elif m.get("permits") and m["permits"] != r["PermitAvailable"]:
                print(f"  ! {n}: hunt list says {m['permits']} tags, draw odds {r['PermitAvailable']}")
            d2 = odds2[year].get(n)
            if d2 and d2.get("PermitAvailable"):
                h["draw2"] = {"tags": d2["PermitAvailable"], "apps": d2["ApplChoice1"], "drew": d2["SuccChoice1"]}
            hh, prev_no = {}, {}
            for y in sorted(hist_years, reverse=True):
                pn = match_history(key, n, area, cls, wins, odds[y], meta[y], taken[y])
                if pn is None:
                    continue
                taken[y].add(pn)
                prev_no[y] = pn
                pr = odds[y][pn]
                prows, pq = pool_rows(pr)
                e = {res: v for res, v in prows.items() if v}
                e["q"] = pq
                e["no"] = pn
                hh[str(y)] = e
            if hh:
                h["hist"] = hh
            if len(hh) < len(hist_years):
                unmatched += 1
            hn = prev_no.get(HARVEST_YEAR) if HARVEST_YEAR != year else n
            hv = harvest.get(hn) if hn else None
            if hv and hv["hunters"]:
                tags = odds[HARVEST_YEAR][hn]["PermitTotal"] if hn in odds[HARVEST_YEAR] else None
                got = hv["harvest"] or 0           # a blank harvest cell is none taken
                h["harvest"] = [tags, hv["hunters"], got, round(100 * got / hv["hunters"], 4)]  # unrounded: the page rounds once
                if hv.get("six") is not None and key == "elk":
                    h["harvestSix"] = hv["six"]
                if hn != n:
                    h["harvestNo"] = hn
            hunts.append(h)
        hunts.sort(key=lambda h: (h["unit"], h["code"]))
        sp = {"key": key, "label": label, "short": short, "icon": icon, "system": "bonus", "rand": "flat",
              "pools": ["R", "N"], "noPts": ["R", "N"], "hunts": hunts,
              "harvestYear": HARVEST_YEAR,
              "harvestSource": f"{BASE}stats/" if hnames else "",
              "seasonSource": {"bear": BG_URL, "turkey": UP_URL}.get(key, MSG_URL if key in ("moose", "sheep", "goat") else BASE + "filter/")}
        species.append(sp)
        print(f"  {short}: {len(hunts)} hunts, {sum(1 for h in hunts if h.get('harvest'))} with harvest,"
              f" {unmatched} missing some earlier years" + (f"; brochure area differs: {mismatch}" if mismatch else ""))
    state = {
        "state": "ID", "name": "Idaho", "drawYear": year, "nextYear": year + 1, "nextTags": False,
        "harvestYear": HARVEST_YEAR, "pools": [["R", "Resident"], ["N", "Nonresident"]],
        # Results only (the owner's call, 2026-12-13): a pure random draw has no points to project.
        "noProj": True,
        # No points in Idaho: no points panel, no guaranteed/split/point-creep columns.
        "noPoints": True,
        "sources": {"odds": ODDS_PAGE, "harvest": BASE + "stats/", "tags": ""},
        "species": species,
    }
    out = ROOT / "data" / "draw-odds" / f"id-{year}.json"
    out.write_text(json.dumps(state, separators=(",", ":")), encoding="utf-8")
    print(f"  wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")
    return state


if __name__ == "__main__":
    if "--assemble" in sys.argv:
        assemble()
        sys.path.insert(0, str(TOOL))
        import build_utah as U
        U.build_preview("ID")      # _preview-idaho.html (not in git) until Idaho goes live
    else:
        download(refresh="--refresh" in sys.argv)
