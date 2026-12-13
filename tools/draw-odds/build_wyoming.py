"""
Wyoming data for the Draw Odds pages (stage 1: download and parse; --assemble: build the page data).

Wyoming Game and Fish (WGFD) publishes one "Demand Report" PDF per species, draw and pool on
https://wgfd.wyo.gov/licenses-applications/draw-results-odds, 2021 on:
  - Preference-point draw (nonresident elk/deer/antelope, regular and special; resident and
    nonresident moose and bighorn sheep): per hunt, the points-draw quota (75% of the
    licenses), then one row per point level from the top: remaining quota, issued, points,
    1st-choice applicants, odds. "< N" rows are party applications (points averaged); the
    last row lumps everyone below the last level that drew.
  - Random draw (the other 25%; residents' elk/deer/antelope, goat and bison are all random):
    per hunt the quota and 1st/2nd/3rd-choice applicants. No issued counts.

The PDFs are small but many (about 27 a year), so they are kept OUTSIDE the repo in the
owner's OneDrive (PDF_DIR). The repo keeps only the parsed tables:
    data/draw-odds/raw/wyoming_<species>_<year>.json
    data/draw-odds/raw/wyoming_sources.json            (where each file came from)

Run:
    python -P tools/draw-odds/build_wyoming.py            # download what's missing, parse what's new
    python -P tools/draw-odds/build_wyoming.py --reparse  # re-parse every PDF (after a parser change)
    python -P tools/draw-odds/build_wyoming.py --assemble # data/draw-odds/wy-2026.json + preview page
See tools/draw-odds/CLAUDE.md (Wyoming).
"""
import argparse, html as htmllib, itertools, json, math, re, sys, urllib.request
from pathlib import Path

TOOL = Path(__file__).resolve().parent
ROOT = TOOL.parent.parent
RAW = ROOT / "data" / "draw-odds" / "raw"
PDF_DIR = Path(r"C:\Users\hayden.j\OneDrive\Documents\Hunting\DrawOddsData\wyoming")

ODDS_PAGE = "https://wgfd.wyo.gov/licenses-applications/draw-results-odds"
YEARS = range(2022, 2027)          # rolling 5 draws, like Utah and Colorado
UA = {"User-Agent": "Mozilla/5.0 (draw-odds builder)"}

# WGFD's species headings -> our species keys.
SPECIES_HEAD = {"antelope": "antelope", "deer": "deer", "elk": "elk", "bighorn sheep": "sheep",
                "moose": "moose", "mountain goat": "goat", "wild bison": "bison"}
# Pool: R resident, N nonresident (regular), S nonresident special.
POOL = {"resident": "R", "nonresident": "N", "non-resident": "N", "nonresident special": "S"}


def get(url, tries=4):
    import time
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"  ! {e}; retrying in {10 * (i + 1)} s", file=sys.stderr)
            time.sleep(10 * (i + 1))


def discover(page_html=None):
    """{(species, year, draw, pool): media id} from the odds page. draw: pts | rand.
    The page nests: h4 year > h2 species > <strong> category > links named by pool."""
    h = page_html or get(ODDS_PAGE).decode("utf-8", "ignore")
    cut = h.find("Leftover drawing odds")
    if cut > 0:
        h = h[:cut]
    tok = re.compile(r'<h4[^>]*>\s*(20\d\d)\s*</h4>|<h2[^>]*>(.*?)</h2>|<strong>(.*?)</strong>'
                     r'|<a [^>]*?href="/(?:es/)?media/(\d+)/download[^"]*"[^>]*>(.*?)</a>', re.S)
    found, year, sp, cat = {}, None, None, None
    for m in tok.finditer(h):
        y, head, strong, mid, label = m.groups()
        if y:
            year, sp, cat = int(y), None, None
        elif head is not None:
            sp, cat = SPECIES_HEAD.get(re.sub(r"<[^>]+>|\s+", " ", htmllib.unescape(head)).strip().lower()), None
        elif strong is not None:
            cat = re.sub(r"<[^>]+>|\s+", " ", htmllib.unescape(strong)).strip().lower()
        elif mid and year in YEARS and sp:
            label = re.sub(r"<[^>]+>|\s+", " ", htmllib.unescape(label)).strip().lower()
            pool = POOL.get(label)
            if not pool:
                continue
            # Goat has no category; bison's is "Bison"/"Bull Bison" (skip "Cow Bison"). Antlered
            # and any-sex licenses come from the random and preference-point draws; doe/fawn,
            # cow/calf, ewe/lamb and landowner draws are left out (the owner's choice).
            if sp == "goat" and cat is None:
                draw = "rand"
            elif sp == "bison" and cat in ("bison", "bull bison"):
                draw = "rand"
            elif cat == "random draw":
                draw = "rand"
            elif cat == "preference points":
                draw = "pts"
            else:
                continue
            found.setdefault((sp, year, draw, pool), int(mid))
    for k, mid in WRONG_LINKS.items():
        if k in found:
            found[k] = mid
    return found


# WGFD's odds page links its 2020 reports (dated 5/1/2020; media 16745, 16746, 16751) under 2022
# for these three. The real 2022 reports (dated 4/25/2022) are on WGFD's site, just not linked.
# Found 2026-12-12 by trying the unused media ids next to the other 2022 moose/sheep/bison files.
WRONG_LINKS = {("goat", 2022, "rand", "N"): 22160, ("goat", 2022, "rand", "R"): 22171,
               ("bison", 2022, "rand", "N"): 22166}


def report_year(path):
    """The year in the report header's "Date: m/d/yyyy", or None."""
    m = re.search(r"Date:\s*\d{1,2}/\d{1,2}/(20\d\d)", " ".join(itertools.islice(pdf_lines(path), 6)))
    return int(m.group(1)) if m else None


# --------------------------------------------------------------------------- parsing
HEADER = re.compile(r"^(Demand Report|.*Wyoming Game and Fish|Fiscal Division|Hunt Hunt|Area Type|----|AM$|PM$|Date: |Time: |Page: |\d{1,2}$)")
# Preference-point rows. A hunt's first row starts with its area, type and description;
# description text is how a hunt start is told from a continuation row (which can also open
# with a 3-digit number: the remaining quota).
PT_START = re.compile(r"^(\S+) (?:(\d{1,2}) )?([A-Za-z].*?) ((?:\d+ )*(?:<=? ?)?\d+(?: \d+)*) (\d+\.\d\d)%$")
PT_CONT = re.compile(r"^((?:\d+ )*(?:<=? ?)?\d+(?: \d+)*) (\d+\.\d\d)%$")
RAND_ROW = re.compile(r"^(\S+) (?:(\d{1,2}) )?(.*?) ?(\d+) (\d+) (\d+) (\d+)$")


def _nums(s, second):
    """'4 0 < 18 0' -> (remaining, issued, kind, pts, apps). kind: '' | '<' | '<='.
    Moose reports add a 2nd-choice column after the applicants (second=True)."""
    m = re.match(r"^((?:\d+ )*)(<=?)? ?(\d+)((?: \d+)*)$", s.strip())
    pre = [int(x) for x in m.group(1).split()]
    kind = m.group(2) or ""
    post = [int(x) for x in m.group(4).split()]
    if kind:
        pts = int(m.group(3))
    else:
        # No "<": the points value is the 3rd number (remaining, issued, pts, apps[, 2nd]).
        allv = pre + [int(m.group(3))] + post
        need_post = 2 if second else 1
        pts = allv[-1 - need_post]
        pre, post = allv[:-1 - need_post], allv[-need_post:]
    apps = post[0] if post else 0
    rem = pre[0] if pre else 0
    issued = pre[1] if len(pre) > 1 else None
    return rem, issued, kind, pts, apps


def pdf_lines(path):
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            for ln in (pg.extract_text() or "").splitlines():
                ln = re.sub(r"\s+", " ", ln).strip()
                if ln and not HEADER.match(ln):
                    yield ln


def parse_points(path):
    """{hunt: {"desc", "quota", "rows": [[kind, pts, apps, drew]]}} top level down.
    drew comes from the remaining-quota column (remaining here minus remaining on the next
    row), except where the issued column is higher: when the draw picks a party, every member
    gets a license even past the quota, and the extra isn't taken from the next step (WGFD,
    "Understanding the Draw"). That happens at the split row only (2026 NR antelope 47-1 at
    9 points: 29 left, 31 issued to all 31 applicants). WGFD's odds column is just remaining
    over applicants, so it doesn't show the extra."""
    second = False
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        second = "Second Choice" in (pdf.pages[0].extract_text() or "")
    hunts, cur, bad = {}, None, []
    for ln in pdf_lines(path):
        m = PT_START.match(ln)
        if m:
            area, typ, desc, nums, odds = m.groups()
            key = f"{area}-{typ}" if typ else area      # general regions: "A", "GEN", "E"
            cur = hunts.setdefault(key, {"desc": desc.strip(" ;,"), "quota": None, "rows": []})
            rem, issued, kind, pts, apps = _nums(nums, second)
            cur["quota"] = rem
            cur["rows"].append([kind, pts, apps, None, rem, float(odds), issued])
            continue
        m = PT_CONT.match(ln)
        if m and cur is not None:
            rem, issued, kind, pts, apps = _nums(m.group(1), second)
            cur["rows"].append([kind, pts, apps, None, rem, float(m.group(2)), issued])
            continue
        bad.append(ln)
    for key, h in hunts.items():
        rows = h["rows"]
        for i, r in enumerate(rows):
            if i + 1 < len(rows):
                r[3] = r[4] - rows[i + 1][4]
            else:
                r[3] = min(r[4], round(r[5] / 100 * r[2]))
        h["check"] = [round(o / 100 * a) if a else None for k, p, a, d, rem, o, iss in rows]
        h["over"] = 0
        for r in rows:
            k, p, a, d, rem, o, iss = r
            if iss is not None and d < iss <= a and d < a:
                h["over"] += iss - d
                r[3] = iss
        h["rows"] = [[k, p, a, d] for k, p, a, d, rem, o, iss in rows]
    return hunts, bad


def parse_random(path):
    """{hunt: {"desc", "quota", "apps": [1st, 2nd, 3rd]}}."""
    hunts, bad = {}, []
    for ln in pdf_lines(path):
        m = RAND_ROW.match(ln)
        if not m:
            bad.append(ln); continue
        area, typ, desc, q, a1, a2, a3 = m.groups()
        if typ is None and not re.match(r"^[A-Za-z]", desc or ""):
            bad.append(ln); continue
        key = f"{area}-{typ}" if typ else area
        hunts[key] = {"desc": (desc or "").strip(" ;,"), "quota": int(q), "apps": [int(a1), int(a2), int(a3)]}
    return hunts, bad


def verify_points(hunts):
    """Problems: drew > applicants, drew disagreeing with the odds column, quota overrun."""
    probs = []
    for k, h in hunts.items():
        tot = 0
        over = []
        for (kind, p, a, d), chk in zip(h["rows"], h["check"]):
            tot += d
            if d < 0 or (a and d > a):
                probs.append(f"{k} {kind}{p}: drew {d} of {a}")
            elif chk is not None and chk < d:
                over.append(d - chk)          # a party drawn past the quota (see parse_points)
            elif chk is not None and abs(chk - d) > 0 and not (d == 0 and a == 0):
                probs.append(f"{k} {kind}{p}: drew {d} vs odds {chk}")
        if len(over) > 1 or (over and over[0] > 5):
            probs.append(f"{k}: over-quota parties on {len(over)} rows ({over})")
        if h["quota"] is not None and tot > h["quota"] + h.get("over", 0):
            probs.append(f"{k}: drew {tot} > quota {h['quota']}")
    return probs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reparse", action="store_true")
    ap.add_argument("--page", help="saved copy of the odds page (instead of fetching it)")
    args = ap.parse_args()
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    page = Path(args.page).read_text(encoding="utf-8", errors="ignore") if args.page else None
    found = discover(page)
    print(f"found {len(found)} reports on the odds page")
    src_f = RAW / "wyoming_sources.json"
    sources = json.loads(src_f.read_text(encoding="utf-8")) if src_f.exists() else {}
    by_sp_year = {}
    for (sp, y, draw, pool), mid in sorted(found.items()):
        name = f"{y}_{sp}_{draw}_{pool}.pdf"
        dest = PDF_DIR / name
        url = f"https://wgfd.wyo.gov/media/{mid}/download"
        if dest.exists() and sources.get(name) not in (None, url):
            # The link was corrected (WRONG_LINKS): keep the old file aside and fetch again.
            dest.replace(dest.with_name(dest.stem + ".replaced.pdf"))
            (RAW / f"wyoming_{sp}_{y}.json").unlink(missing_ok=True)
        if not dest.exists():
            body = get(url)
            if not body.startswith(b"%PDF"):
                print(f"  ! {name}: not a PDF ({url})"); continue
            dest.write_bytes(body)
            print(f"  downloaded {name} ({len(body) // 1024} KB)")
        ry = report_year(dest)
        if ry is not None and ry != y:
            print(f"  ! {name}: the report is dated {ry}, not {y} ({url}); left out")
            continue
        sources[name] = url
        by_sp_year.setdefault((sp, y), []).append((draw, pool, dest))
    src_f.write_text(json.dumps(dict(sorted(sources.items())), indent=1), encoding="utf-8")
    for (sp, y), files in sorted(by_sp_year.items()):
        out = RAW / f"wyoming_{sp}_{y}.json"
        if out.exists() and not args.reparse:
            continue
        data, notes = {}, []
        for draw, pool, path in sorted(files):
            if draw == "pts":
                hunts, bad = parse_points(path)
                notes += [f"{path.name}: {p}" for p in verify_points(hunts)]
            else:
                hunts, bad = parse_random(path)
            notes += [f"{path.name}: unparsed '{b}'" for b in bad]
            for h in hunts.values():
                h.pop("check", None)
            data[f"{draw}_{pool}"] = hunts
        out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
        n = {k: len(v) for k, v in data.items()}
        print(f"  {sp} {y}: {n}" + (f"  ({len(notes)} notes)" if notes else ""))
        for t in notes[:40]:
            print("     " + t.encode("ascii", "replace").decode())


# --------------------------------------------------------------------------- assemble
# key, label, short, icon, pools, no-points pools, rand rule
#   rand "wy":   preference points; 75% of the licenses go top points down, the other 25% at
#                random to everyone left, one equal chance each (points don't count there).
#   rand "flat": no points at all (goat, bison): one random draw.
SPECIES = [
    ("elk", "Elk (any and antlered)", "Elk", "img/drawodds-elk.png", "RNS", "R", "wy"),
    ("deer", "Deer (any and antlered)", "Deer", "img/drawodds-deer.png", "RNS", "R", "wy"),
    ("antelope", "Antelope (pronghorn, any)", "Antelope", "img/drawodds-pronghorn.png", "RNS", "R", "wy"),
    ("moose", "Moose (any and antlered)", "Moose", "img/drawodds-moose.png", "RN", "", "wy"),
    ("sheep", "Bighorn Sheep", "Sheep", "img/drawodds-bighorn.png", "RN", "", "wy"),
    ("goat", "Mountain Goat", "Mtn Goat", "img/drawodds-goat.png", "RN", "RN", "flat"),
    ("bison", "Wild Bison (any)", "Bison", "img/drawodds-bison.png", "RN", "RN", "flat"),
]
POOL_NAMES = [["R", "Resident"], ["N", "Nonres regular"], ["S", "Nonres special"]]
# Antlered/any licenses only (the owner's choice): cow/calf, doe/fawn, ewe/lamb, antlerless
# and "spike or antlerless" are left out. (Types 6-8, the reduced-price licenses, are all
# cow/calf or doe/fawn and come from other reports, which aren't read.)
EXCLUDE = re.compile(r"^(LIMITED QUOTA,? ?)?(ANTLERLESS|ANTERLESS|SPIKE OR ANTLERLES|COW|DOE|EWE)")
# Elk licenses limited to small bulls ("four (4) points or less", "five (5) points or less"),
# matched on the license's main limitation. Any-elk licenses with one small-bull window stay.
SMALL_BULL = re.compile(r"(?i)^antlered elk\b.*\((4|5)\) points? or less")
LETTER = {"elk": "E", "deer": "D", "antelope": "A", "moose": "M", "sheep": "S", "goat": "G", "bison": "B"}
OIAL = {"sheep", "goat", "bison"}            # once in a lifetime (moose: type 1, see hunt_notes)


def wy_rows(h, rand):
    """Page rows [pts, apps, drew, drew by points(, hidden levels)] high to low for one pool's
    points report h, plus the random draw (rand: that pool's random-report row, or None).
    - Party rows ("< N": averaged points between N-1 and N) are at N - 0.5.
    - The last row of a competitive hunt lumps everyone below the last level that drew
      ("< 14": 13 and under, "<= 3": 3 and under). It sits at its top level (13, 3) and
      carries an estimate of how those applicants spread over the levels (hidden_levels).
    - The random draw's winners aren't reported by level; they're spread over the rows
      by how many missed in the points draw there (everyone left has the same chance)."""
    rr = h["rows"]
    rows = []
    for i, (kind, p, a, d) in enumerate(rr):
        lump = i == len(rr) - 1 and kind
        pts = (p - 1 if kind == "<" else p) if lump else (p - 0.5 if kind == "<" else p)
        rows.append([pts, a, d, d] + ([None] if lump else []))
    rows = [r for r in rows if r[1] > 0]
    if rand and rand["quota"] > 0:
        losers = [r[1] - r[3] for r in rows]
        apps1 = rand["apps"][0] or sum(losers)
        won = min(rand["quota"], apps1, sum(losers))
        for r, n in zip(rows, _spread(won, losers)):
            r[2] = r[3] + n
    for r in rows:
        if len(r) > 4:
            r[4] = hidden_levels(rows, r)
    return rows


def _spread(total, weights):
    """Split an integer total over weights (largest remainder), never above each weight."""
    s = sum(weights)
    if not s or total <= 0:
        return [0] * len(weights)
    total = min(total, s)
    raw = [total * w / s for w in weights]
    out = [int(v) for v in raw]
    for i in sorted(range(len(raw)), key=lambda i: -(raw[i] - out[i]))[:total - sum(out)]:
        out[i] += 1
    return out


def hidden_levels(rows, lump):
    """Estimate [[level, applicants]] for the lumped last row (everyone below the last level
    WGFD lists).
    - Usually (_grow_levels): each level down holds more than the one above it, growing by the
      ratio of the two lowest listed levels (capped at 3x, at least flat), until the lump is
      used up; the rest is at 0 points. Picked by backtest over 2023-2026.
    - Thin case: when that leaves more than half the lump at 0, each level down holds as many
      as the biggest listed level (flat) until the lump is used up. Elk 19-2 nonresident 2026:
      its lowest listed level held 1 person, so the usual rule put 1 at each level and 54 of 64
      at 0, and 2027 projected 4 against 11-12 every year; now 12.
      Second review (2026-12-06): better than the usual rule in every pool (elk N 1.53 -> 1.44,
      deer S 2.54 -> 2.40, antelope S 2.66 -> 2.58, sheep R 0.98 -> 0.92, sheep N 1.09 -> 0.56).
      Tested and worse: last year's misses one point up (everywhere, or only in the thin case
      from last year's printed levels), and the mean listed level instead of the biggest. Last
      year's rows with its own lump estimate scored well but snowballed (sheep 17-2 resident:
      74 people put at 2 points)."""
    top, rem = int(lump[0]), float(lump[1])
    out = _grow_levels(rows, lump, top, rem)
    if not rem or sum(c for L, c in out if L == 0) <= 0.5 * rem:
        return out
    b = {}
    for r in rows:
        if r is not lump:
            b[math.ceil(r[0])] = b.get(math.ceil(r[0]), 0) + r[1]
    return _grow_levels(rows, lump, top, rem, d0=max(b.values())) if b else out


def _grow_levels(rows, lump, top, rem, d0=None):
    b = {}
    for r in rows:
        if r is not lump:
            # A party row (13.5) counts with the level above it (14). Counted with the level
            # below, the lowest bucket can be a party row alone (elk Region W special 2026:
            # "< 4", 49 people, against 228 at 4), and the lump spread far too thin.
            k = math.ceil(r[0])
            b[k] = b.get(k, 0) + r[1]
    lv = sorted(b)
    if lv:
        b0 = b[lv[0]]
        b1 = b[lv[1]] if len(lv) > 1 else b0
        g = min(3.0, max(1.0, b0 / b1 if b1 else 1.0))
        d = b0
    else:
        g, d = 1.0, rem / (top + 1)
    if d0 is not None:
        g, d = 1.0, d0
    out = []
    for lvl in range(top, -1, -1):
        if rem <= 1e-9:
            break
        d *= g
        take = rem if lvl == 0 else min(d, rem)
        out.append([lvl, round(take, 1)])
        rem -= take
    return out


# --- the page's draw (template.html: nextPool, withDropins, drawModel, analyze), in Python
def next_pool(rows, flat=False):
    if flat:
        n = sum(r[1] for r in rows)
        return [(0, n)] if n > 0 else []
    m, zero = {}, 0.0
    for r in rows:
        if len(r) > 4 and r[4]:
            # Lumped row: its levels move up one, each missing in the row's share. WGFD hides
            # the 0-point count in it, so the new applicants are as many as drew: the pool
            # keeps its size. (The spread's 0 level is only what's left over; using it shrank
            # big pools, elk Region W special 1,690 -> 630 for 1,074 licenses.)
            keep = 1 - r[2] / r[1]
            for lvl, c in r[4]:
                if c * keep > 0:
                    m[lvl + 1] = m.get(lvl + 1, 0) + c * keep
            zero += sum(x[2] for x in rows)
            continue
        u = r[1] - r[2]
        if u > 0:
            m[r[0] + 1] = m.get(r[0] + 1, 0) + u
        if r[0] == 0:
            zero += r[1]
    if zero:
        m[0] = m.get(0, 0) + zero
    return sorted(m.items(), key=lambda x: -x[0])


def with_dropins(pool, bonus, d):
    if not d or not bonus:
        return pool
    left, split = bonus, None
    for p, c in pool:
        if c <= 0:
            continue
        if left > 0 and c <= left:
            left -= c; continue
        split = p; break
    if split is None:
        return pool
    m = dict(pool)
    for i, rate in enumerate(d):
        if rate > 0:
            k = math.floor(split) + i + 1
            m[k] = m.get(k, 0) + rate * bonus
    return sorted(m.items(), key=lambda x: -x[0])


def bonus_guar(pool, bonus):
    """drawModel's guaranteed level for a points round of `bonus` tags (None: random only)."""
    if bonus <= 0:
        return None
    left, guar, split, k = bonus, None, None, 0
    for p, c in pool:
        if split is None and left > 0 and c <= left:
            left -= c; guar = p; continue
        if split is None:
            split, k, left = p, left, 0
            break
    if split is None:                      # everyone would draw: 0 (as drawModel's m.all)
        return 0
    if k > 0 or guar is None:
        return math.floor(split) + 1
    return math.ceil(guar)


def actual_guar(rows, tags=None):
    """analyze()'s guaranteed level (bonus branch: by-points draws, r[3]). tags: that year's quota."""
    rows = sorted([r for r in rows if r[1] > 0], key=lambda r: -r[0])
    apps = sum(r[1] for r in rows)
    # Everyone drew and a 0-point applicant was sure to as well: all by points, or more licenses
    # than applicants (analyze(); the owner's rule, refined 2026-12-12).
    if rows and sum(r[2] for r in rows) >= apps and (sum(r[3] for r in rows) >= apps or (tags or 0) > apps):
        return 0
    idx = max((i for i, r in enumerate(rows) if r[3] > 0), default=None)
    if idx is None:
        return None
    low = rows[idx]
    if low[3] < low[1]:
        split, guar = low, rows[idx - 1] if idx > 0 else None
    else:
        guar, split = low, rows[idx + 1] if idx + 1 < len(rows) else None
    if split is not None and (split[3] > 0 or guar is None):
        return math.floor(split[0]) + 1
    return math.ceil(guar[0]) if guar is not None else None


PROJ_K = 10   # like Colorado: by-points tags of weight pulling a hunt's own jumper rate toward the species rate


def choose_projection(sp, draw_year):
    """Per pool: next year's draw from this year's (winners out, everyone else +1 point, the
    same new 0-point applicants, the lumped row spread by hidden_levels), with jumpers
    (people above the projected split that pool can't explain) per points tag:
      plain    none
      species  one rate for the species and pool
      E        each hunt's own history, shrunk toward the species rate (PROJ_K)
    Scored by a strict forecast (each year from earlier years only) on hunts that were
    competitive the year before; lowest average miss in guaranteed points wins, ties to
    the simpler. Also scores two rules of thumb for the notes: "same as last year" and
    "+1 a year"."""
    sp["proj"] = {}
    for res in sp["pools"]:
        if res in sp["noPts"]:
            continue
        samples = []
        for h in sp["hunts"]:
            years = {int(y): t[res] for y, t in (h.get("hist") or {}).items() if t.get(res)}
            if h["rows"].get(res):
                years[draw_year] = h["rows"][res]
            tags = {int(y): t["q"][res][1] for y, t in (h.get("hist") or {}).items() if t.get("q", {}).get(res)}
            tags[draw_year] = h["quota"].get(res, [0, 0, 0])[1]
            total = {int(y): t["q"][res][0] for y, t in (h.get("hist") or {}).items() if t.get("q", {}).get(res)}
            total[draw_year] = h["quota"].get(res, [0, 0, 0])[0]
            for y in sorted(years):
                prev, cur = years.get(y - 1), years[y]
                if not prev or not cur or not tags.get(y):
                    continue
                g0, g1 = actual_guar(prev, total.get(y - 1)), actual_guar(cur, total.get(y))
                if not g0 or g1 is None:            # not competitive last year
                    continue
                samples.append({"code": h["code"], "y": y, "prev": prev, "cur": cur, "bonus": tags[y], "act": g1, "g0": g0})

        def extras(s):
            pool = next_pool(s["prev"])
            left, split = s["bonus"], None
            for p, c in pool:
                if left > 0 and c <= left:
                    left -= c; continue
                split = p; break
            if split is None:
                return None
            pb, ab = {}, {}
            for p, c in pool:
                pb[math.floor(p)] = pb.get(math.floor(p), 0) + c
            # Listed levels only: the lumped row's spread is an estimate, and counting it
            # as jumpers inflated them (elk N: miss 2.76 vs 1.85 with none, 2026-12-05).
            for r in s["cur"]:
                if len(r) <= 4:
                    ab[math.floor(r[0])] = ab.get(math.floor(r[0]), 0) + r[1]
            # Levels inside this year's lumped row count as no one there (negative jumpers).
            # Leaving them out on both sides was tested in the second review (2026-12-06) and
            # was no better (sheep R 1.08 -> 1.11, deer N 1.34 -> 1.36), so it stays.
            e = [0.0] * 4
            for L in set(pb) | set(ab):
                if L > math.floor(split):
                    e[min(L - math.floor(split), 4) - 1] += ab.get(L, 0) - pb.get(L, 0)
            return e

        for s in samples:
            s["ex"] = extras(s)

        def rates(train):
            ex, t, byh = [0.0] * 4, 0.0, {}
            for s in train:
                if s["ex"] is None:
                    continue
                t += s["bonus"]
                b = byh.setdefault(s["code"], [[0.0] * 4, 0.0])
                b[1] += s["bonus"]
                for k in range(4):
                    ex[k] += s["ex"][k]; b[0][k] += s["ex"][k]
            return [max(0.0, x / t) if t else 0.0 for x in ex], byh

        def own(byh, code, dsp):
            E, T = byh.get(code, [[0.0] * 4, 0.0])
            return [max(0.0, (E[k] + PROJ_K * dsp[k]) / (T + PROJ_K)) for k in range(4)]

        years = sorted({s["y"] for s in samples})
        err = {"plain": [], "species": [], "E": [], "same": [], "plus1": []}
        for y in years[1:]:
            dsp, byh = rates([s for s in samples if s["y"] < y])
            for s in samples:
                if s["y"] != y:
                    continue
                pool = next_pool(s["prev"])
                g = lambda d: bonus_guar(with_dropins(pool, s["bonus"], d), s["bonus"])
                err["plain"].append(s["act"] - g(None))
                err["species"].append(s["act"] - g(dsp))
                err["E"].append(s["act"] - g(own(byh, s["code"], dsp)))
                err["same"].append(s["act"] - s["g0"])
                err["plus1"].append(s["act"] - s["g0"] - 1)
        if not err["plain"]:
            continue
        mae = {k: round(sum(abs(x) for x in v) / len(v), 3) for k, v in err.items()}
        bias = {k: round(sum(v) / len(v), 2) for k, v in err.items()}
        exact = {k: round(sum(1 for x in v if x == 0) / len(v), 3) for k, v in err.items()}
        # The owner's decision (2026-12-06): always each hunt's own jumper history, one method
        # everywhere, instead of picking per pool. The other scores are still printed and shown.
        method = "E"
        dsp, byh = rates(samples)
        sp["proj"][res] = {"method": method, "d": [round(x, 4) for x in dsp] if method != "plain" else None,
                           "mae": mae, "bias": bias, "exact": exact, "n": len(err["plain"]),
                           "years": f"{years[1]}–{years[-1]}"}
        if method == "E":
            for h in sp["hunts"]:
                if h["code"] in byh:
                    h.setdefault("jd", {})[res] = [round(x, 4) for x in own(byh, h["code"], dsp)]
        print(f"    projection {sp['short']:<9} {res}: " + "  ".join(f"{k} {v:.2f}" for k, v in mae.items())
              + f"  -> {method} (n {len(err['plain'])})")


def _years(ys):
    """[2022, 2023, 2024] -> '2022-24'; [2023] -> '2023'; [2022, 2024] -> '2022, 2024'."""
    ys = sorted(ys)
    if len(ys) > 1 and ys[-1] - ys[0] == len(ys) - 1:
        return f"{ys[0]}–{str(ys[-1])[2:]}"
    return ", ".join(map(str, ys))


def area_label(code):
    """'007-1' -> ('Area 7', 'Type 1'); 'W' -> ('Region W', 'General'); 'GEN' -> ('Statewide', 'General')."""
    if "-" in code:
        a, t = code.split("-")
        return f"Area {int(a) if a.isdigit() else a}", f"Type {t}"
    return ("Statewide" if code == "GEN" else f"Region {code}"), "General"


def nice_desc(d):
    """WGFD's report descriptions are capitals cut at 20 characters ('ANY ELK, ARCHERY ONL')."""
    d = re.sub(r"\s+", " ", d).strip(" ;,.")
    d = re.sub(r"(?i)\bARCHERY ONL?Y?$", "archery only", d)
    d = re.sub(r"(?i)^REGION [A-Z] GENERAL$|^GENERAL$", "General license", d)
    d = d[:1] + d[1:].lower() if d.isupper() else d
    return re.sub(r"(?<= )(Deer|Elk|Antelope|Moose)\b", lambda m: m.group().lower(), d)    # "Any Deer"


def wtype_of(sp, code, desc):
    D = desc.upper()
    if "ARCHERY" in D:
        return "Archery"
    if "MUZZLE" in D:
        return "Muzzleloader"
    if "HANDGUN" in D:
        return "Handgun"
    return "Any weapon"


def hunt_notes(sp, code, desc, res_rows):
    notes = []
    t = code.split("-")[1] if "-" in code else ""
    if sp in OIAL or (sp == "moose" and t == "1"):
        what = {"moose": "an antlered or any-moose license (cow/calf moose is separate, with a 5-year wait)",
                "sheep": "a ram or any-sheep license (ewe/lamb is separate, with a 5-year wait)",
                "goat": "a Type 1 or 2 license (Type A is separate)",
                "bison": "an any-bison license (female/calf is separate, with a 5-year wait)"}[sp]
        notes.append(["Once in a lifetime", f"A once-in-a-lifetime license: once you draw it, you can't apply for {what} in Wyoming again."
                      " Check WGFD's regulations."])
    if "-" not in code:
        notes.append(["General", "A nonresident general license, valid in every general-season hunt area of the region"
                      + (" (statewide before 2024)" if sp == "elk" else "") +
                      ", drawn like a limited-quota license. Residents buy theirs over the counter."
                      " Season dates vary by hunt area: see the general seasons in WGFD's regulations."])
    if "LIMITED QUOTA" in desc.upper():
        notes.append(["Limited", "WGFD labels this license 'limited quota'; check the regulations for where and when it's valid."])
    if "LESS THAN" in desc.upper():
        notes.append(["Partial curl", "A ram license limited by horn size (the license name gives the limit); check the regulations."])
    return notes


# --------------------------------------------------------------------------- harvest and seasons
# Harvest: WGFD's newest harvest survey per species (posted each winter and spring at
# https://wgfd.wyo.gov/hunting-trapping/harvest-reports-surveys). Season dates: the current
# season chapters (Ch. 5 antelope, 6 deer, 7 elk, 8 moose, 9 sheep and goat, 15 bison; new ones
# each April at https://wgfd.wyo.gov/regulations). Each year: put in the new media IDs (the
# number in the link) and delete the cached raw/wyoming_harvest_*.json / wyoming_seasons_*.json.
MEDIA = "https://wgfd.wyo.gov/media/{}/download"
HARVEST_YEAR = 2025
HARVEST_IDS = {"elk": 33482, "deer": 33467, "antelope": 33375, "moose": 33468, "sheep": 33470, "goat": 33469, "bison": 33520}
SEASON_YEAR = 2026
SEASON_IDS = {"antelope": 33693, "deer": 33694, "elk": 33695, "moose": 33696, "sheepgoat": 33697, "bison": 33700}
_MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def _pdf(sub, name, media_id):
    p = PDF_DIR / sub / name
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        print(f"  downloading {sub}/{name}")
        p.write_bytes(get(MEDIA.format(media_id)))
    return p


# Statewide preference point totals: how many hunters hold each point level "going into" a draw
# (nonresident elk, deer, antelope on one sheet; resident and nonresident moose and bighorn
# sheep on another). WGFD overwrites both files each year under the same media IDs, so the
# cache is named by year and the build checks the sheet's own year. No 0-point counts.
POINTS_IDS = {"aed": 29462, "sm": 2649}


def point_totals(year):
    """{species: {pool: [[points, hunters], ...]}} going into the `year` draw (pool R or N; the
    special draw uses N's: the points are the same). {} when WGFD's sheet is for another year."""
    cache = RAW / f"wyoming_points_{year}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    import pdfplumber
    out = {}

    def put(sp, pool, L, n):
        if 1 <= L <= 40:                       # anything else is a totals row
            out.setdefault(sp, {}).setdefault(pool, {})[L] = n
    for kind, mid in POINTS_IDS.items():
        p = _pdf("points", f"{year}_points_{kind}.pdf", mid)
        t = pdfplumber.open(p).pages[0].extract_text() or ""
        ys = set(re.findall(r"Going into the (\d{4}) Draw", t))
        if ys != {str(year)}:
            print(f"  point totals ({kind}): WGFD's sheet is for {sorted(ys) or 'an unknown year'}, not {year}; skipped")
            p.unlink()
            continue
        sec, sp = "ae", None
        for ln in t.splitlines():
            if ln.startswith("Deer"):
                sec = "d"
            if "Bighorn" in ln:
                sp = "sheep"
            if "Moose" in ln:
                sp = "moose"
            if not re.fullmatch(r"[\d\s,]+", ln.strip()):
                continue
            nums = [int(x) for x in re.findall(r"\d+", ln.replace(",", ""))]
            if kind == "aed" and sec == "ae":
                w = len(nums) // 2                 # antelope | elk side by side
                if len(nums) % 2 or w not in (2, 3):
                    print(f"  point totals: skipped line {ln!r}")
                    continue
                put("antelope", "N", nums[0], nums[1]); put("elk", "N", nums[w], nums[w + 1])
            elif kind == "aed":
                if len(nums) in (2, 3):
                    put("deer", "N", nums[0], nums[1])
            elif sp and len(nums) >= 4 and nums[1] + nums[2] == nums[3]:
                put(sp, "R", nums[0], nums[1]); put(sp, "N", nums[0], nums[2])
    out = {sp: {pool: sorted([L, n] for L, n in m.items()) for pool, m in pools.items()} for sp, pools in out.items()}
    for sp, pools in out.items():
        print("  point totals " + sp + ": " + ", ".join(f"{k} {sum(n for _, n in v):,} hunters, 1-{v[-1][0]} pts" for k, v in pools.items()))
    if out:
        cache.write_text(json.dumps(out), encoding="utf-8")
    return out


def _num(x):
    return None if x in ("-", "–", "—", "") else float(x.replace(",", "").rstrip("%"))


def _lines(pg):
    """A page's words grouped into lines (tops within 2 pt), each sorted left to right."""
    lines = {}
    for w in pg.extract_words():
        k = round(w["top"])
        key = next((kk for kk in lines if abs(kk - k) <= 2), k)
        lines.setdefault(key, []).append(w)
    return [(y, sorted(lines[y], key=lambda w: w["x0"])) for y in sorted(lines)]


def _harvest_big(path, title_re, cats):
    """Elk, deer, antelope: the "Harvest Statistics by Hunt Area" table picked by title_re (deer
    has one for mule deer and one for white-tailed). Under each area's heading ("11MedicineBowRiver")
    one row per license type: [(cross areas)] TYPE active-licenses <cats harvest columns> total
    days success% days/harvest [sold]. -> {"011-1": [sold, active, harvested, success%]}."""
    import pdfplumber
    out, area, on, pend = {}, None, False, ""
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            t = pg.extract_text() or ""
            head = t[:300].replace(" ", "")
            if re.search(r"Table\d+", head[:30]):
                on = bool(re.search(title_re, head))
            if not on:
                continue
            for ln in t.splitlines():
                ln = ln.strip()
                m = None if re.match(r"^\d+\s+\d", ln) else re.match(r"^(\d{1,3})[A-Z][A-Za-z'.\-]", ln.replace(" ", ""))
                if m and not re.search(r"\d\s", ln):
                    area = int(m.group(1)); continue
                full = (pend + " " + ln) if pend else ln
                pend = ""
                if re.match(r"^\([\d,\s]*$", ln):          # a cross-area list cut over two lines
                    pend = ln; continue
                cross = full.startswith("(")
                tok = re.sub(r"^\([\d,\s]*\)?\s*", "", full).split()
                if len(tok) < 8 or area is None or not re.match(r"^(GEN|\d+)$", tok[0]):
                    continue
                vals = tok[1:]
                if not all(re.match(r"^(?:[\d,]+(?:\.\d+)?|-)$", x) for x in vals):
                    continue
                if len(vals) == cats + 6:
                    sold, vals = _num(vals[-1]), vals[:-1]
                elif len(vals) == cats + 5:
                    sold = None                     # general licenses: no sold count
                else:
                    continue
                # A license valid in other areas too: WGFD's sold count includes them all. A cross row
                # keeps its list as a 5th item ("(23) 1" under area 128: license 23-1 hunted in 128).
                out[f"{area:03d}-{tok[0]}"] = [None if cross else sold, _num(vals[0]), _num(vals[cats + 1]), _num(vals[cats + 3])] \
                    + ([[int(x) for x in re.findall(r"\d+", re.match(r"^\(([\d,\s]*)", full).group(1))]] if cross else [])
    return out


def _harvest_regions(path, title_re):
    """The nonresident general regions table: 'NREastern 962 ... total days success days/harv sold'."""
    import pdfplumber
    out, on = {}, False
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            for ln in (pg.extract_text() or "").splitlines():
                if re.match(r"Table\d+", ln.replace(" ", "")):
                    on = bool(re.search(title_re, ln.replace(" ", "")))
                m = on and re.match(r"^NR\s?(?:Region)?([A-Za-z]+)\s+([\d,.\s-]+)$", ln.strip())
                if m:
                    tok = m.group(2).split()
                    out[m.group(1)] = [_num(tok[-1]), _num(tok[0]), _num(tok[-5]), _num(tok[-3])]
    return out


def _harvest_small(path):
    """Moose, sheep, goat, bison Table 3: one row per residency under a "Type N" label, with the
    area name and type label centred beside their rows (sometimes above, sometimes between). Rows
    run in groups ending at a Total row; each row takes the nearest area and type label in its
    group. -> {"001-1": [licenses, active, harvested, success%]}, residents and nonresidents summed."""
    import pdfplumber
    out = {}
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            if not re.match(r"Table\s*3\b", (pg.extract_text() or "").strip()):
                continue
            areas, types, rows = [], [], []
            for y, L in _lines(pg):
                if re.search(r"Table\s*4\b", " ".join(w["text"] for w in L)):
                    break                             # bison: the herd-unit table on the same page
                left = [w["text"] for w in L if w["x0"] < 75]
                if left and re.match(r"^\d{1,3}(?:[A-Za-z]|$)", left[0]):    # "1Absaroka", "1 Clark's Fork", "21"
                    areas.append((y, int(re.match(r"\d+", left[0]).group())))
                text = " ".join(w["text"] for w in L if w["x0"] >= 75)
                m = re.search(r"(\()?[\d,\s]*\)?\s*Type\s*(\d+)", text)
                lone = [w["text"] for w in L if 100 <= w["x0"] < 135 and re.match(r"^\d+$", w["text"])]
                if m:
                    types.append((y, m.group(2), "(" in text.split("Type")[0]))
                elif lone:
                    types.append((y, lone[0], False))  # bison: the type number alone
                m = re.search(r"(Resident|Nonresid\w+|Total)\s+((?:(?:[\d,.]+%?|[-–])\s+)+)", text + " ")
                if m:
                    rows.append((y, m.group(1), m.group(2).split()))
            g, grp = 0, []
            for y, kind, tok in rows:
                grp.append((y, kind, tok, g))
                g += kind == "Total"
            for y, kind, tok, g in grp:
                if kind == "Total" or len(tok) < 6:
                    continue
                ys = [r[0] for r in grp if r[3] == g]
                lo, hi = min(ys) - 14, max(ys) + 3
                ct = [t for t in types if lo <= t[0] <= hi] or types
                # A group is one area. Its label is usually centred beside its rows; a name that
                # wraps onto two lines ("24 Big Piney-On Nat'l / Forest") sits higher, out of
                # this window, and then the area is the last label above the group, not the
                # nearest one (which can be the next area's).
                ca = [a for a in areas if lo <= a[0] <= hi] or [a for a in areas if a[0] < min(ys)][-1:]
                if not ca or not ct or _num(tok[0]) is None:
                    continue
                area = min(ca, key=lambda a: abs(a[0] - y))[1]
                typ, cross = min(ct, key=lambda t: abs(t[0] - y))[1:]
                e = out.setdefault(f"{area:03d}-{typ}", [0, 0, 0, None])
                # A type valid in several areas repeats its licenses under each area.
                e[0] = None if cross or e[0] is None else e[0] + _num(tok[0])
                e[1] += _num(tok[1]) or 0
                e[2] += _num(tok[5]) or 0
    for e in out.values():
        e[3] = round(100 * e[2] / e[1], 1) if e[1] else None
    return out


def harvest_tables():
    """{species: {"011-1" | region letter: [sold, active, harvested, success%]}}, plus "deer_wt"
    (white-tailed). Cached in raw/wyoming_harvest_<year>.json."""
    cache = RAW / f"wyoming_harvest_{HARVEST_YEAR}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    f = {k: _pdf("harvest", f"{HARVEST_YEAR}_{k}_harvest.pdf", i) for k, i in HARVEST_IDS.items()}
    reg = lambda p, t: {k[0]: v for k, v in _harvest_regions(p, t).items()}   # "Eastern" -> E, "A" -> A
    hv = {
        "elk": _harvest_big(f["elk"], r"Table3", 4),
        "antelope": _harvest_big(f["antelope"], r"Table3", 3),
        "deer": _harvest_big(f["deer"], r"MuleDeerHarvestStatisticsbyHuntArea", 3),
        "deer_wt": _harvest_big(f["deer"], r"White-TailedDeerHarvestStatisticsbyHuntArea", 3),
    }
    # Regions: elk "Eastern" -> E; deer "RegionA" -> A.
    hv["elk"].update(reg(f["elk"], r"HarvestStatisticsbyNonresidentGeneralRegion"))
    hv["deer"].update(reg(f["deer"], r"MuleDeerHarvestStatisticsbyNonresidentGeneralRegion"))
    hv["deer_wt"].update(reg(f["deer"], r"White-TailedDeerHarvestStatisticsbyNonresidentGeneralRegion"))
    for k in ("moose", "sheep", "goat", "bison"):
        hv[k] = _harvest_small(f[k])
    print("  harvest " + ", ".join(f"{k} {len(v)}" for k, v in hv.items()))
    cache.write_text(json.dumps(hv, separators=(",", ":")), encoding="utf-8")
    return hv


def hunt_harvest(key, code, desc, hv, areas=None, licensed=(), mixed=None):
    """h.harvest = [licenses sold or None, active hunters, harvested, success %], from the hunt
    area and type's row (residents and nonresidents together). Deer: the mule deer table, with the
    white-tailed deer the same licenses took as a 5th item [active, harvested]; white-tailed
    licenses (type 3) use the white-tailed table.
    A license valid in several areas (areas, from the season chapter: elk 25-1 is "25, 27")
    has a row under each area; hunters and harvest are summed over them, the licenses sold
    come from its own area's row (second review, 2026-12-06: elk 25-1 62.4% -> 53.5%). A hunter
    who hunted in two of the areas counts in each, as in WGFD's tables.
    A license "also valid in" an area with no license of its type (elk 23-1 in area 128, 54-9 in
    65; fourth review, 2026-12-13) has a cross row there, "(23) 1": it's added too. `licensed` is
    every area-type WGFD drew that year; a cross row under an area with its own license of the type
    is that license's row (WGFD lumps both), so it isn't claimed."""
    wt = key == "deer" and "WHITE" in desc.upper()
    tab = (hv.get("deer_wt") if wt else hv.get(key)) or {}
    if "-" not in code:
        keys = [code]
    else:
        own, typ = int(code.split("-")[0]), code.split("-")[1]
        keys = [f"{own:03d}-{typ}"] + [f"{a:03d}-{typ}" for a in (areas or []) if a != own]
        keys += [k for k, r in sorted(tab.items()) if len(r) > 4 and own in r[4] and k.endswith(f"-{typ}")
                 and k not in keys and k not in licensed]
        # Rows that also count another license's holders (fifth review, 2026-12-13): a cross row
        # listing an area with its own license of the type ("(54) 1" under area 65 counts 54-1
        # holders hunting in 65 along with 65-1's). WGFD doesn't split them; the page says so.
        if mixed is not None:
            for k in keys:
                r = tab.get(k)
                for a in (r[4] if r and len(r) > 4 else []):
                    if a != own and f"{a:03d}-{typ}" in licensed and f"{a}-{typ}" not in mixed:
                        mixed.append(f"{a}-{typ}")
    rs = [tab.get(k) for k in keys]
    if not rs[0] or not rs[0][1]:
        return None
    act = sum(r[1] or 0 for r in rs if r)
    got = sum(r[2] or 0 for r in rs if r)
    if not act:
        return None
    out = [rs[0][0], round(act), round(got), round(100 * got / act, 1) if len(keys) > 1 else rs[0][3]]
    if out[3] is None:
        return None
    if key == "deer" and not wt:
        ws = [(hv.get("deer_wt") or {}).get(k) for k in keys]
        wa, wg = sum(w[1] or 0 for w in ws if w), sum(w[2] or 0 for w in ws if w)
        if wg:
            out.append([round(wa), round(wg)])
    return out


def _season_chapter(path, sp_of=None):
    """One season chapter's "Hunt areas, season dates and limitations" table ->
    {(species, "007-1"): [[Archery | Regular, start, end, limitations, quota, areas], ...]}, where
    areas lists every hunt area the license is valid in ([25, 27] for "25, 27"). Columns come from
    the header words (Area Type Opens Closes [Opens Closes] Quota Limitations); the first
    Opens/Closes pair is the special archery season. A limitation wraps onto later lines."""
    import pdfplumber
    out, sp = {}, None
    cur_type, cur_wins, cur_q, wrap, cur_areas = None, [], None, False, []
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            cols, last = None, None
            for y, L in _lines(pg):
                text = " ".join(w["text"] for w in L)
                if sp_of and sp_of(text):
                    sp = sp_of(text)
                if re.match(r"^Area Type Opens Closes (Opens Closes )?Quota Limitations", text):
                    # Data sits a few points left of its header (dates ~6, limitations ~26).
                    opens = [w["x0"] for w in L if w["text"] == "Opens"]
                    q = next(w for w in L if w["text"] == "Quota")
                    cols = {"type": L[1]["x0"] - 10, "a1": opens[0] - 10, "r1": opens[-1] - 10 if len(opens) > 1 else -1,
                            "quota": q["x0"] - 12, "lim": q["x1"] + 5}
                    last = None
                    continue
                if not cols:
                    continue
                if text.startswith("Section"):
                    cols = last = None
                    continue
                area_w = [w["text"] for w in L if w["x0"] < cols["type"]]
                type_w = [w["text"] for w in L if cols["type"] <= w["x0"] < cols["a1"]]
                lim_w = [w["text"] for w in L if w["x0"] >= cols["lim"]]
                ds = [w for w in L if cols["a1"] <= w["x0"] < cols["quota"]]
                dates, i = [], 0
                while i + 1 < len(ds):
                    if ds[i]["text"][:3] in _MON and re.match(r"^\d{1,2}$", ds[i + 1]["text"]):
                        dates.append((ds[i]["x0"], _MON[ds[i]["text"][:3]], int(ds[i + 1]["text"]))); i += 2
                    else:
                        i += 1
                if area_w and type_w and len(dates) >= 2 and re.match(r"^\d", area_w[0]):
                    last = []
                    wins = []
                    for j in range(0, len(dates) - 1, 2):
                        (x, m1, d1), (_, m2, d2) = dates[j], dates[j + 1]
                        # The license year runs into the next winter: Jan.-Mar. dates are next year's.
                        y1 = SEASON_YEAR + (m1 <= 3)
                        wins.append(["Archery" if x < cols["r1"] else "Regular", f"{y1}-{m1:02d}-{d1:02d}",
                                     f"{y1 + (m2 < m1)}-{m2:02d}-{d2:02d}"])
                    qw = [w["text"] for w in L if cols["quota"] <= w["x0"] < cols["lim"] and re.match(r"^[\d,]+$", w["text"])]
                    quota = int(qw[0].replace(",", "")) if qw else None
                    cur_type, cur_wins, cur_q = type_w[0], wins, quota
                    wrap = " ".join(area_w).endswith(",")
                    cur_areas = [int(a) for a in re.findall(r"\d+", " ".join(area_w))]   # shared by the group's records
                    for a in list(cur_areas):     # "25, 27" or "2, 30"
                        e = out.setdefault((sp, f"{int(a):03d}-{type_w[0]}"), [])
                        for wv in wins:
                            rec = wv + [" ".join(lim_w), quota, cur_areas]
                            e.append(rec); last.append(rec)
                elif wrap and last is not None and not dates and not type_w and area_w and re.match(r"^[\d,\s]+$", " ".join(area_w)):
                    # A list of areas that wraps ("110," then "111" on the next line): the same
                    # license, dates and limitation, which may wrap too. (A closed area is also
                    # a lone number, "7 Closed", but the line above doesn't end with a comma.)
                    wrap = " ".join(area_w).endswith(",")
                    lim_so_far = last[0][3] if last else ""
                    more = [int(a) for a in re.findall(r"\d+", " ".join(area_w))]
                    cur_areas.extend(more)
                    for a in more:
                        e = out.setdefault((sp, f"{int(a):03d}-{cur_type}"), [])
                        for wv in cur_wins:
                            rec = wv + [lim_so_far, cur_q, cur_areas]
                            e.append(rec); last.append(rec)
                    if lim_w:
                        for rec in last:
                            rec[3] = (rec[3] + " " + " ".join(lim_w)).strip()
                elif last is not None and lim_w and not area_w and not dates:
                    for rec in last:
                        rec[3] = (rec[3] + " " + " ".join(lim_w)).strip()
                elif area_w:
                    last = None
    return out


def season_tables():
    """{"elk:007-1": [[kind, start, end, limitations], ...]}, cached in raw/wyoming_seasons_<year>.json."""
    cache = RAW / f"wyoming_seasons_{SEASON_YEAR}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    out = {}
    for k, i in SEASON_IDS.items():
        p = _pdf("seasons", f"{SEASON_YEAR}_ch_{k}.pdf", i)
        sp_of = (lambda t: "sheep" if "Bighorn Sheep Hunting Seasons" in t else "goat" if "Mountain Goat Hunting Seasons" in t else None) \
            if k == "sheepgoat" else (lambda t, k=k: k)
        for (sp, c), wins in _season_chapter(p, sp_of).items():
            for w in wins:
                w[3] = re.sub(r"(\w)- (\w)", r"\1-\2", w[3])   # "three- quarter", "white- tailed"
                w[3] = re.sub(r"white-tailed$", "white-tailed deer", w[3])    # cut off at a page end
            out[f"{sp}:{c}"] = wins
    print(f"  seasons: {len(out)} area-types")
    cache.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    return out


def hunt_seasons(key, code, se):
    """h.seasons [[label, start, end]]: "Archery" or "Regular season"; where the windows'
    limitations differ (an antlerless-only late window, part of the area), each label adds its own."""
    if "-" not in code:
        return []
    wins = se.get(f"{key}:{int(code.split('-')[0]):03d}-{code.split('-')[1]}") or []
    # The main limitation is the most common one (ties: the shortest); other windows say how
    # they differ ("antlerless elk", or just "valid on private irrigated land ..." when the animal
    # is the same). A window whose limitation is the start of the main one ("Any elk" against
    # "Any elk; also valid in Area 128") gets nothing added.
    lims = [w[3] for w in wins]
    main = min(set(lims), key=lambda x: (-lims.count(x), len(x))) if lims else ""
    head = _lim_head(main)
    out = []
    for kind, s, e, lim, *_ in sorted(wins, key=lambda w: (w[1], w[2])):
        label = "Archery" if kind == "Archery" or "archery only" in lim.lower() else "Regular season"
        if lim != main and not main.startswith(lim):
            extra = lim[len(head):].strip(" ,;") if head and lim.startswith(head) and len(lim) > len(head) else lim
            label += " · " + extra[:1].lower() + extra[1:]
        out.append([label, s, e])
    return out


def _lim_head(lim):
    """The animal part of a limitation: "Antlered moose, valid in the entire area" -> "Antlered moose"."""
    return re.split(r";|,? valid |,? within |,? also ", lim)[0].strip(" ,.")


def season_desc(key, code, desc, se):
    """WGFD's report descriptions are cut at 20 characters ("Any ram less than"). The chapter's
    limitation for the same license, where it starts the same way, gives the whole wording."""
    # The regulation's wording for the hunt's main window (the most common limitation; the
    # season labels say how other windows differ). The report's text is cut at 20 characters,
    # has typos ("ANTELERED") and can name only a minority window (elk 100-2 "ANY ELK", which
    # is its Farson-Eden window; the license is mainly antlered elk four points or less).
    main = main_limitation(key, code, se)
    return _lim_head(main) or desc


def main_limitation(key, code, se):
    """The hunt's most common limitation in the season chapter (ties: the shortest), or ''."""
    if "-" not in code:
        return ""
    lims = [w[3] for w in se.get(f"{key}:{int(code.split('-')[0]):03d}-{code.split('-')[1]}") or []]
    return min(set(lims), key=lambda x: (-lims.count(x), len(x))) if lims else ""


def where_note(key, code, se):
    """A badge for a license valid in only part of its area, or in other areas too ("Any antelope
    valid on private land"): the name keeps the animal, so the rest goes here."""
    main = main_limitation(key, code, se)
    rest = main[len(_lim_head(main)):].strip(" ,;")
    # "Also valid in …" can come after another clause (bison 2-1: the National Elk Refuge permits,
    # then "Also valid in Area 1 within the Clark's Fork …"; fifth review, 2026-12-13).
    later = re.search(r"(?i)\b(also valid in|valid in (?!the entire area))", rest)
    if not (re.match(r"(?i)(valid|also)\b", rest) or later) or re.fullmatch(r"(?i)valid in the entire area", rest):
        return None
    cap = lambda s: s[:1].upper() + s[1:]
    wins = sorted(se.get(f"{key}:{int(code.split('-')[0]):03d}-{code.split('-')[1]}") or [], key=lambda w: (w[1], w[2]))
    lims = list(dict.fromkeys(w[3] for w in wins))
    if len(lims) <= 1:
        return ["Where valid", f"WGFD's {SEASON_YEAR} regulation for this license: “{cap(main).rstrip('.')}.”"]
    # Seasons with different wording (elk 23-1: only the archery window is also valid in Area
    # 128): each wording with its dates, so the badge doesn't stretch one season over all.
    M = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    day = lambda s: f"{M[int(s[5:7]) - 1]} {int(s[8:])}"
    span = lambda w: f"{day(w[1])}–{day(w[2])}" if w[1][5:7] != w[2][5:7] else f"{day(w[1])}–{int(w[2][8:])}"
    parts = [f"{', '.join(span(w) for w in wins if w[3] == L)}: “{cap(L)}”" for L in lims]
    return ["Where valid", f"WGFD's {SEASON_YEAR} regulation for this license, by season. " + "; ".join(parts) + "."]


def assemble(year=2026, hist_years=(2022, 2023, 2024, 2025)):
    data = {y: {} for y in (*hist_years, year)}
    for key, *_ in SPECIES:
        for y in data:
            f = RAW / f"wyoming_{key}_{y}.json"
            data[y][key] = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    species = []
    changed, over = [], []
    HV, SE = harvest_tables(), season_tables()
    for key, label, short, icon, pools, nopts, rand in SPECIES:
        def pool_rows(y, res, code):
            """(rows, quota [tags, by points, random]) for one hunt, pool and year, or None."""
            d = data[y][key]
            if res in nopts:
                r = (d.get(f"rand_{res}") or {}).get(code)
                if not r:
                    return None
                q, a1 = r["quota"], r["apps"][0]
                return ([[0, a1, min(q, a1), 0]] if a1 else []), [q, 0, q]
            p = (d.get(f"pts_{res}") or {}).get(code)
            r = (d.get(f"rand_{res}") or {}).get(code)
            if not p and r and r["quota"] > 0:
                # In the random report only (2026 resident sheep 21-2: 1 license, no points row).
                a1 = r["apps"][0]
                return ([[0, a1, min(r["quota"], a1), 0]] if a1 else []), [r["quota"], 0, r["quota"]]
            if not p:
                return None
            rq = r["quota"] if r else 0
            return wy_rows(p, r), [p["quota"] + rq, p["quota"], rq]

        cur = data[year][key]
        # Every area-type WGFD drew in the harvest year (any license kind), as "023-1".
        hy = data.get(HARVEST_YEAR, {}).get(key, {})
        licensed = {f"{int(c.split('-')[0]):03d}-{c.split('-')[1]}" for rep in hy.values() for c in rep if re.match(r"^\d+-\w+$", c)}
        codes, descs = [], {}
        for res in pools:
            for kind in ("pts", "rand"):
                for code, x in (cur.get(f"{kind}_{res}") or {}).items():
                    if EXCLUDE.match(x["desc"].upper()):
                        continue
                    if "-" not in code and res == "R":
                        continue           # residents' general licenses are over the counter
                    if code not in descs:
                        codes.append(code); descs[code] = x["desc"]
        hunts = []
        for code in codes:
            rows, quota = {}, {}
            for res in pools:
                if "-" not in code and res == "R":
                    continue
                x = pool_rows(year, res, code)
                if x:
                    rows[res], quota[res] = x
            if not rows or not any(q[0] for q in quota.values()):
                continue
            unit, typ = area_label(code)
            desc = nice_desc(season_desc(key, code, descs[code], SE))
            if key == "elk" and SMALL_BULL.search(desc):
                continue           # the owner doesn't track small-bull licenses (4 or 5 points or less)
            # Codes carry a species letter (E-007-1): WGFD's area-type numbers repeat across
            # species, and the page keys stars and open hunts by state and code.
            h = {"code": f"{LETTER[key]}-{code}", "unit": unit, "units": "", "weapon": f"{typ} · {desc}" if typ != "General" else "Nonresident license for the whole region",
                 "seasons": hunt_seasons(key, code, SE), "wtype": wtype_of(key, code, desc), "notes": hunt_notes(key, code, descs[code], rows),
                 "map": "", "quota": quota, "rows": rows}
            wn = where_note(key, code, SE)
            if wn:
                h["notes"].insert(0, wn)
            areas = next((w[5] for w in SE.get(f"{key}:{int(code.split('-')[0]):03d}-{code.split('-')[1]}", []) if len(w) > 5 and len(w[5]) > 1), None) if "-" in code else None
            if areas:
                # Valid in several hunt areas (elk 25-1: 25 and 27). Listed on the page and found by search.
                h["units"] = ", ".join(str(a) for a in sorted(set(areas)))
            mix = []
            hv = hunt_harvest(key, code, descs[code], HV, sorted(set(areas)) if areas else None,
                              licensed, mix)
            if hv:
                h["harvest"] = hv
                if mix:
                    h["harvestMix"] = mix       # other licenses counted in the same WGFD rows
            hh = {}
            for y in hist_years:
                e = {}
                for res in pools:
                    x = pool_rows(y, res, code)
                    if x and x[0]:
                        e[res] = x[0]
                    # The quota, also when nobody applied, and as [0, 0, 0] when people applied but the
                    # pool had no licenses (fifth review: A-062-1 special 2024 had applicants and no
                    # licenses, and without a quota the page's Tag change compared licenses drawn).
                    if x and (x[1][0] or x[0]):
                        e.setdefault("q", {})[res] = x[1]
                if e:
                    hh[str(y)] = e
            if hh:
                h["hist"] = hh
            # The same code can be a different license in earlier years (elk 7-2: antlered five
            # points or less until 2025, any elk in 2026).
            # The reports cut text at different lengths in different years ("Any elk, archery"),
            # so only a different kind counts: any vs antlered, or a points limit added or dropped.
            # 2022 bison writes "LIMITED QUOTA: ANY W" with a colon.
            norm = lambda s: re.sub(r"^LIMITED QUOTA[,:]? ?", "", s.upper()).replace("ANTELERED", "ANTLERED").strip(" ,;")
            kind = lambda s: (norm(s).split()[0], bool(re.search(r"POINTS|FIVE|FOUR|THREE|\(\d", norm(s))))
            was = {}
            for y in hist_years:
                dy = next((v[code]["desc"] for v in data[y][key].values() if code in v), None)
                if dy and str(y) in hh and kind(dy) != kind(descs[code]):
                    was.setdefault(nice_desc(dy), []).append(y)
            if was:
                txt = "; ".join(f"{_years(ys)}: “{d}”" for d, ys in was.items())
                # Name only what those years feed: the trends compare with the two years before
                # the draw, the harvest figure is HARVEST_YEAR's (deer 118-1 changed in 2023 only).
                ys_all = [y for ys in was.values() for y in ys]
                what = ["Those years' draws"] + (["the trends"] if max(ys_all) >= year - 2 else []) \
                    + (["the harvest figure"] if HARVEST_YEAR in ys_all else [])
                what = what[0] if len(what) == 1 else ", ".join(what[:-1]) + " and " + what[-1]
                h["notes"].append(["Changed", f"A different license under the same number in earlier years ({txt}, in WGFD's draw report"
                                   f" wording, cut at 20 characters). {what} are for that license."])
                changed.append((h["code"], descs[code], txt))
            # The three draws' licenses can add up to more than the regulation's quota for the hunt
            # (antelope 23-2: 3,230 against 1,500). Small overruns are each pool rounding up.
            qreg = next((w[4] for w in SE.get(f"{key}:{int(code.split('-')[0]):03d}-{code.split('-')[1]}", []) if len(w) > 4 and w[4]), None) if "-" in code else None
            tot = sum(q[0] for q in quota.values())
            if qreg and tot > qreg + max(5, qreg // 10):
                who = {"R": "resident", "N": "regular nonresident", "S": "special nonresident"}
                parts = ", ".join(f"{quota[r][0]:,} {who[r]}" for r in pools if r in quota)
                h["notes"].append(["Over quota", f"WGFD's draw reports give this hunt {tot:,} licenses ({parts}), more than the {qreg:,}"
                                   f" in its {SEASON_YEAR} season regulation. The page uses the draw reports' numbers, which are what was drawn."])
                over.append((h["code"], tot, qreg, parts))
            hunts.append(h)
        hunts.sort(key=lambda h: (0 if "-" in h["code"] else 1, h["code"]))
        sp = {"key": key, "label": label, "short": short, "icon": icon, "system": "bonus", "rand": rand,
              "pools": list(pools), "noPts": list(nopts), "hunts": hunts,
              "harvestYear": HARVEST_YEAR, "harvestSource": MEDIA.format(HARVEST_IDS[key]),
              "seasonSource": MEDIA.format(SEASON_IDS["sheepgoat" if key in ("sheep", "goat") else key])}
        species.append(sp)
        print(f"  {short}: {len(hunts)} hunts, {sum(1 for h in hunts if h.get('harvest'))} with harvest,"
              f" {sum(1 for h in hunts if h['seasons'])} with season dates")
        if rand == "wy":
            choose_projection(sp, year)
    # hist[y].q = {pool: [tags, by points, random]}: the page's Tag change and year table compare
    # quotas, not licenses drawn (fewer when a hunt is undersubscribed).
    # Statewide point totals going into the draw year (where a hunter stands among everyone
    # holding points). Each pool that draws by points gets its sheet; the special draw uses N's.
    PT = point_totals(year)
    for sp in species:
        sp.setdefault("dropin", {})
        t = PT.get(sp["key"], {})
        pt = {res: t["N" if res == "S" else res] for res in sp["pools"] if res not in sp["noPts"] and t.get("N" if res == "S" else res)}
        if pt:
            sp["ptTotals"] = {"year": year, "pools": pt, "source": MEDIA.format(POINTS_IDS["sm" if sp["key"] in ("moose", "sheep") else "aed"])}
    print(f"  {len(changed)} hunts changed license in earlier years:")
    for c in changed:
        print(f"    {c[0]} now {c[1]!r}; {c[2]}".encode("ascii", "replace").decode())
    print(f"  {len(over)} hunts with more licenses drawn than the regulation quota:")
    for c in over:
        print(f"    {c[0]} {c[1]} > {c[2]} ({c[3]})")
    state = {
        "state": "WY", "name": "Wyoming", "drawYear": year, "nextYear": year + 1, "nextTags": False,
        "harvestYear": year - 1, "pools": POOL_NAMES,
        # Results only, no next-year projection (the owner's call, 2026-12-12): re-running the
        # draw from WGFD's lumped reports was no closer than last year's guaranteed points
        # (2024-2026, weighted over every pool: draw 1.53, last year 1.49, last year + 1 1.42).
        # choose_projection still runs so the page can quote that comparison.
        "noProj": True,
        "sources": {"odds": ODDS_PAGE, "harvest": "", "tags": ""},
        "species": species,
    }
    out = ROOT / "data" / "draw-odds" / f"wy-{year}.json"
    out.write_text(json.dumps(state, separators=(",", ":")), encoding="utf-8")
    print(f"  wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")
    return state


if __name__ == "__main__":
    if "--assemble" in sys.argv:
        assemble()
        sys.path.insert(0, str(TOOL))
        import build_utah as U
        U.build_preview("WY")      # _preview-wyoming.html (not in git) until Wyoming goes live
    else:
        main()
