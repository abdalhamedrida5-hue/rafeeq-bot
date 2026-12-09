"""فحص أمني دفاعي (passive) لرفيق — بيشتغل بس على أصول مصرّح بيها المالك.

مفيش هنا أي استغلال ثغرات ولا هجوم: قراءة هيدرز، شهادة TLS، سجلات DNS،
ومحاولة الوصول لمسارات مكشوفة شائعة بطلبات GET صغيرة ومحدودة المعدل.
"""
import json
import re
import socket
import ssl
import time
import datetime
import urllib.request
import urllib.parse
import urllib.error

UA = "RafeeqSecurity/1.0 (owner-authorized self check)"
MAX_REQ = 22
TIMEOUT = 12


def norm_host(target):
    """يقبل رابط أو دومين ويرجع (host, base_url)."""
    t = (target or "").strip()
    if not t:
        return "", ""
    if not re.match(r"^https?://", t, re.I):
        t = "https://" + t
    p = urllib.parse.urlparse(t)
    host = (p.hostname or "").strip().lower()
    if not host or " " in host:
        return "", ""
    base = p.scheme + "://" + host + ((":" + str(p.port)) if p.port else "")
    return host, base


def _req(url, method="GET", timeout=TIMEOUT, limit=200000, headers=None):
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, method=method, headers=h)
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        body = b""
        if method != "HEAD":
            body = r.read(limit)
        return r.status, dict(r.headers), body


def _finding(fid, title, severity, detail, fix):
    return {"id": fid, "title": title, "severity": severity, "detail": detail, "fix": fix}


# ---------------- الهيدرز ----------------
SEC_HEADERS = {
    "strict-transport-security": ("HSTS", "high",
        "ضيف Strict-Transport-Security: max-age=31536000; includeSubDomains"),
    "content-security-policy": ("CSP", "high",
        "ضيف Content-Security-Policy: default-src 'self'; object-src 'none'; frame-ancestors 'none'"),
    "x-frame-options": ("X-Frame-Options", "medium", "ضيف X-Frame-Options: DENY"),
    "x-content-type-options": ("X-Content-Type-Options", "low", "ضيف X-Content-Type-Options: nosniff"),
    "referrer-policy": ("Referrer-Policy", "low", "ضيف Referrer-Policy: strict-origin-when-cross-origin"),
    "permissions-policy": ("Permissions-Policy", "low",
        "ضيف Permissions-Policy: camera=(), microphone=(), geolocation=()"),
}


def scan_headers(host, base):
    out, reqs = [], 0
    status, headers, _ = _req(base + "/", "GET", limit=2000)
    reqs += 1
    low = {k.lower(): v for k, v in headers.items()}
    for key, (name, sev, fix) in SEC_HEADERS.items():
        if key not in low:
            out.append(_finding("hdr-" + key, "هيدر " + name + " ناقص", sev,
                                "الرد على / مافيهوش " + name + ".", fix))
        else:
            val = low[key]
            if key == "content-security-policy" and ("unsafe-inline" in val or "unsafe-eval" in val):
                out.append(_finding("hdr-csp-weak", "CSP ضعيف", "medium",
                                    "الـ CSP فيه unsafe-inline أو unsafe-eval.", "شيل unsafe-* وحدد المصادر."))
    srv = low.get("server") or low.get("x-powered-by")
    if srv:
        out.append(_finding("banner", "بانر السيرفر مكشوف", "low",
                            "السيرفر بيعلن: " + str(srv)[:80], "اخفي نسخة السيرفر (server_tokens off)."))
    csp = low.get("set-cookie", "")
    if "httponly" not in csp.lower() and csp:
        out.append(_finding("cookie-flags", "كوكي من غير HttpOnly/Secure", "medium",
                            "الرد فيه Set-Cookie من غير الأعلام الأمنية.", "ضيف HttpOnly; Secure; SameSite=Lax."))
    out.append(_finding("hdr-ok", "الهيدرز اتقرأت", "info", "الموقع رد " + str(status), "-"))
    return out, reqs


# ---------------- TLS ----------------
def scan_tls(host):
    out, reqs = [], 0
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((host, 443), timeout=TIMEOUT) as s:
            with ctx.wrap_socket(s, server_hostname=host) as ss:
                cert = ss.getpeercert() or {}
                proto = ss.version()
                cipher = ss.cipher()[0] if ss.cipher() else "?"
        reqs += 1
        out.append(_finding("tls-ok", "TLS شغال", "info",
                            "البروتوكول " + str(proto) + " — الشيفرة " + str(cipher), "-"))
        exp = cert.get("notAfter")
        if exp:
            try:
                d = datetime.datetime.strptime(exp, "%b %d %H:%M:%S %Y %Z")
                days = (d - datetime.datetime.utcnow()).days
                sev = "high" if days < 0 else ("medium" if days < 14 else "info")
                out.append(_finding("tls-expiry", "صلاحية الشهادة", sev,
                                    "فاضل " + str(days) + " يوم (تنتهي " + exp + ")", "جدد الشهادة قبل الانتهاء."))
            except Exception:
                pass
        issuer = ""
        for part in cert.get("issuer", ()):
            for k, v in part:
                if k == "organizationName":
                    issuer = v
        if issuer:
            out.append(_finding("tls-issuer", "جهة الإصدار", "info", issuer, "-"))
    except Exception as e:
        out.append(_finding("tls-fail", "TLS مش سليم", "high",
                            "الاتصال الآمن فشل: " + type(e).__name__, "اتأكد إن HTTPS شغال بشهادة صالحة."))
    for ver_name, ver in (("TLS 1.0", ssl.TLSVersion.TLSv1), ("TLS 1.1", ssl.TLSVersion.TLSv1_1)):
        try:
            c2 = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            c2.check_hostname = False
            c2.verify_mode = ssl.CERT_NONE
            c2.minimum_version = ver
            c2.maximum_version = ver
            with socket.create_connection((host, 443), timeout=8) as s:
                with c2.wrap_socket(s, server_hostname=host):
                    out.append(_finding("tls-old", ver_name + " مدعوم", "medium",
                                        "السيرفر بيقبل " + ver_name + " وده قديم ومكشوف.",
                                        "اقفل " + ver_name + " وخلي TLS 1.2+ بس."))
            reqs += 1
        except Exception:
            pass
    return out, reqs


# ---------------- DNS / بريد ----------------
def dns_lookup(name, rtype):
    url = "https://dns.google/resolve?name=" + urllib.parse.quote(name) + "&type=" + rtype
    _, _, body = _req(url, "GET", limit=100000)
    try:
        return json.loads(body.decode("utf-8", "replace")).get("Answer") or []
    except Exception:
        return []


def scan_dns(host):
    out, reqs = [], 0
    parts = host.split(".")
    domain = ".".join(parts[-2:]) if len(parts) >= 2 else host
    a = dns_lookup(host, "A")
    reqs += 1
    if a:
        out.append(_finding("dns-a", "عنوان الموقع", "info",
                            "، ".join(str(x.get("data")) for x in a[:4]), "-"))
    txt = dns_lookup(domain, "TXT")
    reqs += 1
    spf = [str(x.get("data", "")) for x in txt if "v=spf1" in str(x.get("data", ""))]
    if spf:
        if "-all" in spf[0]:
            out.append(_finding("spf", "SPF موجود", "info", spf[0][:120], "-"))
        else:
            out.append(_finding("spf-weak", "SPF مش صارم", "low",
                                spf[0][:120], "اختم SPF بـ -all بدل ~all."))
    else:
        out.append(_finding("spf-miss", "مفيش SPF", "medium",
                            "الدومين " + domain + " مافيهوش سجل SPF.", "ضيف TXT: v=spf1 include:... -all"))
    dmarc = [str(x.get("data", "")) for x in dns_lookup("_dmarc." + domain, "TXT")]
    reqs += 1
    if dmarc:
        pol = "none" if "p=none" in dmarc[0] else "ok"
        out.append(_finding("dmarc", "DMARC موجود", "info" if pol == "ok" else "low",
                            dmarc[0][:120], "-" if pol == "ok" else "غيّر p=none لـ quarantine أو reject."))
    else:
        out.append(_finding("dmarc-miss", "مفيش DMARC", "medium",
                            "مافيش سجل _dmarc." + domain, "ضيف TXT على _dmarc: v=DMARC1; p=quarantine; rua=mailto:..."))
    dkim = []
    for sel in ("default", "google", "selector1", "k1"):
        got = dns_lookup(sel + "._domainkey." + domain, "TXT")
        reqs += 1
        if got:
            dkim.append(sel)
    if dkim:
        out.append(_finding("dkim", "DKIM موجود", "info", "المحددات: " + ", ".join(dkim), "-"))
    caa = dns_lookup(domain, "CAA")
    reqs += 1
    if not caa:
        out.append(_finding("caa-miss", "مفيش CAA", "low",
                            "أي CA يقدر يصدر شهادة للدومين.", "ضيف CAA يحدد جهات الإصدار المسموحة."))
    return out, reqs


# ---------------- مسارات مكشوفة ----------------
EXPOSED = [
    ("/.git/HEAD", "high", "مستودع Git مكشوف", "اقفل الوصول لـ /.git أو انقل الموقع."),
    ("/.env", "high", "ملف .env مكشوف", "امنع الوصول لملفات .env من السيرفر."),
    ("/backup.zip", "high", "نسخة احتياطية مكشوفة", "شيل النسخ الاحتياطية من جذر الموقع."),
    ("/.DS_Store", "low", "ملف .DS_Store مكشوف", "امنع الملفات المخفية."),
    ("/server-status", "medium", "صفحة حالة السيرفر مكشوفة", "اقفل server-status أو حدده للوكال بس."),
    ("/phpinfo.php", "medium", "phpinfo مكشوف", "امسح phpinfo من السيرفر."),
    ("/wp-config.php.bak", "high", "نسخة إعداد ووردبريس مكشوفة", "امسح النسخ الاحتياطية من جذر الموقع."),
]


def scan_paths(base):
    out, reqs = [], 0
    for path, sev, title, fix in EXPOSED:
        if reqs >= 8:
            break
        try:
            status, headers, body = _req(base + path, "GET", timeout=8, limit=600)
            reqs += 1
            ctype = (headers.get("Content-Type") or "").lower()
            if status == 200 and "text/html" not in ctype and len(body) > 0:
                out.append(_finding("path-" + path.strip("/").replace("/", "-").replace(".", ""),
                                    title, sev, "المسار " + path + " بيرد 200.", fix))
        except urllib.error.HTTPError as e:
            reqs += 1
            if e.code == 200:
                out.append(_finding("path-" + path.strip("/"), title, sev, "بيرد 200", fix))
        except Exception:
            reqs += 1
    return out, reqs


# ---------------- التشغيل والتقرير ----------------
WEIGHT = {"high": 25, "medium": 12, "low": 5, "info": 0}


def scan(host, base):
    started = time.time()
    findings, reqs = [], 0
    for fn in (lambda: scan_headers(host, base), lambda: scan_tls(host),
               lambda: scan_dns(host), lambda: scan_paths(base)):
        try:
            got, n = fn()
            findings += got
            reqs += n
        except Exception as e:
            findings.append(_finding("err-" + type(e).__name__, "خطوة فشلت", "info",
                                     type(e).__name__ + ": " + str(e)[:120], "-"))
    score = 100
    for f in findings:
        score -= WEIGHT.get(f["severity"], 0)
    score = max(0, min(100, score))
    grade = ("A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70
             else "D" if score >= 60 else "F")
    order = {"high": 0, "medium": 1, "low": 2, "info": 3}
    findings.sort(key=lambda f: order.get(f["severity"], 9))
    return {"host": host, "base": base, "score": score, "grade": grade, "findings": findings,
            "requests": reqs, "started": int(started), "finished": int(time.time())}


LABEL = {"high": "🔴 عالي", "medium": "🟠 متوسط", "low": "🟡 منخفض", "info": "⚪ معلومة"}


def report_text(res, limit=12):
    lines = ["فحص أمان: " + res["host"],
             "الدرجة: " + str(res["score"]) + "/100 — تقدير " + res["grade"],
             "طلبات اتقالعت: " + str(res["requests"]) + " — المدة: " + str(res["finished"] - res["started"]) + "ث",
             ""]
    real = [f for f in res["findings"] if f["severity"] != "info"]
    if not real:
        lines.append("مفيش مشاكل ظاهرة في الفحص السطحي ده. الفحص ده مش بديل عن اختبار اختراق كامل.")
    for f in real[:limit]:
        lines.append(LABEL.get(f["severity"], "?") + " — " + f["title"])
        lines.append("   " + f["detail"][:160])
        if f["fix"] and f["fix"] != "-":
            lines.append("   الإصلاح: " + f["fix"][:160])
    if len(real) > limit:
        lines.append("... وفيه " + str(len(real) - limit) + " ملاحظة تانية في التقرير الكامل.")
    return "\n".join(lines)


HARDENING = {
    "nginx": """server {
    listen 443 ssl http2;
    server_name example.com;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header Content-Security-Policy "default-src 'self'; object-src 'none'; frame-ancestors 'none'" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
    server_tokens off;
    ssl_protocols TLSv1.2 TLSv1.3;
    location ~ /\\.(git|env|ht) { deny all; }
}""",
    "apache": """<IfModule mod_headers.c>
  Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"
  Header always set Content-Security-Policy "default-src 'self'; object-src 'none'; frame-ancestors 'none'"
  Header always set X-Frame-Options "DENY"
  Header always set X-Content-Type-Options "nosniff"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set Permissions-Policy "camera=(), microphone=(), geolocation=()"
</IfModule>
ServerSignature Off
SSLProtocol all -SSLv3 -TLSv1 -TLSv1.1""",
    "htaccess": """<IfModule mod_headers.c>
  Header set X-Content-Type-Options "nosniff"
  Header set X-Frame-Options "DENY"
  Header set Referrer-Policy "strict-origin-when-cross-origin"
</IfModule>
<FilesMatch "^\\.(env|git|htaccess|htpasswd)">
  Require all denied
</FilesMatch>""",
    "firewall": """# Debian/Ubuntu (ufw)
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp
ufw allow 80,443/tcp
ufw enable
# منع تكرار محاولات SSH
apt-get install -y fail2ban
systemctl enable --now fail2ban""",
}
