"""تنضيف نص الرد قبل ما يتعرض أو يتقال."""
import re

# ألقاب نداء في أول الرد بس (مش وسط الجملة)
_VOC = re.compile(r"^\s*(?:(بص|تمام|خلاص|طب|يعني|ماشي)\s*[،,]?\s*)?"
                  r"يا\s+(?:صاحبي|صاحبى|سيدي|سيدى|معلم|عم|باشا|بيه)\s*[،,]?\s*")


def strip_vocative(text):
    """يشيل لقب النداء لو الرد بيبدأ بيه، ويسيبه لو جزء من الجملة.

    >>> strip_vocative("يا صاحبي، تمام كده")
    'تمام كده'
    >>> strip_vocative("تمام، يا صاحبي مش مشكلة")
    'تمام، يا صاحبي مش مشكلة'
    """
    s = text or ""
    m = _VOC.match(s)
    if not m:
        return s
    rest = s[m.end():]
    if not rest.strip():
        return s
    op = (m.group(1) or "").strip()
    return (op + "، " + rest.lstrip()) if op else rest


def _t():
    ok = [
        ("يا صاحبي، تمام كده", "تمام كده"),
        ("يا سيدي حصل خير", "حصل خير"),
        ("يا معلم ابعت الإيمي", "ابعت الإيمي"),
        ("يا عم، خلاص", "خلاص"),
        ("بص يا صاحبي، أنا رفيق معاك", "بص، أنا رفيق معاك"),
        ("تمام يا معلم", "تمام يا معلم"),
        ("تمام، يا صاحبي مش مشكلة", "تمام، مش مشكلة"),
        ("ابعتلي يا صاحبي الصورة", "ابعتلي يا صاحبي الصورة"),
        ("يا صاحبي", "يا صاحبي"),
        ("", ""),
    ]
    bad = 0
    for src, want in ok:
        got = strip_vocative(src)
        if got != want:
            bad += 1
            print("FAIL", repr(src), "->", repr(got), "want", repr(want))
    print("vocative tests:", "OK" if not bad else str(bad) + " failed")
    return bad == 0




# ===== فلتر التهكم/الهزار/الكلام الشخصي =====
# بيقسم الرد فقرات، ويشيل أي فقرة فيها سخرية أو تعليق على شخص المستخدم،
# ويسيب الفقرة اللي فيها الإجابة الفعلية. لو الرد كله هزار، بيرجّع سطر محايد قصير.
_BANTER = (
    "عيب عليك", "على البركة", "حركة جديدة", "تسحر", "يسحر", "هزر", "هزار", "بمزح", "بهزر",
    "يا حبيبي", "يا نجم", "يا وحش", "يا برنس", "وحشتني", "درك ومخلص", "على أصولها",
    "إيه الحلاوة", "يا جامد", "بتضحك علي", "بضحك عليك", "مش هزار", "ولا سايبها",
    "خلي الكل", "تطلع تنطق", "الشغلة دي",
)
_SAFE_FALLBACK = "معلش، مش واضح قصدك. اكتب طلبك في سطر وأنا أنفذه."


def _is_banter(par):
    t = (par or "").strip()
    if not t:
        return True
    low = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    for w in _BANTER:
        ww = w.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
        if ww in low:
            return True
    return False


def strip_banter(text, user_name=""):
    """يشيل فقرات التهكم/الهزار/التعليق الشخصي ويسيب الإجابة.

    >>> strip_banter("حبيبي يا أحمد، عيب عليك.\n\nمش بقدر أرسم أشكال حرة.")
    'مش بقدر أرسم أشكال حرة.'
    """
    s = (text or "").strip()
    if not s:
        return s
    parts = [p for p in re.split(r"\n\s*\n", s)]
    keep = [p for p in parts if not _is_banter(p)]
    if len(keep) == len(parts):
        return s
    if not keep:
        return _SAFE_FALLBACK
    return "\n\n".join(keep).strip()


def _t2():
    ok = [
        ("حبيبي يا عبدالحميد، عيب عليك ده أنا برضه رفيق درك ومخلص الشغلة دي على أصولها. هفضلك مرسيدس تطلع تنطق على الموقع وتخلي الكل يسحر بيها. قولي ناوي على حركة جديدة فيها ولا سايبها على البركة؟\n\nمش بقدر أرسم أشكال حرة. الأشكال اللي بطلعها: لوح مستطيل، إطار، قطاع، زاوية، سمار/برغي، صامولة، حلقة، ماسورة.",
         "مش بقدر أرسم أشكال حرة. الأشكال اللي بطلعها: لوح مستطيل، إطار، قطاع، زاوية، سمار/برغي، صامولة، حلقة، ماسورة."),
        ("مش بقدر أرسم أشكال حرة.", "مش بقدر أرسم أشكال حرة."),
        ("هزر معايا شوية", _SAFE_FALLBACK),
        ("", ""),
    ]
    bad = 0
    for src, want in ok:
        got = strip_banter(src)
        if got != want:
            bad += 1
            print("FAIL", repr(src[:50]), "->", repr(got[:80]), "want", repr(want[:80]))
    print("banter tests:", "OK" if not bad else str(bad) + " failed")
    return bad == 0


if __name__ == "__main__":
    raise SystemExit(0 if (_t() and _t2()) else 1)
