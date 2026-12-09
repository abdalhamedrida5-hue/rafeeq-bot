"""عقل أوتوكاد والتخطيط — معرفة + توليد ملف DXF حقيقي (R12 ASCII) بدون مكتبات خارجية.

DWG صيغة مقفولة محتاجة مكتبة مدفوعة (ODA) — البديل هنا DXF مجاني ومفتوح في أي برنامج.
"""
TITLE = "أوتوكاد وتخطيط وإنشاء"
READY = True
keys = ["أوتوكاد", "اوتوكاد", "autocad", "dwg", "dxf", "مخطط", "مساحة", "تخطيط", "إنشائي", "انشائي",
        "معماري", "رسومات تنفيذية", "قطاعات", "مساقط", "كميات", "حصر", "boq", "civil", "structural",
        "revit", "شقة", "غرفة", "متر مربع", "أبعاد"]
points = [
    "الوحدات: 1 وحدة = 1 متر في المخططات المعمارية، وثبّت ده في template لكل مشروع.",
    "الطبقات بمعيار واضح: حوائط، فتحات، أبعاد، نصوص — كل طبقة بلون وسماكة خط.",
    "الأبعاد حقيقية ومربوطة بالعناصر، والمناسيب موحدة (±0.00).",
    "الرسومات التنفيذية: مسقط أفقي + قطاعات + تفاصيل، بدون تعارضات.",
    "حصر الكميات من الرسم نفسه، ومراجعة يدوية لأهم البنود.",
    "قبل التسليم: purge/audit للملف وطباعة PDF بمقياس مضبوط.",
    "DWG محتاج مكتبة مدفوعة — أداة /plan بتطلّع DXF (يفتح في أوتوكاد وكل البرامج المجانية).",
]
sources = []


def _hdr():
    return ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC"]


def _tables(layers):
    out = ["0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", str(len(layers))]
    for name, color in layers:
        out += ["0", "LAYER", "2", name, "70", "0", "62", str(color), "6", "CONTINUOUS"]
    out += ["0", "ENDTAB", "0", "ENDSEC"]
    return out


def _line(layer, x1, y1, x2, y2):
    return ["0", "LINE", "8", layer, "10", "%.4f" % x1, "20", "%.4f" % y1, "30", "0",
            "11", "%.4f" % x2, "21", "%.4f" % y2, "31", "0"]


def _text(layer, x, y, h, s):
    return ["0", "TEXT", "8", layer, "10", "%.4f" % x, "20", "%.4f" % y, "30", "0",
            "40", "%.3f" % h, "1", str(s)]


def plan_dxf(width, length, wall=0.2, rooms=None, title="مخطط"):
    rooms = rooms or []
    layers = [("0", 7), ("WALLS", 7), ("DIMS", 3), ("TEXT", 2)]
    ent = []
    for (x1, y1, x2, y2) in [(0, 0, width, 0), (0, length, width, length), (0, 0, 0, length), (width, 0, width, length)]:
        ent += _line("WALLS", x1, y1, x2, y2)
    t = wall
    for (x1, y1, x2, y2) in [(t, t, width - t, t), (t, length - t, width - t, length - t),
                             (t, t, t, length - t), (width - t, t, width - t, length - t)]:
        ent += _line("WALLS", x1, y1, x2, y2)
    ent += _line("DIMS", 0, -0.6, width, -0.6)
    ent += _text("DIMS", width / 2 - 0.4, -1.2, 0.25, "%.2f م" % width)
    ent += _line("DIMS", -0.6, 0, -0.6, length)
    ent += _text("DIMS", -1.9, length / 2, 0.25, "%.2f م" % length)
    ent += _text("TEXT", t + 0.1, length - 1.0, 0.3, title)
    ent += _text("TEXT", t + 0.1, length - 1.6, 0.22,
                 "المساحة الصافية ≈ %.2f م² (إجمالي %.2f م²)" % (max(0, (width - 2 * t)) * max(0, (length - 2 * t)),
                                                            width * length))
    x = t
    for r in rooms:
        rw, rl = float(r[0]), float(r[1])
        name = str(r[2]) if len(r) > 2 else "غرفة"
        if x + rw > width - t:
            break
        ent += _line("WALLS", x, t, x, t + rl)
        ent += _line("WALLS", x, t + rl, x + rw, t + rl)
        ent += _line("WALLS", x + rw, t, x + rw, t + rl)
        ent += _text("TEXT", x + 0.2, t + rl - 0.5, 0.2, name)
        ent += _text("TEXT", x + 0.2, t + rl - 0.9, 0.18, "%.2f×%.2f م" % (rw, rl))
        x += rw
    lines = _hdr() + _tables(layers) + ["0", "SECTION", "2", "ENTITIES"] + ent + ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(lines) + "\n"


def takeoff(width, length, wall=0.2, height=3.0):
    inner_w, inner_l = max(0, width - 2 * wall), max(0, length - 2 * wall)
    floor = width * length
    wall_vol = (width * length - inner_w * inner_l) * height
    plaster = 2 * (width + length) * height + 2 * (inner_w + inner_l) * height
    return {"المساحة الإجمالية م²": round(floor, 2),
            "المساحة الصافية م²": round(inner_w * inner_l, 2),
            "حجم الحوائط م³": round(wall_vol, 2),
            "مساحة المحارة م²": round(plaster, 2),
            "محيط خارجي م": round(2 * (width + length), 2)}


def pick(text):
    t = (text or "").lower()
    if not any(k in t for k in keys):
        return ""
    return "### " + TITLE + "\n" + "\n".join("- " + p for p in points)
