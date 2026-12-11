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


if __name__ == "__main__":
    raise SystemExit(0 if _t() else 1)
