# -*- coding: utf-8 -*-
"""Rafeeq file generation: turns a JSON document spec into xlsx / docx / pdf bytes.

Spec shape (produced by the model, validated here):
{
  "kind": "xlsx" | "docx" | "pdf",
  "title": "...",
  "filename": "optional-name",
  "blocks": [
    {"type": "heading", "text": "..."},
    {"type": "para", "text": "..."},
    {"type": "bullets", "items": ["...", "..."]},
    {"type": "kv", "items": [["المفتاح", "القيمة"], ...]},
    {"type": "table", "columns": ["..."], "rows": [["..."], ...]}
  ]
}
"""
import io
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE, "fonts")
FONT_URLS = {
    "Amiri-Regular.ttf": [
        "https://raw.githubusercontent.com/google/fonts/main/ofl/amiri/Amiri-Regular.ttf",
        "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Regular.ttf",
    ],
    "Amiri-Bold.ttf": [
        "https://raw.githubusercontent.com/google/fonts/main/ofl/amiri/Amiri-Bold.ttf",
        "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Bold.ttf",
    ],
}


def font_path(name):
    """Repo copy first (fonts/ then repo root), then a cached download, then fetch it."""
    for d in (FONT_DIR, BASE, "/tmp"):
        p = os.path.join(d, name)
        if os.path.exists(p) and os.path.getsize(p) > 10000:
            return p
    for url in FONT_URLS.get(name, []):
        try:
            import urllib.request
            with urllib.request.urlopen(url, timeout=45) as r:
                data = r.read()
            if len(data) > 10000:
                dst = os.path.join("/tmp", name)
                with open(dst, "wb") as f:
                    f.write(data)
                return dst
        except Exception:
            continue
    return os.path.join(FONT_DIR, name)


FONT_REGULAR = font_path("Amiri-Regular.ttf")
FONT_BOLD = font_path("Amiri-Bold.ttf")
FONT_FAMILY = "Amiri"
DOC_FONT = "Arial"

MAX_BLOCKS = 80
MAX_TABLE_ROWS = 400
MAX_TABLE_COLS = 12
MAX_BYTES = 5 * 1024 * 1024

VERBS = (
    "اعمل", "أعمل", "اعملي", "أعملي", "اعملهالي", "اكتب", "اكتبي", "اكتبلي", "اكتبهالي",
    "جهز", "جهزي", "جهزلي", "طلع", "طلعي", "طلعلي", "سوي", "سويلي", "حضر", "حضري",
    "عايز", "عاوز", "محتاج", "محتاجة", "ابعتلي", "ابعتهالي", "هاتلي", "عمل",
    "make", "create", "write", "prepare", "generate", "draft", "build", "produce", "send",
)
FILE_WORDS = (
    "اكسل", "إكسل", "اكسيل", "excel", "xlsx", "شيت", "سبريدشيت", "spreadsheet",
    "ورد", "word", "docx", "مستند", "document", "ملف", "file",
    "pdf", "بي دي اف", "بي دي إف",
    "جدول", "جداول", "table", "ميزانية", "ميزانيه", "budget",
    "فاتورة", "فاتوره", "invoice", "عرض سعر", "عرضسعر", "quotation", "quote",
    "عقد", "اتفاقية", "contract", "سي في", "سيفي", "cv", "resume", "سيرة ذاتية",
    "مقال", "مقالة", "article", "بوست", "post", "إعلان", "اعلان", "ad copy", "كابشن", "caption",
    "تقرير", "report", "خطاب", "letter", "proposal", "مقترح", "قائمة", "لستة", "list",
)


def wants_file(text):
    """True when the message looks like a request to produce a document."""
    low = (text or "").lower()
    if len(low.strip()) < 6:
        return False
    word = any(w in low for w in FILE_WORDS)
    if not word:
        return False
    if any(v in low for v in VERBS):
        return True
    # an explicit format mention is enough on its own
    return any(w in low for w in ("xlsx", "docx", "pdf", "excel", "word", "اكسل", "إكسل", "اكسيل"))


def safe_name(spec):
    kind = spec.get("kind") if spec.get("kind") in ("xlsx", "docx", "pdf") else "docx"
    raw = (spec.get("filename") or spec.get("title") or "rafeeq-file").strip()
    raw = re.sub(r"\.(xlsx|docx|pdf)$", "", raw, flags=re.I)
    raw = re.sub(r"[\\/:*?\"<>|\r\n\t]+", " ", raw)
    raw = re.sub(r"\s+", " ", raw).strip() or "rafeeq-file"
    return raw[:60].strip() + "." + kind


def _num(v):
    """Turn a numeric-looking string into int/float so Excel can compute with it."""
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip().replace("\u066b", ".").replace("\u066c", ",")
    s2 = s.replace(",", "").replace(" ", "")
    s2 = s2.replace("٬", "").replace("٫", ".")
    try:
        if re.fullmatch(r"-?\d+", s2):
            return int(s2)
        if re.fullmatch(r"-?\d+\.\d+", s2):
            return float(s2)
    except Exception:
        pass
    return v


def _blocks(spec):
    out = []
    for b in (spec.get("blocks") or [])[:MAX_BLOCKS]:
        if not isinstance(b, dict):
            continue
        t = b.get("type")
        if t not in ("heading", "para", "bullets", "kv", "table"):
            continue
        if t == "table":
            rows = []
            for r in (b.get("rows") or [])[:MAX_TABLE_ROWS]:
                if isinstance(r, list):
                    rows.append(["" if c is None else str(c) for c in r][:MAX_TABLE_COLS])
            cols = [str(c) for c in (b.get("columns") or [])][:MAX_TABLE_COLS]
            if cols or rows:
                out.append({"type": "table", "columns": cols, "rows": rows})
        elif t == "bullets":
            items = [str(i) for i in (b.get("items") or []) if str(i).strip()]
            if items:
                out.append({"type": "bullets", "items": items})
        elif t == "kv":
            items = []
            for pair in (b.get("pairs") or b.get("items") or []):
                if isinstance(pair, list) and len(pair) >= 2:
                    items.append([str(pair[0]), str(pair[1])])
                elif isinstance(pair, dict) and "key" in pair:
                    items.append([str(pair.get("key")), str(pair.get("value", ""))])
            if items:
                out.append({"type": "kv", "items": items})
        else:
            txt = str(b.get("text") or "").strip()
            if txt:
                out.append({"type": t, "text": txt})
    return out


# ---------------------------------------------------------------- xlsx

def render_xlsx(spec):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    head_fill = PatternFill("solid", fgColor="1F4E5A")
    head_font = Font(name=DOC_FONT, size=11, bold=True, color="FFFFFF")
    title_font = Font(name=DOC_FONT, size=15, bold=True, color="1F4E5A")
    body_font = Font(name=DOC_FONT, size=11)
    side = Side(style="thin", color="BFC9CA")
    box = Border(left=side, right=side, top=side, bottom=side)
    right = Alignment(horizontal="right", vertical="center", wrap_text=True)
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)

    title = (spec.get("title") or "").strip()
    sheets = 0
    pending_heading = ""

    def new_sheet(name):
        nm = re.sub(r"[\\/*?:\[\]]", " ", name or "").strip()[:28] or ("ورقة " + str(sheets + 1))
        ws = wb.create_sheet(nm)
        ws.sheet_view.rightToLeft = True
        return ws

    def put_title(ws, text, width):
        if not text:
            return 1
        ws.cell(row=1, column=1, value=text).font = title_font
        ws.cell(row=1, column=1).alignment = right
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(1, width))
        ws.row_dimensions[1].height = 26
        return 3

    def widths(ws, values_by_col):
        for i, vals in enumerate(values_by_col, start=1):
            longest = max([len(str(v)) for v in vals if v is not None] or [8])
            ws.column_dimensions[get_column_letter(i)].width = min(48, max(10, longest + 4))

    for b in _blocks(spec):
        if b["type"] == "heading":
            pending_heading = b["text"]
            continue
        if b["type"] == "table":
            cols = b["columns"]
            rows = b["rows"]
            width = max(len(cols), max([len(r) for r in rows] or [0]), 2)
            ws = new_sheet(pending_heading or title)
            sheets += 1
            row_i = put_title(ws, title, width)
            if pending_heading:
                hc = ws.cell(row=row_i, column=1, value=pending_heading)
                hc.font = Font(name=DOC_FONT, size=12, bold=True)
                hc.alignment = Alignment(horizontal="right", vertical="center", wrap_text=False)
                ws.merge_cells(start_row=row_i, start_column=1, end_row=row_i, end_column=width)
                ws.row_dimensions[row_i].height = 20
                row_i += 2
            start = row_i
            if cols:
                for j, c in enumerate(cols, start=1):
                    cell = ws.cell(row=row_i, column=j, value=c)
                    cell.font = head_font
                    cell.fill = head_fill
                    cell.alignment = center
                    cell.border = box
                ws.row_dimensions[row_i].height = 24
                row_i += 1
            for r in rows:
                total_row = bool(r) and any(k in str(r[0]) for k in ("إجمالي", "الإجمالي", "المجموع", "total", "Total"))
                for j in range(1, width + 1):
                    v = r[j - 1] if j - 1 < len(r) else ""
                    cell = ws.cell(row=row_i, column=j, value=_num(v) if v != "" else None)
                    cell.font = Font(name=DOC_FONT, size=11, bold=True) if total_row else body_font
                    cell.alignment = center if isinstance(cell.value, (int, float)) else right
                    cell.border = box
                row_i += 1
            ws.freeze_panes = ws.cell(row=start, column=1)
            cols_data = []
            for j in range(width):
                vals = ([cols[j]] if j < len(cols) else []) + [r[j] if j < len(r) else "" for r in rows]
                cols_data.append(vals)
            widths(ws, cols_data)
            pending_heading = ""
            continue

        # kv / bullets / para -> a two-column or one-column sheet
        ws = new_sheet(pending_heading or title)
        sheets += 1
        row_i = put_title(ws, title, 2)
        if pending_heading:
            ws.cell(row=row_i, column=1, value=pending_heading).font = Font(
                name=DOC_FONT, size=12, bold=True)
            ws.cell(row=row_i, column=1).alignment = right
            row_i += 2
        if b["type"] == "kv":
            for k, v in b["items"]:
                kc = ws.cell(row=row_i, column=1, value=k)
                kc.font = Font(name=DOC_FONT, size=11, bold=True)
                kc.alignment = right
                kc.border = box
                vc = ws.cell(row=row_i, column=2, value=_num(v))
                vc.font = body_font
                vc.alignment = center if isinstance(vc.value, (int, float)) else right
                vc.border = box
                row_i += 1
            widths(ws, [[k for k, _ in b["items"]], [v for _, v in b["items"]]])
        else:
            items = b["items"] if b["type"] == "bullets" else [b["text"]]
            for it in items:
                c = ws.cell(row=row_i, column=1, value=("- " + it) if b["type"] == "bullets" else it)
                c.font = body_font
                c.alignment = right
                row_i += 1
            widths(ws, [items])
        pending_heading = ""

    if not wb.sheetnames:
        ws = wb.create_sheet("ورقة 1")
        ws.sheet_view.rightToLeft = True
        put_title(ws, title or "ملف رفيق", 2)
        ws.column_dimensions["A"].width = 40

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------- docx

def render_docx(spec):
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    def set_cs_font(el_rPr, name=DOC_FONT):
        rf = el_rPr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            el_rPr.append(rf)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rf.set(qn(attr), name)

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(2.2)
    try:
        bidi = OxmlElement("w:bidi")
        sec._sectPr.append(bidi)
    except Exception:
        pass

    normal = doc.styles["Normal"]
    normal.font.name = DOC_FONT
    normal.font.size = Pt(12)
    set_cs_font(normal.element.get_or_add_rPr())

    def rtl_par(par, align=WD_ALIGN_PARAGRAPH.RIGHT):
        pPr = par._p.get_or_add_pPr()
        pPr.append(OxmlElement("w:bidi"))
        par.alignment = align
        return par

    def add_run(par, text, bold=False, size=12, color=None):
        r = par.add_run(text)
        r.bold = bold
        r.font.size = Pt(size)
        r.font.name = DOC_FONT
        if color:
            r.font.color.rgb = RGBColor(*color)
        rPr = r._element.get_or_add_rPr()
        rPr.append(OxmlElement("w:rtl"))
        set_cs_font(rPr)
        return r

    title = (spec.get("title") or "").strip()
    if title:
        p = doc.add_paragraph()
        rtl_par(p, WD_ALIGN_PARAGRAPH.CENTER)
        add_run(p, title, bold=True, size=18, color=(0x1F, 0x4E, 0x5A))

    for b in _blocks(spec):
        if b["type"] == "heading":
            p = doc.add_paragraph()
            rtl_par(p)
            add_run(p, b["text"], bold=True, size=14, color=(0x1F, 0x4E, 0x5A))
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
        elif b["type"] == "para":
            p = doc.add_paragraph()
            rtl_par(p, WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.4
            add_run(p, b["text"])
        elif b["type"] == "bullets":
            for it in b["items"]:
                p = doc.add_paragraph(style="List Bullet")
                rtl_par(p)
                p.paragraph_format.space_after = Pt(2)
                add_run(p, it)
        elif b["type"] == "kv":
            t = doc.add_table(rows=0, cols=2)
            t.style = "Table Grid"
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            tblPr = t._tbl.tblPr
            tblPr.append(OxmlElement("w:bidiVisual"))
            for k, v in b["items"]:
                cells = t.add_row().cells
                for cell, val, bold in ((cells[0], k, True), (cells[1], v, False)):
                    cp = cell.paragraphs[0]
                    rtl_par(cp)
                    add_run(cp, val, bold=bold, size=11)
            doc.add_paragraph()
        elif b["type"] == "table":
            cols = b["columns"]
            ncols = max(len(cols), max([len(r) for r in b["rows"]] or [0]), 1)
            t = doc.add_table(rows=0, cols=ncols)
            t.style = "Table Grid"
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t._tbl.tblPr.append(OxmlElement("w:bidiVisual"))
            if cols:
                cells = t.add_row().cells
                for i in range(ncols):
                    cp = cells[i].paragraphs[0]
                    rtl_par(cp, WD_ALIGN_PARAGRAPH.CENTER)
                    add_run(cp, cols[i] if i < len(cols) else "", bold=True, size=11,
                            color=(0x1F, 0x4E, 0x5A))
            for r in b["rows"]:
                cells = t.add_row().cells
                for i in range(ncols):
                    cp = cells[i].paragraphs[0]
                    rtl_par(cp)
                    add_run(cp, r[i] if i < len(r) else "", size=11)
            doc.add_paragraph()

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------- pdf

_PDF_READY = {"ok": False}


def _pdf_fonts():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    if not _PDF_READY["ok"]:
        pdfmetrics.registerFont(TTFont(FONT_FAMILY, FONT_REGULAR))
        bold = FONT_BOLD if os.path.exists(FONT_BOLD) else FONT_REGULAR
        pdfmetrics.registerFont(TTFont(FONT_FAMILY + "-Bold", bold))
        try:
            from reportlab.pdfbase.pdfmetrics import registerFontFamily
            registerFontFamily(FONT_FAMILY, normal=FONT_FAMILY, bold=FONT_FAMILY + "-Bold",
                               italic=FONT_FAMILY, boldItalic=FONT_FAMILY + "-Bold")
        except Exception:
            pass
        _PDF_READY["ok"] = True
    return FONT_FAMILY


def shape(text):
    """Arabic shaping + bidi so reportlab draws joined, correctly ordered letters."""
    t = str(text or "")
    if not t.strip():
        return ""
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(t))
    except Exception:
        return t


def _esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def render_pdf(spec):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    font = _pdf_fonts()
    brand = colors.HexColor("#1F4E5A")
    st_title = ParagraphStyle("t", fontName=font, fontSize=19, leading=26, alignment=TA_CENTER,
                              textColor=brand, spaceAfter=14)
    st_head = ParagraphStyle("h", fontName=font, fontSize=14, leading=20, alignment=TA_RIGHT,
                             textColor=brand, spaceBefore=10, spaceAfter=4)
    st_body = ParagraphStyle("b", fontName=font, fontSize=11.5, leading=20, alignment=TA_JUSTIFY,
                             spaceAfter=6)
    st_cell = ParagraphStyle("c", fontName=font, fontSize=10.5, leading=15, alignment=TA_RIGHT)
    st_cellc = ParagraphStyle("cc", fontName=font, fontSize=10.5, leading=15, alignment=TA_CENTER)
    st_bullet = ParagraphStyle("bl", fontName=font, fontSize=11.5, leading=19, alignment=TA_RIGHT,
                               rightIndent=12, spaceAfter=2)

    story = []
    title = (spec.get("title") or "").strip()
    if title:
        story.append(Paragraph(_esc(shape(title)), st_title))

    for b in _blocks(spec):
        if b["type"] == "heading":
            story.append(Paragraph(_esc(shape(b["text"])), st_head))
        elif b["type"] == "para":
            story.append(Paragraph(_esc(shape(b["text"])), st_body))
        elif b["type"] == "bullets":
            for it in b["items"]:
                story.append(Paragraph(_esc(shape("• " + it)), st_bullet))
            story.append(Spacer(1, 4))
        elif b["type"] == "kv":
            data = [[Paragraph(_esc(shape(k)), st_cell), Paragraph(_esc(shape(v)), st_cell)]
                    for k, v in b["items"]]
            t = Table(data, colWidths=[5.2 * cm, 10.3 * cm])
            t.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BFC9CA")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF1F2")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.append(t)
            story.append(Spacer(1, 8))
        elif b["type"] == "table":
            cols = b["columns"]
            ncols = max(len(cols), max([len(r) for r in b["rows"]] or [0]), 1)
            head = [Paragraph(_esc(shape(cols[i] if i < len(cols) else "")), st_cellc) for i in range(ncols)]
            data = [head] if cols else []
            for r in b["rows"]:
                data.append([Paragraph(_esc(shape(r[i] if i < len(r) else "")), st_cell) for i in range(ncols)])
            if data:
                width = 15.5 * cm / ncols
                t = Table(data, colWidths=[width] * ncols, repeatRows=1 if cols else 0)
                t.setStyle(TableStyle([
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BFC9CA")),
                    ("BACKGROUND", (0, 0), (-1, 0), brand),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]))
                story.append(KeepTogether([t]) if len(data) <= 12 else t)
                story.append(Spacer(1, 8))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm,
                            topMargin=2.0 * cm, bottomMargin=2.0 * cm, title=title or "Rafeeq")
    doc.build(story or [Paragraph(_esc(shape(title or "ملف رفيق")), st_body)])
    return buf.getvalue()


RENDER = {"xlsx": render_xlsx, "docx": render_docx, "pdf": render_pdf}
MIME = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pdf": "application/pdf",
}
LABEL = {"xlsx": "إكسل", "docx": "ورد", "pdf": "PDF"}


def build(spec):
    """Return (kind, filename, mime, bytes) or raise ValueError with a user-safe reason."""
    if not isinstance(spec, dict):
        raise ValueError("spec")
    kind = (spec.get("kind") or "").strip().lower()
    if kind not in RENDER:
        raise ValueError("kind")
    if not _blocks(spec):
        raise ValueError("empty")
    data = RENDER[kind](spec)
    if not data:
        raise ValueError("render")
    if len(data) > MAX_BYTES:
        raise ValueError("big")
    return kind, safe_name(spec), MIME[kind], data


def font_status():
    ok = os.path.exists(FONT_REGULAR) and os.path.exists(FONT_BOLD)
    return "amiri" if ok else "missing"
