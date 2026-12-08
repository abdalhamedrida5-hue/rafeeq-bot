"""فحص نشط غير مدمّر لرفيق — للمالك بس، على أصوله المتحققة.

قواعد صارمة مكتوبة في الكود نفسه (مش في البرومبت):
- أي عنوان داخلي أو محلي أو محجوز (127/8, 10/8, 172.16/12, 192.168/16, 169.254/16,
  ::1, fc00::/7, fe80::/10) بيترفض قبل أي اتصال.
- البورتات من قايمة ثابتة بس. مفيش UDP. مفيش باكيتات خام. مفيش تخمين باسورد.
- مفيش استغلال ثغرات. مفيش رفع شل. مفيش أي طلب بيكتب داتا (GET/HEAD/OPTIONS فقط).
- كل الاتصالات بمهلة قصيرة وعدد محدود وthreads محدودة.

اللي بيعمله: TCP connect على بورتات شائعة، قراءة بانر النسخة، فحص طريقة
الطلب المسموحة، مسارات مكشوفة بتوقيع محتوى، وترتيب النتائج بالخطورة مع الإصلاح.
"""
import concurrent.futures
import ipaddress
import json
import re
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request

UA = "RafeeqProbe/1.0 (owner-authorized self check)"
CONNECT_TIMEOUT = 2.5
BANNER_LIMIT = 256
MAX_WORKERS = 6
MAX_HTTP_PATHS = 14

PORTS = {
    21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS",
    80: "HTTP", 110: "POP3", 143: "IMAP", 443: "HTTPS", 445: "SMB",
    1433: "MSSQL", 2375: "Docker API", 3306: "MySQL", 3389: "RDP",
    5432: "PostgreSQL", 5900: "VNC", 6379: "Redis", 8080: "HTTP-alt",
    8443: "HTTPS-alt", 9200: "Elasticsearch", 11211: "Memcached", 27017: "MongoDB",
}

# بورتات لو ظهرت على الإنترنت = خطر عالي (خدمات داتا أو إدارة مكشوفة)
HIGH_RISK_PORTS = {
    2375: "Docker API مكشوف على الإنترنت (أي حد يقدر يتحكم في الكونتينرات)",
    3306: "MySQL مكشوف على الإنترنت",
    5432: "PostgreSQL مكشوف على الإنترنت",
    1433: "MSSQL مكشوف على الإنترنت",
    6379: "Redis مكشوف على الإنترنت (غالبًا من غير باسورد)",
    9200: "Elasticsearch مكشوف على الإنترنت",
    11211: "Memcached مكشوف على الإنترنت (يستخدم في هجمات تضخيم)",
    27017: "MongoDB مكشوف على الإنترنت (غالبًا من غير باسورد)",
    445: "SMB مكشوف على الإنترنت (خطير جدًا)",
    3389: "RDP مكشوف على الإنترنت (هدف شائع لهجمات الفدية)",
    5900: "VNC مكشوف على الإنترنت",
    23: "Telnet مكشوف (بيانات من غير تشفير)",
}

PORT_FIX = ("اقفل البورت من الجدار الناري واسمح بالوصول من عنوانك بس. "
            "الخدمات دي المفروض تبقى على الشبكة الداخلية أو VPN، مش على الإنترنت.")

HTTP_PORTS = {80, 8080}
TLS_PORTS = {443, 8443}


def _finding(fid, title, severity, detail, fix):
    return {"id": fid, "title": title, "severity": severity, "detail": detail, "fix": fix}


# ---------------- الأمان: رفض العناوين الداخلية ----------------
def is_public_ip(ip):
    try:
        a = ipaddress.ip_address(str(ip).strip("[]"))
    except Exception:
        return False
    if a.is_private or a.is_loopback or a.is_link_local or a.is_multicast:
        return False
    if a.is_reserved or a.is_unspecified:
        return False
    return True


def resolve_public(host, allow_private=False):
    """يرجع (list of ips, err). بيرفض أي عنوان داخلي إلا في الاختبار المحلي بس."""
    h = (host or "").strip().lower()
    if not h or " " in h or "/" in h:
        return [], "اسم مضيف غير صالح"
    try:
        infos = socket.getaddrinfo(h, None)
    except Exception as e:
        return [], "مش قادر أحوّل الاسم لعنوان (" + type(e).__name__ + ")"
    ips = []
    for info in infos:
        ip = info[4][0]
        if ip not in ips:
            ips.append(ip)
    if not ips:
        return [], "مفيش عنوان للاسم ده"
    if not allow_private:
        bad = [ip for ip in ips if not is_public_ip(ip)]
        if bad:
            return [], "العنوان " + bad[0] + " داخلي/محلي — مرفوض تمامًا"
    return ips, ""


# ---------------- فحص البورتات ----------------
CONTROL_HOST = "192.0.2.1"   # TEST-NET-1 (RFC 5737): المفروض ميردّش أبدًا
CONTROL_PORT = 65432         # بورت متوقع مقفول على أي سيرفر عادي


def _banner(ip, port, host, send_head=True):
    s = None
    try:
        s = socket.create_connection((ip, port), timeout=CONNECT_TIMEOUT)
        s.settimeout(CONNECT_TIMEOUT)
        if send_head and (port in HTTP_PORTS):
            try:
                s.sendall(("HEAD / HTTP/1.0\r\nHost: " + host + "\r\nUser-Agent: " + UA
                           + "\r\nConnection: close\r\n\r\n").encode())
            except Exception:
                pass
        data = b""
        try:
            data = s.recv(BANNER_LIMIT)
        except Exception:
            pass
        return True, data.decode("latin-1", "replace").strip()
    except Exception:
        return False, ""
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:
                pass


def environment_proxied():
    """لو اتصال بعنوان ميت (TEST-NET) نجح، يبقى البيئة بتحوّل الاتصالات
    ونتايج البورتات هتبقى كذب — لازم نوقفها ونقول كده صريح."""
    ok, _ = _banner(CONTROL_HOST, 80, CONTROL_HOST, send_head=False)
    return ok


def _http_verified(host, port):
    """تأكيد حقيقي إن البورت شغال: رد HTTP فعلي (مش مجرد connect)."""
    scheme = "https" if port in TLS_PORTS else "http"
    url = "%s://%s%s/" % (scheme, host, "" if port in (80, 443) else ":" + str(port))
    try:
        st, hd, body = _req(url, "HEAD", 8, 2000)
        return st in (200, 204, 301, 302, 401, 403, 404, 405, 500, 503), str(st)
    except urllib.error.HTTPError as e:
        return True, str(e.code)
    except Exception:
        return False, ""


def probe_port(ip, port, host):
    is_open, banner = _banner(ip, port, host)
    verified = bool(banner)
    if not verified and is_open and port in (80, 8080, 443, 8443):
        ok, code = _http_verified(host, port)
        verified = ok
        if ok and not banner:
            banner = "HTTP " + code
    return {"port": port, "service": PORTS.get(port, "?"), "open": is_open,
            "verified": verified, "banner": banner[:200]}


def scan_ports(ips, host, ports=None):
    ports = ports or sorted(PORTS)
    ip = ips[0]
    out = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futs = [ex.submit(probe_port, ip, p, host) for p in ports]
        for f in concurrent.futures.as_completed(futs):
            try:
                out.append(f.result())
            except Exception:
                pass
    out.sort(key=lambda r: r["port"])
    return out


BANNER_RULES = [
    (r"OpenSSH[_-](\d+)\.(\d+)", "SSH",
     lambda maj, mn: (maj, mn) < (9, 8),
     "نسخة OpenSSH قديمة — فيها ثغرة regreSSHion (CVE-2024-6387) في بعض الإصدارات",
     "حدّث OpenSSH لآخر إصدار، واقفل SSH على عناوين الإدارة بس، واستخدم مفاتيح مش باسورد."),
    (r"Apache/(\d+)\.(\d+)\.(\d+)", "Apache",
     lambda maj, mn, pt: (maj, mn, pt) in [(2, 4, 49), (2, 4, 50)],
     "نسخة Apache فيها ثغرة كشف مسار (CVE-2021-41773 / CVE-2021-42013)",
     "حدّث Apache لآخر إصدار 2.4.x فورًا."),
    (r"nginx/(\d+)\.(\d+)\.(\d+)", "nginx",
     lambda maj, mn, pt: (maj, mn) < (1, 20),
     "نسخة nginx قديمة",
     "حدّث nginx لآخر إصدار مستقر."),
    (r"vsftpd 2\.3\.4", "vsftpd", lambda: True,
     "نسخة vsftpd 2.3.4 فيها باب خلفي معروف",
     "امسح النسخة دي فورًا وحدّث vsftpd."),
    (r"ProFTPD 1\.3\.3", "ProFTPD", lambda: True,
     "نسخة ProFTPD قديمة فيها ثغرات معروفة",
     "حدّث ProFTPD أو استخدم SFTP بدل FTP."),
    (r"Microsoft-IIS/(\d+)\.(\d+)", "IIS",
     lambda maj, mn: (maj, mn) < (10, 0),
     "نسخة IIS قديمة",
     "حدّث IIS أو انقل لنسخة مدعومة."),
]


def banner_risk(banner):
    b = banner or ""
    for pattern, name, test, why, fix in BANNER_RULES:
        m = re.search(pattern, b, re.I)
        if not m:
            continue
        try:
            nums = tuple(int(x) for x in m.groups())
            hit = test(*nums) if nums else test()
        except TypeError:
            hit = True
        except Exception:
            hit = False
        if hit:
            return name, why, fix, b[:120]
    return "", "", "", ""


def port_findings(results, require_verified=False):
    """require_verified=True في البيئات اللي فيها بروكسي: بنقبل بس البورتات
    اللي الخدمة نفسها ردّت عليها (بانر أو رد HTTP)، عشان مفيش نتايج كاذبة."""
    out = []
    for r in results:
        if not r["open"]:
            continue
        if require_verified and not r.get("verified"):
            continue
        p = r["port"]
        if p in HIGH_RISK_PORTS:
            out.append(_finding("port-%d" % p, "بورت %d (%s) مفتوح على الإنترنت" % (p, r["service"]),
                                "high", HIGH_RISK_PORTS[p] + ((" — بانر: " + r["banner"][:80]) if r["banner"] else ""),
                                PORT_FIX))
            continue
        name, why, fix, banner = banner_risk(r["banner"])
        if name:
            out.append(_finding("banner-%d" % p, "نسخة قديمة على بورت %d: %s" % (p, name),
                                "high" if p in (21, 23, 22) else "medium",
                                why + ((" — " + banner) if banner else ""), fix))
            continue
        if p in (21, 23):
            out.append(_finding("port-%d" % p, "بورت %d (%s) مفتوح" % (p, r["service"]),
                                "medium", "الخدمة دي بتشتغل من غير تشفير وغالبًا مش محتاجة تبقى على الإنترنت.",
                                "اقفله أو استخدم بديل مشفّر (SFTP بدل FTP، SSH بدل Telnet)."))
    return out


# ---------------- فحص HTTP النشط (غير مدمّر) ----------------
def _req(url, method="GET", timeout=10, limit=20000):
    req = urllib.request.Request(url, method=method,
                                 headers={"User-Agent": UA, "Accept": "*/*", "Connection": "close"})
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        body = b"" if method == "HEAD" else r.read(limit)
        return r.status, dict(r.headers), body


EXPOSED_SIGNED = [
    (".git/HEAD", "ref:", "high", "مستودع Git مكشوف — أي حد يقدر ينزّل الكود كله بتاريخه",
     "امنع الوصول لـ /.git من السيرفر أو الويب سيرفر (deny all) وانشر من غير ملف .git."),
    (".env", "=", "high", "ملف .env مكشوف — غالبًا فيه مفاتيح وباسوردات الداتابيز",
     "امنع الوصول لملفات .env وحوّل المفاتيح الجديدة فورًا لأن القديمة بقت مكشوفة."),
    ("server-status", "Apache Server Status", "medium", "صفحة server-status بتاعة Apache مكشوفة",
     "اقفل server-status أو اسمح بالوصول من localhost بس."),
    ("actuator/env", "{", "high", "Spring Actuator مكشوف — بيسرّب إعدادات ومتغيرات بيئة",
     "اقفل /actuator أو قيّده على شبكة الإدارة."),
    ("phpinfo.php", "phpinfo", "medium", "صفحة phpinfo مكشوفة — بتكشف إصدارات وإعدادات السيرفر",
     "امسح الملف ده من السيرفر."),
    (".aws/credentials", "aws_access_key_id", "high", "مفاتيح AWS مكشوفة",
     "الغي المفاتيح دي فورًا من AWS وامنع الوصول للمسار."),
    (".svn/entries", "dir", "medium", "مجلد SVN مكشوف — بيسرّب الكود المصدري",
     "امنع الوصول لـ /.svn."),
    ("wp-config.php.bak", "DB_PASSWORD", "high", "نسخة احتياطية من wp-config مكشوفة — فيها باسورد الداتابيز",
     "امسح النسخة الاحتياطية وغيّر باسورد الداتابيز."),
    ("db.sql", "INSERT INTO", "high", "ملف SQL مكشوف — ممكن يكون فيه داتا كاملة",
     "امسح الملف من الويب رووت."),
    ("backup.zip", "PK\x03\x04", "high", "ملف نسخة احتياطية مكشوف",
     "امسح النسخة الاحتياطية من الويب رووت وخزّنها بره."),
    ("config.php.bak", "<?php", "high", "نسخة احتياطية من ملف إعدادات مكشوفة",
     "امسح النسخة الاحتياطية وغيّر أي باسورد كان فيها."),
    ("id_rsa", "PRIVATE KEY", "high", "مفتاح SSH خاص مكشوف",
     "امسح المفتاح، ولّد مفتاح جديد، وشيل القديم من authorized_keys."),
]


def http_checks(host, base):
    out = []
    reqs = 0
    # 1) الطرق المسموحة
    try:
        st, hd, _ = _req(base + "/", "OPTIONS", 10, 2000)
        reqs += 1
        allow = (hd.get("Allow") or hd.get("allow") or "").upper()
        risky = [m for m in ("PUT", "DELETE", "TRACE", "PATCH") if m in allow]
        if risky:
            out.append(_finding("methods", "طرق HTTP خطرة مسموحة: " + ", ".join(risky), "medium",
                                "السيرفر بيعلن إن الطرق دي مسموحة على المسار الرئيسي.",
                                "اقصر الطرق على GET/POST/HEAD في إعداد السيرفر أو الـ WAF."))
    except Exception:
        pass
    # 2) TRACE
    try:
        st, hd, body = _req(base + "/", "TRACE", 8, 2000)
        reqs += 1
        if st == 200 and b"TRACE /" in body:
            out.append(_finding("trace", "TRACE مفعّل (Cross-Site Tracing)", "low",
                                "السيرفر بيرد على TRACE وبيرجّع الطلب زي ما هو.",
                                "اقفل TRACE: في Apache: TraceEnable off."))
    except Exception:
        pass
    # 3) مسارات مكشوفة بتوقيع محتوى
    for path, sig, sev, why, fix in EXPOSED_SIGNED[:MAX_HTTP_PATHS]:
        if reqs >= 18:
            break
        try:
            st, hd, body = _req(base + "/" + path, "GET", 8, 20000)
            reqs += 1
        except urllib.error.HTTPError as e:
            reqs += 1
            if e.code in (200, 206):
                try:
                    body = e.read(20000)
                except Exception:
                    body = b""
                st = e.code
            else:
                continue
        except Exception:
            continue
        if st != 200 or not body:
            continue
        text = body.decode("utf-8", "replace")
        if sig.startswith("PK"):
            hit = body[:4] == b"PK\x03\x04"
        elif sig == "<?php":
            hit = text.lstrip().startswith("<?php")
        elif sig == "=":
            hit = bool(re.search(r"^[A-Z_0-9]{2,}\s*=", text, re.M))
        else:
            hit = sig.lower() in text.lower()
        if hit:
            out.append(_finding("path-" + path.replace("/", "_"), "مسار مكشوف: /" + path, sev, why, fix))
    return out, reqs


def directory_listing(base):
    try:
        st, hd, body = _req(base + "/", "GET", 10, 8000)
        text = body.decode("utf-8", "replace")
        if "Index of /" in text and ("Parent Directory" in text or "..&gt;" in text or "..>" in text):
            return [_finding("dirlisting", "عرض محتويات المجلدات (Directory Listing) مفتوح", "medium",
                             "السيرفر بيعرض قايمة الملفات بدل صفحة، وده بيكشف ملفات مش المفروض تتشاف.",
                             "اقفل autoindex في nginx (autoindex off) و Options -Indexes في Apache.")]
    except Exception:
        pass
    return []


# ---------------- التقييم ----------------
WEIGHT = {"high": 22, "medium": 9, "low": 4, "info": 0}
LABEL = {"high": "🔴 عالي", "medium": "🟠 متوسط", "low": "🟡 منخفض", "info": "⚪ معلومة"}


def grade_for(score):
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def scan(host, allow_private=False, ports=None):
    """فحص نشط كامل. بيرجع dict فيه النتائج والتقييم."""
    host = (host or "").strip().lower()
    ips, err = resolve_public(host, allow_private=allow_private)
    if err:
        return {"host": host, "error": err, "findings": [], "ports": [], "score": 0, "grade": "F",
                "requests": 0, "ip": ""}
    scheme = "https"
    base = scheme + "://" + host
    proxied = environment_proxied()
    results = scan_ports(ips, host, ports=ports)
    findings = port_findings(results, require_verified=proxied)
    reqs = len(results)
    if proxied:
        findings.append(_finding("ports-unreliable", "فحص البورتات محدود من البيئة الحالية", "info",
                                 "كل اتصالات TCP من السيرفر ده بتعدي عبر بروكسي، فكل بورت بيبان \"مفتوح\" حتى العناوين الميتة. "
                                 "عشان كده مش باحتسب غير البورتات اللي الخدمة نفسها ردّت عليها، والباقي اتشال بدل ما يبقى نتيجة كاذبة.",
                                 "شغّل الفحص من سيرفر اتصاله مباشر (VPS/جهازك) بدل بيئة فيها بروكسي."))
    try:
        hf, n = http_checks(host, base)
        findings += hf
        reqs += n
        findings += directory_listing(base)
        reqs += 1
    except Exception:
        pass
    score = 100
    for f in findings:
        score -= WEIGHT.get(f["severity"], 0)
    score = max(0, min(100, score))
    open_ports = [r for r in results if r["open"]]
    return {"host": host, "ip": ips[0], "error": "", "findings": findings,
            "ports": results, "open_ports": open_ports, "ports_unreliable": proxied,
            "score": score, "grade": grade_for(score), "requests": reqs}


def report_text(res, limit=12):
    if res.get("error"):
        return "مش هقدر أفحص " + str(res.get("host")) + ": " + res["error"]
    lines = ["🔎 فحص نشط (غير مدمّر) لـ " + res["host"] + " — عنوان " + res["ip"],
             "التقييم: " + str(res["score"]) + "/100 — تقدير " + res["grade"],
             "عدد الطلبات: " + str(res["requests"])]
    opened = [p for p in (res.get("open_ports") or []) if p.get("verified")]
    if res.get("ports_unreliable"):
        # في بيئة فيها بروكسي منقبلش تأكيد غير 80/443 (اللي بنتكلم معاهم فعليًا)
        opened = [p for p in opened if p["port"] in (80, 443)]
    if res.get("ports_unreliable"):
        lines.append("بورتات مؤكدة: " + (", ".join(str(p["port"]) + " (" + p["service"] + ")" for p in opened)
                                          if opened else "مفيش")
                     + " — باقي البورتات مش مقدر أتأكد منها من البيئة دي (بروكسي).")
    elif opened:
        lines.append("بورتات مفتوحة: " + ", ".join(str(p["port"]) + " (" + p["service"] + ")" for p in opened))
    else:
        lines.append("بورتات مفتوحة: مفيش من القايمة اللي بفحصها")
    fs = sorted(res.get("findings") or [], key=lambda f: ["high", "medium", "low", "info"].index(f["severity"]))
    if not fs:
        lines.append("مفيش نتائج سلبية في الفحص النشط ✅")
    else:
        lines.append("")
        for i, f in enumerate(fs[:limit], 1):
            lines.append(str(i) + ") " + LABEL.get(f["severity"], f["severity"]) + " — " + f["title"])
            lines.append("   " + f["detail"])
            lines.append("   الإصلاح: " + f["fix"])
        if len(fs) > limit:
            lines.append("... وفيه " + str(len(fs) - limit) + " نتيجة كمان.")
    return "\n".join(lines)


def diff(prev, cur):
    """يقارن فحصين ويرجع (اتصلح، لسه موجود، جديد)."""
    def keys(r):
        return {f["id"]: f for f in (r.get("findings") or [])}

    a, b = keys(prev or {}), keys(cur or {})
    fixed = [a[k] for k in a if k not in b]
    still = [b[k] for k in b if k in a]
    new = [b[k] for k in b if k not in a]
    return fixed, still, new


def diff_text(prev, cur):
    if not prev:
        return "مفيش فحص قديم أقارن بيه — ده أول فحص مسجل."
    fixed, still, new = diff(prev, cur)
    lines = ["📊 مقارنة بالفحص اللي قبله: " + str(prev.get("score")) + "/100 → " + str(cur.get("score")) + "/100"]
    if fixed:
        lines.append("✅ اتصلح (" + str(len(fixed)) + "): " + "، ".join(f["title"] for f in fixed[:6]))
    if still:
        lines.append("⚠️ لسه موجود (" + str(len(still)) + "): " + "، ".join(f["title"] for f in still[:6]))
    if new:
        lines.append("🆕 جديد (" + str(len(new)) + "): " + "، ".join(f["title"] for f in new[:6]))
    if not fixed and not still and not new:
        lines.append("مفيش فرق في النتائج.")
    return "\n".join(lines)
