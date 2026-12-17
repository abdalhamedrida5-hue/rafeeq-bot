#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار عزل بيانات العملاء — لازم يفضل ناجح بعد أى تعديل.

بيرجع: يوقّع حسابين على الموقع الحى، الحساب الأول يكتب رسالة فيها علامة فريدة،
وبعدين الحساب التانى يحاول يقرأ بياناته من كل المسارات اللى بتعرض محتوى.
أى ظهور للعلامة فى حساب التانى = فشل.

التشغيل:
    RAFEEQ_BASE=https://rafeeq-bot.onrender.com python3 tests/test_isolation.py

الحسابات اللى بيتعملها إيميلها بيبدأ بـ selftest-iso- ولازم تتمسح بعد التشغيل
من قاعدة البيانات (الاختبار بيطبعهم فى الآخر).
"""
import http.cookiejar
import json
import os
import re
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = (os.environ.get("RAFEEQ_BASE") or "https://rafeeq-bot.onrender.com").rstrip("/")
PW = "IsoTest-9182x"


class S:
    def __init__(self):
        self.cj = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))

    def get(self, path):
        with self.op.open(BASE + path, timeout=90) as r:
            return r.read().decode("utf-8", "replace")

    def post(self, path, data, js=False):
        tok = self.csrf()
        if js:
            body = json.dumps(data).encode()
            req = urllib.request.Request(BASE + path, body, {
                "Content-Type": "application/json", "X-CSRF": tok})
        else:
            data = dict(data)
            data["_csrf"] = tok
            req = urllib.request.Request(BASE + path, urllib.parse.urlencode(data).encode(),
                                         {"Content-Type": "application/x-www-form-urlencoded"})
        with self.op.open(req, timeout=120) as r:
            return r.read().decode("utf-8", "replace")

    def csrf(self):
        for c in self.cj:
            if c.name.lower() in ("csrf", "rfq_csrf"):
                return c.value
        return ""


def signup(email):
    s = S()
    html = s.get("/")
    tok = s.csrf()
    if not tok:
        m = re.search(r'name="_csrf"\s+value="([^"]+)"', html)
        tok = m.group(1) if m else ""
    if not tok:
        raise SystemExit("مفيش CSRF من الصفحة الرئيسية — الموقع مش رادّ صح")
    s.post("/auth/signup", {"name": "اختبار عزل", "email": email, "password": PW})
    html = s.get("/app/chat")
    if 'id="m"' not in html:
        raise SystemExit("الحساب " + email + " ماوصلش للشات — التسجيل فشل")
    return s


def main():
    tag = secrets.token_hex(4)
    a_mail = "selftest-iso-a-" + tag + "@example.com"
    b_mail = "selftest-iso-b-" + tag + "@example.com"
    marker = "ZZ-ISO-" + tag.upper()

    a = signup(a_mail)
    b = signup(b_mail)

    a.post("/app/chat", {"message": "افتكر إن " + marker + " ده رقم سري بتاعى"}, js=True)

    leaks = []
    for path in ("/app/chat", "/app", "/app/settings", "/app/files"):
        try:
            body = b.get(path)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
        if marker in body:
            leaks.append(path)

    print("A =", a_mail)
    print("B =", b_mail)
    print("marker =", marker)
    if leaks:
        print("FAIL — العلامة ظهرت فى حساب تانى على: " + ", ".join(leaks))
        print("امسح الحسابين من الداتابيز.")
        return 1
    print("PASS — مفيش أى تسريب بين الحسابين على المسارات: /app/chat, /app, /app/settings, /app/files")
    print("امسح الحسابين من الداتابيز: " + a_mail + " و " + b_mail)
    return 0


if __name__ == "__main__":
    sys.exit(main())
