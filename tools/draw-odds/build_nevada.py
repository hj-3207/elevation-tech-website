"""
Nevada data for the Draw Odds pages (stage 1: download and parse; --assemble: build the page data).

Nevada's big game draw is a weighted lottery: every applicant gets b^2 + 1 draw numbers (b = bonus
points, NAC 502.4189) and only the lowest counts. No tags are held for top points. Each draw number
runs through that applicant's 1st to 5th choices before the next number is drawn. Residents and
nonresidents have separate quotas.

Sources (ndow.org is WordPress; its media API lists every upload):
  - "Nevada Bonus Point and Application Choice Trends" PDFs, one per hunt class and year
    (https://www.ndow.org/blog/bonus-point-data/): for each hunt (residency, class, units,
    season, weapon, quota) the successful applicants and applicants by bonus points and choice 1-5.
  - "Nevada Big Game Hunt Data" xlsx per year: quota, tags, unique applicants, hunters afield,
    successful hunters per hunt (harvest).
  - CR 26-11 (2026-2027 quotas with hunt numbers and seasons).
The PDFs and spreadsheets go to OneDrive (DrawOddsData\\nevada), not the repo; each parsed PDF is
cached as data/draw-odds/raw/nevada_bp_<year>.json.

Run:
    python -P tools/draw-odds/build_nevada.py              # download what's missing, parse
    python -P tools/draw-odds/build_nevada.py --assemble   # data/draw-odds/nv-<year>.json + preview
See tools/draw-odds/CLAUDE.md (Nevada).
"""
import json, math, re, sys, time, urllib.request
from pathlib import Path

TOOL = Path(__file__).resolve().parent
ROOT = TOOL.parent.parent
RAW = ROOT / "data" / "draw-odds" / "raw"
PDF_DIR = Path(r"C:\Users\hayden.j\OneDrive\Documents\Hunting\DrawOddsData\nevada")
YEARS = range(2022, 2026)           # NDOW's 2026 bonus-point data isn't out yet (due ~January 2027)
DRAW_YEAR = 2025
UA = {"User-Agent": "Mozilla/5.0 (draw-odds builder)"}
MEDIA = "https://www.ndow.org/wp-json/wp/v2/media?search={q}&per_page=100&page={p}&_fields=source_url,date"

# Hunt classes kept (the owner's call, 2026-12-23: antlered and rams only). Matched against the
# bonus-point PDF file names; antlerless, junior, guided, depredation, spike, ewe, management ram
# and horns-shorter files are left out.
CLASSES = [
    # key, file-name pattern
    ("deer", r"^Mule-Deer-Antlered-(ALW|Archery|Muzzleloader)-"),
    ("elk", r"^Elk-Antlered-(ALW|Archery|Muzzleloader)-"),
    ("pronghorn", r"^Antelope-Horns-Longer-(ALW|Archery|Muzzle|Muzzleloader)-"),
    ("desert", r"^Desert-Bighorn-Any-Ram-"),
    ("california", r"^California-Bighorn-Any-Ram-"),
    ("rocky", r"^Rocky(-Mountain)?-Bighorn-Any-Ram-"),
    ("goat", r"^Mountain-Goat-Any-Goat-"),
    ("moose", r"^Moose-Antlered-"),
    ("bear", r"^Black-Bear-"),
]
XLSX = "Nevada-Big-Game-Hunt-Data"
QUOTA_2026 = "https://www.ndow.org/wp-content/uploads/2026/08/CR-26-11-2026-2027-Big-Game-Quota-NBWC-Approved-May-2026.pdf"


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


def media(q):
    """Every ndow.org upload whose title matches q: [(url, date)]."""
    out, p = [], 1
    while True:
        try:
            rows = json.loads(get(MEDIA.format(q=q, p=p)).decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 400:            # past the last page
                break
            raise
        if not rows:
            break
        out += [(r["source_url"], r["date"]) for r in rows]
        if len(rows) < 100:
            break
        p += 1
    return out


def bp_files():
    """{(key, year): [file names]} of the bonus-point PDFs to use. Where NDOW re-uploaded a file
    (e.g. "-ADA-update", "-1"), the newest upload of a name wins."""
    newest = {}
    for url, date in media("Bonus-Point-and-Application-Trend"):
        name = url.rsplit("/", 1)[1]
        if not name.lower().endswith(".pdf"):
            continue
        m = re.search(r"Trend(?:-(Resident|NonResident))?-(\d{4})", name)
        if not m or int(m.group(2)) not in YEARS:
            continue
        key = next((k for k, pat in CLASSES if re.search(pat, name)), None)
        if not key:
            continue
        # One file per class, residency split and year: the base name without NDOW's suffixes.
        base = re.sub(r"(-ADA)?(-update)?(-\d)?\.pdf$", "", name, flags=re.I)
        if base not in newest or date > newest[base][1]:
            newest[base] = (url, date, key, int(m.group(2)))
    out = {}
    for base, (url, date, key, year) in sorted(newest.items()):
        out.setdefault((key, year), []).append(url)
    return out


def download():
    (PDF_DIR / "bp").mkdir(parents=True, exist_ok=True)
    n = 0
    files = bp_files()
    for (key, year), urls in sorted(files.items()):
        for url in urls:
            f = PDF_DIR / "bp" / url.rsplit("/", 1)[1]
            if not f.exists():
                f.write_bytes(get(url)); n += 1
    for url, date in media(XLSX):
        name = url.rsplit("/", 1)[1]
        m = re.match(r"(\d{4})-Nevada-Big-Game-Hunt-Data", name)
        if m and name.endswith(".xlsx") and int(m.group(1)) in YEARS:
            f = PDF_DIR / f"{m.group(1)}-Nevada-Big-Game-Hunt-Data.xlsx"
            if not f.exists():
                f.write_bytes(get(url)); n += 1
    f = PDF_DIR / QUOTA_2026.rsplit("/", 1)[1]
    if not f.exists():
        f.write_bytes(get(QUOTA_2026)); n += 1
    (PDF_DIR / "bp-files.json").write_text(json.dumps({f"{k}|{y}": v for (k, y), v in files.items()}, indent=1))
    print(f"  downloaded {n} files into {PDF_DIR}; {sum(len(v) for v in files.values())} bonus-point PDFs in use")
    return files


# ---------------------------------------------------------------------------------------------
# bonus-point PDFs
# ---------------------------------------------------------------------------------------------
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def num(s):
    return int(s.replace(",", ""))


def parse_date(s, year):
    """'Sep 17, 2025' or 'Sep 17' (2022 sheets) -> MM-DD and the year if given."""
    m = re.match(r"([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}),?(?: (\d{4}))?", s.strip())
    if not m:
        return None
    return f"{MON[m.group(1)]:02d}-{int(m.group(2)):02d}", int(m.group(3)) if m.group(3) else None


def parse_bp(path, year):
    """One bonus-point PDF -> [{res, cls, units, season [open, close] as YYYY-MM-DD or MM-DD,
    weapon, quota, rows [[pts, s1..s5, a1..a5]], total {s: [5], a: [5], apps}}].
    Columns are assigned by x-position under the 1st-5th headers: blank cells are omitted."""
    import pdfplumber
    lines = []
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            # A label sits a point or two above its value ("Units:" at 131, "051" at 132): words
            # within 4 points of a line's first word belong to that line.
            cur_line, top = [], None
            for w in sorted(pg.extract_words(), key=lambda w: w["top"]):
                if top is not None and w["top"] - top > 4:
                    lines.append(sorted(cur_line, key=lambda w: w["x0"])); cur_line = []
                if not cur_line:
                    top = w["top"]
                cur_line.append(w)
            if cur_line:
                lines.append(sorted(cur_line, key=lambda w: w["x0"]))
    hunts, cur, cols = [], None, None
    label = None
    for ws in lines:
        text = " ".join(w["text"] for w in ws)
        first = ws[0]["text"]
        if re.match(r"^(Res|NR|Nonres|Non-Res)\b", text) and not re.match(r"^\d", text) and len(ws) <= 8 and "Page" not in text:
            label = text
            cur = {"res": "N" if first.startswith("N") else "R", "cls": label, "units": None, "season": None,
                   "weapon": None, "quota": None, "rows": [], "total": None}
            hunts.append(cur)
            continue
        if cur is None:
            continue
        if first == "Units:":
            cur["units"] = " ".join(w["text"] for w in ws[1:])
        elif first == "Season:":
            s = " ".join(w["text"] for w in ws[1:])
            a, _, b = s.replace("\u2013", "-").partition(" - ")
            cur["season"] = [a.strip(), b.strip()]
        elif first == "Weapon" or first == "Weapon:":
            cur["weapon"] = " ".join(w["text"] for w in ws[1:])
        elif first == "Quota:":
            cur["quota"] = num(ws[1]["text"]) if len(ws) > 1 else None
        elif first == "Bonus" and any(w["text"] == "1st" for w in ws):
            xs = [(w["x0"] + w["x1"]) / 2 for w in ws if w["text"] in ("1st", "2nd", "3rd", "4th", "5th")]
            if len(xs) == 10:
                cols = xs
        elif (re.fullmatch(r"\d+", first) or first == "Total") and cols:
            # "#####": a total too wide for NDOW's spreadsheet column (CA bighorn NR 035, 2022).
            nums = [w for w in ws[1:] if not re.fullmatch(r"#+", w["text"])]
            if not all(re.fullmatch(r"[\d,]+", w["text"]) for w in nums):
                continue
            vals = [0] * 10
            apps = None
            for w in nums:
                x = (w["x0"] + w["x1"]) / 2
                if x > cols[9] + 25:
                    apps = num(w["text"]); continue
                i = min(range(10), key=lambda i: abs(cols[i] - x))
                if abs(cols[i] - x) > 12:
                    raise ValueError(f"{path.name}: {text!r}: a number at x={x:.0f} fits no column")
                vals[i] = num(w["text"])
            if first == "Total":
                cur["total"] = {"s": vals[:5], "a": vals[5:], "apps": apps}
            else:
                cur["rows"].append([num(first)] + vals)
    return hunts


def check_hunt(h, name):
    """The rows must add up to the Total row; successes can't exceed the quota by much."""
    errs = []
    if not h["total"]:
        errs.append("no total row")
    else:
        for j in range(10):
            s = sum(r[1 + j] for r in h["rows"])
            want = (h["total"]["s"] + h["total"]["a"])[j]
            if s != want:
                errs.append(f"column {j}: rows add to {s}, total says {want}")
        if any(r[1 + j] > r[6 + j] for r in h["rows"] for j in range(5)):
            errs.append("more successful than applicants at some level")
    if errs:
        print(f"  ! {name}: {h['res']} {h['units']} {h['season']} {h['weapon']}: " + "; ".join(errs))
    return not errs


# ---------------------------------------------------------------------------------------------
# quotas (Commission Regulation, e.g. CR 26-11)
# ---------------------------------------------------------------------------------------------
# Quota table headers -> species key; only the classes kept (see CLASSES).
QUOTA_CLASS = [
    ("pronghorn", r"Antelope - Horns longer than ears"),
    ("elk", r"Elk - Antlered$"),
    ("deer", r"Mule Deer - Antlered$|Mule Deer$|Deer - Antlered$"),
    ("desert", r"Nelson|Desert"),
    ("california", r"California Bighorn Sheep"),
    ("rocky", r"Rocky Mountain Bighorn Sheep"),
    ("goat", r"Mountain Goat"),
    ("moose", r"Moose"),
    ("bear", r"Black Bear"),
]
SEASON_RE = r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.? \d{1,2})\s*[-\u2013]\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.? \d{1,2})"


def parse_quota(path):
    """Quota regulation -> [{res, cls, key, hunt, weapon, units, season [open, close], quota,
    notes {letter: text}}]. Tables are 'Resident Elk - Antlered' / 'Archery Hunt 4161' / rows of
    'unit group  season  quota' / TOTAL, then lettered footnotes."""
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        text = "\n".join(pg.extract_text() or "" for pg in pdf.pages)
    out, cur, pending_cls, pend, skip = [], None, None, "", set()
    lines = [ln.strip() for ln in text.splitlines()]
    for i, ln in enumerate(lines):
        if re.match(r"^(Resident|Nonresident)\b", ln) and not re.search(r"\d{1,2}\s*$", ln):
            pending_cls = ln
            continue
        # "Archery Hunt 1341", "Muzzleloader Hunt Resident 1371", "Any Legal Weapon Hunt 10151*".
        m = re.search(r"\bHunt\s+(?:Resident\s+|Nonresident\s+)?(\d{4,5})(\**)\s*$", ln)
        if i in skip:
            continue
        if m and pending_cls:
            cls = pending_cls
            body = re.sub(r"^(Resident|Nonresident)\s+", "", cls)
            key = next((k for k, pat in QUOTA_CLASS if re.search(pat, body)), None)
            # Weapon and kind from the line before "Hunt NNNN": "Any Ram - Any Legal Weapon".
            weapon = ln[:m.start()].strip()
            cur = {"res": "R" if cls.startswith("Resident") else "N", "cls": cls, "key": key,
                   "hunt": int(m.group(1)), "weapon": weapon, "rows": [], "notes": {}, "hstar": m.group(2)}
            out.append(cur); pending_cls = None
            continue
        if cur is None:
            continue
        if ln.startswith("Unit Group"):
            continue
        tm = re.match(r"^TOTAL\s+([\d,]+)\s*$", ln, flags=re.I)        # "TOTAl 321" (NR deer archery 2026)
        if tm:
            if "total" not in cur:
                cur["total"] = num(tm.group(1))
            continue
        if re.match(r"^TOTAL\b", ln, flags=re.I):
            continue
        # "A181 East - That portion of Unit 181 east of State Route 839" (desert sheep 2026) too.
        # "A Interstate hunt with Utah" (Rocky ram 091) too.
        nm = re.match(r"^([A-Z])\s*(That portion|This unit|.{0,3}portion|That|Interstate|\d{3} [A-Za-z]+ - That)", ln)
        # Starred footnotes for rows marked *, ** or *** (or a starred "Hunt 10151*" header): elk
        # 091 interstate, NAS Fallon in desert 181 East, NTTR in desert 280-282, private land in
        # California 022, moose skull check. Only the first block of a key ("***Hunters and
        # members ..." continues the NTTR one); deer 203's firearm footnote is the "Weapon limits" note.
        sm_ = re.match(r"^(\*{1,3})\s*(\S.*)$", ln)
        if (nm and "total" in cur) or sm_:
            # A footnote ("B That portion of Unit 108 north of ..."); may wrap.
            k = nm.group(1) if nm and "total" in cur else sm_.group(1)
            txt = ln[len(k):].strip()
            j = i + 1
            while j < len(lines) and lines[j] and not re.match(r"^([A-Z])\s*(That|This|Interstate|\d{3} )|^(Resident|Nonresident)\b|^CR \d|^\d+$|^\*", lines[j]):
                txt += " " + lines[j]; skip.add(j); j += 1
            if k not in cur["notes"] and "Special firearm" not in txt:
                cur["notes"][k] = txt
            continue
        sm = re.search(SEASON_RE + r"\s+([\d,]+)\s*$", ln)
        if sm and "total" not in cur:
            units = ln[:sm.start()].strip()
            # A long unit list wraps around the season (moose 2026: "061, 062, 064, 066 - 068," /
            # "Sept 1 - Nov 30 3" / "071 - 077, 081, 101 - 103").
            if pend:
                units = (pend + " " + units).strip()
            if (not units or units.endswith(",")) and i + 1 < len(lines) and re.fullmatch(r"[\d ,\-\u2013]+", lines[i + 1]):
                units = (units + " " + lines[i + 1]).strip(); skip.add(i + 1)
            pend = ""
            cur["rows"].append({"units": units, "season": [sm.group(1), sm.group(2)], "quota": num(sm.group(3))})
        elif "total" not in cur and i not in skip and re.fullmatch(r"[\d ,\-\u2013]+,", ln):
            pend = ln
        elif re.fullmatch(r"[\d,]+", ln) and cur["rows"] and "total" not in cur and num(ln) == sum(r["quota"] for r in cur["rows"]) and num(ln) > 1:
            # A TOTAL row without the word (resident elk 4151, 2026). Page numbers are bare
            # numbers too, so only a number equal to the rows' sum counts.
            cur["total"] = num(ln)
    rows = []
    for t in out:
        # Kept classes only: no management or one-horn rams, ewes or depredation hunts.
        if not t["key"] or re.search(r"Management|Ewe|Depredation|One Horn", t["weapon"] + " " + t["cls"], flags=re.I):
            continue
        if t["total"] != sum(r["quota"] for r in t["rows"]) if "total" in t else True:
            print(f"  ! quota table {t['cls']} {t['hunt']}: rows add to {sum(r['quota'] for r in t['rows'])}, TOTAL {t.get('total')}")
        for r in t["rows"]:
            rows.append({"res": t["res"], "cls": t["cls"], "key": t["key"], "hunt": t["hunt"], "weapon": t["weapon"],
                         "units": r["units"], "season": r["season"], "quota": r["quota"], "notes": t["notes"], "hstar": t["hstar"]})
    return rows


# ---------------------------------------------------------------------------------------------
# matching hunts across sources and years (NDOW's draw data has no hunt numbers)
# ---------------------------------------------------------------------------------------------
def unit_set(s):
    """'012 - 014, 021' -> {'012','013','014','021'}; portions and names are ignored here."""
    s = (s or "").replace("\u2013", "-").replace("\u2014", "-")
    s = re.sub(r"\(see[^)]*\)", "", s, flags=re.I)
    out = set()
    for a, b in re.findall(r"(\d{2,3})[A-Z]?(?:\s*-\s*(\d{2,3})(?![\d]))?", s):
        if b and int(b) > int(a) and int(b) - int(a) < 30:
            out |= {f"{u:03d}" for u in range(int(a), int(b) + 1)}
        else:
            out.add(f"{int(a):03d}")
    return frozenset(out)


PORTION_WORDS = ["north", "south", "east", "west", "eureka", "white pine", "double h", "pine forest",
                 "mcgee", "jackson", "bloody run"]


def portion(s, notes=None):
    """A word that tells two hunts with the same units apart: 'North portion of 108' and '108 B'
    (B = 'That portion of Unit 108 north of ...') both give 'north'."""
    # The hunt's own label first ("032B Pine Forest, Pueblos"); a footnote only when the label has
    # no portion word ("108 B" -> B's "north of the powerline").
    t = (s or "").lower()
    found = [w for w in PORTION_WORDS if w in t]
    if found:
        return found[0]
    for letter, txt in (notes or {}).items():
        if not letter.isalpha():        # "*" interstate notes name no portion
            continue
        if re.search(rf"\b\d{{3}}\s*\*?{letter}\b|\b\d{{3}}{letter}\b", s or ""):
            found = [w for w in PORTION_WORDS if w in txt.lower()]
            if found:
                return found[0]
    return None


def doy(md):
    """'Sep 17' / 'Sept 17' / 'Sep 17, 2025' -> a day number that runs Jul..Jun."""
    m = re.match(r"([A-Z][a-z]{2})[a-z]*\.? (\d{1,2})", (md or "").strip())
    if not m:
        return None
    mo = MON[m.group(1)]
    return (mo + (12 if mo < 7 else 0)) * 31 + int(m.group(2))


WEAPON_OF = {"Any Legal Weapon": "ALW", "Archery": "Archery", "Muzzleloader": "Muzzleloader",
             "Shotgun or Bow Only": "Shotgun or bow"}


def weapon_key(w):
    w = w or ""
    # Unit 203 deer: "Shotgun or Bow Only" in the 2024-25 draw data, an "Any Legal Weapon" row with
    # special firearm restrictions (NAC 503.170) in the quotas: the same hunt.
    for k, v in (("Archery", "Archery"), ("Muzzleloader", "Muzzleloader"), ("Shotgun", "ALW"), ("Any Legal Weapon", "ALW")):
        if k.lower() in w.lower():
            return v
    return w


# Portions NDOW has named two ways: California ram 035D/035E were "West/East Portion" in 2024 and
# "Jacksons/Bloody Runs" from 2025 (CR 26-11: D is west of Bottle Creek Road, the Jackson Mountains;
# E is east of it, the Bloody Run and Slumbering Hills). Used for matching only, not hunt codes.
PORTION_ALIAS = {(frozenset({"035"}), "jackson"): "west", (frozenset({"035"}), "bloody run"): "east"}


def _portion_key(x):
    p = portion(x["units"], x.get("notes"))
    return PORTION_ALIAS.get((unit_set(x["units"]), p), p)


def _same_kind(h, c):
    if c["key"] != h["key"] or c["res"] != h["res"] or weapon_key(c["weapon"]) != weapon_key(h["weapon"]):
        return False
    pa, pb = _portion_key(h), _portion_key(c)
    return not ((pa or pb) and pa != pb)


def _days(h, c):
    da, db = doy(h["season"][0]), doy(c["season"][0])
    return abs(da - db) if da and db else 99


def best_match(h, cands, days=25):
    """The candidate with the same species, residency, weapon and units (and portion word, when
    either has one) whose opening day is closest, within `days`."""
    best = None
    for c in cands:
        if not _same_kind(h, c) or unit_set(c["units"]) != unit_set(h["units"]):
            continue
        d = _days(h, c)
        if d <= days and (best is None or d < best[0]):
            best = (d, c)
    return best[1] if best else None


def loose_match(h, cands, days=25):
    """Second pass, for what best_match left: the only candidate with the same units whatever its
    dates (pronghorn muzzleloader 141-156: Aug 15 in 2025, Sept 25 in 2026), or the closest-dated
    one whose units mostly overlap (desert ram 131, 132, 164 -> 131, 132)."""
    us = unit_set(h["units"])
    same = [c for c in cands if _same_kind(h, c) and unit_set(c["units"]) == us]
    if len(same) == 1:
        return same[0]
    best = None
    for c in cands:
        if not _same_kind(h, c):
            continue
        cs = unit_set(c["units"])
        if not us or not cs or len(us & cs) / len(us | cs) < 0.5:
            continue
        d = _days(h, c)
        if d <= days and (best is None or d < best[0]):
            best = (d, c)
    return best[1] if best else None


def portion_match(h, cands, items, all_cands, days=25):
    """Last pass: the only candidate with the same units, weapon and dates when just the portion
    wording differs. The hunt data xlsx writes '104, 108, 121' for the draw report's '104, 121,
    North portion of 108'; desert ram 173 was the northwest portion in 2025, the whole unit in 2026.
    Not where the unit is split into portions on either side (desert ram 181: the whole unit in 2022,
    East and West from 2023), so one portion doesn't take the whole unit's history."""
    us = unit_set(h["units"])
    like = lambda a, b, d=days: (a["key"] == b["key"] and a["res"] == b["res"] and weapon_key(a["weapon"]) == weapon_key(b["weapon"])
                                 and unit_set(a["units"]) == us and _days(a, b) <= d)
    same = sorted((c for c in cands if like(c, h)), key=lambda c: _days(h, c))
    if not same or (len(same) > 1 and _days(h, same[1]) == _days(h, same[0])):
        return None
    # Portions of one unit open on the same day; another season of the same units (elk 104, 108,
    # 121: Nov 6 and Nov 21) isn't a sibling.
    if sum(1 for x in items if like(x, h, 3)) != 1 or sum(1 for c in all_cands if like(c, same[0], 3)) != 1:
        return None
    return same[0]


def match_all(items, cands):
    """[(item, candidate or None)]: exact matches first, then loose ones; each candidate once."""
    left = list(cands)
    pairs = {}
    for f in (best_match, loose_match, portion_match):
        for i, h in enumerate(items):
            if i in pairs:
                continue
            m = f(h, left, items, cands) if f is portion_match else f(h, left)
            if m is not None:
                pairs[i] = m
                left.remove(m)
    return [(h, pairs.get(i)) for i, h in enumerate(items)]


# ---------------------------------------------------------------------------------------------
# NDOW's hunt data spreadsheets (harvest, quota, unique applicants)
# ---------------------------------------------------------------------------------------------
XLSX_CLASS = [
    ("pronghorn", r"^Antelope Horns Longer Than Ears$"),
    ("elk", r"^Elk Antlered$"),
    ("deer", r"^Mule Deer Antlered$"),
    ("desert", r"^(Desert|Nelson).*Bighorn Sheep Any Ram$|^Desert Bighorn Sheep Any Ram$"),
    ("california", r"^California Bighorn Sheep Any Ram$"),
    ("rocky", r"^Rocky Mountain Bighorn Sheep Any Ram$"),
    ("goat", r"^Mountain Goat"),
    ("moose", r"^Moose Antlered$"),
    ("bear", r"^Black Bear"),
]
XLSX_WEAPON = {"ALW": "Any Legal Weapon", "AR": "Archery", "M": "Muzzleloader", "WR": "Shotgun or Bow Only",
               "SWR": "Any Legal Weapon"}


def hunt_data(year):
    """NDOW's 'Nevada Big Game Hunt Data' for one year -> [{key, res, weapon, units, season,
    quota, tags, unique, hunters, success_n, success}] for the kept classes."""
    import openpyxl
    f = PDF_DIR / f"{year}-Nevada-Big-Game-Hunt-Data.xlsx"
    if not f.exists():
        return []
    ws = openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(c or "").replace("\n", " ") for c in rows[0]]
    col = lambda name: next(i for i, h in enumerate(head) if h.lower().startswith(name.lower()))
    iH, iR, iW, iU, iS = col("Hunt"), col("Residency"), col("Weapon"), col("Unit Group"), col("Season")
    iQ = next(i for i, h in enumerate(head) if "Quota" in h)
    iT, iA, iSu, iHS = col("Tags Issued"), col("Hunters Afield"), col("Successful Hunters"), col("Hunter Success")
    iUA = next((i for i, h in enumerate(head) if h.startswith("Unique")), None) or next((i for i, h in enumerate(head) if h == "Apps"), None)
    out = []
    for r in rows[1:]:
        name = str(r[iH] or "").strip()
        key = next((k for k, pat in XLSX_CLASS if re.search(pat, name)), None)
        if not key or str(r[iR] or "") not in ("R", "Res", "NR"):      # "Res" in 2022-2024, "R" in 2025
            continue
        season = str(r[iS] or "").replace("\u2013", "-")
        a, _, b = season.partition(" - ")
        intn = lambda v: int(v) if isinstance(v, (int, float)) else None
        out.append({"key": key, "res": "N" if r[iR] == "NR" else "R", "weapon": XLSX_WEAPON.get(str(r[iW]), str(r[iW])),
                    "units": str(r[iU] or ""), "season": [a.strip(), b.strip()], "quota": intn(r[iQ]),
                    "tags": intn(r[iT]), "unique": intn(r[iUA]) if iUA is not None else None,
                    "hunters": intn(r[iA]), "success_n": intn(r[iSu]),
                    "success": r[iHS] if isinstance(r[iHS], (int, float)) else None})
    return out


def check_against_xlsx(year, bp):
    """The bonus-point PDFs against the hunt data spreadsheet: each hunt's quota and total
    applications (1st-5th choices). Returns (matched, quota differences, applicant differences)."""
    xs = hunt_data(year)
    pairs = match_all(bp, xs)
    n = dq = da = 0
    for h, x in pairs:
        if not x:
            continue
        n += 1
        if h["quota"] != x["quota"]:
            dq += 1
            print(f"  ! {year} {h['key']} {h['res']} {h['units']} {h['season'][0]}: quota {h['quota']} in the PDF, {x['quota']} in the xlsx")
        tot = sum(h["total"]["a"]) if h["total"] else None
        if x["unique"] is not None and tot != x["unique"]:
            da += 1
            print(f"  ! {year} {h['key']} {h['res']} {h['units']} {h['season'][0]}: {tot} applications in the PDF, {x['unique']} in the xlsx")
    return len(bp), n, dq, da


def parse_all(files):
    for year in YEARS:
        f = RAW / f"nevada_bp_{year}.json"
        out, bad = [], 0
        for (key, y), urls in sorted(files.items()):
            if y != year:
                continue
            for url in urls:
                p = PDF_DIR / "bp" / url.rsplit("/", 1)[1]
                for h in parse_bp(p, year):
                    h["key"], h["file"] = key, p.name
                    bad += not check_hunt(h, p.name)
                    out.append(h)
        f.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
        print(f"  {year}: {len(out)} hunts parsed, {bad} with problems -> {f.relative_to(ROOT)}")


# ---------------------------------------------------------------------------------------------
# assemble
# ---------------------------------------------------------------------------------------------
# key, label, short, icon, code letter
SPECIES = [
    ("deer", "Mule Deer (antlered)", "Deer", "img/drawodds-deer.png", "D"),
    ("elk", "Elk (antlered)", "Elk", "img/drawodds-elk.png", "E"),
    ("pronghorn", "Pronghorn (horns longer than ears)", "Pronghorn", "img/drawodds-pronghorn.png", "A"),
    ("desert", "Desert Bighorn (rams)", "Desert Bighorn", "img/drawodds-bighorn.png", "S"),
    ("california", "California Bighorn (rams)", "California Bighorn", "img/drawodds-bighorn.png", "C"),
    ("rocky", "Rocky Mountain Bighorn (rams)", "Rocky Bighorn", "img/drawodds-bighorn.png", "R"),
    ("goat", "Mountain Goat", "Mtn Goat", "img/drawodds-goat.png", "G"),
    ("moose", "Moose (antlered)", "Moose", "img/drawodds-moose.png", "M"),
    ("bear", "Black Bear", "Bear", "img/drawodds-bear.png", "B"),
]
# CR 26-12 (black bear has its own regulation): one hunt per residency over the same unit groups,
# closing early once each group's female harvest limit is met.
BEAR_URL = "https://www.ndow.org/wp-content/uploads/2026/08/CR-26-12-2026-Black-Bear-Seasons-and-Quotas-NBWC-Approved-May-2026.pdf"
BEAR_2026 = [
    {"res": "R", "cls": "Resident Black Bear - Either Sex", "key": "bear", "hunt": 6151, "weapon": "Any Legal Weapon",
     "units": "192, 194 - 196, 201 - 204, 206, 291", "season": ["Sept 15", "Dec 1"], "quota": 38, "notes": {}},
    {"res": "N", "cls": "Nonresident Black Bear - Either Sex", "key": "bear", "hunt": 6251, "weapon": "Any Legal Weapon",
     "units": "192, 194 - 196, 201 - 204, 206, 291", "season": ["Sept 15", "Dec 1"], "quota": 4, "notes": {}},
]
# Waiting periods (2026 guide p20), shown as a badge on the long ones (like Idaho's once-in-a-lifetime).
WAIT = {"desert": ("10-year wait", "Anyone who draws a bighorn ram tag waits 10 years before applying for that kind of sheep again, harvest or not. Check NDOW's rules."),
        "california": ("10-year wait", "Anyone who draws a bighorn ram tag waits 10 years before applying for that kind of sheep again, harvest or not. Check NDOW's rules."),
        "rocky": ("10-year wait", "Anyone who draws a bighorn ram tag waits 10 years before applying for that kind of sheep again, harvest or not. Check NDOW's rules."),
        "goat": ("10-year wait", "Anyone who draws a mountain goat tag waits 10 years before applying again, harvest or not. Check NDOW's rules."),
        "moose": ("Once in a lifetime", "Anyone who draws an antlered moose tag can't apply for one again. Check NDOW's rules.")}
DRAW_YEAR_NEXT = 2026


def mmdd26(s, year=DRAW_YEAR_NEXT):
    m = re.match(r"([A-Z][a-z]{2})[a-z]*\.? (\d{1,2})", s.strip())
    return f"{MON[m.group(1)]:02d}-{int(m.group(2)):02d}"


def fmt_season(season):
    """['Aug 22, 2025', 'Sep 07, 2025'] -> 'Aug 22 - Sep 7' (an en dash)."""
    f = lambda s: re.sub(r"^([A-Z][a-z]{2})[a-z]*\.? 0?(\d{1,2}).*", r"\1 \2", s.strip())
    return f"{f(season[0])} \u2013 {f(season[1])}"


def iso_season(a, b, year=DRAW_YEAR_NEXT):
    """Season ['Aug 22', 'Sept 7'] -> ISO dates; a close before the open is in the next year. The
    quota regulation covers the 2026-2027 seasons, so one opening January to June (desert sheep
    archery 268: Jan 5 - Feb 20) is in 2027."""
    oa, ob = mmdd26(a), mmdd26(b)
    y0 = year + (1 if oa < "07" else 0)
    return f"{y0}-{oa}", f"{y0 + (1 if ob < oa else 0)}-{ob}"


def clean_units(s):
    """For display: '181 East*A' -> '181 East'; '091*' -> '091'; '144 A' -> '144'."""
    s = re.sub(r"\(see[^)]*\)", "", s or "", flags=re.I)
    s = re.sub(r"\*+[A-Z]?\b|\*+", "", s)
    s = re.sub(r"(\d{3})\s?[A-E]\b(?!\w)", r"\1", s)
    s = re.sub(r"(\b[A-Za-z]{3,})\s[A-E](?=\s*(,|$))", r"\1", s)     # "181 West B" (footnote B)
    s = re.sub(r"\s*\b(Early|Late|Mid)\b", "", s)
    return re.sub(r"\s+", " ", s.replace("\u2013", "-")).strip(" ,")


def unit_label(raw):
    """Units for display, the same text whichever table they came from: a plain list of numbers is
    rebuilt from the unit set ('061,071' and '061, 071' -> '061, 071'; '021 - 022' -> '021, 022';
    '182, 044' -> '044, 182'; runs of 3+ -> '151 - 156'). Lists with names keep their wording."""
    s = clean_units(raw)
    if re.fullmatch(r"[\d,\s\-]+", s):
        us = sorted(int(u) for u in unit_set(s))
        parts, i = [], 0
        while i < len(us):
            j = i
            while j + 1 < len(us) and us[j + 1] == us[j] + 1:
                j += 1
            parts += [f"{us[i]:03d} - {us[j]:03d}"] if j - i >= 2 else [f"{u:03d}" for u in us[i:j + 1]]
            i = j + 1
        return ", ".join(parts), len(us)
    s = re.sub(r"\s*,\s*", ", ", re.sub(r"\s*-\s*", " - ", s))
    return s, len(unit_set(s))


def season_tag(units):
    m = re.search(r"\b(Early|Mid|Late)\b", units or "")
    return m.group(1) if m else None


def change_note(q, p):
    """A 2026 hunt whose 2025 match had other units, another portion or a season that opened more
    than 10 days apart -> the note text, else None."""
    parts = []
    if unit_set(q["units"]) != unit_set(p["units"]) or portion(q["units"], q["notes"]) != portion(p["units"], p.get("notes")):
        u = clean_units(p["units"])
        m = re.match(r"^(\w+) portion of (\d{3})$", u, re.I)
        if m:
            parts.append(f"covered only the {m.group(1).lower()} portion of Unit {m.group(2)}")
        else:
            lab, n = unit_label(p["units"])
            parts.append(f"covered Unit{'s' if n > 1 else ''} {lab}")
    if _days(q, p) > 10:
        parts.append(f"ran {fmt_season(p['season'])}")
    if not parts:
        return None
    return (f"In {DRAW_YEAR} this hunt {' and '.join(parts)}. The {DRAW_YEAR} results and the forecast come from that hunt, "
            "so treat them as a rougher guide.")


def first_rows(h):
    """A bonus-point hunt -> rows [points, 1st-choice applicants, 1st-choice drew, 0]."""
    return [[r[0], r[6], r[1], 0] for r in sorted(h["rows"], key=lambda r: -r[0]) if r[6] > 0]


# ---------------------------------------------------------------------------------------------
# forecast: Nevada's draw gives each applicant points^2 + 1 draw numbers and keeps the lowest
# (NAC 502.4189), which is a weighted draw without replacement: P = 1 - e^(-w*tau), tau set so
# the expected winners equal the tags. The page's JS (RAND.nv, drawModel) does the same.
# ---------------------------------------------------------------------------------------------
NV_W = lambda b: b * b + 1


def nv_solve(rows, tags):
    """rows [(points, applicants)] -> tau with expected winners = tags."""
    if tags <= 0:
        return 0.0
    if tags >= sum(a for _, a in rows):
        return math.inf
    f = lambda t: sum(a * (1 - math.exp(-NV_W(b) * t)) for b, a in rows)
    lo, hi = 0.0, 1.0
    while f(hi) < tags:
        hi *= 2
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < tags else (lo, mid)
    return hi


def nv_p(b, t):
    return 1.0 if t == math.inf else 1 - math.exp(-NV_W(b) * t)


def roll_forward(rows):
    """[(points, applicants, drew)] -> next year's pool: winners out, the rest +1 point, the same
    number of new 0-point applicants. Mirrors the page's nextPool()."""
    pool = {}
    for b, a, s in rows:
        if a - s > 0:
            pool[b + 1] = pool.get(b + 1, 0) + a - s
    z = sum(a for b, a, _ in rows if b == 0)
    if z:
        pool[0] = pool.get(0, 0) + z
    return list(pool.items())


def backtest(bp):
    """Each year forecast from the year before, scored against what happened, per point level
    weighted by applicants: the page's forecast (roll forward, 1st-choice tags scaled by the quota
    change) against last year's draw rate at the same points. Mean absolute error in percentage
    points, and the share of hunter-levels within 10 points."""
    out = {"years": f"{min(YEARS) + 1}-{max(YEARS)}", "species": {}}
    tot = {"n": 0, "apps": 0, "fc": 0.0, "last": 0.0, "fc10": 0, "last10": 0}
    for y in sorted(YEARS)[1:]:
        for h, prev in match_all(bp[y], bp[y - 1]):
            if not prev:
                continue
            now, was = [(r[0], r[6], r[1]) for r in h["rows"] if r[6]], [(r[0], r[6], r[1]) for r in prev["rows"] if r[6]]
            if not now or not was or not h["quota"] or not prev["quota"]:
                continue
            s1p = sum(s for *_, s in was)
            t_fc = nv_solve(roll_forward(was), s1p * h["quota"] / prev["quota"])
            last = {b: s / a for b, a, s in was}
            k = out["species"].setdefault(h["key"], {"n": 0, "apps": 0, "fc": 0.0, "last": 0.0, "fc10": 0, "last10": 0})
            for d in (k, tot):
                d["n"] += 1
            for b, a, s in now:
                act = s / a
                # Last year's rate at these points; a level nobody held last year takes the nearest below.
                lb = max([x for x in last if x <= b], default=min(last))
                pf = nv_p(b, t_fc)
                # Only levels with a real chance (10%+ forecast, last year or actual): the many
                # low-point applicants at ~0% would make any method look close.
                if max(pf, last[lb], act) < 0.1:
                    continue
                e_fc, e_last = abs(pf - act), abs(last[lb] - act)
                for d in (k, tot):
                    d["apps"] += a; d["fc"] += a * e_fc; d["last"] += a * e_last
                    d["fc10"] += a * (e_fc <= 0.1); d["last10"] += a * (e_last <= 0.1)
    fin = lambda d: {"n": d["n"], "apps": 0} if not d["apps"] else {"n": d["n"], "apps": d["apps"], "fc": round(100 * d["fc"] / d["apps"], 2), "last": round(100 * d["last"] / d["apps"], 2),
                     "fc10": round(100 * d["fc10"] / d["apps"], 1), "last10": round(100 * d["last10"] / d["apps"], 1)}
    out["species"] = {k: fin(d) for k, d in out["species"].items()}
    out["all"] = fin(tot)
    return out


def assemble():
    bp = {y: json.loads((RAW / f"nevada_bp_{y}.json").read_text(encoding="utf-8")) for y in YEARS}
    q26 = parse_quota(PDF_DIR / QUOTA_2026.rsplit("/", 1)[1]) + BEAR_2026
    x25 = hunt_data(DRAW_YEAR)
    # 2026 quota rows -> the same hunt in the 2025 draw; 2025 -> 2024 -> 2023 -> 2022.
    to25 = {id(q): m for q, m in match_all(q26, bp[2025])}
    # A 2025 hunt split into several 2026 seasons (pronghorn 141, 143, 151-156: one any-legal-weapon
    # hunt Aug 22 - Sep 7 with 300 resident tags became Aug 15-26 and Aug 27 - Sep 7, 169 each).
    # match_all gives the 2025 hunt to one of them; every piece gets it, and the forecast splits its
    # applicants by tags (h["share"]).
    fam = {}
    for q in q26:
        fam.setdefault((q["key"], q["res"], weapon_key(q["weapon"]), unit_set(q["units"]), portion(q["units"], q["notes"])), []).append(q)
    split = {}
    for qs in fam.values():
        got = [q for q in qs if to25.get(id(q))]
        new = [q for q in qs if not to25.get(id(q))]
        if len(got) != 1 or not new:
            continue
        p = to25[id(got[0])]
        # Opens within 25 days of the 2025 hunt, or overlaps its season (California ram 068: Sep 1 -
        # Oct 31 in 2025 became Aug 20 - Sep 30 and Oct 1 - Nov 10).
        pa, pb = doy(p["season"][0]), doy(p["season"][1])
        near = [q for q in new if doy(q["season"][0]) is not None and pa is not None
                and (abs(doy(q["season"][0]) - pa) <= 25 or (pb is not None and pa <= doy(q["season"][0]) <= pb))]
        if not near:
            continue
        tot = sum(q["quota"] for q in got + near)
        for q in got + near:
            to25[id(q)] = p
            split[id(q)] = (q["quota"] / tot, len(got + near))
    back = {}
    for y in sorted(YEARS, reverse=True)[:-1]:
        for h, m in match_all(bp[y], bp[y - 1]):
            back[id(h)] = m
    harv = {id(h): x for h, x in match_all(bp[2025], x25)}
    # Species share of tags that went to 1st choices: for a hunt whose 2025 tags all went to 2nd+
    # choices, so its own share (0) would forecast 0% for every 1st choice.
    share = {}
    for k, *_ in SPECIES:
        hs = [h for h in bp[2025] if h["key"] == k and h["quota"]]
        q, s = sum(h["quota"] for h in hs), sum(h["total"]["s"][0] for h in hs)
        share[k] = s / q if q else 1.0

    # Resident and nonresident rows of one hunt (same species, weapon, units and season) -> one page hunt.
    groups = {}
    for q in q26:
        g = (q["key"], weapon_key(q["weapon"]), unit_set(q["units"]), portion(q["units"], q["notes"]),
             season_tag(q["units"]), tuple(mmdd26(x) for x in q["season"]))
        groups.setdefault(g, {})[q["res"]] = q
    species = []
    stats = {"hunts": 0, "new": 0, "harvest": 0}
    for key, label, short, icon, letter in SPECIES:
        hunts, codes = [], set()
        for g, by in groups.items():
            if g[0] != key:
                continue
            q0 = by.get("R") or by.get("N")
            units, n_units = unit_label(q0["units"])
            tag = season_tag(q0["units"])
            first_unit = (sorted(unit_set(q0["units"])) or ["000"])[0]
            pnt = portion(q0["units"], q0["notes"])
            base = f"{q0['hunt']}-{first_unit}{(tag or '')[:1]}{('-' + pnt[:1].upper()) if pnt and pnt not in units.lower() else ''}"
            code, n = base, 2
            while code in codes:
                code, n = f"{base}-{n}", n + 1
            codes.add(code)
            wk = weapon_key(q0["weapon"])
            wlabel = {"ALW": "Any legal weapon", "Archery": "Archery", "Muzzleloader": "Muzzleloader"}[wk]
            a, b = iso_season(*q0["season"])
            h = {"code": code, "unit": f"Unit{'s' if n_units > 1 else ''} {units}", "units": "",
                 "weapon": wlabel + (f" · {tag}" if tag else ""), "huntNo": " / ".join(f"{by[r]['hunt']}" for r in ("R", "N") if r in by),
                 "seasons": [["Season", a, b]], "wtype": wlabel, "notes": [], "map": "",
                 "quota": {}, "next": {}, "rows": {}, "choices": {}}
            notes = {}
            changed = {}
            was = {}
            prev_any = None
            for res in ("R", "N"):
                q = by.get(res)
                if not q:
                    continue
                for k2, txt in q["notes"].items():
                    if k2.startswith("*"):
                        # Exactly that many stars on the row ("271, 242**", "181 East*A"), or on the
                        # table's "Hunt 10151*" header.
                        if re.search(rf"(?<!\*){re.escape(k2)}(?!\*)", q["units"]) or q.get("hstar") == k2:
                            notes[k2] = txt
                        continue
                    if re.search(rf"\d{{3}}\s*\*?{re.escape(k2)}\b|\d{{3}}{re.escape(k2)}\b|\d{re.escape(k2)}(?!\*)|[*\s]{re.escape(k2)}(?=\s*(,|$))", q["units"]):
                        notes[k2] = txt
                p = to25.get(id(q))
                h["next"][res] = [q["quota"], 0, 0]
                if not p:
                    h["quota"][res] = [0, 0, 0]
                    continue
                prev_any = prev_any or p
                rows = first_rows(p)
                s1 = p["total"]["s"][0]
                h["rows"][res] = rows
                h["quota"][res] = [p["quota"], 0, s1]
                h["choices"][res] = {"s": p["total"]["s"], "a": p["total"]["a"]}
                apps1 = sum(r[1] for r in rows)
                sh = s1 / p["quota"] if p["quota"] else share[key]
                if s1 == 0 and apps1 and p["quota"]:
                    sh = share[key]
                h["next"][res][2] = round(q["quota"] * sh, 3)
                if id(q) in split:
                    h.setdefault("share", {})[res] = round(split[id(q)][0], 4)
                    h["_split"] = (split[id(q)][1], p)
                # Earlier draws of the same hunt.
                cur = p
                for y in sorted(YEARS, reverse=True)[1:]:
                    cur = back.get(id(cur))
                    if not cur:
                        break
                    e = h.setdefault("hist", {}).setdefault(str(y), {"q": {}})
                    e[res] = first_rows(cur)
                    e["q"][res] = [cur["quota"], 0, cur["total"]["s"][0]]
                if id(q) not in split:
                    cn = change_note(q, p)
                    if cn:
                        changed[cn] = 1
                was[res] = p
                hv = harv.get(id(p))
                if hv:      # tags count even where nobody went afield (deer 201 NR muzzleloader)
                    t = h.setdefault("_harv", [0, 0, 0])
                    t[0] += hv["tags"] or 0; t[1] += hv["hunters"] or 0; t[2] += hv["success_n"] or 0
            # Earlier years linked for one pool only: where NDOW did draw the other pool in these
            # units that year (California ram 035 residents: the whole unit in 2022-23, not the
            # Jacksons portion), say so, so the page doesn't read it as "no tags that year".
            for y, e in h.get("hist", {}).items():
                for res, p in was.items():
                    if res not in e and any(c["key"] == key and c["res"] == res and weapon_key(c["weapon"]) == wk
                                            and unit_set(c["units"]) & unit_set(p["units"]) for c in bp[int(y)]):
                        e.setdefault("nolink", []).append(res)
            if "_harv" in h:
                t = h.pop("_harv")
                if t[1]:
                    h["harvest"] = [t[0], t[1], t[2], round(100 * t[2] / t[1], 4)]
                    stats["harvest"] += 1
            for cn in ([] if "_split" in h else changed):      # a split hunt's note already gives the 2025 season
                h["notes"].append(["Changed in 2026", cn])
            if not prev_any:
                h["notes"].append(["New in 2026", "Not in the 2025 draw under these units and dates, so there are no past results or forecast."])
                stats["new"] += 1
            if "_split" in h:
                n, p = h.pop("_split")
                h["notes"].append(["Split in 2026", f"In 2025 this was one hunt, {fmt_season(p['season'])}. {DRAW_YEAR_NEXT} splits it into {n} seasons, "
                                   f"so the {DRAW_YEAR} results are for the whole hunt, and the forecast assumes its applicants divide between the seasons in proportion to their tags."])
            if key in WAIT:
                h["notes"].append(list(WAIT[key]))
            if "Shotgun" in (prev_any or {}).get("weapon", "") or re.search(r"\b203\*", q0["units"]):
                h["notes"].append(["Weapon limits", "Special firearm restrictions apply in this unit; NDOW's draw report lists it as shotgun or bow only. Check the regulations for the details."])
            for txt in dict.fromkeys(notes.values()):      # R and N tables can repeat a footnote
                h["notes"].append(["Interstate" if "Interstate" in txt else "Note", txt.rstrip(".") + "."])
            if key == "bear":
                h["notes"].append(["Harvest limit", "The hunt closes early in each unit group once its female harvest limit is met. Tag holders must take NDOW's mandatory bear hunter course. Check the regulations before hunting."])
            hunts.append(h)
            stats["hunts"] += 1
        hunts.sort(key=lambda h: (unit_set(h["unit"]) and sorted(unit_set(h["unit"]))[0], h["code"]))
        species.append({"key": key, "label": label, "short": short, "icon": icon, "system": "bonus", "rand": "nv",
                        "pools": ["R", "N"] if any("N" in h["next"] for h in hunts) else ["R"], "hunts": hunts,
                        "harvestYear": DRAW_YEAR, "harvestSource": "https://www.ndow.org/blog/hunt-statistics/",
                        "seasonSource": BEAR_URL if key == "bear" else QUOTA_2026})
        print(f"  {short}: {len(hunts)} hunts, {sum(1 for h in hunts if h.get('harvest'))} with harvest,"
              f" {sum(1 for h in hunts if not h['rows'])} new in 2026,"
              f" {sum(1 for h in hunts if h['rows'] and len(h.get('hist', {})) < len(YEARS) - 1)} with fewer than {len(YEARS) - 1} earlier years")
    bt = backtest(bp)
    print(f"  backtest {bt['years']}: forecast off by {bt['all']['fc']} pct pts on average, last year's rate {bt['all']['last']}"
          f" ({bt['all']['n']} hunt-years)")
    state = {"state": "NV", "name": "Nevada", "drawYear": DRAW_YEAR, "nextYear": DRAW_YEAR_NEXT, "nextTags": True,
             "harvestYear": DRAW_YEAR, "seasonYear": DRAW_YEAR_NEXT, "lottery": True, "backtest": bt,
             "sources": {"odds": "https://www.ndow.org/blog/bonus-point-data/", "harvest": "https://www.ndow.org/blog/hunt-statistics/",
                         "tags": QUOTA_2026},
             "species": species}
    out = ROOT / "data" / "draw-odds" / f"nv-{DRAW_YEAR}.json"
    out.write_text(json.dumps(state, separators=(",", ":")), encoding="utf-8")
    print(f"  wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB); {stats}")
    return state


if __name__ == "__main__":
    if "--assemble" in sys.argv:
        assemble()
        sys.path.insert(0, str(TOOL))
        import build_utah as U
        U.build_preview("NV")      # _preview-nevada.html (not in git) until Nevada is reviewed
    else:
        files = download()
        parse_all(files)
