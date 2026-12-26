"""Phase 5, step 2: one-page fact sheets for the top 10.
Usage: python scripts/phase5_sheets.py   (run phase5_score.py first)

Every fact comes from the company's own Form D. No people, street addresses or
phone numbers are read. The opinion box is left empty on purpose.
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
NAVY, GREY = RGBColor(0x1F, 0x3A, 0x5F), RGBColor(0x55, 0x55, 0x55)
STATES = {"NY": "New York", "CO": "Colorado", "MA": "Massachusetts", "NJ": "New Jersey",
          "WA": "Washington", "TX": "Texas"}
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


def load_top():
    top = pd.read_csv(DATA / "phase5_scores.csv", dtype=str, keep_default_na=False)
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
    return top.merge(names, on="ACCESSIONNUMBER", validate="1:1"), total


def form_link(r):
    return f"{r.SOURCE}xslFormDX01/primary_doc.xml"


def fact_rows(r):
    """(fact, what the form says, where it is on the form)"""
    late = (pd.Timestamp(r.FILED) - pd.Timestamp(r.FIRST_SALE)).days
    sold, target = float(r.TOTALAMOUNTSOLD), float(r.TOTALOFFERINGAMOUNT)
    before = [n for n in (r.ISSUER_PREVIOUSNAME_1, r.EDGAR_PREVIOUSNAME_1) if n not in ("", "None")]
    kinds = [text for flag, text in [
        (r.ISEQUITYTYPE, "equity (shares)"), (r.ISDEBTTYPE, "debt"),
        (r.ISOPTIONTOACQUIRETYPE, "option, warrant or similar right"),
        (r.ISSECURITYTOBEACQUIREDTYPE, "securities to be acquired through an option, warrant or similar right"),
        (r.ISOTHERTYPE, "other")] if flag == "true"]
    assert r.FEDERALEXEMPTIONS_ITEMS_LIST == "06b" and r.REVENUERANGE == "Decline to Disclose"
    fees = float(r.SALESCOMM_DOLLARAMOUNT) + float(r.FINDERSFEE_DOLLARAMOUNT)
    minimum = float(r.MINIMUMINVESTMENTACCEPTED)
    rows = [
        ("Company", f"{r.JURISDICTIONOFINC.title()} {r.ENTITYTYPE.lower()}, formed in "
                    f"{r.YEAROFINC_VALUE_ENTERED}", "Item 1"),
        ("Earlier name", before[0], "Item 1") if before else None,
        ("Based in", STATES[r.STATEORCOUNTRY], "Item 2"),
        ("Industry box ticked", r.INDUSTRYGROUPTYPE, "Item 4"),
        ("Revenue", "Declined to disclose", "Item 5"),
        ("Legal basis", "Rule 506(b): a private raise, not publicly advertised", "Item 6"),
        ("First sale", nice(r.FIRST_SALE), "Item 7"),
        ("Form filed", f"{nice(r.FILED)} ({late} days after the first sale)", "Filing record"),
        ("What it sold", "; ".join(kinds).capitalize(), "Item 9"),
        ("Minimum investment", usd(minimum) if minimum else "None ($0)", "Item 11"),
        ("Raised so far", usd(sold), "Item 13"),
        ("Target", f"{usd(target)} ({int(sold / target * 100)}% raised)", "Item 13"),
        ("Investors so far", f"{int(r.TOTALNUMBERALREADYINVESTED)}", "Item 14"),
        ("Sales and finder's fees", usd(fees), "Item 15")]
    if r.DESCRIPTIONOFOTHERTYPE:
        rows.append(("Company's note", f"\u201c{r.DESCRIPTIONOFOTHERTYPE}\u201d", "Item 9"))
    if r.SALESAMTCLARIFICATIONOFRESP:
        rows.append(("Company's note", f"\u201c{r.SALESAMTCLARIFICATIONOFRESP}\u201d", "Item 13"))
    return [x for x in rows if x]


def reasons(r):
    n = int(r.TOTALNUMBERALREADYINVESTED)
    text = {"money": "the amount raised against its target", "investors": f"having {n} investors",
            "state": f"being based in {STATES[r.STATEORCOUNTRY]}",
            "company": f"company type and age (formed in {r.YEAROFINC_VALUE_ENTERED})",
            "offering": "the type of offering", "revenue": "declining to give revenue",
            "delay": "the gap between first sale and filing"}
    push = pd.Series({k: sum(float(getattr(r, f"PUSH_{c}")) for c in cols)
                      for k, cols in REASONS.items()}).sort_values(ascending=False)
    up = [text[k] for k, v in push.head(3).items() if v > 0.02]
    down = [text[k] for k, v in push[::-1].items() if v < -0.02]
    return up, down


def run(p, text, bold=False, color=None, size=None):
    x = p.add_run(text)
    x.bold = bold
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


def shade(cell, fill):
    s = OxmlElement("w:shd")
    for k, v in (("val", "clear"), ("color", "auto"), ("fill", fill)):
        s.set(qn(f"w:{k}"), v)
    cell._tc.get_or_add_tcPr().append(s)


def sheet(doc, r, total, first):
    h = para(doc, after=0, style="Heading 1")
    h.paragraph_format.page_break_before = not first
    run(h, r.ENTITYNAME, bold=True, color=NAVY, size=20)
    p = para(doc, after=4)
    run(p, f"Rank {r.RANK} of {total} first-time tech startup filers, July to September 2026",
        color=GREY)
    p = para(doc, after=4)
    run(p, "Source for the table below: ")
    link(p, f"the company's Form D on sec.gov, no. {r.ACCESSIONNUMBER}", form_link(r))

    rows = fact_rows(r)
    widths = [Inches(1.75), Inches(4.2), Inches(1.05)]
    t = doc.add_table(rows=0, cols=3, style="Table Grid")
    t.autofit = False
    for i, row in enumerate([("Fact", "What the form says", "Where"), *rows]):
        cells = t.add_row().cells
        for j, (cell, value) in enumerate(zip(cells, row)):
            cell.width = widths[j]
            q = cell.paragraphs[0]
            q.paragraph_format.space_after = Pt(0)
            run(q, value, bold=(i == 0 or j == 0), color=GREY if i and j == 2 else None, size=11)
            if i == 0:
                shade(cell, "DCE6F1")

    up, down = reasons(r)
    p = para(doc, before=8, after=2)
    run(p, "Why it ranked here. ", bold=True, color=NAVY)
    run(p, f"Pushed up most by {', '.join(up[:-1])}{',' if len(up) > 2 else ''} and {up[-1]}. " if len(up) > 1
        else f"Pushed up most by {up[0]}. ")
    run(p, f"Pushed down by {' and '.join(down)}. " if down else "Nothing pushed it down noticeably. ")
    run(p, "(Source: our basic model, Phase 3 report.)", color=GREY)
    p = para(doc, after=2)
    run(p, "Trust this rank only a little. ", bold=True, color=NAVY)
    run(p, "In our 2022-2023 test, 22 of 80 companies ranked in the top 10 of their quarter raised "
           "again within 24 months, and 58 did not. For companies that first raised $2 million or "
           "more, like this one, the model had no clear lead over a simple rule. (Source: "
           "phase5_score.txt and the Phase 4 report.)")
    p = para(doc, after=2)
    run(p, "What we don't know. ", bold=True, color=NAVY)
    run(p, "The form doesn't describe the product, growth or customers. It's the first Form D we "
           "found under this company's SEC number since 2011, but some startups never file, so it "
           "may not be the first raise. Raising again is not the same as success.")

    p = para(doc, before=6, after=3, style="Heading 2")
    run(p, "My opinion", bold=True, color=NAVY, size=13)
    box = doc.add_table(rows=1, cols=1, style="Table Grid")
    box.autofit = False
    box.rows[0].height, box.rows[0].height_rule = Inches(2.3), WD_ROW_HEIGHT_RULE.AT_LEAST
    box.rows[0].cells[0].width = Inches(7)
    # Word needs a paragraph after a table; keep it tiny so the page doesn't spill.
    end = para(doc, after=0)
    end.paragraph_format.line_spacing = Pt(1)
    run(end, "", size=1)


def main():
    top, total = load_top()
    assert (top.TOTALAMOUNTSOLD.astype(float) >= 2e6).all(), "the $2 million note would be wrong"
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(0.75)
    base = doc.styles["Normal"]
    base.font.name, base.font.size = "Calibri", Pt(11)
    base.paragraph_format.line_spacing = 1.0
    for name in ("Heading 1", "Heading 2"):
        st = doc.styles[name]
        st.font.name = "Calibri"
        fonts = st.element.get_or_add_rPr().get_or_add_rFonts()
        for a in list(fonts.attrib):
            if "Theme" in a:
                del fonts.attrib[a]
    doc.core_properties.title = "Top 10 fact sheets: first-time Form D filers, 2026 Q3"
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
