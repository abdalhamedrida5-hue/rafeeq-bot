"""عقل تصميم 3D — معرفة + توليد ملفات ثلاثية الأبعاد حقيقية (STL) بدون مكتبات خارجية.

بيولّد أشكال بارامترية (مكعب/علبة/أسطوانة/كرة) كملف STL ثنائي جاهز للفتح في أي سلايسر.
"""
import math
import struct

TITLE = "تصميم 3D"
READY = True
keys = ["3d", "ثلاثي الأبعاد", "مجسم", "مودل", "modeling", "بلندر", "blender", "مايا", "maya", "3ds max",
        "zbrush", "رندر", "render", "material", "خامات", "إضاءة", "طباعة ثلاثية", "3d print", "stl", "obj",
        "علبة", "موديل ثلاثي"]
points = [
    "حدد المخرج قبل ما تبدأ: صورة/فيديو للعرض، مجسم للطباعة، أو أصل لمحرك ألعاب — كل واحد له متطلبات مختلفة.",
    "الوحدات والمقياس من أول لحظة: في الطباعة بالمليمتر — الخطأ هنا بيكسر كل حاجة بعدين.",
    "Topology نظيف (كوادات) للمجسمات اللي هتتحرك أو تتحاكي.",
    "خامات واقعية = PBR (Base color, Roughness, Metallic, Normal) مش لون بس.",
    "الإضاءة: مصدر رئيسي + مصدر ملء + خلفية؛ HDRI أسرع نتيجة واقعية.",
    "للطباعة: سمك جدار لا يقل عن 1.2 مم، وتجنّب البروزات الكبيرة بدون دعامات.",
    "أداة: /model box 100x60x30 | cyl 40x80 | sphere 50 — بتطلع STL جاهز للطباعة.",
]
sources = []


def _tri(a, b, c):
    return (a, b, c)


def box(w, d, h, wall=0.0):
    """علبة (أو مكعب) في الوسط، ولو wall>0 تبقى مفرغة من فوق."""
    x, y, z = w / 2.0, d / 2.0, h / 2.0
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
         (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7),
             (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
             (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    tris = [_tri(v[a], v[b], v[c]) for a, b, c in faces]
    if wall and wall > 0 and min(w, d, h) > 2 * wall:
        ix, iy, iz = x - wall, y - wall, h / 2.0 - wall
        iv = [(-ix, -iy, -z), (ix, -iy, -z), (ix, iy, -z), (-ix, iy, -z),
              (-ix, -iy, iz), (ix, -iy, iz), (ix, iy, iz), (-ix, iy, iz)]
        ifaces = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6),
                  (0, 5, 1), (0, 4, 5), (1, 5, 6), (1, 6, 2),
                  (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)]
        tris += [_tri(iv[a], iv[b], iv[c]) for a, b, c in ifaces]
    return tris


def cylinder(r, h, seg=48):
    tris = []
    z0, z1 = -h / 2.0, h / 2.0
    for i in range(seg):
        a0 = 2 * math.pi * i / seg
        a1 = 2 * math.pi * (i + 1) / seg
        p0 = (r * math.cos(a0), r * math.sin(a0))
        p1 = (r * math.cos(a1), r * math.sin(a1))
        tris.append(_tri((p0[0], p0[1], z0), (p1[0], p1[1], z0), (p1[0], p1[1], z1)))
        tris.append(_tri((p0[0], p0[1], z0), (p1[0], p1[1], z1), (p0[0], p0[1], z1)))
        tris.append(_tri((0, 0, z0), (p1[0], p1[1], z0), (p0[0], p0[1], z0)))
        tris.append(_tri((0, 0, z1), (p0[0], p0[1], z1), (p1[0], p1[1], z1)))
    return tris


def sphere(r, rings=24, seg=48):
    tris = []
    pts = []
    for i in range(rings + 1):
        phi = math.pi * i / rings
        row = []
        for j in range(seg):
            th = 2 * math.pi * j / seg
            row.append((r * math.sin(phi) * math.cos(th), r * math.sin(phi) * math.sin(th), r * math.cos(phi)))
        pts.append(row)
    for i in range(rings):
        for j in range(seg):
            a = pts[i][j]
            b = pts[i][(j + 1) % seg]
            c = pts[i + 1][j]
            d = pts[i + 1][(j + 1) % seg]
            tris.append(_tri(a, b, c))
            tris.append(_tri(b, d, c))
    return tris


def stl_bytes(tris, name="rafeeq"):
    out = [b"solid " + name.encode()[:40]]
    for a, b, c in tris:
        u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
        n = (n[0] / ln, n[1] / ln, n[2] / ln)
        out.append(struct.pack("<3f", *n) + struct.pack("<3f", *a) + struct.pack("<3f", *b)
                   + struct.pack("<3f", *c) + struct.pack("<H", 0))
    out.append(b"endsolid " + name.encode()[:40])
    return b"".join(out)


def build(kind, dims, wall=0.0):
    """kind: box | cyl | sphere. dims: قايمة أرقام بالمليمتر."""
    k = (kind or "").lower()
    if k in ("box", "علبة", "مكعب"):
        w, d, h = (list(dims) + [50, 50, 50])[:3]
        tris, label = box(w, d, h, wall), "علبة %.0fx%.0fx%.0f مم" % (w, d, h)
    elif k in ("cyl", "cylinder", "أسطوانة"):
        r, h = (list(dims) + [20, 50])[:2]
        tris, label = cylinder(r, h), "أسطوانة قطر %.0f ارتفاع %.0f مم" % (2 * r, h)
    elif k in ("sphere", "كرة"):
        r = (list(dims) + [25])[0]
        tris, label = sphere(r), "كرة قطر %.0f مم" % (2 * r)
    else:
        raise ValueError("نوع غير معروف: " + str(kind))
    return tris, label


def stats(tris):
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    return {"triangles": len(tris),
            "size_mm": (round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1), round(max(zs) - min(zs), 1))}


def pick(text):
    t = (text or "").lower()
    if not any(k in t for k in keys):
        return ""
    return "### " + TITLE + "\n" + "\n".join("- " + p for p in points)
