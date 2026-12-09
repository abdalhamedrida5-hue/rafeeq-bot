"""راوتر العقول لرفيق: كل تخصص عقله في ملف لوحده، وبيتحمّل وقت الحاجة بس.

- REGISTRY: قايمة العقول (id + ملف + عنوان).
- route(text): يختار العقل/العقول المناسبة من كلام المستخدم.
- context(text): يرجّع نص مرجعي مختصر للعقول المختارة (يتحقن في الطلب).
- listing(): وصف العقول المتاحة.
"""
import importlib

REGISTRY = [
    {"id": "security", "module": "brains.security", "title": "الأمن السيبراني"},
    {"id": "programming", "module": "brains.programming", "title": "البرمجة وهندسة البرمجيات"},
    {"id": "mobile_software", "module": "brains.mobile_software", "title": "سوفت وير الموبايل"},
    {"id": "design3d", "module": "brains.design3d", "title": "تصميم 3D"},
    {"id": "autocad", "module": "brains.autocad", "title": "أوتوكاد وتخطيط وإنشاء"},
    {"id": "accounting", "module": "brains.accounting", "title": "محاسبة وميزانيات"},
]

_CACHE = {}


def load(bid):
    if bid in _CACHE:
        return _CACHE[bid]
    for r in REGISTRY:
        if r["id"] == bid:
            try:
                m = importlib.import_module(r["module"])
            except Exception as e:
                print("brain load failed", bid, type(e).__name__, flush=True)
                return None
            _CACHE[bid] = m
            return m
    return None


def _score(module, text):
    t = (text or "").lower()
    s = 0
    for k in getattr(module, "keys", []):
        if k and k in t:
            s += 3 if len(k) > 4 else 2
    return s


def route(text, limit=2, min_score=2):
    out = []
    for r in REGISTRY:
        m = load(r["id"])
        if not m:
            continue
        sc = _score(m, text)
        if sc >= min_score:
            out.append((sc, r["id"]))
    out.sort(key=lambda x: -x[0])
    return [bid for _, bid in out[:limit]]


def context(text, max_chars=2400, limit=2):
    """نص مرجعي من العقل/العقول المناسبة. بيرجع "" لو مفيش عقل مناسب."""
    parts = []
    used = 0
    for bid in route(text, limit=limit):
        m = load(bid)
        if not m:
            continue
        try:
            piece = m.pick(text)
        except Exception:
            piece = ""
        if not piece:
            continue
        if used + len(piece) > max_chars and parts:
            break
        parts.append(piece)
        used += len(piece)
    return "\n\n".join(parts)[:max_chars]


def listing():
    lines = ["العقول المتاحة:"]
    for r in REGISTRY:
        m = load(r["id"])
        ready = "جاهز" if (m and getattr(m, "READY", True)) else "قيد التوسيع"
        lines.append("- " + r["id"] + " — " + r["title"] + " (" + ready + ")")
    return "\n".join(lines)


def describe(bid):
    m = load(bid)
    if not m:
        return "مفيش عقل بالاسم ده. " + listing()
    title = getattr(m, "TITLE", bid)
    points = getattr(m, "points", None) or []
    head = "### " + title
    body = "\n".join("- " + p for p in points[:8])
    src = getattr(m, "sources", None) or []
    tail = ("\nالمصادر: " + " ، ".join(n + " " + u for n, u in src)) if src else ""
    return head + "\n" + body + tail
