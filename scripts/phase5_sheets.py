"""Phase 5, step 2: one-page fact sheets for the top 10.
Usage: python scripts/phase5_sheets.py   (run phase8_more_checks.py small first)

Every fact comes from the company's own Form D. No people, street addresses or
phone numbers are read. The opinion box is left empty on purpose. Since Phase 8 the list
covers only startups that first raised under $2 million.
"""
import io
import re
import zipfile

import pandas as pd
from docx import Document
from docx.enum.table import WD_ROW_HEIGHT_RULE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

import formd

DATA = formd.RAW.parent
OUT = DATA.parent / "reports" / "fact_sheets"
GREY, TYPED = RGBColor(0x48, 0x53, 0x5B), "Courier New"
STATES = {"DE": "Delaware", "OR": "Oregon", "WA": "Washington", "VA": "Virginia",
          "NY": "New York", "CO": "Colorado", "CA": "California"}
REVENUE = {"Decline to Disclose": "Declined to disclose", "$1 - $1,000,000": "$1 to $1,000,000"}
EXTRA_OFFER = ["ACCESSIONNUMBER", "ISSECURITYTOBEACQUIREDTYPE", "ISOTHERTYPE",
               "DESCRIPTIONOFOTHERTYPE", "SALESAMTCLARIFICATIONOFRESP"]
EXTRA_NAMES = ["ACCESSIONNUMBER", "IS_PRIMARYISSUER_FLAG", "ISSUER_PREVIOUSNAME_1",
               "EDGAR_PREVIOUSNAME_1"]
# Facts that overlap are added together, so the reasons are easier to read.
REASONS = {
    "money": ["amount_raised", "amount_sought", "share_of_target_raised", "no_fixed_target"],
    "investors": ["investors", "average_per_investor", "minimum_investment",
                  "non_accredited_investors"],
    "state": ["state"],
    "company": ["delaware", "is_llc", "company_age", "industry"],
    "offering": ["advertised_publicly_506c", "private_506b", "lasts_over_a_year", "sells_equity",
                 "sells_debt", "sells_options", "paid_sales_fees"],
    "revenue": ["revenue"], "delay": ["days_sale_to_filing"]}


def usd(v):
    return f"${int(float(v)):,}"


def nice(d):
    d = pd.Timestamp(d)
    return f"{d:%B} {d.day}, {d.year}"


def nice_name(name):
    """Company names typed all in capitals become normal case. Others stay as filed."""
    if name != name.upper():
        return name
    return " ".join(w if re.fullmatch(r"(LLC|LP|II|III|IV|AI|USA|US)[.,]?", w) else w.capitalize()
                    for w in name.split())


def load_top():
    top = pd.read_csv(DATA / "phase8_reading_list.csv", dtype=str, keep_default_na=False)
    total = len(top)
    top = top.head(10)
    with zipfile.ZipFile(formd.zip_path("2026q3")) as z:
        def read(name, cols):
            m = next(n for n in z.namelist() if n.endswith(f"/{name}.tsv"))
            return pd.read_csv(io.BytesIO(z.read(m)), sep="\t", dtype=str, quoting=3,
                               keep_default_na=False, usecols=cols)
        offer, names = read("OFFERING", EXTRA_OFFER), read("ISSUERS", EXTRA_NAMES)
    names = names[names.IS_PRIMARYISSUER_FLAG == "YES"]
    top = top.merge(offer, on="ACCESSIONNUMBER", validate="1:1")
    top = top.merge(names, on="ACCESSIONNUMBER", validate="1:1")
    top["ENTITYNAME"] = top.ENTITYNAME.map(nice_name)
    return top, total


def form_link(r):
    return f"{r.SOURCE}xslFormDX01/primary_doc.xml"


def headline(r):
    """The three facts shown first: (label, answer, item on the form)"""
    return [("Raised so far", usd(r.TOTALAMOUNTSOLD), "13"),
            ("Investors so far", str(int(r.TOTALNUMBERALREADYINVESTED)), "14"),
            ("Date filed", nice(r.FILED), "")]


def fact_rows(r):
    """The rest of the form: (fact, what the form says, item on the form)"""
    late = (pd.Timestamp(r.FILED) - pd.Timestamp(r.FIRST_SALE)).days
    sold, target = float(r.TOTALAMOUNTSOLD), float(r.TOTALOFFERINGAMOUNT)
    before = [n for n in (r.ISSUER_PREVIOUSNAME_1, r.EDGAR_PREVIOUSNAME_1) if n not in ("", "None")]
    kinds = [text for flag, text in [
        (r.ISEQUITYTYPE, "equity (shares)"), (r.ISDEBTTYPE, "debt"),
        (r.ISOPTIONTOACQUIRETYPE, "option, warrant or similar right"),
        (r.ISSECURITYTOBEACQUIREDTYPE, "securities to be acquired through an option, warrant or similar right"),
        (r.ISOTHERTYPE, r.DESCRIPTIONOFOTHERTYPE or "other")] if flag == "true"]
    assert r.FEDERALEXEMPTIONS_ITEMS_LIST == "06b" and target >= sold > 0
    fees = float(r.SALESCOMM_DOLLARAMOUNT) + float(r.FINDERSFEE_DOLLARAMOUNT)
    minimum = float(r.MINIMUMINVESTMENTACCEPTED)
    kinds = "; ".join(kinds)
    rows = [
        ("Company", f"{r.JURISDICTIONOFINC.title()} {r.ENTITYTYPE.lower()}, formed in "
                    f"{r.YEAROFINC_VALUE_ENTERED}", "1"),
        ("Earlier name", nice_name(before[0]), "1") if before else None,
        ("Based in", STATES[r.STATEORCOUNTRY], "2"),
        ("Industry box ticked", r.INDUSTRYGROUPTYPE, "4"),
        ("Revenue", REVENUE[r.REVENUERANGE], "5"),
        ("Legal basis", "Rule 506(b): a private raise, not publicly advertised", "6"),
        ("First sale", f"{nice(r.FIRST_SALE)} ({late} days before filing)", "7"),
        ("What it sold", kinds[0].upper() + kinds[1:], "9"),
        ("Smallest investment", usd(minimum) if minimum else "None ($0)", "11"),
        ("Target", f"{usd(target)} ({int(sold / target * 100)}% raised)", "13"),
        ("Sales and finder's fees", usd(fees), "15")]
    if r.SALESAMTCLARIFICATIONOFRESP:
        rows.append(("Company's note", f"\u201c{r.SALESAMTCLARIFICATIONOFRESP}\u201d", "13"))
    return [x for x in rows if x]


def reasons(r):
    n = int(r.TOTALNUMBERALREADYINVESTED)
    text = {"money": "the amount raised against its target", "investors": f"having {n} investor{'s' * (n != 1)}",
            "state": f"being based in {STATES[r.STATEORCOUNTRY]}",
            "company": f"company type and age (formed in {r.YEAROFINC_VALUE_ENTERED})",
            "offering": "the type of offering", "revenue": "declining to give revenue" if r.REVENUERANGE == "Decline to Disclose"
            else "giving a revenue range",
            "delay": "the gap between first sale and filing"}
    push = pd.Series({k: sum(float(getattr(r, f"PUSH_{c}")) for c in cols)
                      for k, cols in REASONS.items()}).sort_values(ascending=False)
    up = [text[k] for k, v in push.head(3).items() if v > 0.02]
    down = [text[k] for k, v in push[::-1].items() if v < -0.02]
    return up, down


def run(p, text, bold=False, color=None, size=None, typed=False):
    x = p.add_run(text)
    x.bold = bold
    if typed:
        x.font.name = TYPED
    if color is not None:
        x.font.color.rgb = color
    if size:
        x.font.size = Pt(size)
    return x


def link(p, text, url):
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), p.part.relate_to(
        url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True))
    x = run(p, text, color=RGBColor(0x05, 0x63, 0xC1))
    x.underline = True
    h.append(x._r)
    p._p.append(h)


def para(doc, before=0, after=4, style=None):
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(before), Pt(after)
    return p


def grid(doc, widths):
    t = doc.add_table(rows=0, cols=len(widths), style="Table Grid")
    t.autofit = False
    return t


def fill(t, widths, write):
    """Adds a row. write is a list with one list of paragraphs per cell: (text, style)"""
    for cell, width, lines in zip(t.add_row().cells, widths, write):
        cell.width = width
        for i, (text, style) in enumerate(lines):
            q = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
            q.paragraph_format.space_before = Pt(1 if i == 0 else 0)
            q.paragraph_format.space_after = Pt(1 if i == len(lines) - 1 else 0)
            run(q, text, **style)


def sheet(doc, r, total, first):
    h = para(doc, after=0, style="Heading 1")
    h.paragraph_format.page_break_before = not first
    run(h, r.ENTITYNAME, bold=True, size=22)
    p = para(doc, after=6)
    run(p, f"Rank {r.RANK} of {total} startups whose first raise was under $2 million, filed July to "
           "September 2026. ", color=GREY)
    link(p, f"Form D no. {r.ACCESSIONNUMBER} on sec.gov", form_link(r))

    label, small = {"color": GREY, "size": 10}, {"bold": True, "size": 10}
    widths = [Inches(2.2), Inches(1.8), Inches(3)]
    top = grid(doc, widths)
    fill(top, widths, [[(f"{no}  {name}" if no else name, label), (value, {"typed": True, "size": 17})]
                       for name, value, no in headline(r)])
    gap = para(doc, after=0)
    gap.paragraph_format.line_spacing = Pt(6)
    widths = [Inches(.45), Inches(1.75), Inches(4.8)]
    rest = grid(doc, widths)
    for name, value, no in fact_rows(r):
        fill(rest, widths, [[(no, small)], [(name, label)], [(value, {"typed": True, "size": 11})]])

    up, down = reasons(r)
    p = para(doc, before=9, after=3)
    run(p, "Why it ranked here. ", bold=True)
    run(p, f"Pushed up most by {', '.join(up[:-1])}{',' if len(up) > 2 else ''} and {up[-1]}. " if len(up) > 1
        else f"Pushed up most by {up[0]}. ")
    run(p, f"Pushed down by {' and '.join(down)}." if down else "Nothing pushed it down noticeably.")
    p = para(doc, after=3)
    run(p, "Trust this rank only a little. ", bold=True)
    run(p, "Among small first raises in 2022 and 2023, 37 of the 80 startups ranked in the top 10 of their "
           "quarter raised again within 24 months. Among those from January to September 2024, only 5 of "
           "30 did. (Source: Phase 8 report.)")
    p = para(doc, after=3)
    run(p, "What we don't know. ", bold=True)
    run(p, "The form doesn't describe the product, growth or customers. Some startups never file, so this "
           "may not be the first raise. Raising again is not the same as success.")

    p = para(doc, before=6, after=3, style="Heading 2")
    run(p, "My opinion", bold=True, size=13)
    box = doc.add_table(rows=1, cols=1, style="Table Grid")
    box.autofit = False
    box.rows[0].height, box.rows[0].height_rule = Inches(2), WD_ROW_HEIGHT_RULE.AT_LEAST
    box.rows[0].cells[0].width = Inches(7)
    # Word needs a paragraph after a table; keep it tiny so the page doesn't spill.
    end = para(doc, after=0)
    end.paragraph_format.line_spacing = Pt(1)
    run(end, "", size=1)


def main():
    top, total = load_top()
    assert (top.TOTALAMOUNTSOLD.astype(float) < 2e6).all(), "the $2 million note would be wrong"
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(0.75)
    base = doc.styles["Normal"]
    base.font.name, base.font.size = "Arial", Pt(10.5)
    base.paragraph_format.line_spacing = 1.0
    for name in ("Heading 1", "Heading 2"):
        st = doc.styles[name]
        st.font.name, st.font.color.rgb = "Arial", RGBColor(0, 0, 0)
        fonts = st.element.get_or_add_rPr().get_or_add_rFonts()
        for a in list(fonts.attrib):
            if "Theme" in a:
                del fonts.attrib[a]
    doc.core_properties.title = "Ten fact sheets: first Form D raises under $2 million, 2026 Q3"
    doc.core_properties.author = ""
    for i, r in enumerate(top.itertuples()):
        sheet(doc, r, total, i == 0)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "Top10_Fact_Sheets.docx"
    doc.save(path)
    print(f"Saved {len(top)} sheets to {path.relative_to(DATA.parent)}")
    for r in top.itertuples():
        up, down = reasons(r)
        print(f"{r.RANK:>2} {r.ENTITYNAME}: up {up} | down {down}")
    text = "\n".join(p.text for p in doc.paragraphs)
    assert not re.search(r"\(?\d{3}\)?[ -]\d{3}-\d{4}", text), "looks like a phone number"


if __name__ == "__main__":
    main()
