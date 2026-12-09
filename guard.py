# -*- coding: utf-8 -*-
"""طبقة الحماية: مين المالك، وإيه الأوامر الحساسة، وإزاي بتتسجل المحاولات المرفوضة.

قواعد الملف ده (مهمة):
- تعريف المالك من متغيرات البيئة على السيرفر (OWNER_IDS / OWNER_EMAILS)، مش من الكود.
- الفحص بيحصل في أول نقطة استقبال للطلب، قبل أي هاندلر وقبل ما يوصل للموديل.
- الملف ده خارج نطاق أي تعديل من رفيق نفسه (devmode.PROTECTED_FILES)، وأي محاولة تعديل عليه بتترفض وبتتبعت للمالك.
- الفشل بيقفل: لو متغيرات البيئة فاضية، مفيش مالك، ومفيش حد بياخد الصلاحية.
"""
import os

REFUSE_TEXT = ("الأمر ده لصاحب النشاط بس. حسابك شغال عادي في باقي الخدمات، "
               "ولو محتاج حاجة منها اسألني وأنا أساعدك.")

# أوامر مايصحّ تنفذها غير المالك. السلاش كوماند صريحة، والكلمات الإنجليزية أول الجملة.
SENSITIVE_SLASH = (
    "dev", "deploy", "rollback", "rule", "rules", "asset", "scan", "verify", "sec", "seclog",
    "probe", "retest", "harden", "hardening", "device", "model", "plan", "budget", "be",
)
SENSITIVE_WORDS = ("dev", "deploy", "rollback", "rules", "rule")


def _split(raw):
    return [x.strip().lower() for x in (raw or "").replace(";", ",").split(",") if x.strip()]


def owner_ids():
    return set(_split(os.environ.get("OWNER_IDS")))


def owner_emails():
    return set(_split(os.environ.get("OWNER_EMAILS")))


def is_owner_id(chat_id):
    ids = owner_ids()
    return bool(ids) and str(chat_id).strip().lower() in ids


def is_owner_email(email):
    mails = owner_emails()
    return bool(mails) and (email or "").strip().lower() in mails


def is_owner_user(u):
    """مستخدم الويب مالك؟ الإيميل من متغيرات البيئة، أو علامة admin اللي اتحطت في قاعدة البيانات."""
    if not isinstance(u, dict) or not u:
        return False
    if is_owner_email(u.get("email")):
        return True
    return u.get("is_admin") is True


def command_name(text):
    t = (text or "").strip().lower()
    if not t:
        return ""
    if t.startswith("/"):
        rest = t[1:].split()
        return rest[0] if rest else ""
    return t.split()[0].strip("؟?!.:،")


def is_sensitive(text):
    """الأمر ده حساس (للمالك بس)؟ بيتنده قبل أي هاندلر."""
    t = (text or "").strip()
    if not t:
        return False
    name = command_name(t)
    if t.startswith("/"):
        return name in SENSITIVE_SLASH
    return name in SENSITIVE_WORDS


_logger = {"fn": None}


def set_logger(fn):
    """تسجيل دالة التسجيل المركزية (سجل التدقيق)."""
    _logger["fn"] = fn


def note_denied(source, actor, text, why="not_owner"):
    """كل محاولة من غير المالك بتتسجل — حتى لو اترفضت."""
    fn = _logger["fn"]
    if fn is None:
        print("guard denied", source, str(actor)[:40], (text or "")[:60], flush=True)
        return
    try:
        fn(source, actor, text, why)
    except Exception as e:
        print("guard log failed", type(e).__name__, flush=True)
