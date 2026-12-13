"""
Colorado data for the Draw Odds pages (stage 1: download and parse).

Colorado Parks and Wildlife publishes, per species and year, a "Draw Recap" PDF (every
hunt code: quota, how many residents/nonresidents/youth/landowners drew, and the
applicants and successful draws at every preference point level for choices 1-4) and a
"Drawn Out At" report. The species statistics pages link them on CPW's file host
(cpw.widen.net). Valid units per hunt code come from CPW's Chapter W-2 regulation.

The PDFs are large (the 2026 elk recap is 1,282 pages / 29 MB), so they are kept OUTSIDE
the repo, in the owner's OneDrive (PDF_DIR). The repo keeps only the parsed tables:
    data/draw-odds/raw/colorado_<species>_<year>_recap.json
    data/draw-odds/raw/colorado_<species>_<year>_drawnout.json   (2024: the only record)
    data/draw-odds/raw/colorado_w2_units_<year>.json
    data/draw-odds/raw/colorado_sources.json                      (where each file came from)

Run:
    python -P tools/draw-odds/build_colorado.py            # download what's missing, parse what's new
    python -P tools/draw-odds/build_colorado.py --reparse  # re-parse every PDF (after a parser change)
Parsing takes ~3 minutes per large recap; parsed JSON is cached, so reruns are quick.
See tools/draw-odds/CLAUDE.md.
"""
import argparse, json, re, sys, urllib.request
from pathlib import Path

TOOL = Path(__file__).resolve().parent
ROOT = TOOL.parent.parent
RAW = ROOT / "data" / "draw-odds" / "raw"
PDF_DIR = Path(r"C:\Users\hayden.j\OneDrive\Documents\Hunting\DrawOddsData\colorado")

STATS = "https://cpw.state.co.us/hunting/big-game/{slug}/statistics"
# page slug -> [(species key, test on the link's file name)]
PAGES = {
    "elk": [("elk", lambda n: True)],
    "deer": [("deer", lambda n: True)],
    "pronghorn": [("pronghorn", lambda n: True)],
    "moose": [("moose", lambda n: True)],
    "bear": [("bear", lambda n: True)],
    "mountain-goat": [("goat", lambda n: True)],
    "bighorn-sheep": [("desert-bighorn", lambda n: "deser" in n),
                      ("rocky-bighorn", lambda n: "deser" not in n)],
}
YEARS = range(2022, 2027)          # rolling 5 draws, like Utah
W2_URL = "https://cpw.state.co.us/sites/default/files/dam/ykldhjuxtt/chw02-as-approved-may-2026.pdf"
W2_YEAR = 2026
UA = {"User-Agent": "Mozilla/5.0 (draw-odds builder)"}


def get(url, tries=4):
    """Fetch with retries: CPW's file host occasionally drops a request or a DNS lookup."""
    import time
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"  ! {e}; retrying in {10 * (i + 1)} s", file=sys.stderr)
            time.sleep(10 * (i + 1))


def link_year(name):
    m = re.search(r"(20\d\d)", name)
    if m:
        return int(m.group(1))
    m = re.search(r"-(\d\d)_\d{8}", name)      # postdrawrecapreport_elk-26_05142026_1426
    return 2000 + int(m.group(1)) if m else None


def discover():
    """{(species, year, kind): share_url} from CPW's statistics pages (kind: recap | drawnout)."""
    found = {}
    for slug, variants in PAGES.items():
        html = get(STATS.format(slug=slug)).decode("utf-8", "ignore")
        for url, name in re.findall(r'href="(https://cpw\.widen\.net/s/[a-z0-9]+/([^"]+))"', html):
            n = name.lower()
            if "secondary" in n:
                continue
            # 2024's recaps are named "2024-primary-elk-post-draw-report" (no "recap").
            kind = ("drawnout" if ("drawnout" in n or "drawn-out" in n)
                    else "recap" if ("recap" in n or "post-draw-report" in n) else None)
            year = link_year(n)
            if not kind or year not in YEARS:
                continue
            for key, test in variants:
                if test(n):
                    found.setdefault((key, year, kind), url)
    return found


def download_share(share_url, dest):
    """cpw.widen.net share page -> the original PDF."""
    page = get(share_url).decode("utf-8", "ignore")
    m = re.search(r'"(/content/[a-z0-9]+/original/[^"]+?download=true)"', page)
    if not m:
        raise RuntimeError(f"no download link on {share_url}")
    body = get("https://cpw.widen.net" + m.group(1).replace("&amp;", "&"))
    if not body.startswith(b"%PDF"):
        raise RuntimeError(f"{share_url} did not return a PDF")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(body)


# --------------------------------------------------------------------------- recap
CODE = re.compile(r"^([A-Z]{2}[A-Z0-9]{3}[A-Z]\d[A-Z])$")   # goat/sheep units are letters: GEG01O1A
# What starts a new hunt page. Broader than CODE so the preference-point-only code at the
# end of each recap ("EP99999P", statewide point-only applications) starts its own entry;
# before 2026-11-27 it didn't, and its statewide table was merged into the file's last hunt.
START = re.compile(r"^[A-Z]{2}[A-Z0-9]{5}[A-Z]$")
TOK = r"(?:\d+|-)"
ROW = re.compile(rf"^(?:1 )?(\d+) ({TOK}) ({TOK}) ({TOK}) ({TOK}) ({TOK}) ({TOK}) (?:1 )?(\d+) ({TOK}) ({TOK}) ({TOK}) ({TOK}) ({TOK}) ({TOK})$")
# Moose, Rocky Mountain bighorn and goat: two key columns, preference points (0-3) and
# weighted points. Row key "3w24" = 3 preference points, 24 weighted.
ROW_W = re.compile(rf"^(?:1 )?(\d+) (\d+) ({TOK}) ({TOK}) ({TOK}) ({TOK}) ({TOK}) ({TOK}) (?:1 )?(\d+) (\d+) ({TOK}) ({TOK}) ({TOK}) ({TOK}) ({TOK}) ({TOK})$")
TOT = re.compile(rf"^Total Choice (\d) ((?:{TOK} ){{5}}{TOK}) Total Choice \1 ((?:{TOK} ){{5}}{TOK})$")
EIGHT = re.compile(r"(?:^| )(\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)$")   # 2022 has labels before the numbers
HEADER = re.compile(r"(?i)^(colorado parks and wildlife|.*post draw report|\d+/\d+/\d{4} |page \d+ of )")
_n = lambda x: 0 if x == "-" else int(x)


WEIGHTED = {"moose", "goat", "rocky-bighorn"}   # preference + weighted points (two key columns)


def parse_recap(path, weighted=False):
    """{code: {quota, drawn, hybrid, nrcap, rows, choice}} from a CPW Draw Recap PDF.
      drawn  post-draw # drawn: [total, balance, adult R, adult N, youth R, youth N, LPP unres, LPP res]
      hybrid [max %, licenses drawn in the hybrid draw]   nrcap [nonresident cap %, nonresidents drawn]
      rows   {pts: [apps aR, aN, yR, yN, drew aR, aN, yR, yN]} for first choice
      choice {1-4: {"apps": [aR, aN, yR, yN], "drew": [...]}}
    Checked: every hunt's rows add up to CPW's own Total Choice 1 line (verify_recap)."""
    import pdfplumber
    hunts, cur, in_table = {}, None, False
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            lines = [l.strip() for l in (page.extract_text() or "").splitlines()]
            body = [l for l in lines if not HEADER.match(l)]
            # A hunt starts with its code on the first line. Older recaps (2022) also have
            # combined hunts: several codes sharing one quota and one table, listed together
            # ("EF003O2R EF003O3R"). Those are keyed "EF003O2R+EF003O3R" with "shared".
            first = body[0].split() if body else []
            if first and all(START.match(c) for c in first):
                cur = {"quota": None, "drawn": None, "hybrid": None, "nrcap": None, "rows": {}, "choice": {}}
                if len(first) > 1:
                    cur["shared"] = first
                hunts["+".join(first)] = cur
                in_table = False
                quota_from = None
            if cur is None:
                continue
            for i, l in enumerate(body):
                # Total quota: the first line after the "Total Quota ..." header that starts
                # with a number (2026: two lines down; 2022: the next line).
                if cur["quota"] is None and l.startswith("Total Quota"):
                    quota_from = i
                if cur["quota"] is None and quota_from is not None and i > quota_from:
                    m = re.match(r"^(\d+) ", l)
                    if m:
                        cur["quota"] = int(m.group(1))
                m = re.search(r"Hybrid Draw \(up to\) (\d+)% (\d+)", l)
                if m and cur["hybrid"] is None:
                    cur["hybrid"] = [int(m.group(1)), int(m.group(2))]
                m = re.search(r"NonResident Cap \(up to\) (\d+)% (\d+)", l)
                if m and cur["nrcap"] is None:
                    cur["nrcap"] = [int(m.group(1)), int(m.group(2))]
                if cur["drawn"] is None and "Hybrid Draw" in l:
                    for j in range(i, min(i + 5, len(body))):   # same line on goat/sheep/moose pages
                        m = EIGHT.search(body[j])
                        if m:
                            cur["drawn"] = [int(x) for x in m.groups()]
                            break
                # Table header. On weighted-point species it comes out scrambled
                # ("Choice Pre P fe o r in e t n s ce W P e o ig ..."), so key on its ends.
                if l.startswith("Choice ") and "Res NonRes" in l:
                    in_table = True
                    continue
                # A weighted row for 1 preference point ("1 0 5 3 ...") also fits the
                # one-column pattern with a choice label, so the species decides which.
                m = (ROW_W if weighted else ROW).match(l)
                if in_table and m:
                    g = [_n(x) for x in m.groups()]
                    if weighted:
                        cur["rows"][f"{g[0]}w{g[1]}"] = g[2:6] + g[10:14]
                    else:
                        cur["rows"][g[0]] = g[1:5] + g[8:12]
                    continue
                m = TOT.match(l)
                if m:
                    a = [_n(x) for x in m.group(2).split()]
                    b = [_n(x) for x in m.group(3).split()]
                    cur["choice"][int(m.group(1))] = {"apps": a[:4], "drew": b[:4]}
                    in_table = False
    return hunts


def verify_recap(hunts, quirks=None):
    """Hunts whose point rows don't add up to CPW's own Total Choice 1 line.
    A known CPW quirk is listed separately in `quirks` instead: on the once-in-a-lifetime
    species CPW's total counts 1-6 more APPLICANTS than its point rows show (checked by
    hand on SMS06O1A 2026: rows add to 28, total says 29), while the "drew" columns always
    match. That doesn't affect who drew, so it isn't treated as a parse error."""
    bad = []
    for code, h in hunts.items():
        c = h["choice"].get(1) or h["choice"].get("1")   # int keys when fresh, str after JSON
        s = [sum(r[i] for r in h["rows"].values()) for i in range(8)]
        if not c:
            bad.append(code); continue
        if s == c["apps"] + c["drew"]:
            continue
        extra_apps = [t - r for t, r in zip(c["apps"], s[:4])]
        if s[4:] == c["drew"] and all(0 <= x <= 6 for x in extra_apps):
            if quirks is not None:
                quirks.append(code)
            continue
        bad.append(code)
    # Adult licenses drawn (post-draw box) must equal the 1st-4th choice draws; a hunt where
    # they differ has had another code's table merged into it.
    for code, h in hunts.items():
        ch, d = h["choice"], h.get("drawn")
        if not d or code in bad:
            continue
        drew = [sum(((ch.get(k) or ch.get(str(k))) or {"drew": [0] * 4})["drew"][i] for k in (1, 2, 3, 4)) for i in (0, 1)]
        if drew != d[2:4]:
            bad.append(code)
    return bad


def parse_cutoffs(path):
    """{code: [adult resident label, adult nonresident label]} from a Draw Recap PDF's "Drawn
    Out At" box, e.g. ["25 Pref Points", "26 Pref Points"], "Choice 2", "None Drawn", "No Apps".
    That's CPW's own preference cut-off; on hybrid hunts the draws below it are the hybrid draw's
    (2026-12-04: 11 hunts where the 90% rule missed it). The box's text comes out of order, so
    this reads it as a table: under the "Drawn Out At ... Res NonRes ..." header row, the next
    row holds adult Res and NonRes in the columns of its first "Res" and "NonRes" (column 1-2
    in 2026, 3-4 in 2022-2025)."""
    import pdfplumber
    out = {}
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if "Drawn Out At" not in text:
                continue
            body = [l.strip() for l in text.splitlines() if not HEADER.match(l.strip())]
            first = body[0].split() if body else []
            if not first or not all(START.match(c) for c in first):
                continue
            rows = [[re.sub(r"\s+", " ", c or "").strip() for c in r] for t in page.extract_tables() for r in t]
            for i, r in enumerate(rows[:-1]):
                if r and "Drawn Out At" in r[0] and "Res" in r:
                    j = r.index("Res")
                    if len(rows[i + 1]) > j + 1:
                        for code in first:
                            out[code] = rows[i + 1][j:j + 2]
                    break
    return out


def cutoff_points(label):
    """"25 Pref Points" -> 25; anything else (Choice 2, Leftover, None Drawn, No Apps) -> None."""
    m = re.match(r"(\d+) Pref Points$", label or "")
    return int(m.group(1)) if m else None


def cutoff_kind(label):
    """What CPW's "Drawn Out At" label says for one residency: ("pts", n) a point cut-off;
    ("left",) licenses reached 2nd+ choices or were left over ("Choice N", "Leftover"), so every
    1st choice could draw; ("none",) nobody drew by points ("None Drawn"); None: no applicants
    or no label."""
    n = cutoff_points(label)
    if n is not None:
        return ("pts", n)
    if re.match(r"(Choice \d+|Leftover)$", label or ""):
        return ("left",)
    if label == "None Drawn":
        return ("none",)
    return None


# --------------------------------------------------------------------------- drawn out
DO_CODE = re.compile(r"\b([A-Z]{2}[A-Z0-9]{3}[A-Z]\d[A-Z])\b")


def parse_drawnout(path):
    """{code: {"R": [label, k, n], "N": [...]}} from a "Drawn Out At" report (adults).
    2024 has no recap for most species, so this is that year's only record. Via
    pdfplumber's tables: a "Drawn Out At" row (code, list, label, Res, NonRes, youth...,
    e.g. "4 Pref\\nPoints", "Choice 2", "Leftover", "None\\nDrawn", "No Apps") followed by a
    "# Drawn at Final Level" row ("369 of\\n415"). k of n drew at that final level."""
    import pdfplumber
    out, cur = {}, None
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for t in page.extract_tables():
                for row in t:
                    cells = [re.sub(r"\s+", " ", c or "").strip() for c in row]
                    if len(cells) < 5:
                        continue
                    if DO_CODE.fullmatch(cells[0] or "") and cells[2] == "Drawn Out At":
                        cur = cells[0]
                        out[cur] = {"R": [cells[3], None, None], "N": [cells[4], None, None]}
                    elif cur and cells[2].startswith("# Drawn at Final Level"):
                        for res, c in (("R", cells[3]), ("N", cells[4])):
                            m = re.match(r"(\d+) of (\d+)", c)
                            if m:
                                out[cur][res][1:] = [int(m.group(1)), int(m.group(2))]
                        cur = None
    return out


def drawnout_record(v):
    """[label, k, n] -> {"guar": points, "split": [pts, n, k] or None} the way the page reads a
    year (guaranteed = the level above a partly drawn final level), or None if nothing drew."""
    label, k, n = v
    m = re.match(r"(\d+) Pref Points$", label or "")
    if m:
        x = int(m.group(1))
        if k is not None and n and k < n:
            return {"guar": x + 1, "split": [x, n, k]}
        return {"guar": x, "split": None}
    if (label or "").startswith(("Choice", "Leftover")):
        return {"guar": 0, "split": None}          # every first choice drew
    return None


# --------------------------------------------------------------------------- W-2 units
W2_CODE = re.compile(r"\b([DEAMBSG][MEF][A-Z0-9]{3}[A-Z]\d[ARMX])\b")


def parse_w2_units(path):
    """{code: "41, 42, 52, 411, 421, 521"} from CPW Chapter W-2 via pdfplumber's tables.
    The unit cell is merged over a group of code rows (None below the first row, '' at
    the top of a continued page), so the last unit text carries down. Ranching for
    Wildlife codes aren't in W-2.
    Some groups are missing a border in the PDF (deer 62 and 70, elk 61), so pdfplumber
    gives those rows no unit cell at all and the label sits in a span no cell covers; the
    previous group's units used to carry onto them. A row with no cell that lies below the
    last unit cell reads the unit column's text over that uncovered span instead."""
    import pdfplumber
    unit_text = re.compile(r"^\s*(\d|Public|All |Statewide|That portion|Those portions)")
    clean = lambda u: re.sub(r"\s+", " ", u).replace(",,", ",").strip()
    out, carry = {}, ""
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for tb in page.find_tables():
                t = tb.extract()
                if not t:
                    continue
                hdr = [((c or "").replace("\n", " ")) for c in t[0]]
                ucol = next((i for i, c in enumerate(hdr) if c.lower().startswith("unit")), 0 if len(t[0]) >= 3 else None)
                if ucol is None:
                    continue
                xs = [r.cells[ucol] for r in tb.rows if ucol < len(r.cells) and r.cells[ucol]]
                x0, x1 = (min(c[0] for c in xs), max(c[2] for c in xs)) if xs else (None, None)
                tops = [r.bbox[1] for r in tb.rows] + [tb.bbox[3]]
                cell_bottom = None          # bottom of the last unit cell seen in this table
                for i, (row, prow) in enumerate(zip(t, tb.rows)):
                    cells = [(c or "") for c in row]
                    codes = [m.group(1) for c in cells for m in W2_CODE.finditer(c)]
                    box = prow.cells[ucol] if ucol < len(prow.cells) else None
                    u = row[ucol] if ucol < len(row) else None
                    if box:
                        cell_bottom = box[3]
                    elif codes and x0 is not None and cell_bottom is not None and prow.bbox[1] >= cell_bottom - 1:
                        # Uncovered span: from here down to the next row that has a unit cell.
                        j = next((k for k in range(i + 1, len(tb.rows)) if ucol < len(tb.rows[k].cells) and tb.rows[k].cells[ucol]), len(tb.rows))
                        u = page.crop((x0, prow.bbox[1], x1, tops[j])).extract_text() or ""
                        cell_bottom = tops[j]
                    if u and u.strip() and not W2_CODE.search(u) and unit_text.match(u):
                        carry = clean(u)
                    for c in codes:
                        if carry:
                            out[c] = carry
    return out


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reparse", action="store_true")
    ap.add_argument("--only", help="species key to limit to (e.g. elk)")
    ap.add_argument("--year", type=int, help="draw year to limit to (e.g. 2022)")
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    src_path = RAW / "colorado_sources.json"
    sources = json.loads(src_path.read_text(encoding="utf-8")) if src_path.exists() else {}

    found = discover()
    print(f"  CPW links found: {len(found)}")
    for (key, year, kind), url in sorted(found.items()):
        if (a.only and key != a.only) or (a.year and year != a.year):
            continue
        if kind == "drawnout" and (key, year, "recap") in found:
            continue   # the recap already has everything the drawn-out report does
        pdf = PDF_DIR / f"{key}_{year}_{kind}.pdf"
        out = RAW / f"colorado_{key}_{year}_{kind}.json"
        if not pdf.exists():
            print(f"  downloading {key} {year} {kind} ...")
            download_share(url, pdf)
        sources[f"{key}_{year}_{kind}"] = url
        # CPW's "Drawn Out At" cut-offs (preference species): a separate pass and cache, since
        # the recap tables are parsed from text and this box only reads right as a table.
        cut = RAW / f"colorado_{key}_{year}_cutoff.json"
        if kind == "recap" and key not in WEIGHTED and key != "desert-bighorn" and (a.reparse or not cut.exists()):
            data = parse_cutoffs(pdf)
            cut.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
            print(f"  parsed {key} {year} cut-offs: {len(data)} hunt codes")
        if out.exists() and not a.reparse:
            continue
        if kind == "recap":
            data = parse_recap(pdf, weighted=key in WEIGHTED)
            quirks = []
            bad = verify_recap(data, quirks)
            print(f"  parsed {key} {year} recap: {len(data)} hunt codes, {len(bad)} not matching CPW's totals {bad[:5]}"
                  + (f" ({len(quirks)} with CPW's extra-applicant quirk)" if quirks else ""))
        else:
            data = parse_drawnout(pdf)
            print(f"  parsed {key} {year} drawn-out: {len(data)} hunt codes")
        out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")

    w2_pdf = PDF_DIR / f"w2_{W2_YEAR}.pdf"
    w2_out = RAW / f"colorado_w2_units_{W2_YEAR}.json"
    if not w2_pdf.exists():
        w2_pdf.parent.mkdir(parents=True, exist_ok=True)
        w2_pdf.write_bytes(get(W2_URL))
    sources[f"w2_{W2_YEAR}"] = W2_URL
    if not w2_out.exists() or a.reparse:
        units = parse_w2_units(w2_pdf)
        w2_out.write_text(json.dumps(units, separators=(",", ":")), encoding="utf-8")
        print(f"  parsed W-2 units: {len(units)} hunt codes")
    src_path.write_text(json.dumps(sources, indent=1, sort_keys=True), encoding="utf-8")


# --------------------------------------------------------------------------- season dates
# 2026 dates per hunt code, from CPW's 2026 big game brochure and the 2026 sheep and goat
# brochure (state library copies, kept in PDF_DIR). Two kinds:
#  - row dates: "Oct. 14–18 Cow E-F-018-O1-R B", or with a license count on sheep/goat
#    "Sept. 8–22 3 Ram S-M-S03-O1-R";
#  - table dates: a title like "Archery — Limited Licenses — Season Dates: Sept. 2–30"
#    covering codes on that page without a date of their own.
# Codes the brochures don't date readably get the most common dates of their species,
# season and method (e.g. elk 1st rifle Oct. 14–18), marked "standard" on the page.
BROCHURES = {
    "biggame_brochure_2026.pdf": "https://spl.cde.state.co.us/artemis/nrserials/nr1431internet/nr14312026internet.pdf",
    "sheepgoat_brochure_2026.pdf": "https://spl.cde.state.co.us/artemis/nrserials/nr1430internet/nr14302026internet.pdf",
}
_MON = r"(?:Jan|Feb|March|Mar|April|Apr|May|June|July|Aug|Sept|Oct|Nov|Dec)\.?"
_DATE = rf"{_MON} \d{{1,2}}\s?[–-]\s?(?:{_MON} )?\d{{1,2}}"
# "Early Buck", "Late Buck", "Early Either": wilderness early rifle, private-land late (2026-12-05).
_SEX = r"(?:New\s+)?(?:\d+\s+)?(?:(?:Early|Late)\s+)?(?:Either|Bull|Cow|Buck|Doe|Antlered|Antlerless|Ram|Ewe|Billy|Nanny|Male|Female|Either-sex|Any)?"
_ROWD = re.compile(rf"({_DATE})\s+{_SEX}\s*\+?\s*([A-Z]-[A-Z]-[A-Z0-9]{{3}}-[A-Z]\d-[A-Z])")
# Moose "season choice" (X) rows print three windows: archery, muzzleloader, rifle.
_ROW3 = re.compile(rf"({_DATE})\s+({_DATE})\s+({_DATE})\s+{_SEX}\s*([A-Z]-[A-Z]-[A-Z0-9]{{3}}-[A-Z]\d-X)")
_DATES = re.compile(_DATE)
# Bear 5th-season rows print 3-4 windows before the code (see parse_brochure_dates).
_ROWN = re.compile(rf"((?:{_DATE}\s+){{3,4}}){_SEX}\s*\+?\s*([A-Z]-[A-Z]-[A-Z0-9]{{3}}-[A-Z]\d-[A-Z])")
_BCODE = re.compile(r"\b([A-Z]-[A-Z]-[A-Z0-9]{3}-[A-Z]\d-[A-Z])\b")
_TITLE = re.compile(rf"(?i)(Archery|Muzzleloader|Rifle)[^:]{{0,80}}?Season Dates?:\s*({_DATE})")
_TITLE_METHOD = {"archery": "A", "muzzleloader": "M", "rifle": "R"}
_MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}


def _iso(text, year):
    m = re.match(rf"({_MON}) (\d+)\s?[–-]\s?(?:({_MON}) )?(\d+)", text)
    if not m:
        return None
    m1, d1 = _MONTHS[m.group(1)[:3]], int(m.group(2))
    m2, d2 = (_MONTHS[m.group(3)[:3]] if m.group(3) else m1), int(m.group(4))
    # The license year's seasons run from August into the next winter: a January-March opener
    # is next year's (late elk EM020L2R, RFW cow and sheep hunts: Jan. 2027, not Jan. 2026).
    y1 = year + 1 if m1 <= 3 else year
    return [f"{y1}-{m1:02d}-{d1:02d}", f"{y1 + 1 if m2 < m1 else y1}-{m2:02d}-{d2:02d}"]


def parse_brochure_dates(path, year):
    """{code: [start, end]} (ISO dates) from one brochure PDF. Moose season-choice codes get
    [[archery start, end], [muzzleloader ...], [rifle ...]] instead (brochure p. 71)."""
    import pdfplumber
    out = {}
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            flat = " ".join((pg.extract_text() or "").split())
            for m in _ROW3.finditer(flat):
                out.setdefault(m.group(4).replace("-", ""), [_iso(m.group(i), year) for i in (1, 2, 3)])
            for m in _ROWD.finditer(flat):
                out.setdefault(m.group(2).replace("-", ""), _iso(m.group(1), year))
            # A table title's dates cover that table's codes only: same weapon as the title
            # ("Archery — Limited Licenses — Season Dates: Sept. 2–30" doesn't date a
            # muzzleloader code printed elsewhere on the page). No weapon in the title: none.
            tm = _TITLE.search(flat)
            if tm and tm.group(1):
                d, meth = _iso(tm.group(2), year), _TITLE_METHOD[tm.group(1).lower()]
                for m in _BCODE.finditer(flat):
                    c = m.group(1).replace("-", "")
                    if c[7] == meth:
                        out.setdefault(c, d)
    # Second pass over pdfium's text, which reads three layouts pdfplumber scrambles (stacked
    # dates interleave letter by letter, rotated ranch names). Checked by hand 2026-12-02:
    #  - 3-4 windows before a code: bear 5th-season rows "Oct. 14–18 Oct. 24–Nov. 1 Nov. 7–15
    #    Nov. 18–22 B-E-001-O5-R" (pdfplumber kept only one window). These replace pdfplumber's.
    #  - plain rows pdfplumber missed: goat "Weekdays only" units (G7, G10, G16), Ranching for
    #    Wildlife ranches ("Burns Hole Ranch 25, 26, 35 Oct. 13–21 Either E-E-025-W1-R A").
    # Not read: Ranching for Wildlife second windows ("Sept. 23–27 Buck D-M-006-W1-R A Nov. 16–20").
    # pdfium's order in those tables isn't reliable enough to tell whose window a date is (tried
    # 2026-12-02: it produced windows like Dec. 12 - Dec. 1), so RFW hunts show the first window.
    import pypdfium2
    doc = pypdfium2.PdfDocument(str(path))
    try:
        for i in range(len(doc)):
            flat = " ".join(doc[i].get_textpage().get_text_range().split())
            for m in _ROWN.finditer(flat):
                # Only a run of its own: plains deer "X" tables stack six dates in two columns,
                # and the last four of those aren't one code's windows.
                if re.search(rf"{_DATE},?\s*$", flat[:m.start()]):
                    continue
                ws = [_iso(d, year) for d in _DATES.findall(m.group(1))]
                if all(w and w[0] <= w[1] for w in ws):
                    out[m.group(2).replace("-", "")] = ws
            for m in _ROWD.finditer(flat):
                d = _iso(m.group(1), year)
                if d and d[0] <= d[1]:
                    out.setdefault(m.group(2).replace("-", ""), d)
    finally:
        doc.close()
    return out


def season_dates(year=2026):
    """All brochure dates, cached as data/draw-odds/raw/colorado_dates_<year>.json."""
    cache = RAW / f"colorado_dates_{year}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    out = {}
    for name, url in BROCHURES.items():
        pdf = PDF_DIR / name
        if not pdf.exists():
            pdf.write_bytes(get(url))
        for k, v in parse_brochure_dates(pdf, year).items():
            out.setdefault(k, v)
    cache.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    return out


def parse_sg_units(path):
    """{code: "S12, S78"} for the sheep and goat hunts valid in more than one unit, from the
    sheep and goat brochure (they aren't in W-2). The brochure is two-column text, so this
    works from word positions: a code takes the nearest unit list ("S12, S78") to its left,
    within 40 pt vertically, that contains the code's own unit. Codes with no list are
    valid only in their own unit. 2026: 16 codes, checked by hand against the brochure
    (S-M-S80-O1-R sits beside S23's "S23, S27" label but has its own "S80")."""
    import pdfplumber
    out = {}
    unit = re.compile(r"^■?([SG]\d{1,2}),?$")
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            words = pg.extract_words()
            lists = []            # (x0, top, [units]) for runs like "S12," "S78" on one line
            i = 0
            while i < len(words):
                w = words[i]
                if unit.match(w["text"]) and w["text"].endswith(","):
                    run, j = [unit.match(w["text"]).group(1)], i + 1
                    while j < len(words) and abs(words[j]["top"] - w["top"]) < 2:
                        if words[j]["text"] == "New":      # "S59, New S67": a newly added unit
                            j += 1
                            continue
                        if not unit.match(words[j]["text"]):
                            break
                        run.append(unit.match(words[j]["text"]).group(1))
                        if not words[j]["text"].endswith(","):
                            break
                        j += 1
                    if len(run) > 1:
                        lists.append((w["x0"], w["top"], run))
                    i = j + 1
                    continue
                i += 1
            for w in words:
                m = re.fullmatch(r"([SG])-[MEF]-([SG]\d{2})-[A-Z]\d-[ARMX]", w["text"])
                if not m:
                    continue
                own = m.group(2)[0] + str(int(m.group(2)[1:]))       # S01 -> S1, as printed
                near = [(abs(t - w["top"]), us) for x, t, us in lists
                        if own in us and x < w["x0"] and w["x0"] - x < 320 and abs(t - w["top"]) <= 40]
                if near:
                    out[w["text"].replace("-", "")] = ", ".join(min(near)[1])
    return out


def sg_units(year=2026):
    """Sheep/goat multi-unit lists, cached as raw/colorado_sg_units_<year>.json."""
    cache = RAW / f"colorado_sg_units_{year}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    out = parse_sg_units(PDF_DIR / "sheepgoat_brochure_2026.pdf")
    cache.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    return out


def standard_dates(hunts, dates, agree=0.8, min_dated=3):
    """{(species letter, season, method): most common [start, end]} from the dated codes, only
    where those dates mostly agree (>= 80% of >= 3 dated codes). Checked 2026: the regular
    seasons agree 85-100% (elk rifle, deer 2nd-4th rifle, archery, muzzleloader); Ranching for
    Wildlife, sheep, goat and some private-land seasons vary by hunt, so they get no guess."""
    import collections
    by = collections.defaultdict(collections.Counter)
    for c in hunts:
        if dates.get(c):
            by[(c[0], c[5:7], c[7])][json.dumps(dates[c])] += 1
    out = {}
    for k, v in by.items():
        top, n = v.most_common(1)[0]
        if sum(v.values()) >= min_dated and n / sum(v.values()) >= agree:
            out[k] = json.loads(top)
    return out


# --------------------------------------------------------------------------- harvest
# CPW's harvest reports are a hunter survey reported by game management unit and season,
# not by hunt code (unlike Utah's). The newest posted is 2023. Each hunt gets the harvest
# and hunters of its season's table summed over its valid units: antlered harvest for
# antlered hunts, total harvest for either-sex. All license types in those units and that
# season are mixed in, so it's an approximation, said so on the page. CPW withholds tiny
# samples ("su5m"); those units are skipped. Bear's report has no hunter counts, so bear
# gets no success rate.
HARVEST_YEAR = 2023
HARVEST_NAMES = {   # species key -> (statistics page slug, link name on it)
    "elk": ("elk", "2023-statewide-elk-hunting-harvest-estimates"),
    "deer": ("deer", "2023statewidedeerhuntingharvestestimates"),
    "pronghorn": ("pronghorn", "2023-statewide-pronghorn-harvest-estimates"),
    "moose": ("moose", "2023-statewide-moose-hunting-estimated-harvest-statistics"),
    "rocky-bighorn": ("bighorn-sheep", "2023-statewide-rocky-mountain-bighorn-sheep-hunting-harvest"),
    "desert-bighorn": ("bighorn-sheep", "2023-statewide-desert-bighorn-sheep-harvest"),
    "goat": ("mountain-goat", "2023-statewide-mountain-goat-hunting-harvest"),
}
_HROW = re.compile(r"^([0-9]{1,3}|[SG]\d{2})\s+((?:[\d,.]+|su\S*)(?:\s+(?:[\d,.]+|su\S*|#DIV/0!))+)$")


def parse_harvest_report(path):
    """{table title: {unit: [numbers or None]}}; the title is each page's first line.
    Some tables (deer percent-success) put a row number before the unit ("33 22 12 14 87 0
    0 0" = row 33, unit 22): a row with one value more than its table's usual count is
    read that way."""
    import pdfplumber, collections
    raw = collections.defaultdict(list)
    with pdfplumber.open(path) as pdf:
        for pg in pdf.pages:
            lines = [l.strip() for l in (pg.extract_text() or "").splitlines() if l.strip()]
            if not lines:
                continue
            title = re.sub(r"^20\d\d\s+", "", lines[0])
            for l in lines[1:]:
                m = _HROW.match(l)
                if m:
                    raw[title].append((m.group(1), m.group(2).split()))
    num = lambda v: None if (v.startswith("su") or "DIV" in v) else float(v.replace(",", ""))
    norm = lambda u: u.lstrip("0") if u[0].isdigit() else u
    out = {}
    for title, rows in raw.items():
        # Expected number columns: percent-success tables have 6 (antlered harvest, hunters,
        # %, antlerless ...); elk/deer/pronghorn recreation-days tables 7 (bulls, cows,
        # calves, total, hunters, %, days). Some pages number every row, so the most
        # common width can't be trusted there. Other species' tables: the most common.
        if "Percent Success for" in title:
            width = 6
        elif title.startswith(("Elk Harvest", "Deer Harvest", "Pronghorn Harvest")) and "Recreation Days" in title:
            width = 7
        else:
            width = collections.Counter(len(v) for _, v in rows).most_common(1)[0][0]
        t = out.setdefault(title, {})
        for first, vals in rows:
            if len(vals) == width + 1 and re.fullmatch(r"[0-9]{1,3}|[SG]\d{2}", vals[0]):
                first, vals = vals[0], vals[1:]          # leading row number
            if len(vals) == width:
                t[norm(first)] = [num(v) for v in vals]
    return out


def harvest_tables(key):
    cache = RAW / f"colorado_{key}_harvest_{HARVEST_YEAR}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    if key not in HARVEST_NAMES:
        return None
    slug, name = HARVEST_NAMES[key]
    html = get(STATS.format(slug=slug)).decode("utf-8", "ignore")
    m = re.search(r'href="(https://cpw\.widen\.net/s/[a-z0-9]+/' + re.escape(name) + r')"', html)
    if not m:
        print(f"  ! no {HARVEST_YEAR} harvest report link for {key}", file=sys.stderr)
        return None
    pdf = PDF_DIR / f"{key}_harvest_{HARVEST_YEAR}.pdf"
    if not pdf.exists():
        download_share(m.group(1), pdf)
    t = parse_harvest_report(pdf)
    cache.write_text(json.dumps({"url": m.group(1), "tables": t}, separators=(",", ":")), encoding="utf-8")
    return {"url": m.group(1), "tables": t}


_ORD_WORD = {"1": "First", "2": "Second", "3": "Third", "4": "Fourth"}
_ORD_NUM = {"1": "1st", "2": "2nd", "3": "3rd", "4": "4th"}


def harvest_source(code, tables):
    """(table title, harvest column, hunters column) for a hunt code, or None."""
    sp, sex, season, n, method = code[0], code[1], code[5], code[6], code[7]
    T = lambda s: next((t for t in tables if t.startswith(s)), None)
    # Bulls/Bucks Cows/Does Calves/Fawns Total Hunters ...: antlered = col 0, total = col 3, hunters = col 4
    rec = lambda title: (title, 0 if sex == "M" else 3, 4) if title else None
    pct = lambda title: (title, 0, 1) if title else None            # Antlered Harvest, Antlered Hunters, ...
    if sp == "E":
        if season == "O" and method == "R":
            return rec(T(f"Elk Harvest, Hunters and Recreation Days for {_ORD_NUM.get(n, n)} Season Limited {'Antlered' if sex == 'M' else 'Either-sex'} Seasons"))
        if method == "A" or season == "V": return rec(T("Elk Harvest, Hunters and Recreation Days for All Archery Seasons"))
        if method == "M": return (pct if sex == "M" else rec)(T("Elk Harvest, Hunters and Percent Success for All Muzzleloader") if sex == "M" else T("Elk Harvest, Hunters and Recreation Days for All Muzzleloader"))
        if season == "E": return rec(T("Elk Harvest, Hunters and Recreation Days for Early Seasons"))
        if season == "L": return rec(T("Elk Harvest, Hunters and Recreation Days for All Late Seasons"))
        if season == "P": return rec(T("Elk Harvest, Hunters and Recreation Days for Private Land Only Seasons"))
        if season in "WJ": return rec(T("Elk Harvest, Hunters and Recreation Days for All Ranching for Wildlife"))
    if sp == "D":
        if season == "O" and method == "R":
            if sex == "M" and n in "234": return pct(T(f"Deer Harvest, Hunters and Percent Success for {_ORD_NUM[n]} Rifle Seasons"))
            if n in "234": return rec(T(f"Deer Harvest, Hunters and Recreation Days for {_ORD_NUM[n]} Rifle Seasons"))
            return rec(T("Deer Harvest, Hunters and Recreation Days for All Rifle Seasons"))
        if method == "A" or season == "V": return rec(T("Deer Harvest, Hunters and Recreation Days for All Archery Seasons"))
        if method == "M": return (pct if sex == "M" else rec)(T("Deer Harvest, Hunters and Percent Success for All Muzzleloader") if sex == "M" else T("Deer Harvest, Hunters and Recreation Days for All Muzzleloader"))
        if season in "EL": return rec(T("Deer Harvest, Hunters and Recreation Days for Early and Late Seasons"))
        if season == "P": return rec(T("Deer Harvest, Hunters and Recreation Days for All Rifle Seasons"))
        if season in "WJ": return rec(T("Deer Harvest, Hunters and Recreation Days for All Ranching for Wildlife"))
    if sp == "A":
        if method == "A": return rec(T("Pronghorn Harvest, Hunters and Recreation Days for All Archery Seasons"))
        if method == "M": return rec(T("Pronghorn Harvest, Hunters and Recreation Days for All Muzzleloader Seasons"))
        if season == "L": return rec(T("Pronghorn Harvest, Hunters and Recreation Days for All Late Rifle Seasons"))
        if season == "P": return rec(T("Pronghorn Harvest, Hunters and Recreation Days for All Private Land Only"))
        if season in "WJ": return rec(T("Pronghorn Harvest, Hunters and Recreation Days for All Ranching for Wildlife"))
        return rec(T("Pronghorn Harvest, Hunters and Recreation Days for All Regular Rifle Seasons"))
    title = next(iter(tables), None)   # moose, sheep, goat: one table for all manners of take
    if not title:
        return None
    if sp == "M":                       # Licenses M F T, Hunters M F T, Harvest M F T, ...
        return (title, 6 if sex == "M" else 8, 3 if sex == "M" else 5)
    if sp in "SC":                      # same layout with Ram / Ewe
        return (title, 6 if sex == "M" else 8, 3 if sex == "M" else 5)
    if sp == "G":                       # Licenses, Hunters, Male, Female, Total, %, days
        return (title, 2 if sex == "M" else 4, 1)
    return None


def unit_tokens(units_text, code):
    # Wilderness descriptions name elevations ("above 10,000 feet"); those aren't units.
    text = re.sub(r"\d{1,2},\d{3}\s*feet", "", units_text or "")
    toks = re.findall(r"\b([SG]\d{1,2}|\d{1,3})\b", text)
    out = []
    for t in toks or [code[2:5]]:
        t = t.lstrip("0") if t[0].isdigit() else (t[0] + t[1:].zfill(2))
        if t and t not in out:
            out.append(t)
    return out


def hunt_harvest(code, units_text, hv):
    """[None, hunters, harvested, percent] summed over the hunt's units, or None."""
    if not hv:
        return None
    src = harvest_source(code, hv["tables"])
    if not src:
        return None
    title, hcol, ncol = src
    t = hv["tables"].get(title) or {}
    har = hun = 0.0; used = []
    for u in unit_tokens(units_text, code):
        r = t.get(u)
        if not r or max(hcol, ncol) >= len(r) or r[hcol] is None or r[ncol] is None:
            continue
        har += r[hcol]; hun += r[ncol]; used.append(u)
    if not used or hun <= 0:
        return None
    return [None, round(hun), round(har), round(100 * har / hun, 1)]


# --------------------------------------------------------------------------- stage 2: assemble
# Turns the parsed recaps into data/draw-odds/co-<year>.json in the same shape as Utah's,
# so the page's analysis, projection and drop-in code work unchanged. Rows are
# [points, applicants, drew, drew by preference] per residency (adults, first choice);
# quotas are [tags, preference tags, random tags].
#
# The draw rules (checked against the 2026 results by point level, 2026-11-25):
#  - elk, deer, pronghorn, bear: preference points top-down. A few applicants at levels
#    above the cut-off miss (group applications draw at the lowest member's points), so the
#    split is found like Utah's general-season deer: scanning up from the bottom, the
#    guaranteed level is the lowest where >= 90% drew. The hybrid draw (hunts that took 10+
#    resident points the year before, 5+ licenses) is a flat random draw among first-choice
#    applicants with 5+ points; its size is CPW's own per-hunt hybrid count (set_hybrid).
#    Other below-split draws (group applications) are left out of both parts of the quota,
#    so quota [tags, by points, hybrid] can sum to less than tags. -> "rand": "hybrid"
#  - moose, Rocky bighorn, goat: nobody under 3 preference points drew (0 of ~29,000 in
#    2026). With 3, the random number is divided by (weighted points + 1): the chance is
#    linear in (weighted + 1) up to 1, which matched the 2026 draws by weighted band.
#    Points are entered as one number, 3 + weighted.  -> "rand": "weighted"
#  - desert bighorn: no points, pure random.  -> "rand": "flat"
SPECIES = [  # key, label, short, rand rule, icon
    ("elk", "Elk (antlered and either-sex)", "Elk", "hybrid", "img/drawodds-elk.png"),
    ("deer", "Deer (antlered and either-sex)", "Deer", "hybrid", "img/drawodds-deer.png"),
    ("pronghorn", "Pronghorn (antlered and either-sex)", "Pronghorn", "hybrid", "img/drawodds-pronghorn.png"),
    ("moose", "Moose (antlered and either-sex)", "Moose", "weighted", "img/drawodds-moose.png"),
    ("rocky-bighorn", "Rocky Mountain Bighorn Sheep (rams and either-sex)", "Rocky Sheep", "weighted", "img/drawodds-bighorn.png"),
    ("desert-bighorn", "Desert Bighorn Sheep (rams)", "Desert Sheep", "flat", "img/drawodds-bighorn.png"),
    ("goat", "Mountain Goat (billy and either-sex)", "Mtn Goat", "weighted", "img/drawodds-goat.png"),
    ("bear", "Black Bear (limited draw)", "Bear", "hybrid", "img/drawodds-bear.png"),
]
METHOD = {"A": "Archery", "M": "Muzzleloader", "R": "Rifle", "X": "Season choice"}   # X: CPW's "season choice"
ORD = {"1": "1st", "2": "2nd", "3": "3rd", "4": "4th", "5": "5th", "6": "6th"}


def season_label(code):
    s, n, m = code[5], code[6], METHOD.get(code[7], code[7])
    if s == "O":
        return m if m in ("Archery", "Muzzleloader") else f"{ORD.get(n, n)} rifle" if m == "Rifle" else m
    pre = {"P": "Private land", "E": "Early", "L": "Late", "S": "Special", "V": "Nonresident",
           "W": "Ranching for Wildlife", "J": "Ranching for Wildlife", "U": "Unlimited",
           "G": "Fire-affected"}.get(s, s)
    # P1-P6 only number a unit's private-land hunts (E-F-007-P5-R isn't a 5th season), so no ordinal.
    return f"{pre} {m.lower()}"


def hunt_notes(code, choice2):
    notes = []
    if code[5] == "P":
        notes.append(["Private land only", "Valid only on private land in these units. You need permission from a landowner before you apply."])
    if code[5] in "WJ":
        # "RFW": the row already reads "Ranching for Wildlife rifle"; the long badge repeated it
        # and widened the Hunt column past 1,400 px with the trend columns on (2026-12-05).
        notes.append(["RFW", "Ranching for Wildlife: a hunt on a specific private ranch, for Colorado residents only."])
    if code[5] == "V":
        notes.append(["Nonresident only", "A limited license for nonresidents only."])
    if choice2:
        notes.append(["2nd choice", f"In the last draw {choice2} tag{'s' if choice2 != 1 else ''} went to 2nd-choice (or later) applicants after every first choice drew, so this hunt can be drawn as a second choice."])
    return notes


def split_index(rows, cpw=False):
    """rows [(pts, apps, drew)] high to low with apps > 0: index of the split row, or None.
    cpw=True (hunt-years with no hybrid draw): CPW's own "drawn out at" rule, the lowest level
    where anyone drew. Misses above it are group applications (a group draws at its lowest
    member's points). Against CPW's 2024 report: 98% of 3,610 non-hybrid hunt-rows vs 92% for
    the 90% rule, and 95% vs 0% of the 104 where most draws fell below the 90% split
    (2026-12-02). Hybrid hunt-years keep the 90% rule (86% vs 47%): the hybrid draw's random
    licenses land below the real cut-off."""
    if cpw:
        j = max((i for i, r in enumerate(rows) if r[2] > 0), default=None)
        if j is None:
            return None
        if rows[j][2] < rows[j][1]:
            return j                                  # partly drawn: the split
        return None if j == len(rows) - 1 else j + 1  # all drew there: tags ran out exactly
    i = len(rows) - 1
    while i >= 0 and rows[i][2] / rows[i][1] < 0.9:
        i -= 1
    if i < 0:
        # No level reached 90%: the highest level where anyone drew is the split. Levels above
        # it that drew nobody are odd applicants (likely groups), not where the tags ran out.
        # Same rule as analyze() and build_utah._actual_guar(). 33 Colorado hunt-years.
        return next((j for j, r in enumerate(rows) if r[2] > 0), 0)
    return None if i == len(rows) - 1 else i + 1


def point_rows(x, ri, rule):
    """[[pts, apps, drew, drew_by_preference]] high to low for one residency (ri 0 = resident)."""
    out = []
    for key, r in x["rows"].items():
        if rule == "weighted":
            p, w = (int(v) for v in str(key).split("w"))
            pts = p if p < 3 else 3 + w      # one number: 3 preference points + weighted points
        else:
            pts = int(key)
        if r[ri] > 0:
            out.append([pts, r[ri], r[4 + ri], 0])
    out.sort(key=lambda r: -r[0])
    if rule == "hybrid":
        for r in out:
            r[3] = r[2]      # by points, unless set_hybrid() moves some to the hybrid draw
    return out               # weighted/flat: every draw is random (r[3] stays 0)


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


def set_hybrid(rows, cpw_count):
    """Mark hybrid (random) draws in {"R": rows, "N": rows} and return {res: hybrid tags}.
    The candidates are draws below the split (90% rule) at 5+ points: the hybrid draw is
    only for 5+ points. CPW prints each hunt's hybrid count, which is the truth; hunts not in
    the hybrid draw have none, and below-split draws there are group applications drawing at
    the lowest member's points (2026 elk: 66 such hunts, 2,275 draws). CPW's count includes
    youth, who aren't in these adult rows, so the adult count is min(CPW, candidates); it is
    split between residents and nonresidents, then over the point levels, by candidates.
    Returns {res: (hybrid tags, all draws below the split)}."""
    cand, below = {}, {}
    for res, rs in rows.items():
        s = split_index([(r[0], r[1], r[2]) for r in rs], cpw=not cpw_count)
        cand[res] = [r[2] if s is not None and i > s and r[0] >= 5 else 0 for i, r in enumerate(rs)]
        below[res] = sum(r[2] for i, r in enumerate(rs) if s is not None and i > s)
    keys = list(rows)
    per_res = dict(zip(keys, _spread(cpw_count or 0, [sum(cand[k]) for k in keys])))
    for res in keys:
        for r, n in zip(rows[res], _spread(per_res[res], cand[res])):
            r[3] = r[2] - n
    return {k: (per_res[k], below[k]) for k in keys}


def apply_cutoff(rows, labels, cpw_count):
    """Hybrid hunt-years with CPW's printed cut-off: draws at or above it are by points (r[3]),
    draws below it at 5+ points are the hybrid draw's, and any other below-cut draw is neither.
    "None Drawn" for a residency: none of its draws were by points, so its 5+ point draws are the
    hybrid draw's (EE001O1A nonresidents 2026: one 8-point hybrid license). "Choice N" or
    "Leftover": every draw is by points. Returns {res: hybrid tags} (adults; capped at CPW's
    count, which includes youth), or None if neither residency has a label (the 90% rule is
    used instead). The page then finds the split from r[3] (cpwCut), like CPW's own rule."""
    kinds = {res: cutoff_kind(l) for res, l in zip(("R", "N"), labels or [])}
    if all(k is None for k in kinds.values()):
        return None
    cand = {}
    for res, rs in rows.items():
        k = kinds.get(res)
        c = k[1] if k and k[0] == "pts" else (10 ** 6 if k and k[0] == "none" else None)
        for r in rs:
            r[3] = r[2] if c is None or r[0] >= c else 0
        cand[res] = sum(r[2] for r in rs if c is not None and r[0] < c and r[0] >= 5)
    keys = list(rows)
    return dict(zip(keys, _spread(min(cpw_count or 0, sum(cand.values())), [cand[k] for k in keys])))


PROJ_K = 10   # shrink weight (by-points tags) pulling a hunt's own jumper rate toward the species rate


def choose_projection(species, draw_year):
    """Pick each preference species' jumper method per residency by a strict forecast: project
    each year only from earlier years (hunts competitive the year before), score the average
    miss in guaranteed points, keep the best. Every method is the same draw (2026's winners
    out, everyone else back with +1 point, the same number of new 0-point applicants); they
    differ only in the high-point jumpers added:
      species  one jumper rate per by-points tag for the species
      E        each hunt's own jumper history, shrunk toward the species rate (PROJ_K)
      plain    no jumpers
    ("Last year's level", next year's guaranteed = this year's, was dropped 2026-12-05 at the
    owner's request: the page always shows the draw itself.)
    Writes sp["proj"][res] = {method, d (base rates), mae per method, n, years} and, when E
    wins, h["jd"][res] = the hunt's own rates. Tested 2026-12-01 (tools/draw-odds/CLAUDE.md)."""
    import build_utah as U

    def competitive(rows):
        i = len(rows) - 1
        while i >= 0 and rows[i][2] / rows[i][1] < 0.9:
            i -= 1
        return i < len(rows) - 1

    def extras(s):
        pool = U._next_pool(s["prev"])
        _, split = U._bonus_round(pool, s["bonus"])
        if split is None:
            return None
        act = {r[0]: r[1] for r in s["cur"]}
        e = [0.0] * 4
        for p in set(pool) | set(act):
            if p > split:
                e[min(p - split, 4) - 1] += act.get(p, 0) - pool.get(p, 0)
        return e

    def rates(train):
        """(species rate, {code: [extras, tags]}) from training samples."""
        ex, t, byh = [0.0] * 4, 0.0, {}
        for s in train:
            if s["ex"] is None:
                continue
            t += s["bonus"]
            b = byh.setdefault(s["code"], [[0.0] * 4, 0.0])
            b[1] += s["bonus"]
            for k in range(4):
                ex[k] += s["ex"][k]
                b[0][k] += s["ex"][k]
        return [max(0.0, x / t) if t else 0.0 for x in ex], byh

    def own(byh, code, dsp):
        E, T = byh.get(code, [[0.0] * 4, 0.0])
        return [max(0.0, (E[k] + PROJ_K * dsp[k]) / (T + PROJ_K)) for k in range(4)]

    for sp in species:
        sp["proj"] = {}
        for res in ("R", "N"):
            samples = []
            for h in sp["hunts"]:
                # 2022 tables CPW shared between codes are left out: each code's pool is the sum.
                years = {int(y): t[res] for y, t in (h.get("hist") or {}).items()
                         if isinstance(t, dict) and t.get(res) and not t.get("out") and not t.get("shared")}
                years[draw_year] = h["rows"][res]
                # Which hunt-years use CPW's lowest-level rule (no hybrid draw; see split_index).
                # For those, build_utah's "bonus" branch is that rule: by-points draws = all draws.
                cut = {int(y): bool(t.get("cpwCut")) for y, t in (h.get("hist") or {}).items() if isinstance(t, dict)}
                cut[draw_year] = bool(h.get("cpwCut"))
                # Licenses reached 2nd choice or were left over: guaranteed 0 (as the page shows).
                left = {int(y) for y, t in (h.get("hist") or {}).items() if isinstance(t, dict) and res in (t.get("leftover") or {})}
                if res in (h.get("leftover") or {}):
                    left.add(draw_year)
                rule = lambda y: "bonus" if cut.get(y) else sp["system"]
                for y in sorted(years):
                    prev, cur = years.get(y - 1), years[y]
                    if not prev or not cur:
                        continue
                    prev = sorted([r for r in prev if r[1] > 0], key=lambda r: -r[0])
                    cur = sorted([r for r in cur if r[1] > 0], key=lambda r: -r[0])
                    if not prev or not cur or not competitive(prev):
                        continue
                    # By-points tags as the page counts them (quota[1] = tags - below): the draws
                    # at and above the split. Below-split draws (groups, hybrid) aren't by points.
                    c = cut.get(y, False)    # CPW's rule reads by-points draws (r[3]; = r[2] w/o hybrid)
                    si = split_index([(r[0], r[1], r[3] if c else r[2]) for r in cur], cpw=c)
                    bonus = sum((r[3] if c else r[2]) for i, r in enumerate(cur) if si is None or i <= si)
                    # The page's everyone-drew rule (analyze): the quota is known for the draw year
                    # only, and a hybrid species' draws by points are r[3].
                    act = 0 if y in left else U._actual_guar(cur, rule(y), (h["quota"].get(res) or [0])[0] if y == draw_year else None,
                                                             sum(r[3] for r in cur) if sp["rand"] == "hybrid" else None)
                    if bonus <= 0 or act is None:
                        continue
                    s = {"code": h["code"], "y": y, "prev": prev, "cur": cur, "bonus": bonus, "act": act}
                    s["ex"] = extras(s)
                    samples.append(s)
            years = sorted({s["y"] for s in samples})
            err = {"species": [], "E": [], "plain": []}
            for y in years[1:]:                      # needs at least one earlier year to train on
                dsp, byh = rates([s for s in samples if s["y"] < y])
                for s in samples:
                    if s["y"] != y:
                        continue
                    pool = U._next_pool(s["prev"])
                    g = lambda d: U._bonus_round(U._with_dropins(pool, s["bonus"], d), s["bonus"])[0]
                    err["plain"].append(s["act"] - U._bonus_round(pool, s["bonus"])[0])
                    err["species"].append(s["act"] - g(dsp))
                    err["E"].append(s["act"] - g(own(byh, s["code"], dsp)))
            if not err["plain"]:
                continue
            mae = {k: round(sum(abs(x) for x in v) / len(v), 3) for k, v in err.items()}
            bias = {k: round(sum(v) / len(v), 2) for k, v in err.items()}
            # Lowest average miss; ties go to fewer assumptions (plain, then species, then E).
            method = min(["plain", "species", "E"], key=lambda k: mae[k])
            dsp, byh = rates(samples)
            # d: the species rate the page adds (E: the base for hunts with no history of their own).
            use_d = method in ("E", "species")
            sp["proj"][res] = {"method": method, "d": [round(x, 4) for x in dsp] if use_d else None,
                               "mae": mae, "bias": bias, "n": len(err["plain"]), "years": f"{years[1]}–{years[-1]}"}
            if method == "E":
                for h in sp["hunts"]:
                    if h["code"] in byh:
                        h.setdefault("jd", {})[res] = [round(x, 4) for x in own(byh, h["code"], dsp)]
            print(f"    projection {sp['short']:<10} {res}: " + "  ".join(f"{k} {v:.2f}" for k, v in mae.items())
                  + f"  -> {method} (n {len(err['plain'])})")


def assemble(year=2026, hist_years=(2022, 2023, 2024, 2025)):
    sys.path.insert(0, str(TOOL))
    import build_utah as U
    units = json.loads((RAW / f"colorado_w2_units_{W2_YEAR}.json").read_text(encoding="utf-8"))
    dates = season_dates(year)
    sg = sg_units(year)
    species = []
    for key, label, short, rule, icon in SPECIES:
        cur = json.loads((RAW / f"colorado_{key}_{year}_recap.json").read_text(encoding="utf-8"))
        hist, outs = {}, {}
        for y in hist_years:
            f = RAW / f"colorado_{key}_{y}_recap.json"
            if f.exists():
                for k, x in json.loads(f.read_text(encoding="utf-8")).items():
                    # 2022 combined hunts: CPW printed one table for several codes. Each code gets
                    # it, marked "shared" (the page says so; the backtest leaves those years out).
                    for code in k.split("+"):
                        hist.setdefault(code, {})[str(y)] = (x, k.split("+") if "+" in k else None)
                continue
            # No recap that year (2024 for most species): CPW's "Drawn Out At" report gives
            # the guaranteed level and split, not applicants. Only meaningful for the
            # preference species.
            f = RAW / f"colorado_{key}_{y}_drawnout.json"
            if f.exists() and rule == "hybrid":
                for code, v in json.loads(f.read_text(encoding="utf-8")).items():
                    rec = {res: drawnout_record(v[res]) for res in ("R", "N")}
                    if rec["R"] or rec["N"]:
                        outs.setdefault(code, {})[str(y)] = rec
        cutoffs = {}
        for y in (*hist_years, year):
            f = RAW / f"colorado_{key}_{y}_cutoff.json"
            if f.exists():
                cutoffs[y] = json.loads(f.read_text(encoding="utf-8"))

        def leftover(code, y, rws):
            """{res: CPW's label} where it says the licenses reached 2nd+ choices or were left
            over ("Choice 2", "Leftover") and that residency drew: every 1st choice could draw,
            so guaranteed is 0 (the owner's call, 2026-12-05), even where a few 0-point 1st
            choices missed (likely group applications; EM007O2R 2026: 194 of 200).
            Stored compactly as {res: n}: n = the choice it reached (2-4), 0 = "Leftover"."""
            labels = cutoffs.get(y, {}).get(code) or []
            return {res: int(l.split()[1]) if l.startswith("Choice") else 0 for res, l in zip(("R", "N"), labels)
                    if cutoff_kind(l) == ("left",) and any(r[2] > 0 for r in rws.get(res, []))}

        def split_rows(code, y, rws, x):
            """Mark by-points vs hybrid draws in rws for hunt-year (code, y). Returns
            ({res: (hybrid tags, draws below the split)}, cpwCut): CPW's cut-off when the hunt had a hybrid
            draw and the recap prints one, else set_hybrid's 90% rule; no hybrid draw: cpwCut."""
            n = (x.get("hybrid") or [0, 0])[1]
            if not n:
                return {k: (0, 0) for k in rws}, True
            hc = apply_cutoff(rws, cutoffs.get(y, {}).get(code), n)
            if hc is not None:
                return {k: (hc[k], sum(r[2] - r[3] for r in rws[k])) for k in rws}, True
            return set_hybrid(rws, n), False

        hunts = []
        for code, x in cur.items():
            if "+" in code or code[1] not in "ME" or code[5] == "K" or not x.get("drawn"):
                continue
            rows = {"R": point_rows(x, 0, rule), "N": point_rows(x, 1, rule)}
            if not rows["R"] and not rows["N"]:
                continue
            drawn = x["drawn"]
            quota = {}
            hyb, cut_rule = split_rows(code, year, rows, x) if rule == "hybrid" else (None, False)
            for res, ri in (("R", 2), ("N", 3)):
                tags = drawn[ri]
                if rule == "hybrid":
                    # By points: the draws at and above the split (r[3]). Hybrid: CPW's count.
                    # Other draws below the split (group applications) are neither: no single
                    # applicant below the split can count on them, and counting them as
                    # by-points tags pushed the model's split too low (2026 elk: guaranteed
                    # reproduced 365/449 that way vs 429/449 this way).
                    hy, below = hyb[res]
                    hy = min(hy, tags)
                    quota[res] = [tags, max(0, tags - below), hy]
                else:
                    quota[res] = [tags, 0, tags]
            ch = x["choice"]
            choice2 = sum(sum((ch.get(str(c)) or ch.get(c) or {"drew": [0, 0]})["drew"][:2]) for c in (2, 3, 4))
            # Sheep/goat units are letters: S01 -> "S1", as CPW prints them.
            unit_no = (code[2:5].lstrip("0") or "0") if code[2].isdigit() else code[2] + str(int(code[3:5]))
            h = {
                "code": code,
                "unit": f"Unit {unit_no}",
                "units": units.get(code) or sg.get(code) or unit_no,
                "weapon": season_label(code),
                "seasons": [],
                "wtype": METHOD.get(code[7], "Other"),     # Archery / Muzzleloader / Rifle / Season choice
                "notes": hunt_notes(code, choice2),
                "map": "",
                "quota": quota,
                "rows": rows,
                "plo": code[5] == "P",
                "rfw": code[5] in "WJ",
            }
            # cpwCut: the split is the lowest level drawn by points (r[3]), CPW's own "drawn out
            # at" rule: no hybrid draw that year, or CPW's printed cut-off placed the hybrid
            # draws. The page's analyze() reads the same flag.
            if cut_rule:
                h["cpwCut"] = True
            if rule == "hybrid" and leftover(code, year, rows):
                h["leftover"] = leftover(code, year, rows)
            hh = {}
            for y, (hx, shared) in hist.get(code, {}).items():
                if hx.get("rows"):
                    hh[y] = {"R": point_rows(hx, 0, rule), "N": point_rows(hx, 1, rule)}
                    if rule == "hybrid" and split_rows(code, int(y), hh[y], hx)[1]:
                        hh[y]["cpwCut"] = True
                    if rule == "hybrid" and leftover(code, int(y), hh[y]):
                        hh[y]["leftover"] = leftover(code, int(y), hh[y])
                    if shared:
                        hh[y]["shared"] = shared
            for y, rec in outs.get(code, {}).items():
                hh[y] = {"R": [], "N": [], "out": rec}     # guaranteed/split only (no applicants)
            if hh:
                h["hist"] = dict(sorted(hh.items()))
            hunts.append(h)
        hv = harvest_tables(key)
        n_hv = 0
        for h in hunts:
            r = hunt_harvest(h["code"], h["units"], hv)
            if r:
                h["harvest"] = r; n_hv += 1
        print(f"    harvest ({HARVEST_YEAR}, by unit and season): {n_hv} of {len(hunts)} hunts")
        # Season dates: the brochure's own, else the standard dates for that species,
        # season and method ("standard": true, said so on the page).
        std = standard_dates([h["code"] for h in hunts], dates)
        n_own = n_std = 0

        def seasons(h, d):
            if isinstance(d[0], list):
                if h["code"][7] == "X" and len(d) == 3:     # moose season choice: one window per weapon
                    return [[w, s, e] for w, (s, e) in zip(("Archery", "Muzzleloader", "Rifle"), d)]
                return [[h["weapon"], s, e] for s, e in d]  # bear 5th season, RFW second windows
            return [[h["weapon"], d[0], d[1]]]
        for h in hunts:
            d = dates.get(h["code"])
            if d:
                h["seasons"] = seasons(h, d); n_own += 1
            elif std.get((h["code"][0], h["code"][5:7], h["code"][7])):
                h["seasons"] = seasons(h, std[(h["code"][0], h["code"][5:7], h["code"][7])])
                h["stdDates"] = True; n_std += 1
        print(f"    season dates: {n_own} from the brochures, {n_std} standard, {len(hunts) - n_own - n_std} none")
        hunts.sort(key=lambda h: (int(re.sub(r"\D", "", h["unit"]) or 0), h["unit"], h["weapon"], h["code"]))
        sp = {"key": key, "label": label, "short": short, "icon": icon, "system": "preference" if rule == "hybrid" else "bonus",
              "rand": rule, "hunts": hunts}
        if hv:
            sp["harvestYear"], sp["harvestSource"], sp["harvestByUnit"] = HARVEST_YEAR, hv["url"], True
            if rule != "hybrid":
                sp["harvestAllSeasons"] = True   # moose/sheep/goat: one table for every season
        species.append(sp)
        print(f"  {short}: {len(hunts)} antlered/either-sex hunts")
    # Drop-ins (people who show up above the split that last year's pool can't explain):
    # same fit and leave-one-year-out test as Utah, only for the preference species.
    pref = [s for s in species if s["rand"] == "hybrid"]
    U.fit_dropins(pref, year)
    choose_projection(pref, year)
    for s in species:
        s.setdefault("dropin", {})
    state = {
        "state": "CO", "name": "Colorado", "drawYear": year, "nextYear": year + 1, "nextTags": False,
        "harvestYear": year - 1,
        "sources": {"odds": "https://cpw.state.co.us/hunting/big-game/elk/statistics", "harvest": "", "tags": ""},
        "species": species,
    }
    out = ROOT / "data" / "draw-odds" / f"co-{year}.json"
    out.write_text(json.dumps(state, separators=(",", ":")), encoding="utf-8")
    print(f"  wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")
    return state


if __name__ == "__main__":
    if "--assemble" in sys.argv:
        assemble()
        import build_utah as U
        U.build_preview("CO")      # _preview-colorado.html (not in git) until Colorado goes live
    else:
        main()
