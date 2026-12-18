#!/usr/bin/env python3
"""Build a branded Infintrix proposal (PDF + editable DOCX) from an APPROVED markdown draft.

    python3 build_proposal.py proposal.md [--out-dir DIR] [--brand-dir PATH] [--no-docx] [--no-preview]

The markdown must follow reference/proposal-template.md:
  * line 1: "# <Title>"   * next paragraph: subtitle
  * the cover table (| **Prepared for** | ... |, Prepared by, Date, Valid until)
  * a "---" line, then the sections as "## 01. Section name" (numbers are added if missing)
  * a final "---" line, then the closing contact block (first line bold company name)
  * a table whose header cells start with "For " becomes the signature boxes.

Branding (logo, fonts, colours) comes from the infintrix-brand skill. It is found via --brand-dir,
$INFINTRIX_BRAND_DIR, a sibling folder, installed skill folders, or a clone of
github.com/Infintrix-Technologies/infintrix-skills.

Outputs, next to the markdown unless --out-dir is given:
  <name>.pdf, <name>.docx, and preview/page-N.jpg for visual checks.
Needs: pandoc, Google Chrome or Chromium, python-docx, beautifulsoup4, Pillow.
"""
import argparse, glob, html, os, re, shutil, subprocess, sys, tempfile

REPO = "https://github.com/Infintrix-Technologies/infintrix-skills"
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- brand skill
def find_brand(explicit=None):
    cands = [explicit, os.environ.get("INFINTRIX_BRAND_DIR"), os.path.join(HERE, "..", "..", "infintrix-brand")]
    for pat in ["~/.claude/skills/**/infintrix-brand", "/mnt/skills/**/infintrix-brand", "./**/skills/infintrix-brand",
                "~/.cache/infintrix-skills/plugins/infintrix-skills/skills/infintrix-brand"]:
        cands += glob.glob(os.path.expanduser(pat), recursive=True)
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "reference", "logo-master.svg")) and os.path.isfile(os.path.join(c, "scripts", "brand_assets.py")):
            return os.path.abspath(c)
    dest = os.path.expanduser("~/.cache/infintrix-skills")
    if not os.path.isdir(dest):
        print("infintrix-brand not found locally; cloning", REPO, file=sys.stderr)
        subprocess.run(["git", "clone", "--depth", "1", REPO, dest], check=True)
    c = os.path.join(dest, "plugins", "infintrix-skills", "skills", "infintrix-brand")
    if not os.path.isdir(c):
        sys.exit("Could not find the infintrix-brand skill. Pass --brand-dir.")
    return c


# ---------------------------------------------------------------- markdown parsing
def parse(md):
    lines = md.replace("\r\n", "\n").split("\n")
    rules = [i for i, l in enumerate(lines) if l.strip() == "---"]
    if len(rules) < 2:
        sys.exit("The markdown needs a '---' line after the cover table and another before the closing contact block.")
    head, body, tail = lines[:rules[0]], lines[rules[0] + 1:rules[-1]], lines[rules[-1] + 1:]
    title = next((l[2:].strip() for l in head if l.startswith("# ")), "Proposal")
    paras = [l.strip() for l in head if l.strip() and not l.startswith("#") and not l.startswith("|") and not l.startswith("<!--")]
    subtitle = paras[0] if paras else ""
    m = re.search(r"<!--\s*eyebrow:\s*(\S+)\s*-->", "\n".join(head))
    eyebrow = m.group(1) if m else "/proposals/" + re.sub(r"[^a-z0-9]+", "-", re.sub(r"\bproposal\b", "", title.lower())).strip("-")
    meta = []
    for l in head:
        if l.startswith("|") and not re.match(r"^\|\s*:?-", l):
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[0]:
                meta.append((re.sub(r"\*", "", cells[0]), [re.sub(r"\*\*", "", x).strip() for x in re.split(r"<br\s*/?>", cells[1])]))
    closing = [re.sub(r"<br\s*/?>", "", l).strip() for l in tail if l.strip()]
    return dict(title=title, subtitle=subtitle, eyebrow=eyebrow, meta=meta, body="\n".join(body), closing=closing)


def md_to_html(md):
    return subprocess.run(["pandoc", "-f", "gfm", "-t", "html", "--wrap=none"], input=md, capture_output=True, text=True, check=True).stdout


# ---------------------------------------------------------------- HTML / PDF
CSS = r"""
@font-face{font-family:Geist;src:url("file://%(geist)s");font-weight:100 900}
@font-face{font-family:GeistMono;src:url("file://%(mono)s");font-weight:100 900}
@page{size:A4;margin:16mm 17mm 18mm 17mm;
  @bottom-left{content:"%(footer)s";font:400 7.5pt GeistMono;color:#7A869A}
  @bottom-right{content:"Page " counter(page) " of " counter(pages);font:400 7.5pt GeistMono;color:#7A869A}}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Geist;font-size:10.5pt;line-height:1.5;color:#0B0F14;-webkit-print-color-adjust:exact;print-color-adjust:exact;font-feature-settings:"tnum"}
.cover{position:relative;overflow:hidden;background:#EEF4FB;border-radius:12px;padding:20px 28px 20px}
.cover .band{position:absolute;top:-20px;bottom:-20px;width:46px;background:#164A91;transform:skewX(-40deg);right:70px}
.cover .band2{position:absolute;top:-20px;bottom:-20px;width:12px;background:#3C80C2;transform:skewX(-40deg);right:36px}
.eyebrow{font:500 8.5pt GeistMono;color:#164A91;margin:16px 0 5px}
h1{font-weight:600;font-size:25pt;line-height:1.15;letter-spacing:-.025em;color:#0B1F3F;max-width:420px}
.sub{font-size:10.5pt;color:#586174;margin-top:6px;max-width:400px}
.meta{display:grid;grid-template-columns:repeat(%(metacols)s);gap:8px 16px;margin:12px 0 16px;padding:0 4px 12px;border-bottom:1px solid #B5CFEC}
.meta .k{font:500 7.5pt GeistMono;color:#586174;margin-bottom:3px}
.meta .v{font-size:9.5pt;line-height:1.4}.meta .v b{font-weight:600}.meta .web{font:500 8.8pt GeistMono;color:#164A91}
section{margin-bottom:15px}
h2{font-weight:600;font-size:14.5pt;letter-spacing:-.015em;color:#164A91;margin-bottom:8px;display:flex;align-items:baseline;gap:10px;break-after:avoid;padding-bottom:6px;border-bottom:1px solid #DDE3EC}
h2 .num{font:500 9pt GeistMono;color:#3C80C2}
h3{font-weight:600;font-size:11pt;color:#0B1F3F;margin:10px 0 5px;break-after:avoid}
p{margin-bottom:7px}
strong{font-weight:600;color:#0B1F3F}
a{color:#164A91;text-decoration:none}
table{width:100%%;border-collapse:collapse;font-size:9.8pt;break-inside:avoid;margin:4px 0 10px}
th{background:#EEF4FB;color:#164A91;font-weight:600;text-align:left;padding:7px 10px;font-size:9pt}
td{padding:6px 10px;border-bottom:1px solid #DDE3EC;vertical-align:top}
td:first-child{font-weight:500;color:#0B1F3F}
td .usd,td code{font-family:GeistMono;font-weight:600;color:#164A91;background:none}
ul,ol{padding-left:18px;margin:4px 0 9px}li{margin-bottom:4px;font-size:10pt}
ul li::marker{color:#3C80C2}ol li::marker{color:#164A91;font-weight:600}
ul.cols{columns:3;column-gap:18px}ul.cols li{break-inside:avoid}
li input[type=checkbox]{appearance:none;width:11px;height:11px;border:1.4px solid #164A91;border-radius:2px;margin-right:7px;vertical-align:-1px}
ul.tasks{list-style:none;padding-left:0}
blockquote{background:#EEF4FB;border-left:3px solid #164A91;border-radius:0 8px 8px 0;padding:9px 13px;margin:6px 0 10px;break-inside:avoid}
blockquote p{margin:0;font-size:10.5pt}
em{color:#586174}
hr{display:none}
.sign{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:6px;break-inside:avoid}
.sbox{border:1px solid #DDE3EC;border-radius:12px;padding:13px 15px}
.sbox h4{font:500 8pt GeistMono;color:#164A91;margin-bottom:10px}
.line{display:flex;align-items:flex-end;gap:8px;margin-bottom:10px;font-size:9.2pt;color:#586174}
.line span{width:62px;flex:none}.line i{flex:1;border-bottom:1px solid #C3CCD9;height:16px;font-style:normal;color:#0B0F14;font-size:9.6pt}
.contact{margin-top:16px;padding-top:12px;border-top:1px solid #DDE3EC;display:flex;justify-content:space-between;align-items:center;break-inside:avoid}
.contact .c{font:400 8.6pt GeistMono;color:#164A91;text-align:right;line-height:1.6}.contact .c b{font-family:Geist;font-weight:600;color:#0B1F3F}
.pb{break-before:page}
section:has(.sign){break-inside:avoid}
"""


def build_html(p, brand, fonts):
    from bs4 import BeautifulSoup
    logo = open(os.path.join(brand, "reference", "logo-master.svg"), encoding="utf-8").read()
    logo_big = re.sub(r'width="\d+" height="\d+"', 'width="190" height="37.5"', logo, count=1)
    logo_small = re.sub(r'width="\d+" height="\d+"', 'width="150" height="29.6"', logo, count=1)
    soup = BeautifulSoup(md_to_html(p["body"]), "html.parser")

    # numbered sections
    out, n = [], 0
    for h2 in soup.find_all("h2"):
        n += 1
        txt = " ".join(h2.get_text().split())
        m = re.match(r"^(\d+)[.)]?\s+(.*)$", txt)
        num, name = (m.group(1).zfill(2), m.group(2)) if m else (str(n).zfill(2), txt)
        h2.clear(); s = soup.new_tag("span", attrs={"class": "num"}); s.string = num; h2.append(s); h2.append(name)
    # signature tables
    for t in soup.find_all("table"):
        ths = [th.get_text().strip() for th in t.find_all("th")]
        if ths and all(h.lower().startswith("for ") for h in ths):
            cols = [[] for _ in ths]
            for tr in t.find("tbody").find_all("tr") if t.find("tbody") else []:
                for i, td in enumerate(tr.find_all("td")[:len(ths)]):
                    k, _, v = td.get_text().partition(":")
                    cols[i].append((k.strip(), "" if set(v.strip()) <= set("_ ") else v.strip()))
            boxes = "".join(f'<div class="sbox"><h4>{html.escape(h)}</h4>' + "".join(
                f'<div class="line"><span>{html.escape(k)}</span><i>{html.escape(v)}</i></div>' for k, v in col) + "</div>" for h, col in zip(ths, cols))
            t.replace_with(BeautifulSoup(f'<div class="sign">{boxes}</div>', "html.parser"))
    # task lists and long short-item lists
    for ul in soup.find_all("ul"):
        if ul.find("input"):
            ul["class"] = ul.get("class", []) + ["tasks"]
        items = ul.find_all("li", recursive=False)
        if len(items) >= 7 and all(len(li.get_text()) < 60 for li in items):
            ul["class"] = ul.get("class", []) + ["cols"]
    # wrap sections
    body = str(soup)
    parts = re.split(r"(?=<h2)", body)
    body = parts[0] + "".join(f"<section>{x}</section>" for x in parts[1:])

    # cover meta
    metas = []
    for k, vals in p["meta"]:
        v = [f'<b>{html.escape(vals[0])}</b>'] + [f'<span class="web">{html.escape(x)}</span>' if x.startswith("www.") else html.escape(x) for x in vals[1:]]
        metas.append(f'<div><div class="k">{html.escape(k)}</div><div class="v">{"<br>".join(v)}</div></div>')
    big = [i for i, (_, v) in enumerate(p["meta"]) if len(v) > 1]
    small = [i for i, (_, v) in enumerate(p["meta"]) if len(v) <= 1]
    css_meta = ""
    if big and small:  # stack the one-line items (date, valid until) in one column
        cols = len(big) + 1
        for j, i in enumerate(big): css_meta += f".meta>div:nth-child({i+1}){{grid-column:{j+1};grid-row:1/{len(small)+1}}}"
        for j, i in enumerate(small): css_meta += f".meta>div:nth-child({i+1}){{grid-column:{cols};grid-row:{j+1}}}"
        metacols = " ".join(["1.05fr"] + ["1.7fr"] * (len(big) - 1) + [".8fr"])
    else:
        metacols = f"{max(len(metas),1)},1fr"
    company = p["closing"][0].strip("* ") if p["closing"] else "Infintrix Technologies"
    web = next((re.search(r"www\.[\w.-]+", l).group(0) for l in p["closing"] if re.search(r"www\.[\w.-]+", l)), "www.infintrixtech.com")
    client = next((v[0] for k, v in p["meta"] if k.lower().startswith("prepared for")), "")
    footer = "  ·  ".join(x for x in [web, p["title"], client] if x).replace('"', "'")
    closing = "<br>".join([f"<b>{html.escape(company)}</b>"] + [html.escape(l) for l in p["closing"][1:]])

    css = CSS % dict(geist=fonts["geist"], mono=fonts["mono"], footer=footer, metacols=metacols) + css_meta
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(p['title'])}</title><style>{css}</style></head><body>
<div class="cover"><div class="band"></div><div class="band2"></div>{logo_big}
<div class="eyebrow">{html.escape(p['eyebrow'])}</div><h1>{html.escape(p['title'])}</h1><div class="sub">{html.escape(p['subtitle'])}</div></div>
<div class="meta">{''.join(metas)}</div>
{body}
<div class="contact">{logo_small}<div class="c">{closing}</div></div>
</body></html>"""


def chrome():
    for b in ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"]:
        if shutil.which(b):
            return shutil.which(b)
    mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if os.path.exists(mac):
        return mac
    sys.exit("Google Chrome or Chromium is needed to print the PDF.")


def print_pdf(html_path, pdf_path):
    subprocess.run([chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--allow-file-access-from-files",
                    "--no-pdf-header-footer", f"--print-to-pdf={pdf_path}", "file://" + os.path.abspath(html_path)],
                   check=True, capture_output=True)


# ---------------------------------------------------------------- DOCX
def build_docx(md_text, p, brand, logo_png, out):
    from docx import Document
    from docx.shared import Pt, RGBColor, Cm, Emu
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    BLUE, NAVY, INK, SKY, GREY = RGBColor(0x16, 0x4A, 0x91), RGBColor(0x0B, 0x1F, 0x3F), RGBColor(0x0B, 0x0F, 0x14), RGBColor(0x3C, 0x80, 0xC2), RGBColor(0x58, 0x61, 0x74)
    tmp = tempfile.mkdtemp()
    ref = os.path.join(tmp, "ref.docx")
    with open(ref, "wb") as f:
        f.write(subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"], capture_output=True, check=True).stdout)
    rd = Document(ref)
    st = rd.styles
    by_name = {x.name.lower(): x for x in st}
    def style(name, size=None, color=None, bold=None, font="Arial"):
        s = by_name.get(name.lower())
        if s is None: return
        s.font.name = font
        rpr = s.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
        if rf is None: rf = OxmlElement("w:rFonts"); rpr.append(rf)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): rf.set(qn(a), font)
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
            if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
        if size: s.font.size = Pt(size)
        if color is not None: s.font.color.rgb = color
        if bold is not None: s.font.bold = bold
    for n in ["Normal", "Body Text", "First Paragraph", "Compact"]: style(n, 10, INK)
    style("Title", 24, NAVY, True); style("Subtitle", 12, GREY, False)
    style("Heading 1", 22, NAVY, True); style("Heading 2", 15, BLUE, True); style("Heading 3", 11, NAVY, True)
    style("Block Text", 10.5, NAVY)
    for n in ["body text", "first paragraph"]:
        if n in by_name: by_name[n].paragraph_format.space_after = Pt(6)
    for sec in rd.sections:
        sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
        sec.left_margin = sec.right_margin = Cm(1.9); sec.top_margin = sec.bottom_margin = Cm(1.8)
    rd.save(ref)

    md_body = md_text
    raw = os.path.join(tmp, "raw.docx")
    lua = os.path.join(tmp, "br.lua")
    open(lua, "w").write("function RawInline(el)\n  if el.format:match('html') and el.text:match('^<br%s*/?>$') then return pandoc.LineBreak() end\nend\n")
    subprocess.run(["pandoc", "-f", "gfm", "-t", "docx", "--reference-doc", ref, "--lua-filter", lua, "-o", raw], input=md_body, text=True, check=True)
    doc = Document(raw)

    def shade(cell, fill):
        tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
        sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), fill); tcPr.append(sh)
    def borders(tbl):
        tblPr = tbl._tbl.tblPr; b = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            e = OxmlElement(f"w:{side}")
            if side in ("bottom", "insideH"):
                e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), "DDE3EC")
            else:
                e.set(qn("w:val"), "nil")
            b.append(e)
        tw = tblPr.find(qn("w:tblW"))
        if tw is None: tw = OxmlElement("w:tblW"); tblPr.append(tw)
        tw.set(qn("w:w"), "5000"); tw.set(qn("w:type"), "pct")
        old = tblPr.find(qn("w:tblBorders"))
        if old is not None: tblPr.remove(old)
        tblPr.append(b)
        cm = OxmlElement("w:tblCellMar")
        for side, v in (("top", 70), ("bottom", 70), ("left", 120), ("right", 120)):
            e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); cm.append(e)
        tblPr.append(cm)
    for i, t in enumerate(doc.tables):
        borders(t)
        if i == 0:  # cover meta table: no header shading
            continue
        for c in t.rows[0].cells:
            shade(c, "EEF4FB")
            for par in c.paragraphs:
                for r in par.runs: r.font.color.rgb = BLUE; r.font.bold = True; r.font.size = Pt(9)
        for row in t.rows[1:]:
            for par in row.cells[0].paragraphs:
                for r in par.runs: r.font.color.rgb = NAVY
            for c in row.cells:
                for par in c.paragraphs:
                    for r in par.runs:
                        if r.font.size is None: r.font.size = Pt(9.5)
    # Number section headings and add a rule under them
    n = 0
    for par in doc.paragraphs:
        if par.style.name.lower() == "heading 2":
            n += 1
            if not re.match(r"^\d", par.text):
                par.runs[0].text = f"{n:02d}. " + par.runs[0].text if par.runs else par.text
            pPr = par._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr"); bt = OxmlElement("w:bottom")
            bt.set(qn("w:val"), "single"); bt.set(qn("w:sz"), "4"); bt.set(qn("w:space"), "4"); bt.set(qn("w:color"), "DDE3EC")
            bd.append(bt); pPr.append(bd)
            par.paragraph_format.space_before = Pt(16); par.paragraph_format.space_after = Pt(8); par.paragraph_format.keep_with_next = True
        if par.style.name.lower() == "heading 1":
            par.paragraph_format.space_after = Pt(4)
    # Hide horizontal-rule paragraphs pandoc emits? (pandoc renders --- as a line; keep)
    # Logo + eyebrow at top
    first = doc.paragraphs[0]
    lp = first.insert_paragraph_before(); lp.add_run().add_picture(logo_png, width=Cm(5.3)); lp.paragraph_format.space_after = Pt(14)
    ep = first.insert_paragraph_before(); er = ep.add_run(p["eyebrow"]); er.font.name = "Consolas"; er.font.size = Pt(8.5); er.font.color.rgb = BLUE
    # Footer: website + title + page X of Y
    web = next((re.search(r"www\.[\w.-]+", l).group(0) for l in p["closing"] if re.search(r"www\.[\w.-]+", l)), "www.infintrixtech.com")
    client = next((v[0] for k, v in p["meta"] if k.lower().startswith("prepared for")), "")
    for sec in doc.sections:
        fp = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
        fp.text = ""
        def fr(t):
            r = fp.add_run(t); r.font.name = "Consolas"; r.font.size = Pt(7); r.font.color.rgb = RGBColor(0x7A, 0x86, 0x9A); return r
        def field(code):
            r = fr("")
            for tag, txt in (("begin", None), (None, code), ("end", None)):
                if tag:
                    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag); r._r.append(e)
                else:
                    e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; r._r.append(e)
        fr("  ·  ".join(x for x in [web, p["title"], client] if x) + "     Page "); field("PAGE"); fr(" of "); field("NUMPAGES")
    doc.core_properties.title = p["title"]; doc.core_properties.author = p["closing"][0].strip("* ") if p["closing"] else "Infintrix Technologies"
    doc.save(out)
    # drop zip folder entries (Word via cloud co-editing can refuse them)
    subprocess.run(["zip", "-d", out, "*/"], capture_output=True)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("markdown"); ap.add_argument("--out-dir"); ap.add_argument("--brand-dir")
    ap.add_argument("--no-docx", action="store_true"); ap.add_argument("--no-preview", action="store_true")
    a = ap.parse_args()
    md_path = os.path.abspath(a.markdown)
    md = open(md_path, encoding="utf-8").read()
    p = parse(md)
    brand = find_brand(a.brand_dir)
    sys.path.insert(0, os.path.join(brand, "scripts"))
    import brand_assets as B
    fonts = dict(geist=B.font_path("geist"), mono=B.font_path("mono"))
    out_dir = os.path.abspath(a.out_dir or os.path.dirname(md_path)); os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(md_path))[0]
    work = os.path.join(out_dir, ".build"); os.makedirs(work, exist_ok=True)

    html_path = os.path.join(work, stem + ".html")
    open(html_path, "w", encoding="utf-8").write(build_html(p, brand, fonts))
    pdf = os.path.join(out_dir, stem + ".pdf"); print_pdf(html_path, pdf); print("PDF ", pdf)

    if not a.no_docx:
        logo_png = os.path.join(work, "logo.png"); B.logo(200, "full").save(logo_png)
        docx = os.path.join(out_dir, stem + ".docx"); build_docx(md, p, brand, logo_png, docx); print("DOCX", docx)

    if not a.no_preview and shutil.which("pdftoppm"):
        pv = os.path.join(out_dir, "preview"); os.makedirs(pv, exist_ok=True)
        for f in glob.glob(os.path.join(pv, "page-*.jpg")): os.remove(f)
        subprocess.run(["pdftoppm", "-jpeg", "-r", "80", pdf, os.path.join(pv, "page")], check=True)
        pages = sorted(glob.glob(os.path.join(pv, "page-*.jpg")))
        print(f"Preview: {len(pages)} page(s) in {pv}")


if __name__ == "__main__":
    main()
