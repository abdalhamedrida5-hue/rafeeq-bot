"""أشكال بارامترية: من أبعاد العميل لملف DXF حقيقي + ورقة رسم PDF.

مفيش أي مكتبة خارجية. DXF R12 بـLINE entities (بيتفتح في أي برنامج أوتوكاد)،
وPDF مكتوب بالكود (خطوط + Helvetica للعناوين اللاتينية).
"""
import io

MM = 1.0


def _fmt(v):
    return ("%.3f" % float(v)).rstrip("0").rstrip(".")


def dxf_lines(segments, texts=()):
    """segments: [(x1,y1,x2,y2)] بالمليمتر. texts: [(x,y,height,string)]."""
    out = ["0", "SECTION", "2", "ENTITIES"]
    for (x1, y1, x2, y2) in segments:
        out += ["0", "LINE", "8", "0",
                "10", _fmt(x1), "20", _fmt(y1), "30", "0.0",
                "11", _fmt(x2), "21", _fmt(y2), "31", "0.0"]
    for (x, y, h, s) in texts:
        out += ["0", "TEXT", "8", "0", "10", _fmt(x), "20", _fmt(y), "30", "0.0",
                "40", _fmt(h), "1", str(s)]
    out += ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(out) + "\n"


def _rect(x, y, w, h):
    return [(x, y, x + w, y), (x + w, y, x + w, y + h), (x + w, y + h, x, y + h), (x, y + h, x, y)]


def plate(w, h):
    """لوح مستطيل: العرض والطول بالمليمتر."""
    segs = _rect(0, 0, w, h)
    segs += [(0, h + 8, w, h + 8)]          # بعد أفقي
    segs += [(w + 8, 0, w + 8, h)]          # بعد رأسي
    texts = [(w / 2 - 10, h + 12, 5, "%.0f" % w), (w + 12, h / 2, 5, "%.0f" % h)]
    return segs, texts, "plate_%gx%g" % (w, h)


def frame(w, h, t):
    """إطار مستطيل بسمك t."""
    segs = _rect(0, 0, w, h) + _rect(t, t, w - 2 * t, h - 2 * t)
    texts = [(w / 2 - 10, h + 12, 5, "%.0f x %.0f x t%.0f" % (w, h, t))]
    return segs, texts, "frame_%gx%g_t%g" % (w, h, t)


def c_channel(h, b, t):
    """قطاع C: الارتفاع h، عرض الجناح b، السمك t."""
    w = b
    pts = [(0, 0), (w, 0), (w, t), (t, t), (t, h - t), (w, h - t), (w, h), (0, h), (0, 0)]
    segs = [(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) for i in range(len(pts) - 1)]
    texts = [(w + 10, h / 2, 5, "H %.0f" % h), (w / 2, -12, 5, "B %.0f" % b), (w + 10, t / 2, 4, "t %.1f" % t)]
    return segs, texts, "c_channel_%gx%g_t%g" % (h, b, t)


def bracket(a, b, t):
    """زاوية L: ضلع أفقي a وضلع رأسي b بسمك t."""
    pts = [(0, 0), (a, 0), (a, t), (t, t), (t, b), (0, b), (0, 0)]
    segs = [(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) for i in range(len(pts) - 1)]
    texts = [(a / 2, -12, 5, "A %.0f" % a), (a + 10, b / 2, 5, "B %.0f" % b)]
    return segs, texts, "bracket_%gx%g_t%g" % (a, b, t)


SHAPES = {
    "plate": ("لوح مستطيل", ("w", "h")),
    "frame": ("إطار", ("w", "h", "t")),
    "c_channel": ("قطاع C", ("h", "b", "t")),
    "bracket": ("زاوية L", ("a", "b", "t")),
}


def build(kind, dims):
    """يرجع (segments, texts, base_name) للشكل المطلوب."""
    k = (kind or "").strip().lower()
    if k == "plate":
        return plate(dims["w"], dims["h"])
    if k == "frame":
        return frame(dims["w"], dims["h"], dims.get("t", 5))
    if k == "c_channel":
        return c_channel(dims["h"], dims["b"], dims.get("t", 3))
    if k == "bracket":
        return bracket(dims["a"], dims["b"], dims.get("t", 3))
    raise ValueError("shape")


# ---------------------------------------------------------------- PDF ورقة رسم
def _pdf_escape(s):
    return str(s).replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def pdf_sheet(segments, title, dims_text, box=(595, 842)):
    """ورقة A4 فيها الرسم + مربع عنوان. بمليمتر على الورق (1pt = 0.3528mm)."""
    W, H = box
    xs = [s[0] for s in segments] + [s[2] for s in segments]
    ys = [s[1] for s in segments] + [s[3] for s in segments]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    dw, dh = max(1.0, maxx - minx), max(1.0, maxy - miny)
    area_w, area_h = W - 120.0, H - 260.0
    scale = min(area_w / dw, area_h / dh)
    ox, oy = 60.0, 200.0

    def tp(x, y):
        return (ox + (x - minx) * scale, oy + (y - miny) * scale)

    ops = ["0.5 w"]
    for (x1, y1, x2, y2) in segments:
        a, b = tp(x1, y1)
        c, d = tp(x2, y2)
        ops.append("%.2f %.2f m %.2f %.2f l S" % (a, b, c, d))
    # مربع العنوان
    ops.append("0.8 w 20 20 m 575 20 l 575 150 l 20 150 l h S")
    ops.append("20 120 m 575 120 l S")
    ops.append("20 90 m 575 90 l S")
    ops.append("20 60 m 575 60 l S")
    ops.append("300 20 m 300 150 l S")
    ops.append("BT /F1 14 Tf 30 128 Td (%s) Tj ET" % _pdf_escape(title))
    ops.append("BT /F1 10 Tf 30 100 Td (DIMENSIONS) Tj ET")
    ops.append("BT /F1 11 Tf 30 70 Td (%s) Tj ET" % _pdf_escape(dims_text))
    ops.append("BT /F1 9 Tf 30 35 Td (UNITS: mm   SCALE: 1:%d) Tj ET" % max(1, int(round(1 / scale)) if scale < 1 else 1))
    ops.append("BT /F1 9 Tf 310 35 Td (RAFiQ - automatic drawing) Tj ET")
    content = "\n".join(ops).encode("latin-1", "replace")

    objs = []
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objs.append(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>" % (W, H)).encode())
    objs.append(b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(("%d 0 obj\n" % i).encode() + body + b"\nendobj\n")
    xref_at = out.tell()
    out.write(("xref\n0 %d\n" % (len(objs) + 1)).encode())
    out.write(b"0000000000 65535 f \n")
    for off in offsets:
        out.write(("%010d 00000 n \n" % off).encode())
    out.write(("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref_at)).encode())
    return out.getvalue()
