"""
New Mexico data for the Draw Odds pages (stage 1: download; --assemble: build the page data).

New Mexico Department of Wildlife (NMDOW, formerly NMDGF) runs a pure random draw: no points.
Each application lists up to three hunt choices (deer and elk can add a 4th: any hunt with
licenses left for the same weapon). Applications get random sequence numbers; each one, in turn,
runs down its choices before the next. State law splits each hunt's licenses into pools: at least
84% to residents, 10% to residents or nonresidents applying with a registered outfitter, 6% to
nonresidents without one. Wildlife-management-area hunts are residents only.

Sources (all downloaded into DrawOddsData\\newmexico; nothing personal is used):
  - Big game drawing odds, complete report (xlsx), 2022-2026: per hunt code, licenses, 1st/2nd/3rd
    choice applicants per pool, and licenses drawn per pool by choice.
  - Bear and turkey draw odds report (xlsx), 2022-2026: the same for bear and turkey permits.
  - 2027-2028 Hunting Rules & Info booklet: the 2027 hunts (new hunt codes:
    SPECIES-UNIT-WEAPON+SEASON-BAG-TYPE), dates and licenses.
  - 2026-2027 booklet: the 2026 hunts under the old codes (XXX-d-ddd), with dates, to link the new
    codes to their 2026 draw results.
  - 2025-26 harvest reports (pdf) per species, and the 2025 turkey report.

Run:
    python -P tools/draw-odds/build_newmexico.py             # download what's missing
    python -P tools/draw-odds/build_newmexico.py --assemble  # data/draw-odds/nm-2026.json + preview page
See tools/draw-odds/CLAUDE.md (New Mexico).
"""
import collections, json, math, re, sys, time, urllib.request
from datetime import date
from pathlib import Path

TOOL = Path(__file__).resolve().parent
ROOT = TOOL.parent.parent
SRC = Path(r"C:\Users\hayden.j\OneDrive\Documents\Hunting\DrawOddsData\newmexico")
SITE = "https://wildlife.dgf.nm.gov"
DRAW_PAGE = SITE + "/hunting/applications-and-draw-information/how-new-mexico-draw-works/"
HARVEST_PAGE = SITE + "/hunting/harvest-reporting-information/"
YEARS = range(2022, 2027)          # rolling 5 draws, like the other states
DRAW_YEAR = 2026
NEXT_YEAR = 2027
HARVEST_YEAR = 2025
UA = {"User-Agent": "Mozilla/5.0 (draw-odds builder)"}

# file name -> download slug and id on NMDOW's site (/download/<slug>/?wpdmdl=<id>)
FILES = {
    "2022-big-game-draw-odds-complete-report.xlsx": ("2022-big-game-draw-odds-complete-report", 48730),
    "2023-big-game-draw-odds-complete-report.xlsx": ("2023-big-game-draw-odds-complete-report", 48734),
    "2024-drawing-odds-complete-report.xlsx": ("2024-drawing-odds-complete-report", 48997),
    "2025-drawing-odds-complete-report.xlsx": ("2025-drawing-odds-complete-report", 52046),
    "2026-big-game-drawing-odds-complete-report.xlsx": ("2026-big-game-drawing-odds-complete-report", 56113),
    "2022-bear-and-turkey-draw-odds-report.xlsx": ("2022-bear-and-turkey-draw-odds-report", 48731),
    "2023-bear-and-turkey-draw-odds-report.xlsx": ("2023-bear-and-turkey-draw-odds-report", 48733),
    "2024-bear-and-turkey-draw-odds-report.xlsx": ("2024-bear-and-turkey-draw-odds-report", 48995),
    "2025-bear-and-turkey-draw-odds-report.xlsx": ("2025-bear-and-turkey-draw-odds-report", 50810),
    "2026-bear-and-turkey-draw-odds-report.xlsx": ("2026-bear-and-turkey-draw-odds-report", 55353),
    "2027-2028-hunting-rules-and-info.pdf": ("2027-2028-new-mexico-hunting-rules-and-info", 57416),
    "2026-2027-hunting-rules-and-info.pdf": ("2026-2027-new-mexico-hunting-rules-and-info", 52826),
    "2027-2028-hunt-code-key.pdf": ("2027-2028-hunt-code-key", 57569),
    "2025-2026-elk-harvest-report.pdf": ("2025-2026-elk-harvest-report", 55155),
    "2025-2026-deer-harvest-report.pdf": ("2025-2026-deer-harvest-report", 55156),
    "2025-2026-pronghorn-harvest-report.pdf": ("2025-2026-pronghorn-harvest-report", 55149),
    "2025-2026-oryx-harvest-report.pdf": ("2025-2026-oryx-harvest-report", 55152),
    "2025-2026-ibex-harvest-report.pdf": ("2025-2026-ibex-harvest-report", 55154),
    "2025-2026-barbary-sheep-harvest-report.pdf": ("2025-2026-barbary-sheep-harvest-report", 55157),
    "2025-2026-bighorn-sheep-harvest-report.pdf": ("2025-2026-bighorn-sheep-harvest-report", 57079),
    "2025-2026-javelina-harvest-report.pdf": ("2025-2026-javelina-harvest-report", 55153),
    "2025-turkey-harvest-report.pdf": ("2025-turkey-harvest-report", 56963),
}
ODDS_XLSX = {2022: "2022-big-game-draw-odds-complete-report.xlsx", 2023: "2023-big-game-draw-odds-complete-report.xlsx",
             2024: "2024-drawing-odds-complete-report.xlsx", 2025: "2025-drawing-odds-complete-report.xlsx",
             2026: "2026-big-game-drawing-odds-complete-report.xlsx"}
BT_XLSX = {y: f"{y}-bear-and-turkey-draw-odds-report.xlsx" for y in YEARS}
BOOK27 = "2027-2028-hunting-rules-and-info.pdf"
BOOK26 = "2026-2027-hunting-rules-and-info.pdf"


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"  ! {e}; retrying in {10 * (i + 1)} s", file=sys.stderr)
            time.sleep(10 * (i + 1))


def src_file(name):
    """The downloaded file for a FILES name, whichever format NMDOW sent (xlsx or pdf), or None."""
    stem = name.rsplit(".", 1)[0]
    for ext in ("xlsx", "pdf"):
        if (SRC / f"{stem}.{ext}").exists():
            return SRC / f"{stem}.{ext}"
    return None


def download(refresh=False):
    SRC.mkdir(parents=True, exist_ok=True)
    n = 0
    for name, (slug, wid) in FILES.items():
        if src_file(name) and not refresh:
            continue
        b = get(f"{SITE}/download/{slug}/?wpdmdl={wid}")
        kind = "xlsx" if b[:2] == b"PK" else "pdf" if b[:4] == b"%PDF" else None
        if kind is None:
            raise SystemExit(f"{name}: NMDOW sent something else ({b[:60]!r})")
        # Some years' reports are PDFs, not spreadsheets (bear and turkey 2023): kept as sent.
        name = name.rsplit(".", 1)[0] + "." + kind
        (SRC / name).write_bytes(b); n += 1
        print(f"  {name} ({len(b) // 1024} KB)")
    print(f"  downloaded {n} files into {SRC}")


# ---------------------------------------------------------------------------------------------
# drawing odds reports
# ---------------------------------------------------------------------------------------------
def num(v):
    if isinstance(v, (int, float)):
        return int(v)
    t = str(v or "").replace(",", "").strip()
    return int(float(t)) if re.fullmatch(r"-?\d+(\.\d+)?", t) else 0


GROUP = {"resident": "R", "non-resident": "N", "nonresident": "N", "outfitter": "O", "outiftter": "O"}
TOT = {"res": "R", "resident": "R", "nr": "N", "non-resident": "N", "out": "O", "outfitter": "O"}
CODE_OLD = r"[A-Z]{3}-\d-\d{3}"


def blank_hunt(code):
    return {"code": code, "desc": "", "bag": "", "lic": 0, "apps": {p: [0, 0, 0] for p in "RNO"},
            "drew": {p: [0, 0, 0, 0] for p in "RNO"}, "tot": {}, "byChoice": False}


def parse_xlsx(path):
    """A drawing odds report (big game, or bear and turkey) -> {code: hunt}. The layouts change
    from year to year (column order, a "Total" column or not, by-choice results or pool totals),
    so columns are found from the two header rows: the group row (Hunt Total, Resident,
    Non-Resident, Outfitter) and the label row under it (1st, 2nd, 3rd, 4th, T, Res, NR, ...).
    Columns before the second "Hunt" header are applicants before the draw; after it, licenses
    drawn. hunt: {desc, bag, lic, apps {R,N,O: [1st, 2nd, 3rd]}, drew {R,N,O: [1st..4th]} (when
    the report gives choices), tot {R,N,O} (licenses each pool drew), byChoice}."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {}
    for ws in wb.worksheets:
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        cols = None
        for i, r in enumerate(rows):
            c0 = str(r[0]).strip() if r and r[0] is not None else ""
            if c0 in ("Hunt Code", "Hunt"):
                g = next(x for x in reversed(rows[:i]) if any(v is not None for v in x))
                starts = sorted((j, str(v).replace("\xa0", " ").strip().lower()) for j, v in enumerate(g) if v is not None and j > 0)
                second = next(j for j, v in enumerate(r) if j > 0 and str(v or "").strip() in ("Hunt Code", "Hunt"))
                cols = {}
                for j, v in enumerate(r):
                    if v is None:
                        continue
                    grp = ""
                    for s, name in starts:
                        if s <= j:
                            grp = name
                    cols[j] = ("post" if j >= second else "pre", grp, str(v).strip().lower())
                continue
            if not cols or not re.fullmatch(CODE_OLD, c0):
                continue
            h = blank_hunt(c0)
            for j, (side, grp, lab) in cols.items():
                v = r[j] if j < len(r) else None
                pool = next((GROUP[k] for k in GROUP if grp.startswith(k)), None)
                if lab in ("unit/description", "unit description"):
                    h["desc"] = re.sub(r"\s+", " ", str(v or "")).strip()
                elif lab.startswith("bag"):
                    h["bag"] = str(v or "").strip()
                elif lab in ("licenses", "lic.", "permits"):
                    if side == "pre" or not h["lic"]:
                        h["lic"] = num(v)
                elif side == "pre":
                    if pool and lab in ("1st", "2nd", "3rd"):
                        h["apps"][pool][["1st", "2nd", "3rd"].index(lab)] = num(v)
                elif grp.startswith("hunt") and lab in TOT:
                    h["tot"][TOT[lab]] = num(v)
                elif pool and lab in ("1st", "2nd", "3rd", "4th"):
                    h["drew"][pool][["1st", "2nd", "3rd", "4th"].index(lab)] = num(v)
                    h["byChoice"] = True
                elif pool and lab == "t":
                    h["tot"][pool] = num(v)
            if h["byChoice"]:
                for p in "RNO":
                    h["tot"].setdefault(p, sum(h["drew"][p]))
            out[c0] = h
    return out


def parse_bt_pdf(path):
    """The 2023 bear and turkey report, a PDF: each hunt's line ends in 27 numbers (permits;
    applicants 1st/2nd/3rd/total for the hunt, residents, nonresidents and outfitter clients; the
    hunt number and permits again; permits drawn per pool and in all; the pool shares). The
    description can wrap onto the lines around it."""
    import pdfplumber
    out = {}
    with pdfplumber.open(path) as pdf:
        text = "\n".join(pg.extract_text() or "" for pg in pdf.pages)
    before = []   # a wrapped description's first lines come before the hunt's line
    for ln in text.splitlines():
        m = re.match(rf"^({CODE_OLD})\s+(.*)$", ln)
        if not m:
            if "Hunt Code" in ln or re.match(r"^(BEAR|TURKEY) Hunt", ln):
                before = []
            else:
                # The code column wraps too ("BER-1-" at the end of the line before): drop it.
                t = re.sub(r"\s*\b[A-Z]{3}-\d-$", "", ln).strip()
                if t:
                    before.append(t)
            continue
        prefix, before = before, []
        toks = m.group(2).split()
        nums = []
        while toks and re.fullmatch(r"[\d.,]+", toks[-1]):
            nums.insert(0, toks.pop())
        if len(nums) < 27:
            continue
        v = [num(x) for x in nums[-27:]]
        h = blank_hunt(m.group(1))
        h["desc"] = " ".join(prefix + toks + [x for x in nums[:-27]])
        h["lic"] = v[0]
        for k, p in enumerate("RNO"):
            h["apps"][p] = v[5 + 4 * k: 8 + 4 * k]
        h["tot"] = {"R": v[19], "N": v[20], "O": v[21]}
        out[h["code"]] = h
    return out


def odds_year(y):
    """Every hunt in year y's big game and bear and turkey reports, by old code."""
    d = parse_xlsx(src_file(ODDS_XLSX[y]))
    f = src_file(BT_XLSX[y])
    if f:
        d.update(parse_xlsx(f) if f.suffix == ".xlsx" else parse_bt_pdf(f))
    return d


# ---------------------------------------------------------------------------------------------
# booklets
# ---------------------------------------------------------------------------------------------
_TEXT = {}


def book_pages(name):
    """The booklet's text, one string per page (cached next to the PDF: pdfplumber takes a minute)."""
    if name in _TEXT:
        return _TEXT[name]
    pdf_f = SRC / name
    cache = SRC / (name + ".txt.json")
    if cache.exists() and cache.stat().st_mtime >= pdf_f.stat().st_mtime:
        _TEXT[name] = json.loads(cache.read_text(encoding="utf-8"))
    else:
        import pdfplumber
        with pdfplumber.open(pdf_f) as pdf:
            _TEXT[name] = [pg.extract_text() or "" for pg in pdf.pages]
        cache.write_text(json.dumps(_TEXT[name]), encoding="utf-8")
    return _TEXT[name]


MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
MON = r"(?:Jan|Feb|March|Mar|April|Apr|May|June|Jun|July|Jul|Aug|Sept|Sep|Oct|Nov|Dec)\.?"
# "Sept 27 - Oct 3", "Oct 23-27", "Jan 1-15, '28", "Oct. 31-Nov.4", "Aug 15- Jan 15, '28"
DATES = rf"({MON}) ?(\d{{1,2}}) ?(?:[-–] ?(?:({MON}) ?)?(\d{{1,2}}))?(?:,* ?[‘'’`](\d\d))?"


def season(m, year):
    """A DATES match -> [start, end] ISO dates in the license year that opens in `year`. A season
    in January to March is in the next calendar year (the booklet marks those '28); a two-year
    date like "Aug 15 - Jan 15, '28" ends in the next year."""
    mo1 = MONTHS[m.group(1)[:3].lower()]
    d1 = int(m.group(2))
    mo2 = MONTHS[m.group(3)[:3].lower()] if m.group(3) else mo1
    d2 = int(m.group(4)) if m.group(4) else d1
    # The license year runs April 1 to March 31: January to March dates are in the next calendar year.
    y1 = year + (1 if mo1 < 4 else 0)
    y2 = 2000 + int(m.group(5)) if m.group(5) else year + (1 if mo2 < 4 else 0)
    if y2 < y1:
        y2 = y1
    return [date(y1, mo1, d1).isoformat(), date(y2, mo2, d2).isoformat()]


FEE = r"(?:S|Q|HD|Q/HD)"
NEW_CODE = r"([A-Z]{3})[- ]([A-Z0-9]+)-([BMPRS])(\d?)-([A-Z0-9/]+)-([A-Z]{3})"
SPECIES_PAGES27 = {"DER": (54, 76), "ELK": (80, 97), "PRG": (101, 115), "BHS": (116, 118), "IBX": (119, 120),
                   "BBY": (121, 123), "ORX": (124, 128), "TUR": (129, 130), "JAV": (131, 132), "BER": (136, 136)}
HEAD = re.compile(r"^(?:Units?(?!-)|GMUs?|Premium Statewide|Statewide)\b")
# Qualifier lines wrapped under a hunt row: "Any Legal /" + "Youth Only", "Once-in-a-" + "lifetime".
CONT = re.compile(r"^(?:NM |Only|Youth|Resident|Impaired|[Ll]ifetime|Military|Veterans?|Mobility)")


def book27():
    """The 2027 draw hunts in the 2027-2028 booklet -> [row]. row: {sp, code, unit, area (the
    unit header above it), weapon (the line's weapon text, with any qualifier lines under it),
    seasons [[start, end]], fee, lic (None for "TBD"), bag, type}. Bear keeps its old codes."""
    pages = book_pages(BOOK27)
    rows = []
    for sp, (a, b) in SPECIES_PAGES27.items():
        lines = [ln.strip() for p in range(a, b + 1) for ln in pages[p - 1].splitlines()]
        head, last = "", None
        for i, ln in enumerate(lines):
            # A code broken over two lines: "ELK-34-B1-APRE/6/A- S 200" + "PUB".
            mw = re.match(rf"^(.*?)\b([A-Z]{{3}}-[A-Z0-9]+-[BMPRS]\d?-[A-Z0-9/]+)-\s+({FEE})\s+(\d+|TBD\*?)$", ln)
            if mw and i + 1 < len(lines) and re.match(r"^(PUB|PVT|YTH|YPV|MOB|MPV|MIL|VET)\b", lines[i + 1]):
                ln = f"{mw.group(1)}{mw.group(2)}-{lines[i + 1][:3]} {mw.group(3)} {mw.group(4)}"
                lines[i + 1] = lines[i + 1][3:].strip()
            m = re.match(rf"^(.*?)\s*\b{NEW_CODE}\s+({FEE})\s+(\d+|TBD\*?|Unlimited)$", ln) if sp != "BER" else \
                re.match(rf"^(.*?)\s*\b(BER)-(\d)-(\d{{3}})()()()\s+({FEE})\s+(\d+)$", ln)
            if m:
                pre = m.group(1)
                # Dates broken over two lines: "Sept 1 - Jan" + "31, '28".
                mx = re.match(r"^(\d{1,2}(?:,* ?[‘'’`]\d\d)?)\s*(.*)$", lines[i + 1]) if i + 1 < len(lines) else None
                if re.search(rf"[-–] ?{MON}$", pre) and mx:
                    pre += " " + mx.group(1)
                    lines[i + 1] = mx.group(2)
                elif re.search(rf"[-–] ?{MON}$", pre) and i + 1 < len(lines):
                    # ... with a qualifier line between: "Any Legal / NM Oct 16 - Feb" + "Resident Only 2, '28".
                    my = re.search(r"\b(\d{1,2},* ?[‘'’`]\d\d)", lines[i + 1])
                    if my:
                        pre += " " + my.group(1)
                        lines[i + 1] = (lines[i + 1][:my.start()] + lines[i + 1][my.end():]).strip()
                md = list(re.finditer(DATES, pre))
                wtxt = pre[:md[0].start()].strip() if md else pre
                seasons = [season(x, NEXT_YEAR) for x in md]
                if sp == "BER":
                    code, unit, bag, typ = f"BER-{m.group(3)}-{m.group(4)}", "", "1B", "PUB"
                else:
                    code = "-".join([m.group(2), m.group(3), m.group(4) + m.group(5), m.group(6), m.group(7)])
                    unit, bag, typ = m.group(3), m.group(6), m.group(7)
                lic = m.group(9)
                area = head
                if unit.isdigit() and re.fullmatch(rf"Unit {unit}\d", head):
                    area = f"Unit {unit}"         # "Unit 82": unit 8, footnote 2
                last = {"sp": sp, "code": code, "unit": unit, "area": area, "weapon": wtxt, "seasons": seasons,
                        "fee": m.group(8), "lic": int(lic) if lic.isdigit() else None if lic.startswith("TBD") else "U",
                        "bag": bag, "type": typ}
                rows.append(last)
                continue
            if HEAD.match(ln) and len(ln) < 120:
                # Footnote marks stuck to the header: "Unit 6B (Valles Caldera)1", "Unit 82" (8, note 2).
                head, last = re.sub(r"(?<=[)a-z])\d$", "", ln).strip(), None
                continue
            if last and (CONT.match(ln) or re.search(r"[/-]$", last["weapon"])) and len(ln) < 40:
                last["weapon"] = (last["weapon"] + " " + ln).strip()
    return rows


def book26():
    """The 2026 draw hunts in the 2026-2027 booklet, under the old codes -> {code: row}. row:
    [{sp, code, area, weapon, seasons, lic, bag}]: a code can be listed twice, in the private-land
    table and the public one, with different licenses (pronghorn ANT-1-214: 95 and 24); the odds
    report's licenses say which is the draw's (pick26). Rows: "Bow Sept. 1-24 DER-2-141 Q 10 FAD";
    turkey and bear have no fee column, turkey's bag is words ("1 bearded turkey")."""
    pages = book_pages(BOOK26)
    out, head, last = {}, "", None
    lines = [ln.strip() for t in pages for ln in t.splitlines()]
    for i, ln in enumerate(lines):
        ln = ln.replace("–", "-") if re.search(r"[A-Z]{3}–\d–\d{3}", ln) else ln
        m = re.match(rf"^(.*?)\s*\b([A-Z]{{3}})-(\d)-(\d{{3}})\s+(?:({FEE})\s+)?(\d+)(?:\s+(.+))?$", ln)
        if m and m.group(2) in SP_OLD:
            pre = m.group(1)
            mx = re.match(r"^(\d{1,2}(?:,* ?[‘'’`]\d\d)?)\s*(.*)$", lines[i + 1]) if i + 1 < len(lines) else None
            if re.search(rf"[-–] ?{MON}$", pre) and mx:
                pre += " " + mx.group(1)
                lines[i + 1] = mx.group(2)
            md = list(re.finditer(DATES, pre))
            code = f"{m.group(2)}-{m.group(3)}-{m.group(4)}"
            last = {"sp": m.group(2), "code": code, "area": head, "weapon": (pre[:md[0].start()] if md else pre).strip(" -–"),
                    "seasons": [season(x, DRAW_YEAR) for x in md], "lic": int(m.group(6)), "bag": (m.group(7) or "").strip()}
            out.setdefault(code, []).append(last)
            continue
        if HEAD.match(ln) and len(ln) < 120:
            head, last = re.sub(r"(?<=[)a-z])\d$", "", ln).strip(), None
            continue
        if last and (CONT.match(ln) or re.search(r"[/-]$", last["weapon"])) and len(ln) < 40:
            last["weapon"] = (last["weapon"] + " " + ln).strip()
    return out


def pick26(b, code, lic):
    """The booklet's listing of a 2026 code that matches the draw's licenses (else the last)."""
    xs = b.get(code) or []
    return next((x for x in xs if x["lic"] == lic), xs[-1] if xs else None)


# Old code species (2026 and before) -> new (2027): pronghorn was ANT.
SP_OLD = {"DER": "DER", "ELK": "ELK", "ANT": "PRG", "BHS": "BHS", "IBX": "IBX", "BBY": "BBY", "ORX": "ORX",
          "TUR": "TUR", "JAV": "JAV", "BER": "BER"}
# Weapon: the old code's middle digit, the new code's letter.
W_OLD = {"1": "R", "2": "B", "3": "M"}
W_NEW = {"B": "B", "M": "M", "P": "M", "R": "R", "S": "R"}
FLAGS = ["wsmr", "mcgregor", "valle vidal", "burro", "excluding", "public land", "stallion", "rhodes", "fort bayard",
         "ft. bayard", "mimbres", "marquez", "sargent", "humphries", "rio chama", "urraca", "barker", "neblett", "roswell",
         "bosque", "sevilleta", "statewide", "premium", "south of", "north of", "east of", "west of", "white sands", "off-range"]


def unit_key(area, weapon=""):
    """What says where a hunt is: its unit numbers ("Units 6A and 6C" -> {6A, 6C}; "Unit 16 (A,
    B, C, D, and E)" -> {16}) and words that set it apart from other hunts in those units."""
    a = re.sub(r"\((?:[^)]*\b(?:see|page|p\.)\b[^)]*)\)", "", area)
    a = re.sub(r"\bCWD detected in this area, see p(?:age|\.) ?\d+", "", a)
    toks = set(re.findall(r"\b(\d{1,3}[A-E]?)\b", re.sub(r"\(Bag Limit[^)]*\)", "", a)))
    # Units run 2 to 59: "Unit 191 WSMR", "Unit 281" carry a footnote mark.
    toks = {t if int(re.match(r"\d+", t).group()) <= 59 else t[:-1] if t[-1].isdigit() else t for t in toks}
    toks = {t for t in toks if 2 <= int(re.match(r"\d+", t).group()) <= 59}
    text = (area + " " + weapon).lower()
    return toks, {f for f in FLAGS if f in text}


def unit_nums(toks):
    """Unit numbers without their letters: 55A and 55 are the same unit here (Valle Vidal hunts)."""
    return {int(re.match(r"\d+", t).group()) for t in toks}


def hunt_type_old(row, desc):
    """A 2026 hunt's type, from its qualifiers: anything but a public draw for everyone is left out."""
    t = (row["weapon"] + " " + desc).lower() if row else desc.lower()
    if "youth" in t:
        return "YTH"
    if "mobility" in t:
        return "MOB"
    if "military" in t:
        return "MIL"
    if "veteran" in t:
        return "VET"
    return "PUB"


# Bags kept (the owner's call, 2026-12-30: public draw hunts for antlered or either-sex animals).
# Left out: antlerless (A), female/immature (F/IM), ewes. MB/A and APRE/6/A let the hunter take a
# bull or a cow, so they count as either-sex.
KEEP_BAGS = {"DER": {"FAD", "FAMD", "FAWTD", "ESWTD"}, "ELK": {"ES", "MB", "MB/A", "APRE/6", "APRE/6/A"},
             "PRG": {"MB", "ES"}, "BHS": {"RAM"}, "IBX": {"ES"}, "BBY": {"ES"}, "ORX": {"ES", "BHO"},
             "TUR": {"BT"}, "JAV": {"ES"}, "BER": {"1B"}}
BAG_OLD = {"F-IM": "F/IM", "VB": "BT", "1B": "1B"}
# Bighorn sheep: one code per kind in every year; the 2027 booklet lists the hunt areas under it.
BHS_LINK = {"BHS-RM-R-RAM-PUB": "BHS-1-201", "BHS-D-R-RAM-PUB": "BHS-1-204"}


def iso_day(s):
    return date.fromisoformat(s).toordinal()


SCORES = {}


def link_2026(rows27, odds26, b26):
    """{new code: old 2026 code}: the same hunt in the 2026 draw. Same species, weapon and bag, the
    same units (and the same special-area words: WMA names, WSMR ranges, "excluding", ...),
    opening within 25 days; the closest such pair first, then the next, so no 2026 hunt is used
    twice. Bear kept its codes; bighorn sheep has one code per kind."""
    out, pairs = {}, []
    for r in rows27:
        if r["sp"] == "BER":
            if r["code"] in odds26:
                out[r["code"]] = r["code"]
            continue
        if r["sp"] == "BHS":
            if r["code"] in BHS_LINK:
                out[r["code"]] = BHS_LINK[r["code"]]
            continue
        tk, fl = unit_key(r["area"], r["weapon"])
        w = W_NEW[r["code"].split("-")[2][0]]
        for c, h in odds26.items():
            if SP_OLD.get(c[:3]) != r["sp"] or W_OLD.get(c[4]) != w:
                continue
            if BAG_OLD.get(h["bag"], h["bag"]) != r["bag"]:
                continue
            o = pick26(b26, c, h["lic"])
            if not o or hunt_type_old(o, h["desc"]) != "PUB":
                continue
            tk2, fl2 = unit_key(o["area"] if unit_key(o["area"])[0] else h["desc"], o["weapon"] + " " + h["desc"])
            # Opening days a year apart (365 or 366 days); a 2026 row the booklet printed without
            # readable dates (turkey 55A Valle Vidal: "EAST SIDE: ...") counts as a week off.
            if r["seasons"] and o["seasons"]:
                a, b = iso_day(r["seasons"][0][0]), iso_day(o["seasons"][0][0])
                dd = min(abs(a - 365 - b), abs(a - 366 - b))
            else:
                dd = 7
            lic = r["lic"] if isinstance(r["lic"], int) else None
            # The same units: opening within two weeks, or within 25 days with the same licenses
            # (deer muzzleloader hunts moved from early November to early October in 2027). Other
            # units (javelina's "units 19, 23-27" became "statewide except 28"; pronghorn 47 became
            # 47 & 48): only with the same licenses and within two weeks, and the hunt is marked.
            n1, n2 = unit_nums(tk), unit_nums(tk2)
            if n1 == n2 and not (dd <= 14 or (dd <= 25 and lic == h["lic"])):
                continue
            if n1 != n2 and not (lic == h["lic"] and dd <= 14 and (n1 & n2 or not n1 or not n2)):
                continue
            score = (0 if tk == tk2 else 1 if n1 == n2 else 2) + 0.7 * len(fl ^ fl2) + dd / 7 + (0 if lic == h["lic"] else 0.5)
            pairs.append((score, r["code"], c))
            SCORES[(r["code"], c)] = score
    used = set(out.values())
    for score, new, old in sorted(pairs):
        if new in out or old in used:
            continue
        out[new] = old
        used.add(old)
    return out


def bhs_areas():
    """{2027 bighorn code: [[hunt area, start, end, licenses or None for TBD]]}, from the area
    tables under each code (2027-2028 booklet p117-118)."""
    pages = book_pages(BOOK27)
    out, cur = {}, None
    lines = [ln.strip() for p in (117, 118) for ln in pages[p - 1].splitlines()]
    for i, ln in enumerate(lines):
        mh = re.search(r"Hunt Code (BHS-[A-Z-]+?-PUB)", ln)
        if mh:
            cur = out.setdefault(mh.group(1), [])
            continue
        m = re.match(rf"^(GMUs? .+?)\s+({MON} ?\d{{1,2}}.*?)\s+(\d+|TBD\*?)\s+(Ram|Ewe)$", ln)
        if not (m and cur is not None):
            continue
        dates = m.group(2)
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if re.search(r"[-–]$", dates) or re.match(r"^\d{1,2} [‘'’]\d\d$", nxt):
            dates += " " + nxt               # "Aug 15-" + "Jan 15, '28"; "Dec 27-Jan" + "3 '28"
        dates = re.sub(r"[-–] ?({MON}) ?(?=\d{1,2} [‘'’])", r"- \1 ", dates) if False else dates
        md = re.search(DATES, re.sub(r"(Jan|Feb)\s+(\d{1,2}) ([‘'’]\d\d)", r"\1 \2, \3", dates.replace("Jan ", "Jan ")))
        area = re.sub(r"\s*\d(?:,\s*\d)*$", "", re.sub(r"\)\s*\d+(?:,\s*\d+)*", ")", m.group(1))).strip()
        cur.append([area] + (season(md, NEXT_YEAR) if md else ["", ""]) + [int(m.group(3)) if m.group(3).isdigit() else None])
    return out


# ---------------------------------------------------------------------------------------------
# harvest reports
# ---------------------------------------------------------------------------------------------
HARVEST_PDFS = ["2025-2026-elk-harvest-report.pdf", "2025-2026-deer-harvest-report.pdf", "2025-2026-pronghorn-harvest-report.pdf",
                "2025-2026-oryx-harvest-report.pdf", "2025-2026-ibex-harvest-report.pdf", "2025-2026-barbary-sheep-harvest-report.pdf",
                "2025-2026-javelina-harvest-report.pdf"]
BHS_HARVEST_PDF = "2025-2026-bighorn-sheep-harvest-report.pdf"
# NMDOW's turkey harvest report has no hunt codes (it's by unit), and there is no bear harvest by
# hunt: those species show no harvest.


def pdf_lines(path):
    """A PDF's text line by line, rebuilt from the characters: NMDOW's harvest reports space some
    rows out letter by letter, which pdfplumber's own text extraction scrambles."""
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            rows = collections.defaultdict(list)
            for c in pg.chars:
                rows[round(c["top"])].append(c)
            for t in sorted(rows):
                s, prev = "", None
                for c in sorted(rows[t], key=lambda c: c["x0"]):
                    if prev and c["x0"] - prev["x1"] > 1.2:
                        s += " "
                    s += c["text"]
                    prev = c
                yield s


def parse_harvest():
    """{2025 old code: [[licenses, hunters afield (None where the report has no estimate),
    animals taken, success %], ...]}. A code can appear twice (pronghorn public and private
    land); the draw's row is picked by its licenses later. Columns after the code: licenses sold,
    hunters reporting, % reporting, [estimated hunters], success %, males, females."""
    out = {}
    rx = re.compile(rf"\b([A-Z]{{3}})[-–](\d)[-–](\d{{3}})\b.*?\s(\d[\d,]*)\s+(\d[\d,]*)\s+(\d+)%\s+(?:(\d[\d,]*)\s+)?(\d+)%\s+(\d+)\s+(\d+)\b")
    for name in HARVEST_PDFS:
        for ln in pdf_lines(SRC / name):
            m = rx.search(ln)
            if m:
                code = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
                lic, hunters = num(m.group(4)), num(m.group(7)) if m.group(7) else None
                out.setdefault(code, []).append([lic, hunters, num(m.group(9)) + num(m.group(10)), num(m.group(8))])
    # Bighorn sheep: a small table ("BHS 1-204 Any Ram | 25 25 100% | 100% | 25 ."), whose text
    # layer is out of order; read the table, public rows only (private, auction and raffle
    # licenses aren't drawn).
    import pdfplumber
    with pdfplumber.open(SRC / BHS_HARVEST_PDF) as pdf:
        kind = None
        for pg in pdf.pages:
            for t in pg.extract_tables():
                for r in t:
                    kind = r[0] or kind
                    m = re.match(r"BHS (\d)-(\d{3}) \w+ (Ram|Ewe)", r[1] or "")
                    if kind != "Public" or not m or m.group(3) != "Ram":
                        continue
                    sold, _, _ = r[2].split()
                    taken = r[4].split()[0]
                    out[f"BHS-{m.group(1)}-{m.group(2)}"] = [[num(sold), None, num(taken), num(r[3].rstrip("%"))]]
    return out


# ---------------------------------------------------------------------------------------------
# stage 1b: parse into data/draw-odds/raw (kept in git, like the other states' raw data)
# ---------------------------------------------------------------------------------------------
RAW = ROOT / "data" / "draw-odds" / "raw"


def parse_all(refresh=False):
    RAW.mkdir(parents=True, exist_ok=True)
    jobs = {f"newmexico_odds_{y}.json": (lambda y=y: odds_year(y)) for y in YEARS}
    jobs[f"newmexico_hunts_{NEXT_YEAR}.json"] = lambda: {"rows": book27(), "bhs": bhs_areas()}
    jobs[f"newmexico_hunts_{DRAW_YEAR}.json"] = book26
    jobs[f"newmexico_harvest_{HARVEST_YEAR}.json"] = parse_harvest
    for name, fn in jobs.items():
        f = RAW / name
        if f.exists() and not refresh:
            continue
        f.write_text(json.dumps(fn(), separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
        print(f"  parsed {name} ({f.stat().st_size // 1024} KB)")


def raw(name):
    return json.loads((RAW / name).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------------------------
# assemble
# ---------------------------------------------------------------------------------------------
# key, label, short, icon, code letters (2027)
SPECIES = [
    ("deer", "Deer (antlered and either-sex)", "Deer", "img/drawodds-deer.png", "DER"),
    ("elk", "Elk (bulls and either-sex)", "Elk", "img/drawodds-elk.png", "ELK"),
    ("pronghorn", "Pronghorn (bucks and either-sex)", "Pronghorn", "img/drawodds-pronghorn.png", "PRG"),
    ("sheep", "Bighorn Sheep (rams)", "Bighorn Sheep", "img/drawodds-bighorn.png", "BHS"),
    ("oryx", "Oryx", "Oryx", "", "ORX"),
    ("ibex", "Ibex", "Ibex", "", "IBX"),
    ("barbary", "Barbary Sheep (either sex)", "Barbary Sheep", "", "BBY"),
    ("javelina", "Javelina", "Javelina", "", "JAV"),
    ("bear", "Black Bear", "Bear", "img/drawodds-bear.png", "BER"),
    ("turkey", "Turkey (spring, bearded)", "Turkey", "img/drawodds-turkey.png", "TUR"),
]
WEAPON = {"B": ("Bow", "Archery"), "M": ("Muzzleloader", "Muzzleloader"), "P": ("Primitive muzzleloader", "Muzzleloader"),
          "R": ("Any legal weapon", "Any Legal Weapon"), "S": ("Any legal weapon", "Any Legal Weapon")}
BAG = {"FAD": "Fork-antlered deer", "FAMD": "Fork-antlered mule deer", "FAWTD": "Fork-antlered whitetail",
       "ESWTD": "Either-sex whitetail", "ES": "Either sex", "MB/A": "Mature bull or antlerless", "APRE/6": "Bull, 6+ points",
       "APRE/6/A": "6+ point bull or antlerless", "RAM": "Ram", "BHO": "Broken-horn oryx", "BT": "Bearded turkey", "1B": "One bear"}
BAG_TIP = {"FAD": "Any deer with a forked antler (mule deer or whitetail).", "FAMD": "Any mule deer with a forked antler.",
           "FAWTD": "Any white-tailed deer with a forked antler.", "ESWTD": "Any white-tailed deer, buck or doe.",
           "MB/A": "A bull with at least one brow tine (no spikes) or an antlerless elk.",
           "APRE/6": "A bull with six or more points on at least one antler.",
           "APRE/6/A": "A bull with six or more points on at least one antler, or an antlerless elk.",
           "BHO": "An oryx of either sex with at least one horn missing at least part of its length (see NMDOW's definition)."}


def bag_label(sp, bag):
    if bag == "MB":
        return "Buck (horns longer than ears)" if sp == "PRG" else "Mature bull"
    return BAG.get(bag, bag)


def alloc(total, res_only):
    """2027 licenses per pool, by statute: at least 84% residents (rounded up), 10% outfitter
    clients, 6% nonresidents; wildlife-management-area hunts all to residents. NMDOW's exact
    rounding isn't published; this rule matches most 2022-2026 hunts (see the backtest)."""
    if res_only:
        return {"R": total, "N": 0, "O": 0}
    r = math.ceil(total * 0.84 - 1e-9)
    o = max(0, min(math.ceil(total * 0.10 - 0.5 - 1e-9), total - r))
    return {"R": r, "N": total - r - o, "O": o}


def norm_desc(s):
    s = re.sub(r"\b(units?|gmus?)\b", "", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


QUALS = ("youth", "mobility", "military", "veteran", "private", "resident")


def similar(a, b):
    """Two years' descriptions of a hunt under one code agree: the same qualifiers (youth only,
    mobility impaired, ...) and the same units, or near-identical wording. NMDOW rewords them
    ("Unit 9" became "Unit 9, including Water Canyon WMA"; bear and turkey add "Permit bag limit
    is ...")."""
    import difflib
    qa = {q for q in QUALS if q in (a or "").lower()}
    qb = {q for q in QUALS if q in (b or "").lower()}
    if qa - {"resident"} != qb - {"resident"}:
        return False
    a, b = (re.sub(r"\s*permit bag limit is [^.]*\.?", "", norm_desc(x)).strip() for x in (a, b))
    if a == b or a.startswith(b) or b.startswith(a) or difflib.SequenceMatcher(None, a, b).ratio() >= 0.75:
        return True
    ta, tb = unit_key(a)[0], unit_key(b)[0]
    return bool(ta) and ta == tb


def chain(code26, odds):
    """{year: old code} for 2022-2025: the same hunt in earlier draws. 2023-2026 kept their codes
    (same code, same bag, a matching description); 2022 was another rule cycle that reused the
    numbers, so 2022 links only where exactly one hunt has the same species, weapon, bag and
    description."""
    h26 = odds[DRAW_YEAR][code26]
    out, prev = {}, h26
    for y in range(DRAW_YEAR - 1, YEARS[0], -1):
        h = odds[y].get(code26)
        # Bighorn sheep: one code per kind every year, whatever the description says.
        same = h and code26.startswith("BHS")
        if not same and (not h or h["bag"] and prev["bag"] and h["bag"] != prev["bag"] or not similar(h["desc"], prev["desc"])):
            break
        out[y] = code26
        prev = h
    y = YEARS[0]
    if y + 1 in out or DRAW_YEAR == y + 1:
        if code26.startswith("BHS"):
            cands = [code26] if code26 in odds[y] else []
        else:
            cands = [c for c, h in odds[y].items() if c[:5] == code26[:5] and (h["bag"] == prev["bag"] or not h["bag"] or not prev["bag"])
                     and similar(h["desc"], prev["desc"])]
            exact = [c for c in cands if norm_desc(odds[y][c]["desc"]) == norm_desc(prev["desc"])]
            cands = exact if len(exact) == 1 else cands
        if len(cands) == 1:
            out[y] = cands[0]
    return out


def pool_data(h, by_choice=True):
    """An odds-report hunt -> (rows, quota, choices) for the page, per pool R, N, O:
    rows [[0, 1st-choice applicants, 1st choices drawn, 0]] (no points: one level),
    quota [licenses the pool drew, 0, 1st choices drawn], choices [a1, a2, a3, d1, d2, d3, d4].
    Without choices (bear and turkey reports after 2022) "1st choices drawn" is every license
    the pool drew: an upper bound."""
    rows, quota, ch = {}, {}, {}
    for p in "RNO":
        a, d, t = h["apps"][p], h["drew"][p], h["tot"].get(p, 0)
        d1 = d[0] if h["byChoice"] else min(t, a[0])
        rows[p] = [[0, a[0], d1, 0]] if a[0] else []
        quota[p] = [t, 0, d1]
        ch[p] = a + (d if h["byChoice"] else [])
    return rows, quota, ch


def estimate(L27, lic27, h26):
    """{pool: [licenses 2027 (split by the pool rule), estimated 1st-choice chance or None, how]}.
    The estimate is the pool's 2026 1st-choice rate (1st choices drawn / 1st-choice applicants)
    scaled by the change in the hunt's licenses, at most 100%: the same applicants, and the same
    share of licenses going to 1st choices. Backtested on 2022-2026 against simply repeating last
    year's rate and against scaling by each pool's own licenses: about as good as the first and
    better than the second (pool numbers are small, and the rule's rounding isn't always NMDOW's).
    how: "rate", "nofirst" (no 1st-choice applicants in 2026), "none" (no licenses for the pool in
    2027)."""
    out = {}
    scale = lic27 / h26["lic"] if h26["lic"] else 1.0
    for p in "RNO":
        a1 = h26["apps"][p][0]
        t = h26["tot"].get(p, 0)
        d1 = h26["drew"][p][0] if h26["byChoice"] else min(t, a1)
        if not L27[p]:
            out[p] = [0, 0 if a1 else None, "none"]
        elif not a1:
            out[p] = [L27[p], None, "nofirst"]
        else:
            out[p] = [L27[p], round(min(1.0, d1 / a1 * scale), 5), "rate"]
    return out


def backtest(odds):
    """How close the estimate gets, year to year (2022->2023 ... 2025->2026), on hunts that kept
    their code (same bag and description): the estimate from year y's draw and year y+1's licenses
    against what 1st choices actually drew in y+1, and simply repeating year y's rate. Mean
    absolute error in percentage points, per pool, over pools with 1st-choice applicants both
    years. Also how often the pool rule gives NMDOW's exact split (oversubscribed hunts)."""
    res = {p: {"n": 0, "est": 0.0, "same": 0.0} for p in "RNO"}
    rule_ok = rule_n = 0
    for y in YEARS:
        if y - 1 not in odds:
            continue
        for c, h1 in odds[y].items():
            h0 = odds[y - 1].get(c)
            if not h0 or not h0["byChoice"] or not h1["byChoice"] or c[:3] in ("BER", "TUR"):
                continue
            if h0["bag"] != h1["bag"] or not similar(h0["desc"], h1["desc"]):
                continue
            res_only = not (h1["tot"].get("N") or h1["tot"].get("O") or h0["tot"].get("N") or h0["tot"].get("O"))
            L1 = alloc(h1["lic"], res_only)
            if sum(h1["tot"].values()) == h1["lic"] and all(sum(h1["apps"][p]) >= L1[p] for p in "RNO"):
                rule_n += 1
                rule_ok += all(h1["tot"].get(p, 0) == L1[p] for p in "RNO")
            est = estimate(L1, h1["lic"], h0)
            for p in "RNO":
                a0, a1 = h0["apps"][p][0], h1["apps"][p][0]
                if not a0 or not a1 or est[p][1] is None:
                    continue
                actual = h1["drew"][p][0] / a1
                r = res[p]
                r["n"] += 1
                r["est"] += abs(est[p][1] - actual)
                r["same"] += abs(h0["drew"][p][0] / a0 - actual)
    out = {p: {"n": r["n"], "est": round(100 * r["est"] / r["n"], 1) if r["n"] else None,
               "same": round(100 * r["same"] / r["n"], 1) if r["n"] else None} for p, r in res.items()}
    out["rule"] = {"n": rule_n, "ok": rule_ok}
    return out


def unit_label(r):
    """The page's unit group: "Unit 2B", "Units 6A & 6C", "Statewide"."""
    if r["sp"] == "BHS":
        return "Rocky Mountain bighorn" if "-RM-" in r["code"] else "Desert bighorn"
    a = r["area"]
    m = re.match(r"^(Units?|GMUs?) ((?:\d{1,2}[A-E]?(?:\s*(?:,|&|and|/)\s*(?=\d))?)+)", a)
    if m:
        u = re.sub(r"\s*(?:,|&|and|/)\s*", lambda x: " & " if x.group().strip() in ("&", "and") else ", " if "," in x.group() else "/", m.group(2).strip())
        return ("Units " if re.search(r"[,&/]", u) else "Unit ") + u
    if r["unit"] in ("STW",) or "Statewide" in a or not a:
        return "Statewide"
    return a


def clean_area(a):
    a = re.sub(r",?\s*CWD detected in this area, see p(?:age|\.) ?\d+\)?", ")", a)
    a = re.sub(r"\(\s*\)", "", re.sub(r"\(see page \d+\)", "", a))
    a = re.sub(r"\(Bag Limit: [^)]*\)", "", a)
    return re.sub(r"\s+", " ", a).replace(" )", ")").strip(" ,")


def assemble():
    odds = {y: raw(f"newmexico_odds_{y}.json") for y in YEARS}
    b27 = raw(f"newmexico_hunts_{NEXT_YEAR}.json")
    b26 = raw(f"newmexico_hunts_{DRAW_YEAR}.json")
    harvest = raw(f"newmexico_harvest_{HARVEST_YEAR}.json")
    rows27 = [r for r in b27["rows"] if r["type"] == "PUB" and r["bag"] in KEEP_BAGS[r["sp"]] and r["unit"] != "OTC"]
    # Bighorn rams: one row per code (the hunt areas are listed under it).
    for c in BHS_LINK:
        rows27.append({"sp": "BHS", "code": c, "unit": c.split("-")[1], "area": "", "weapon": "Any legal", "seasons": [],
                       "fee": "S", "lic": None, "bag": "RAM", "type": "PUB"})
    link = link_2026(rows27, odds[DRAW_YEAR], b26)
    bt = backtest(odds)
    print(f"  backtest (MAE, points): " + ", ".join(f"{p} est {bt[p]['est']} vs same {bt[p]['same']} (n={bt[p]['n']})" for p in "RNO")
          + f"; pool rule exact on {bt['rule']['ok']}/{bt['rule']['n']}")
    species = []
    for key, label, short, icon, spc in SPECIES:
        hunts = []
        for r in [x for x in rows27 if x["sp"] == spc]:
            wl, wtype = WEAPON[r["code"].split("-")[2][0]] if spc != "BER" else WEAPON[{"1": "R", "2": "B"}[r["code"][4]]]
            text = r["area"] + " " + r["weapon"]
            res_only = bool(re.search(r"Residents? Only", text, re.I))
            notes = []
            if res_only:
                notes.append(["Residents only", "Open to New Mexico residents only (a wildlife management area hunt)."])
            if spc == "BHS":
                notes.append(["Once in a lifetime", "One Rocky Mountain bighorn ram and one desert bighorn ram in a lifetime. Applicants choose"
                              " up to three hunt areas and dates under the code; NMDOW's odds report counts the code as one hunt."])
            elif re.search(r"once[- ]in[- ]a[- ]+lifetime", text, re.I):
                notes.append(["Once in a lifetime", "A once-in-a-lifetime license: anyone who has held one can't apply for it again. Check NMDOW's rules."])
            if r["fee"] in ("HD", "Q/HD"):
                notes.append(["High demand", "At least 22% of applicants were nonresidents in the past two years; nonresidents pay a higher license fee."])
            if r["fee"] in ("Q", "Q/HD"):
                notes.append(["Quality", "A quality hunt set by the Wildlife Commission; nonresidents pay a higher license fee."])
            if r["bag"] in BAG_TIP:
                notes.append([bag_label(spc, r["bag"]), BAG_TIP[r["bag"]]])
            if re.search(r"Restricted", r["weapon"]):
                notes.append(["Restricted muzzleloader", "Restricted muzzleloader rules apply (see the booklet)."])
            seasons = [["Season" if len(r["seasons"]) == 1 else f"Season {i + 1}", s[0], s[1]] for i, s in enumerate(r["seasons"])]
            lic = r["lic"]
            areas = None
            if spc == "BHS":
                areas = b27["bhs"].get(r["code"], [])
                seasons = [[a[0], a[1], a[2]] for a in areas if a[1]]
                lic = None if any(a[3] is None for a in areas) else sum(a[3] for a in areas)
            ul = unit_label(r)
            area = clean_area(r["area"])
            h = {"code": r["code"], "unit": ul, "units": re.sub(r"^(Units?|GMUs?) ", "", area) if area and not area.startswith(("Premium", "Statewide")) else "",
                 "weapon": f"{wl} · {bag_label(spc, r['bag'])}", "wtype": wtype, "seasons": seasons, "notes": notes, "map": "",
                 "fee": r["fee"]}
            # The booklet's area as written, shown under the hunt when it says more than the unit.
            if h["units"]:
                h["place"] = re.sub(r"^(?:Units?|GMUs?) ", "Units " if re.match(r"^(?:Units?|GMUs?) \S+\s*(?:,|&|and\b|/)", area) else "Unit ", area)
            if spc == "BHS":
                h["areas"] = areas
                h["units"] = ""
            old = link.get(r["code"])
            if old is None:
                h["notes"].append(["New for 2027", "No matching hunt in the 2026 draw (new, split or changed under 2027's new hunt codes),"
                                   " so there are no earlier draws and no estimate."])
                L27 = alloc(lic or 0, res_only)
                h.update({"quota": {p: [0, 0, 0] for p in "RNO"}, "rows": {p: [] for p in "RNO"},
                          "next": {p: [L27[p], 0, L27[p]] for p in "RNO"}, "est": {p: [L27[p], None, "new"] for p in "RNO"},
                          "lic27": lic, "isNew": 1})
                hunts.append(h)
                continue
            h26 = odds[DRAW_YEAR][old]
            tbd = lic is None
            L = h26["lic"] if tbd else lic
            # A hunt residents-only in 2026 (no nonresident or outfitter licenses, NMDOW's WMA rule)
            # stays that way when the booklet's wording says so; otherwise the statute's split.
            L27 = alloc(L, res_only)
            rows, quota, ch = pool_data(h26)
            h.update({"code26": old, "lic26": h26["lic"], "lic27": lic, "quota": quota, "rows": rows, "ch": ch,
                      "next": {p: [L27[p], 0, L27[p]] for p in "RNO"}, "est": estimate(L27, L, h26)})
            if tbd:
                h["tbd"] = 1
                h["notes"].append(["Licenses TBD", f"Some of the 2027 hunt areas' licenses are to be posted by NMDOW by December 31, 2026;"
                                   f" until then the estimate uses 2026's {h26['lic']} licenses."])
            if not h26["byChoice"]:
                h["noChoice"] = 1
            o26 = pick26(b26, old, h26["lic"])
            if o26 and unit_nums(unit_key(r["area"], r["weapon"])[0]) != unit_nums(unit_key(o26["area"] if unit_key(o26["area"])[0] else h26["desc"])[0]):
                h["notes"].append(["Area changed", f"In 2026 this hunt ({old}) was \"{h26['desc'] or o26['area']}\"; the 2026 results are for that area."])
            hist = {}
            for y, c in chain(old, odds).items():
                e = odds[y][c]
                prow, pq, pch = pool_data(e)
                hist[str(y)] = {**{p: v for p, v in prow.items() if v}, "q": pq, "ch": pch, "no": c, "lic": e["lic"]}
                if not e["byChoice"]:
                    hist[str(y)]["noChoice"] = 1
            if hist:
                h["hist"] = hist
            # Harvest: the 2025 hunt (same old code), the row whose licenses match the 2025 draw.
            c25 = (h.get("hist") or {}).get(str(HARVEST_YEAR), {}).get("no")
            hv = harvest.get(c25) if c25 else None
            if hv:
                lic25 = odds[HARVEST_YEAR][c25]["lic"]
                x = next((v for v in hv if v[0] == lic25), hv[0])
                h["harvest"] = [x[0], x[1], x[2], x[3]]
                if c25 != old:
                    h["harvestNo"] = c25
            hunts.append(h)
        hunts.sort(key=lambda h: (natkey(h["unit"]), h["code"]))
        sp = {"key": key, "label": label, "short": short, "icon": icon, "system": "bonus", "rand": "flat",
              "pools": ["R", "N", "O"], "noPts": ["R", "N", "O"], "hunts": hunts, "harvestYear": HARVEST_YEAR,
              "harvestSource": HARVEST_PAGE if any(h.get("harvest") for h in hunts) else ""}
        species.append(sp)
        n_new = sum(1 for h in hunts if h.get("isNew"))
        print(f"  {short}: {len(hunts)} hunts, {len(hunts) - n_new} linked to 2026, {n_new} new,"
              f" {sum(1 for h in hunts if h.get('harvest'))} with harvest, {sum(1 for h in hunts if len(h.get('hist', {})) == 4)} with all 4 earlier years")
    state = {
        "state": "NM", "name": "New Mexico", "drawYear": DRAW_YEAR, "nextYear": NEXT_YEAR, "nextTags": True,
        "harvestYear": HARVEST_YEAR, "pools": [["R", "Resident"], ["N", "Nonres"], ["O", "Outfitter"]],
        # A random draw with no points (like Idaho), with a 2027 estimate per pool (st.est).
        "noProj": True, "noPoints": True, "est": True, "backtest": bt,
        "sources": {"odds": DRAW_PAGE, "harvest": HARVEST_PAGE,
                    "tags": f"{SITE}/download/2027-2028-new-mexico-hunting-rules-and-info/?wpdmdl=57416"},
        "species": species,
    }
    out = ROOT / "data" / "draw-odds" / f"nm-{DRAW_YEAR}.json"
    out.write_text(json.dumps(state, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"  wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")
    return state


def natkey(s):
    return re.sub(r"\d+", lambda m: m.group().zfill(4), s.lower())


if __name__ == "__main__":
    if "--assemble" in sys.argv:
        assemble()
        sys.path.insert(0, str(TOOL))
        import build_utah as U
        U.build_preview("NM")
    else:
        download(refresh="--refresh" in sys.argv)
        parse_all(refresh="--refresh" in sys.argv or "--reparse" in sys.argv)
