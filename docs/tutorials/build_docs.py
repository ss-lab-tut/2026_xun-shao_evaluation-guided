"""Markdown の教材から Word 版と確認用 PDF を作る。

    python docs/tutorials/build_docs.py [--pandoc PATH] [--soffice PATH]

本文の基準は master_A.md・master_B.md。変換で変えるのは次の三点だけで、本文の文章は変えない。
  1. Markdown の手書きの目次（<!-- toc --> から <!-- /toc --> まで）を、Word の自動目次に置き換える。
  2. 先頭の題名の 4 行（題名・英題・版・所属）を、Word の表紙に移す。
  3. リポジトリ内への相対リンクを、GitHub の URL に置き換える（Word の中では相対リンクが働かないため）。
必要なもの：pandoc 3.x、LibreOffice（soffice）、python-docx。
"""
import argparse
import pathlib
import re
import shutil
import subprocess
import tempfile
import zipfile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from docx.text.paragraph import Paragraph

HERE = pathlib.Path(__file__).resolve().parent
REPO_URL = "https://github.com/ss-lab-tut/2026_xun-shao_evaluation-guided/blob/main"
BODY_FONT = "游明朝"
HEAD_FONT = "游ゴシック"
LATIN_FONT = "Times New Roman"
DOCS = ["master_A", "master_B"]
# 確認用 PDF を作る LibreOffice（macOS）では游明朝・游ゴシックが正しく解決されないため、
# PDF 用の一時コピーでだけフォント名をヒラギノに差し替える（本文は同じ）
PDF_FONTS = {BODY_FONT: "Hiragino Mincho ProN", HEAD_FONT: "Hiragino Sans"}


def pdf_from_docx(soffice, docx, pdf_dir, td):
    tmp = td / docx.name
    with zipfile.ZipFile(docx) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith(".xml"):
                t = data.decode("utf-8")
                for a, b in PDF_FONTS.items():
                    t = t.replace(f'"{a}"', f'"{b}"')
                data = t.encode("utf-8")
            zout.writestr(item, data)
    subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(pdf_dir), str(tmp)],
                   check=True, capture_output=True)


def which(name, given):
    if given:
        return given
    p = shutil.which(name)
    if not p:
        raise SystemExit(f"{name} が見つかりません。--{name} でパスを指定してください。")
    return p


def prepare_markdown(src):
    text = src.read_text()
    lines = text.split("\n")
    assert lines[0].startswith("# "), "1 行目は題名（# ...）であること"
    title, _, theme = lines[0][2:].strip().partition("　")   # 「修士A チュートリアル」と研究題目
    english = lines[2].strip().strip("*")
    subtitle = theme.strip()
    edition_line = lines[4].strip()
    edition = edition_line.split("｜")[0].replace("**", "").strip()
    org = edition_line.split("｜")[1].strip() if "｜" in edition_line else ""
    body = "\n".join(lines[5:])
    body = re.sub(r"<!-- toc -->.*?<!-- /toc -->\n", "", body, flags=re.S)

    def fix_link(m):
        label, target = m.group(1), m.group(2)
        if re.match(r"[a-z]+://", target) or target.startswith("#"):
            return m.group(0)
        if target.startswith("figures/") and target.endswith(".png") and m.group(0).startswith("!"):
            return m.group(0)
        path = (src.parent / target.split("#")[0]).resolve()
        rel = path.relative_to(HERE.parents[1])
        return f"{'!' if m.group(0).startswith('!') else ''}[{label}]({REPO_URL}/{rel.as_posix()})"

    body = re.sub(r"!?\[([^\]]*)\]\(([^)]+)\)", fix_link, body)
    return title, subtitle, edition, org + "\n" + english, body


def make_reference(pandoc, path):
    data = subprocess.run([pandoc, "--print-default-data-file", "reference.docx"],
                          check=True, capture_output=True).stdout
    path.write_bytes(data)
    doc = Document(path)

    def set_font(style, east, size=None, bold=None, color=None):
        style.font.name = LATIN_FONT
        rpr = style.element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.append(fonts)
        for k in ("w:ascii", "w:hAnsi", "w:cs"):
            fonts.set(qn(k), LATIN_FONT)
        fonts.set(qn("w:eastAsia"), east)
        for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if fonts.get(qn(k)) is not None:
                del fonts.attrib[qn(k)]
        if size:
            style.font.size = Pt(size)
        if bold is not None:
            style.font.bold = bold
        if color is not None:
            style.font.color.rgb = color

    st = doc.styles
    for name in ("Normal", "Body Text", "First Paragraph", "Compact", "Block Text", "Table"):
        if name in [s.name for s in st]:
            set_font(st[name], BODY_FONT, 10.5)
    for name in ("Verbatim Char", "Source Code"):
        if name in [s.name for s in st]:
            rpr = st[name].element.get_or_add_rPr()
            fonts = rpr.find(qn("w:rFonts"))
            if fonts is None:
                fonts = OxmlElement("w:rFonts")
                rpr.append(fonts)
            fonts.set(qn("w:eastAsia"), HEAD_FONT)
    ink = RGBColor(0x1F, 0x2A, 0x44)
    for name, size in (("Title", 22), ("Subtitle", 13), ("Heading 1", 16), ("Heading 2", 14),
                       ("Heading 3", 12), ("Heading 4", 11), ("Date", 12)):
        if name in [s.name for s in st]:
            set_font(st[name], HEAD_FONT, size, bold=name.startswith("Heading") or name == "Title",
                     color=ink)
    for name in ("Body Text", "First Paragraph", "Compact"):
        if name in [s.name for s in st]:
            pf = st[name].paragraph_format
            pf.line_spacing = 1.15
            pf.space_after = Pt(4)
    for name in ("Heading 2", "Heading 3"):
        st[name].paragraph_format.space_before = Pt(14)
        st[name].paragraph_format.keep_with_next = True
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(22)
    sec.top_margin = sec.bottom_margin = Mm(22)
    doc.save(path)


def add_page_number_footer(doc):
    for sec in doc.sections:
        p = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
            if tag:
                fc = OxmlElement("w:fldChar")
                fc.set(qn("w:fldCharType"), tag)
                run._r.append(fc)
            else:
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = text
                run._r.append(it)


def page_break_after(paragraph):
    paragraph.add_run().add_break(WD_BREAK.PAGE)


TEXT_WIDTH_TWIPS = int((210 - 44) / 25.4 * 1440)


def _norm(t):
    return re.sub(r"\s+", "", t)


def headings(doc):
    out = []
    for p in doc.paragraphs:
        if p.style.name in ("Heading 2", "Heading 3") and p.text.strip():
            out.append((2 if p.style.name == "Heading 2" else 3, p.text.strip()))
    return out


def add_toc(doc, after_par, pages):
    """Word の目次フィールド（TOC \\o "2-3"）を、表示内容つきで after_par のあとに入れる。
    pages は見出しごとのページ番号（None なら空欄）。Word では開くときに更新される。"""
    hs = headings(doc)
    anchor = after_par._p
    title = OxmlElement("w:p")
    anchor.addnext(title)
    tp = Paragraph(title, after_par._parent)
    r = tp.add_run("目次")
    r.bold = True
    r.font.size = Pt(16)
    tp.paragraph_format.space_after = Pt(12)
    prev = title
    for i, (lvl, text) in enumerate(hs):
        el = OxmlElement("w:p")
        prev.addnext(el)
        prev = el
        par = Paragraph(el, after_par._parent)
        pPr = el.get_or_add_pPr()
        tabs = OxmlElement("w:tabs")
        tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "right")
        tab.set(qn("w:leader"), "dot")
        tab.set(qn("w:pos"), str(TEXT_WIDTH_TWIPS))
        tabs.append(tab)
        pPr.append(tabs)
        par.paragraph_format.left_indent = Pt(0 if lvl == 2 else 14)
        par.paragraph_format.space_after = Pt(1 if lvl == 3 else 3)
        par.paragraph_format.space_before = Pt(4 if lvl == 2 else 0)
        if i == 0:
            for tag, txt in (("begin", None), (None, ' TOC \\o "2-3" \\h \\z \\u '), ("separate", None)):
                rr = OxmlElement("w:r")
                if tag:
                    fc = OxmlElement("w:fldChar")
                    fc.set(qn("w:fldCharType"), tag)
                    rr.append(fc)
                else:
                    it = OxmlElement("w:instrText")
                    it.set(qn("xml:space"), "preserve")
                    it.text = txt
                    rr.append(it)
                el.append(rr)
        run = par.add_run(text)
        run.bold = lvl == 2
        par.add_run("\t" + (str(pages[i]) if pages and pages[i] else ""))
        if i == len(hs) - 1:
            rr = OxmlElement("w:r")
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), "end")
            rr.append(fc)
            el.append(rr)
    brk = OxmlElement("w:p")
    prev.addnext(brk)
    Paragraph(brk, after_par._parent).add_run().add_break(WD_BREAK.PAGE)
    # Word が開くときにフィールドを更新するよう求める
    settings = doc.settings.element
    uf = OxmlElement("w:updateFields")
    uf.set(qn("w:val"), "true")
    settings.append(uf)


def heading_pages(pdf, hs):
    """PDF の各ページの文字列から、各見出しが最初に現れるページを探す（目次のページは除く）。"""
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True,
                                                         text=True).stdout).group(1))
    texts = []
    for i in range(1, n + 1):
        t = subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", str(pdf), "-"],
                           capture_output=True, text=True).stdout
        texts.append([_norm(line) for line in t.split("\n")])
    toc_end = max(i for i, lines in enumerate(texts) if any(l == "目次" for l in lines)) if any(
        "目次" in lines for lines in texts) else 0
    out, start = [], toc_end + 1
    for lvl, h in hs:
        key = _norm(h)
        page = None
        for i in range(start, n):
            if any(l.startswith(key[:18]) for l in texts[i]):
                page = i + 1
                start = i
                break
        out.append(page)
    return out


def postprocess(path, org, pages=None):
    doc = Document(path)
    body = doc.element.body
    paras = doc.paragraphs
    # 表紙：題名・英題・版のあとに所属を置き、改ページ
    date_p = next(p for p in paras if p.style.name == "Date")
    date_p.paragraph_format.space_before = Pt(36)
    for p in paras[:4]:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p = next(p for p in paras if p.style.name == "Title")
    title_p.paragraph_format.space_before = Pt(150)
    new = OxmlElement("w:p")
    date_p._p.addnext(new)

    org_p = Paragraph(new, date_p._parent)
    org_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    org_text, english = org.split("\n", 1)
    r = org_p.add_run(org_text)
    r.font.size = Pt(12)
    # 英題は副題の直後に置く
    sub_p = next(p for p in doc.paragraphs if p.style.name == "Subtitle")
    eng = OxmlElement("w:p")
    sub_p._p.addnext(eng)
    eng_p = Paragraph(eng, sub_p._parent)
    eng_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    er = eng_p.add_run(english)
    er.italic = True
    er.font.size = Pt(11)
    page_break_after(org_p)
    add_toc(doc, org_p, pages)
    # 第 1 章以降（## の見出し）は新しいページから
    for p in doc.paragraphs:
        if p.style.name == "Heading 2" and not p.text.startswith("0 "):
            p.paragraph_format.page_break_before = True
    # 表：罫線と幅
    for t in doc.tables:
        tbl = t._tbl
        tblPr = tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "bottom", "insideH"):
            e = OxmlElement(f"w:{edge}")
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), "4")
            e.set(qn("w:color"), "808080")
            borders.append(e)
        tblPr.append(borders)
    add_page_number_footer(doc)
    doc.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pandoc")
    ap.add_argument("--soffice")
    a = ap.parse_args()
    pandoc = which("pandoc", a.pandoc)
    soffice = which("soffice", a.soffice)
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        ref = td / "reference.docx"
        make_reference(pandoc, ref)
        for name in DOCS:
            title, subtitle, edition, org, body = prepare_markdown(HERE / f"{name}.md")
            md = td / f"{name}.md"
            md.write_text(body)
            out = HERE / f"{name}.docx"
            subprocess.run([pandoc, str(md), "-f", "markdown+tex_math_dollars-yaml_metadata_block",
                            "-o", str(out), f"--reference-doc={ref}",
                            f"--resource-path={HERE}", "-M", f"title={title}", "-M",
                            f"subtitle={subtitle}", "-M", f"date={edition}"], check=True)
            raw = td / f"{name}_raw.docx"
            shutil.copy(out, raw)
            pages = None
            converged = False
            for _ in range(4):
                shutil.copy(raw, out)
                postprocess(out, org, pages)
                pdf_from_docx(soffice, out, HERE, td)
                new = heading_pages(HERE / f"{name}.pdf", headings(Document(raw)))
                if new == pages:
                    converged = True
                    break
                pages = new
            if not converged:
                raise SystemExit(f"{name}: 目次のページ番号が収束しませんでした")
            missing = [h for h, p in zip(headings(Document(raw)), pages) if p is None]
            if missing:
                raise SystemExit(f"ページが見つからない見出し: {missing}")
            print("written", out.name, (HERE / f"{name}.pdf").name)


if __name__ == "__main__":
    main()
