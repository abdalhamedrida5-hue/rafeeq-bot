# -*- coding: utf-8 -*-
"""Rafeeq dev mode: stage a code change on a separate branch, test it, publish only on approval.

Nothing in here deploys by itself. A change is prepared on a branch (never main),
guarded, compiled, smoke-tested together with the test the model wrote, reviewed by a
second pass, and then held as a pending change. Only an explicit "deploy yes"
fast-forwards main to that branch, and a backup tag is created first.
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

EDITABLE = ("bot.py", "gen_files.py", "webapp.py")
# ملفات الحماية: مش قابلة للتعديل من رفيق بأي حال
PROTECTED_FILES = ("guard.py", "devmode.py")
MAX_EDITS = 6
MAX_CHANGED_LINES = 120
MAX_EDIT_CHARS = 6000
IMPORT_TIMEOUT = 90
UNIT_TIMEOUT = 45
SUITE_TIMEOUT = 150

# anything that would let a change reach secrets, environment config or delete files
BLOCK_PATTERNS = (
    "GEMINI_API_KEY",
    "TELEGRAM_BOT_TOKEN",
    "UPSTASH_",
    "RENDER_API",
    "os.environ[",
    "os.environ.pop",
    "os.environ.update",
    "environ.setdefault",
    "shutil.rmtree",
    "os.remove",
    "os.unlink",
    "os.rmdir",
    "unlink(",
    "rm -rf",
    "git push",
    ".env",
)

# الدوال اللي فيها قرار الصلاحيات: أي تغيير في جسمها بيترفض إلا بأمر صريح من المالك
PROTECTED_FUNCS = {
    "bot.py": ("handle", "is_owner_chat", "dev_guard", "handle_dev", "handle_deploy", "sec_run"),
    "webapp.py": ("is_admin", "owner_only", "audit_denied", "denied_page"),
}

# استدعاءات الحماية اللي لازم تفضل موجودة بنفس العدد على الأقل
PROTECTED_CALLS = {
    "bot.py": ("is_owner_chat(chat_id)", "guard.is_sensitive(", "dev_guard(chat_id"),
    "webapp.py": ("owner_only(u)",),
}


def _func_block(src, name):
    """جسم دالة على المستوى الأعلى، من غير أي حاجة بعدها."""
    key = "def " + name + "("
    i = src.find(key)
    if i < 0:
        return None
    j = len(src)
    for stop in ("\ndef ", "\nclass ", "\n@", "\nif __name__"):
        k = src.find(stop, i + 1)
        if 0 < k < j:
            j = k
    return src[i:j]


def check_protected(old_files, new_files):
    """بيمنع أي تعديل يلمس ملفات الحماية أو دوال الصلاحيات أو استدعاءاتها."""
    for name in new_files:
        if name in PROTECTED_FILES:
            raise DevError("protected-file:" + name)
    for name, funcs in PROTECTED_FUNCS.items():
        old = old_files.get(name)
        new = new_files.get(name)
        if old is None or new is None:
            continue
        for fn in funcs:
            a = _func_block(old, fn)
            b = _func_block(new, fn)
            if a is not None and a != b:
                raise DevError("protected-rule:" + name + ":" + fn)
    for name, calls in PROTECTED_CALLS.items():
        old = old_files.get(name) or ""
        new = new_files.get(name) or ""
        for call in calls:
            if old.count(call) > new.count(call):
                raise DevError("protected-call:" + name + ":" + call)

EDIT_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "summary": {"type": "STRING"},
        "risk": {"type": "STRING"},
        "test": {"type": "STRING"},
        "edits": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "file": {"type": "STRING", "enum": list(EDITABLE)},
                    "find": {"type": "STRING"},
                    "replace": {"type": "STRING"},
                },
                "required": ["file", "find", "replace"],
            },
        },
    },
    "required": ["summary", "edits"],
}

RULES = """## وضع التطوير
بتجهّز تعديل صغير ومحترم على كود البوت، ومش بتنشره. رجّع JSON بالمخطط وبس.

### شكل التعديل
- كل تعديل: find (نص موجود بالحرف مرة واحدة بس في الملف) و replace (النص الجديد الكامل).
- الملفات المسموحة: bot.py و gen_files.py بس. ممنوع تلمس المفاتيح أو متغيرات البيئة أو الإعدادات، وممنوع تحذف أي ملف أو دالة موجودة.
- أصغر تعديل يحقق الطلب: أقصى ٦ تعديلات وأقل من ١٢٠ سطر متغير.

### قبل ما تكتب التعديل
- دوّر على الكود اللي هتعدله في الملفات فوق، وخد نص find بالحرف من الكود الموجود (مش من دماغك).
- اقرأ الدالة كلها الأول، وشوف مين بينادي عليها، عشان ماتكسرش حاجة شغالة.
- غيّر أقل حاجة تحقق الطلب: ماتلمسش دالة تانية ولا تغيّر سلوك مش مطلوب.
- ماتشيلش تحقق أو حماية موجودة (زي فحص المالك أو الفاليديشن) إلا لو الطلب ده بالظبط.
- لو الطلب غامض أو محتاج ملف جديد أو مكتبة جديدة، متخمنش: رجّع edits فاضية واكتب في summary إنه محتاج توضيح أو تنفيذ يدوي.

### ستايل الكود (مهم)
- بايثون نضيف ومقروء: أسماء واضحة، دالة واحدة لكل مهمة، مفيش تكرار ولا كود ميت.
- سطرين مسافة قبل كل دالة، تعليقات قصيرة بالإنجليزي لما الكود مش واضح لوحده بس.
- التزم بنفس ستايل الملف الموجود (أسماء، ترتيب الدوال، طريقة الرسائل).
- أي رسالة للمستخدم تبقى بالعامية المصرية زي باقي البوت.

### الاختبار (إلزامي)
- test: سكربت بايثون قصير (أقل من ٦٠ سطر) بيتشغل بعد التعديل ويتأكد إن السلوك الجديد شغال فعلًا.
- السكربت بيتشغل من غير شبكة ومن غير مفاتيح: اكتبه يختبر الدوال النقية مباشرة (زي دوال النص أو الحساب)، واستخدم assert.
- لو التعديل بيغيّر رسالة أو شرط، اختبر الشرط ده تحديدًا.
- لو الطلب كبير أو غامض أو محتاج ملف جديد أو مكتبة جديدة: رجّع edits فاضية واكتب في summary إنه محتاج تنفيذ يدوي وليه.

### الرد
- summary: ٢-٤ سطور بالعامية المصرية: إيه اللي هيتغير بالظبط.
- risk: سطر واحد عن أي خطر أو حاجة ممكن تتأثر."""

REVIEW_RULES = """انت بتراجع تعديل كود قبل ما يتبعت لصاحب البوت.
- بص على التغيير: هل بيعمل اللي الطلب طلبه بالظبط؟ فيه أخطاء منطقية؟ كسر حاجة موجودة؟ ستايل وحش؟ خطر أمني؟
- ردك سطرين بالعامية المصرية: أول كلمة OK لو التعديل سليم، أو NO لو فيه مشكلة لازم تتصلح، وبعدها السبب باختصار."""


class DevError(Exception):
    pass


def _line_count(text):
    return text.count("\n") + 1


def apply_edits(files, edits):
    """Apply find/replace edits with hard guards. Returns (new_files, stats)."""
    if not edits:
        raise DevError("empty")
    if len(edits) > MAX_EDITS:
        raise DevError("too-many-edits")
    out = dict(files)
    changed = 0
    touched = []
    for e in edits:
        name = str(e.get("file") or "").strip().replace("\\", "/").lstrip("./")
        if "/" in name:
            name = name.rsplit("/", 1)[-1]
        find = e.get("find") or ""
        replace = e.get("replace") or ""
        if name in PROTECTED_FILES:
            raise DevError("protected-file:" + name)
        if name not in EDITABLE:
            raise DevError("file-not-allowed:" + name)
        if len(find.strip()) < 8:
            raise DevError("find-too-short")
        if len(replace) > MAX_EDIT_CHARS:
            raise DevError("replace-too-big")
        src = out.get(name)
        if src is None:
            raise DevError("file-missing:" + name)
        if src.count(find) != 1:
            raise DevError("find-not-unique:" + name)
        low_find = find.lower()
        low_rep = replace.lower()
        for pat in BLOCK_PATTERNS:
            if low_rep.count(pat.lower()) > low_find.count(pat.lower()):
                raise DevError("blocked-pattern:" + pat)
        changed += max(_line_count(find), _line_count(replace))
        if changed > MAX_CHANGED_LINES:
            raise DevError("too-many-lines")
        out[name] = src.replace(find, replace, 1)
        touched.append(name)
    return out, {"lines": changed, "files": sorted(set(touched))}


def _prepare_dir(files, base_dir):
    tmp = tempfile.mkdtemp(prefix="rafeeq_dev_")
    for name, src in files.items():
        with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
            f.write(src)
    clients = os.path.join(base_dir, "clients.json")
    if os.path.exists(clients):
        shutil.copy(clients, os.path.join(tmp, "clients.json"))
    fonts = os.path.join(base_dir, "fonts")
    if os.path.isdir(fonts):
        shutil.copytree(fonts, os.path.join(tmp, "fonts"), dirs_exist_ok=True)
    return tmp


def _run(tmp, code, timeout):
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "TELEGRAM_BOT_TOKEN": "1:test",
        "GEMINI_API_KEY": "test",
        "OWNER_IDS": "1",
        "PYTHONPATH": tmp,
        "HOME": tmp,
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    return subprocess.run([sys.executable, "-c", code], cwd=tmp, env=env,
                          capture_output=True, text=True, timeout=timeout)


def test_files(files, base_dir, unit_test=""):
    """Compile, import, run the built-in smoke checks and the model's own test."""
    report = {"compile": False, "import": False, "smoke": False, "unit": False,
              "suite": False, "error": ""}
    tmp = _prepare_dir(files, base_dir)
    try:
        for name, src in files.items():
            if name.endswith(".py"):
                try:
                    compile(src, name, "exec")
                except SyntaxError as e:
                    report["error"] = "syntax: line " + str(e.lineno) + " " + str(e.msg)[:80]
                    return report
        report["compile"] = True

        smoke = (
            "import bot, gen_files\n"
            "assert callable(bot.handle) and callable(bot.send_reply)\n"
            "assert bot.gen_files is not None\n"
            "assert bot.pick_edge('code', '1') == bot.pick_edge('code', '1')\n"
            "assert isinstance(bot.gen_files.wants_file('اعملي ميزانية اكسل'), bool)\n"
            "k, fn, mime, data = gen_files.build({'kind': 'pdf', 'title': 't', "
            "'blocks': [{'type': 'para', 'text': 'تجربة'}]})\n"
            "assert data[:4] == b'%PDF'\n"
            "print('SMOKE_OK')\n"
        )
        try:
            p = _run(tmp, smoke, IMPORT_TIMEOUT)
            out = (p.stdout or "") + (p.stderr or "")
            report["import"] = "SMOKE_OK" in out
            report["smoke"] = report["import"]
            if not report["import"]:
                tail = [ln for ln in out.strip().splitlines() if ln.strip()][-3:]
                report["error"] = " | ".join(tail)[:300]
        except subprocess.TimeoutExpired:
            report["error"] = "smoke timeout"
            return report

        if unit_test and unit_test.strip():
            if any(bad in unit_test for bad in ("os.environ", "urllib", "requests", "subprocess", "open(")):
                report["unit"] = False
                report["error"] = "unit test uses blocked calls"
            else:
                try:
                    p = _run(tmp, unit_test, UNIT_TIMEOUT)
                    out = (p.stdout or "") + (p.stderr or "")
                    report["unit"] = p.returncode == 0
                    if not report["unit"]:
                        tail = [ln for ln in out.strip().splitlines() if ln.strip()][-3:]
                        report["error"] = "unit: " + " | ".join(tail)[:260]
                except subprocess.TimeoutExpired:
                    report["unit"] = False
                    report["error"] = "unit test timeout"

        suite = run_suite(files, base_dir)
        report["suite"] = bool(suite.get("ok"))
        if not report["suite"]:
            report["error"] = (report["error"] + " || " if report["error"] else "") + \
                              "suite: " + str(suite.get("error") or "failed")[:240]
        return report
    except Exception as e:
        report["error"] = type(e).__name__ + ": " + str(e)[:120]
        return report
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run_suite(files, base_dir):
    """بيشغّل اختبارات المشروع الحقيقية (tests/) على النسخة المعدّلة — شبكة وقاعدة بيانات مقفولة."""
    report = {"ok": False, "error": ""}
    src = os.path.join(base_dir, "tests")
    if not os.path.isdir(src):
        report["error"] = "no-tests-dir"
        return report
    tmp = _prepare_dir(files, base_dir)
    try:
        for extra in ("devmode.py", "guard.py"):
            p = os.path.join(base_dir, extra)
            if os.path.exists(p):
                shutil.copy(p, os.path.join(tmp, extra))
        brains = os.path.join(base_dir, "brains")
        if os.path.isdir(brains):
            shutil.copytree(brains, os.path.join(tmp, "brains"),
                            ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(src, os.path.join(tmp, "tests"))
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "TELEGRAM_BOT_TOKEN": "1:test",
            "GEMINI_API_KEY": "test",
            "OWNER_IDS": "1",
            "OWNER_EMAILS": "owner@example.com",
            "PYTHONPATH": tmp,
            "HOME": tmp,
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                           cwd=tmp, env=env, capture_output=True, text=True, timeout=SUITE_TIMEOUT)
        out = (p.stdout or "") + (p.stderr or "")
        report["ok"] = p.returncode == 0
        if not report["ok"]:
            tail = [ln for ln in out.strip().splitlines() if ln.strip()][-4:]
            report["error"] = " | ".join(tail)[:300]
        return report
    except subprocess.TimeoutExpired:
        report["error"] = "suite timeout"
        return report
    except Exception as e:
        report["error"] = type(e).__name__ + ": " + str(e)[:120]
        return report
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def passed(report):
    return bool(report.get("compile") and report.get("import") and report.get("unit")
                and report.get("suite"))


def diff_text(edits, limit=2600):
    parts = []
    for e in edits[:6]:
        parts.append("--- " + str(e.get("file")) + "\n- " + str(e.get("find"))[:700]
                     + "\n+ " + str(e.get("replace"))[:1400])
    text = "\n\n".join(parts)
    return text[:limit]


def describe(result):
    """Egyptian-Arabic summary of a staged change."""
    tests = result.get("tests") or {}
    head = ("**التعديل جاهز للنشر — لسه مش منشور**" if result.get("ready")
            else "**التعديل مش جاهز للنشر**")
    lines = [head, "", result.get("summary") or ""]
    if result.get("risk"):
        lines.append("⚠️ " + result["risk"])
    lines.append("")
    lines.append("الملفات: " + ", ".join(result.get("files") or []) + " — "
                 + str(result.get("lines", 0)) + " سطر متغير")
    checks = []
    checks.append("ترجمة " + ("✅" if tests.get("compile") else "❌"))
    checks.append("تحميل البوت " + ("✅" if tests.get("import") else "❌"))
    checks.append("اختبار التعديل " + ("✅" if tests.get("unit") else "❌"))
    checks.append("اختبارات المشروع " + ("✅" if tests.get("suite") else "❌"))
    lines.append("الاختبارات: " + " · ".join(checks))
    if int(result.get("attempts") or 1) > 1:
        if result.get("ready"):
            lines.append("ظبط من المحاولة " + str(result.get("attempts")))
        else:
            lines.append("جربت " + str(result.get("attempts")) + " مرات ولسه فيه مشكلة")
    if result.get("review"):
        lines.append("مراجعة: " + result["review"])
    if tests.get("error"):
        lines.append("الخطأ: " + str(tests["error"])[:200])
    lines.append("")
    if result.get("ready"):
        lines.append("للنشر اكتب: deploy yes\nللإلغاء اكتب: deploy no")
    else:
        lines.append("مش هينفع ينشر كده. اكتب deploy no وأنا ألغي، أو اطلب تعديل تاني.")
    return "\n".join(lines)


YES_WORDS = ("yes", "y", "ok", "okay", "انشر", "نشر", "ايوه", "أيوه", "أيوة", "ايوة",
             "تمام", "موافق", "يلا", "ماشي")
NO_WORDS = ("no", "n", "cancel", "الغاء", "إلغاء", "الغي", "ألغي", "ألغيه", "الغيه",
            "لا", "بلاش", "خلاص")


def parse_deploy(text):
    """Read the owner's answer to a staged change: "yes", "no", or None when unclear."""
    low = (text or "").strip().lower()
    for prefix in ("/deploy", "deploy", "ديبلوي", "نشر", "/نشر"):
        if low.startswith(prefix):
            low = low[len(prefix):].strip(" :—-")
            break
    words = low.replace("،", " ").replace("!", " ").split()
    if not words:
        return None
    head = words[0].strip("؟?!.،:;")
    if head in YES_WORDS:
        return "yes"
    if head in NO_WORDS:
        return "no"
    return None


class GitHub(object):
    """Minimal GitHub REST client: refs, tags and file contents only."""

    def __init__(self, token, repo):
        self.token = token
        self.repo = repo

    def call(self, method, path, body=None):
        url = "https://api.github.com/repos/" + self.repo + path
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", "Bearer " + self.token)
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        if data:
            req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=45) as response:
            raw = response.read()
        return json.loads(raw) if raw else {}

    def branch_sha(self, branch):
        return self.call("GET", "/git/ref/heads/" + branch)["object"]["sha"]

    def create_branch(self, name, sha):
        return self.call("POST", "/git/refs", {"ref": "refs/heads/" + name, "sha": sha})

    def put_file(self, branch, path, content, message):
        body = {"message": message,
                "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
                "branch": branch}
        try:
            body["sha"] = self.call("GET", "/contents/" + path + "?ref=" + branch)["sha"]
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
        return self.call("PUT", "/contents/" + path, body)

    def tag(self, name, sha):
        return self.call("POST", "/git/refs", {"ref": "refs/tags/" + name, "sha": sha})


def source_context(files, limit=160000):
    """The current code, so the model can quote exact snippets to replace."""
    parts = []
    for name in sorted(files):
        src = files[name]
        if len(src) > limit:
            src = src[:limit]
        parts.append("### " + name + "\n```python\n" + src + "\n```")
    return "\n\n".join(parts)


def stage(request, files, base_dir, gen, review, gh, day_key, allow_protected=False):
    """Prepare, test and review a change; stage it on a branch when a token exists."""
    prompt = "## الكود الحالي\n\n" + source_context(files) + "\n\n## الطلب\n" + request
    note = ""
    attempts = 0
    tests = {"compile": False, "import": False, "smoke": False, "unit": False, "error": "no-attempt"}
    for attempt in range(3):
        attempts = attempt + 1
        spec = gen(EDIT_SCHEMA, RULES, prompt + note)
        if not isinstance(spec, dict):
            raise DevError("no-spec")
        edits = spec.get("edits") or []
        summary = (spec.get("summary") or "").strip()
        if not edits:
            raise DevError("needs-manual:" + (summary or "الطلب محتاج تنفيذ يدوي"))
        try:
            new_files, stats = apply_edits(files, edits)
            if not allow_protected:
                check_protected(files, new_files)
        except DevError as e:
            msg = str(e)
            if attempt < 2 and (msg.startswith("find-not-unique") or msg.startswith("find-too-short")):
                note = ("\n\n## تصحيح المحاولة السابقة\n"
                        "المحاولة دي اترفضت (" + msg + "). نص find لازم يطابق مرة واحدة بس في الملف. "
                        "خد سطرين أو تلاتة حوالين المكان عشان يبقى فريد، وارجع JSON كامل من جديد.")
                continue
            raise
        tests = test_files(new_files, base_dir, spec.get("test") or "")
        if passed(tests):
            break
        if attempt < 2:
            note = ("\n\n## المحاولة السابقة فشلت في الاختبار\n"
                    "الخطأ: " + str(tests.get("error") or "الاختبار رجع فشل")[:400] + "\n"
                    "صلّح السبب وارجع JSON كامل لنفس الطلب: لو الغلط في الكود صلّح الكود، "
                    "ولو الغلط في الاختبار نفسه اكتب اختبار أصح. ماتغيّرش أي حاجة تانية.")
            continue
        break
    result = {
        "id": "dev-" + time.strftime("%Y%m%d-%H%M%S"),
        "request": request[:500],
        "summary": summary,
        "risk": (spec.get("risk") or "").strip(),
        "files": stats["files"],
        "lines": stats["lines"],
        "tests": tests,
        "review": "",
        "branch": "",
        "base_sha": "",
        "staged": False,
        "ready": False,
        "day": day_key,
        "attempts": attempts,
    }

    if tests.get("compile") and tests.get("import"):
        result["review"] = review(REVIEW_RULES, diff_text(edits)) or ""
    reviewed_ok = result["review"].strip().upper().startswith("OK")
    result["ready"] = bool(passed(tests) and reviewed_ok)

    if result["ready"] and gh is not None:
        base = gh.branch_sha("main")
        gh.create_branch(result["id"], base)
        for name in stats["files"]:
            gh.put_file(result["id"], name, new_files[name],
                        "dev: " + summary[:60] + "\n\nrequest: " + request[:200])
        result.update({"branch": result["id"], "base_sha": base, "staged": True})
    return result


def open_pr(gh, branch, title, body):
    """بيفتح Pull Request من الفرع لـ main. الدمج بإيد المالك في جيت هاب، مش من البوت."""
    if gh is None:
        raise DevError("no-token")
    res = gh.call("POST", "/pulls", {"head": branch, "base": "main",
                                     "title": (title or "تعديل من رفيق")[:120],
                                     "body": (body or "")[:4000]})
    return {"number": res.get("number"), "url": res.get("html_url")}


def publish(pending, gh):
    """مقفول عن قصد: البوت مبيعملش دمج ولا كتابة على main.

    سلطة النشر خرجت من إيد البوت: البوت بيفتح PR بس، والمالك هو اللي يدمج في جيت هاب،
    والنشر بيتنفذ من GitHub Actions بمفتاح في أسرار الريبو، مش في بيئة البوت.
    """
    raise DevError("publish-moved")


def pr_body(pending):
    tests = pending.get("tests") or {}
    lines = ["طلب المالك: " + str(pending.get("request") or "")[:400], "",
             "الملفات: " + ", ".join(pending.get("files") or []),
             "الاختبارات: ترجمة " + ("ok" if tests.get("compile") else "fail")
             + " · تحميل " + ("ok" if tests.get("import") else "fail")
             + " · اختبار التعديل " + ("ok" if tests.get("unit") else "fail")
             + " · اختبارات المشروع " + ("ok" if tests.get("suite") else "fail"),
             "الخطورة: " + str(pending.get("risk") or "—"), ""]
    return "\n".join(lines)


def submit_pr(pending, gh):
    """يفتح PR للتعديل الجاهز. مفيش أي كتابة على main من هنا."""
    if not pending.get("staged") or not pending.get("branch"):
        raise DevError("not-staged")
    if not pending.get("ready"):
        raise DevError("not-ready")
    return open_pr(gh, pending["branch"],
                   "رفيق: " + str(pending.get("summary") or "تعديل")[:90], pr_body(pending))


def open_revert_pr(gh, tag_name):
    """الرجوع بيبقى PR كمان: فرع من النسخة الاحتياطية، والمالك هو اللي يدمج."""
    if gh is None:
        raise DevError("no-token")
    sha = gh.call("GET", "/git/ref/tags/" + tag_name)["object"]["sha"]
    name = "revert-" + tag_name
    try:
        gh.create_branch(name, sha)
    except Exception:
        pass
    return open_pr(gh, name, "رجوع للنسخة " + tag_name,
                   "رجوع لنسخة " + tag_name + " (" + sha[:7] + ") بناءً على طلب المالك.")


def rollback(gh, tag_name):
    """قديم: كان بيحرّك main مباشرة. اتقفل — استخدم open_revert_pr."""
    raise DevError("publish-moved")

