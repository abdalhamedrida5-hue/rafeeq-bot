"""عقل سوفت وير الموبايل — معرفة + أدوات حقيقية (تحقق IMEI، سجل جهاز، إيصال ضمان).

القاعدة الحاكمة: مفيش أي عملية (بيع/استلام/صيانة) من غير إثبات ملكية كامل:
كرتونة + فاتورة + IMEI صحيح + اسم العميل + رقم بطاقته. الفحص ده في الكود.
"""
import datetime
import re

TITLE = "سوفت وير الموبايل"
READY = True
keys = ["موبايل", "تطبيق", "أبلكيشن", "اندرويد", "أندرويد", "android", "ios", "ايفون", "آيفون", "flutter",
        "react native", "kotlin", "swift", "apk", "بلاي ستور", "app store", "ابل ستور", "push", "notification",
        "شاشة", "واجهة", "تطبيق ويب", "pwa", "offline", "مزامنة", "api للموبايل", "imei", "ايمي",
        "جهاز", "موبايلات", "ضمان", "فاتورة جهاز", "كرتونة"]
points = [
    "اختار المنصة قبل الكود: تطبيق أصلي (Kotlin/Swift) للأداء والوصول الكامل، أو Flutter/React Native لكود واحد على المنصتين.",
    "ابدأ بالتدفق الأساسي: شاشة الدخول، الشاشة الرئيسية، أهم عملية واحدة — وبعدها الباقي.",
    "العمل بدون نت (offline-first) لو التطبيق بيشتغل في مكان شبكته ضعيفة: تخزين محلي + طابور مزامنة + حل التعارضات.",
    "الأسرار ممنوعة في التطبيق: أي مفتاح في الـ APK/IPA مكشوف — المفاتيح الحساسة تبقى على السيرفر.",
    "التخزين الآمن: Keystore (أندرويد) / Keychain (iOS) للتوكنات، مش SharedPreferences عادية.",
    "الاتصال: HTTPS إجباري + شهادة صحيحة + (اختياري) certificate pinning للتطبيقات الحساسة.",
    "الإشعارات: FCM لأندرويد و APNs لـ iOS، واذن المستخدم قبل أي إشعار.",
    "النشر: نسخة تجريبية أول (TestFlight / internal testing)، بعدها المتجر — وراجع سياسة الخصوصية وبيان جمع البيانات.",
    "IMEI: 15 رقم، آخر رقم بيتحسب بـ Luhn — أي رقم مش مطابق للقاعدة مش IMEI صحيح.",
    "بيع/استلام جهاز مستعمل: متعملش أي عملية من غير كرتونة + فاتورة + IMEI + اسم العميل ورقم بطاقته (إثبات ملكية).",
]
sources = []


# ---------------- أدوات حقيقية ----------------
def digits_only(s):
    return re.sub(r"\D", "", str(s or ""))


def luhn_ok(num):
    s = digits_only(num)
    if len(s) < 12 or len(s) > 17:
        return False
    total = 0
    for i, ch in enumerate(reversed(s)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def imei_info(imei):
    s = digits_only(imei)
    out = {"imei": s, "valid": False, "tac": "", "serial": "", "check": "", "why": ""}
    if len(s) != 15:
        out["why"] = "IMEI لازم يكون 15 رقم (اللي انت كتبته " + str(len(s)) + ")"
        return out
    out["tac"], out["serial"], out["check"] = s[:8], s[8:14], s[14]
    if not luhn_ok(s):
        out["why"] = "رقم التحقق (آخر رقم) مش مطابق لقاعدة Luhn — غالبًا الرقم مكتوب غلط"
        return out
    out["valid"] = True
    return out


def validate_record(rec):
    """بيرجع قايمة مشاكل بالعربي. فاضية = إثبات ملكية كامل."""
    r = rec or {}
    problems = []
    info = imei_info(r.get("imei"))
    if not info["valid"]:
        problems.append("IMEI: " + (info["why"] or "غير صحيح"))
    if not str(r.get("model") or "").strip():
        problems.append("موديل الجهاز ناقص")
    if not str(r.get("carton") or "").strip():
        problems.append("الكرتونة ناقصة (رقم/حالة الكرتونة)")
    if not str(r.get("invoice") or "").strip():
        problems.append("الفاتورة ناقصة (رقم الفاتورة)")
    if not str(r.get("customer") or "").strip():
        problems.append("اسم العميل ناقص")
    cid = digits_only(r.get("customer_id"))
    if len(cid) != 14:
        problems.append("رقم بطاقة العميل لازم 14 رقم (اللي موجود " + str(len(cid)) + ")")
    return problems


def receipt_spec(rec):
    """spec إيصال/ضمان PDF من بيانات الجهاز."""
    d = datetime.date.today().strftime("%d/%m/%Y")
    return {
        "kind": "pdf",
        "title": "إيصال بيع وجهاز بضمان — " + str(rec.get("model", "")),
        "blocks": [
            {"type": "kv", "pairs": [
                ["التاريخ", d],
                ["الجهاز", str(rec.get("model", ""))],
                ["IMEI", str(rec.get("imei", ""))],
                ["العميل", str(rec.get("customer", ""))],
                ["رقم البطاقة", "**** **** **** " + digits_only(rec.get("customer_id"))[-4:]],
                ["الفاتورة", str(rec.get("invoice", ""))],
                ["الكرتونة", str(rec.get("carton", ""))],
                ["السعر", str(rec.get("price", ""))],
            ]},
            {"type": "heading", "text": "إثبات الملكية"},
            {"type": "bullets", "items": [
                "تم التحقق من IMEI بقاعدة Luhn (15 رقم).",
                "الكرتونة والفاتورة واسم العميل ورقم بطاقته مسجلين قبل العملية.",
                "أي عملية استبدال أو إرجاع تحتاج نفس المستندات.",
            ]},
            {"type": "heading", "text": "الضمان"},
            {"type": "bullets", "items": [
                "الضمان يغطي عيوب الصناعة فقط، ولا يغطي الكسر أو السوائل أو فك الجهاز خارج المركز.",
                "الإصلاح بموجب هذا الإيصال + إثبات الهوية.",
            ]},
        ],
    }


def pick(text):
    t = (text or "").lower()
    if not any(k in t for k in keys):
        return ""
    lines = ["### " + TITLE] + ["- " + p for p in points]
    if "imei" in t or "ايمي" in t:
        lines.append("- أداة: /device add IMEI | موديل | كرتونة | فاتورة | اسم العميل | رقم البطاقة (14 رقم)")
        lines.append("- الأداة بتتحقق من IMEI بقاعدة Luhn وترفض أي عملية ناقصة إثبات ملكية.")
    return "\n".join(lines)
