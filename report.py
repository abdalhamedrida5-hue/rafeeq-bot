"""مولّد تقرير مخاطر جاهز للعميل + تحصين جاهز للنسخ (مرحلة ٣).

بياخد نتايج الفحص الدفاعي (security.py) والفحص النشط (active.py) ويطلع:
- تقرير عربي مرتّب بالخطورة، جاهز يتبعت لعميل.
- snippets تحصين جاهزة للنسخ (nginx / apache / .htaccess / DNS).
- قسم "قبل/بعد" لما يكون فيه فحص سابق.
"""
import datetime

SEV_ORDER = ["high", "medium", "low", "info"]
SEV_LABEL = {"high": "🔴 عالي", "medium": "🟠 متوسط", "low": "🟡 منخفض", "info": "⚪ معلومة"}
SEV_AR = {"high": "عالية", "medium": "متوسطة", "low": "منخفضة", "info": "معلوماتية"}
WEIGHT = {"high": 22, "medium": 9, "low": 4, "info": 0}


def _uniq(passive, active):
    seen = set()
    out = []
    for src, res in (("فحص دفاعي", passive), ("فحص نشط", active)):
        for f in (res or {}).get("findings") or []:
            fid = str(f.get("id"))
            if fid in seen:
                continue
            seen.add(fid)
            g = dict(f)
            g["source"] = src
            out.append(g)
    out.sort(key=lambda f: SEV_ORDER.index(f.get("severity", "info")) if f.get("severity") in SEV_ORDER else 3)
    return out


def combined_score(findings):
    s = 100 - sum(WEIGHT.get(f.get("severity"), 0) for f in findings)
    return max(0, min(100, s))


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


GRADE_WORD = {
    "A": "وضع أمني قوي — المشاكل الباقية تحسينات.",
    "B": "وضع جيد — فيه نقاط ناقصة لازم تتظبط.",
    "C": "وضع متوسط — فيه ثغرات إعداد لازم تتصلح بسرعة.",
    "D": "وضع ضعيف — فيه مشاكل خطيرة محتاجة تدخل فوري.",
    "F": "وضع خطر — الموقع محتاج إصلاح عاجل قبل أي حاجة تانية.",
}


def apex(host):
    parts = (host or "").split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "com", "net", "org", "ac", "gov", "edu") and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def counts(findings):
    c = {"high": 0, "medium": 0, "low": 0, "info": 0}
    for f in findings:
        c[f.get("severity", "info")] = c.get(f.get("severity", "info"), 0) + 1
    return c


# ---------------- التحصين الجاهز ----------------
def hardening(host, findings, passive=None):
    """snippets جاهزة للنسخ مبنية على نتايج الفحص الفعلي."""
    d = apex(host)
    ids = {str(f.get("id")) for f in findings or []}
    out = {}

    nginx = """server {
    listen 443 ssl http2;
    server_name %s;

    # --- هيدرز الأمان ---
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header Content-Security-Policy "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;

    # --- TLS ---
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers off;
    ssl_session_tickets off;
""" % host
    if any(x in ids for x in ("path-.git_HEAD", "path-.env", "path-.aws_credentials", "path-id_rsa",
                              "path-.svn_entries", "path-db.sql", "path-backup.zip",
                              "path-wp-config.php.bak", "path-config.php.bak")):
        nginx += """
    # --- منع الملفات الحساسة ---
    location ~ /\\.(git|svn|env|aws) { deny all; return 404; }
    location ~* \\.(bak|sql|zip|old|swp)$ { deny all; return 404; }
    location ~* /(wp-config|config)\\.php\\.(bak|old|txt)$ { deny all; return 404; }
"""
    if "dirlisting" in ids:
        nginx += """
    autoindex off;
"""
    nginx += "}\n"
    out["nginx"] = nginx

    apache = """# .htaccess — هيدرز الأمان
<IfModule mod_headers.c>
  Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"
  Header always set Content-Security-Policy "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'"
  Header always set X-Frame-Options "DENY"
  Header always set X-Content-Type-Options "nosniff"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set Permissions-Policy "camera=(), microphone=(), geolocation=()"
</IfModule>

# منع الملفات الحساسة
<FilesMatch "^\\.(git|env|svn|aws)|(\\.bak|\\.sql|\\.zip|\\.old)$">
  Require all denied
</FilesMatch>

# منع عرض محتويات المجلدات
Options -Indexes
"""
    out["htaccess"] = apache

    out["apache"] = """# httpd.conf / vhost
TraceEnable off
ServerTokens Prod
ServerSignature Off
SSLProtocol all -SSLv3 -TLSv1 -TLSv1.1
SSLCipherSuite ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384
"""

    dns = ["; سجلات DNS — بدّل %s بقيمك" % d,
           "; ملاحظة: لو الموقع على استضافة مشتركة (onrender.com / github.io / vercel...) "
           "السجلات دي مسؤولية مالك الدومين الأساسي. سجّلها على دومينك انت لو عندك واحد.",
           'SPF     TXT  @   "v=spf1 include:_spf.%s ~all"' % d,
           'DMARC   TXT  _dmarc   "v=DMARC1; p=quarantine; rua=mailto:dmarc@%s; adkim=s; aspf=s; pct=100"' % d,
           'CAA     CAA  @   0 issue "letsencrypt.org"']
    out["dns"] = "\n".join(dns)

    out["headers_check"] = ("بعد التطبيق: curl -sI https://%s | grep -Ei "
                            "'strict-transport|content-security|x-frame|x-content-type|referrer|permissions'"
                            % host)
    return out


def hardening_text(host, findings, kind="all"):
    h = hardening(host, findings)
    order = ["nginx", "htaccess", "apache", "dns", "headers_check"]
    if kind and kind in h:
        return "```\n" + h[kind] + "\n```"
    parts = ["التحصين الجاهز لـ " + host + ":"]
    for k in order:
        parts.append("\n[" + k + "]\n```\n" + h[k] + "\n```")
    return "\n".join(parts)


# ---------------- التقرير ----------------
def plan_by_priority(findings):
    now, week, month = [], [], []
    for f in findings:
        sev = f.get("severity")
        if sev == "high":
            now.append(f["title"])
        elif sev == "medium":
            week.append(f["title"])
        elif sev == "low":
            month.append(f["title"])
    return now, week, month


def diff_lines(prev, passive, active):
    if not prev:
        return []
    pf = {(f.get("id")): f for f in (prev.get("passive") or {}).get("findings") or []}
    af = {(f.get("id")): f for f in (prev.get("active") or {}).get("findings") or []}
    old = {}
    old.update(pf)
    old.update(af)
    cur = {f.get("id"): f for f in _uniq(passive, active)}
    fixed = [old[k] for k in old if k not in cur]
    still = [cur[k] for k in cur if k in old]
    new = [cur[k] for k in cur if k not in old]
    prev_score = combined_score([dict(f, severity=f.get("severity", "info")) for f in old.values()])
    lines = []
    if fixed:
        lines.append("✅ اتصلح (" + str(len(fixed)) + "): " + "، ".join(f.get("title", "") for f in fixed[:8]))
    if still:
        lines.append("⚠️ لسه موجود (" + str(len(still)) + "): " + "، ".join(f.get("title", "") for f in still[:8]))
    if new:
        lines.append("🆕 ظهر جديد (" + str(len(new)) + "): " + "، ".join(f.get("title", "") for f in new[:8]))
    if not fixed and not still and not new:
        lines.append("مفيش فرق في النتايج.")
    lines.append("الدرجة: " + str(prev_score) + "/100 → " + str(combined_score(_uniq(passive, active))) + "/100")
    return lines


def _split_notes(findings):
    """البنود المعلوماتية (tls-ok / dns-a / dkim ...) مش مخاطر — بتتعرض كتحقق ناجح."""
    issues = [f for f in findings if f.get("severity") in ("high", "medium", "low")]
    notes = [f for f in findings if f.get("severity") == "info"
             and not str(f.get("id", "")).startswith("err-")]
    return issues, notes


def build_text(host, passive, active, prev=None, client_name=""):
    all_findings = _uniq(passive, active)
    findings, notes = _split_notes(all_findings)
    score = combined_score(all_findings)
    grade = grade_for(score)
    c = counts(all_findings)
    today = datetime.date.today().strftime("%d/%m/%Y")
    L = []
    L.append("تقرير تقييم أمني — " + host)
    if client_name:
        L.append("العميل: " + client_name)
    L.append("تاريخ التقرير: " + today)
    L.append("")
    L.append("١) الملخص التنفيذي")
    L.append("الدرجة الإجمالية: " + str(score) + "/100 — تقدير " + grade + " (" + GRADE_WORD.get(grade, "") + ")")
    L.append("النتايج: " + str(c["high"]) + " عالية، " + str(c["medium"]) + " متوسطة، "
             + str(c["low"]) + " منخفضة، " + str(c["info"]) + " معلوماتية.")
    if findings:
        top = [f for f in findings if f.get("severity") in ("high", "medium")][:3]
        if top:
            L.append("أهم المخاطر:")
            for i, f in enumerate(top, 1):
                L.append("  " + str(i) + ". " + f["title"])
    else:
        L.append("مفيش نتايج سلبية في نطاق الفحص.")
    L.append("")
    L.append("٢) نطاق الفحص والمنهجية")
    L.append("- فحص دفاعي: هيدرز الأمان وCSP، إصدار TLS وصلاحية الشهادة، سجلات DNS (SPF/DMARC/DKIM/CAA)، "
             "ومسارات مكشوفة شائعة بطلبات GET محدودة.")
    L.append("- فحص نشط غير مدمّر: حالة المنافذ الشائعة، بانرات الخدمات، طرق HTTP المسموحة، ومنع عرض المجلدات.")
    L.append("- لم يتم: استغلال أي ثغرة، تخمين كلمات مرور، تعديل أي بيانات، أو أي اختبار حِمل/حرمان خدمة.")
    L.append("- الفحص من خارج الشبكة ونتايجه تعكس لحظة الفحص، وقد تتغير بعدها.")
    if (active or {}).get("ports_unreliable"):
        L.append("- ملاحظة: فحص المنافذ من بيئة الفحص محدود (اتصالات عبر بروكسي) — لم يُحتسب فيه إلا ما أكدته الخدمة نفسها.")
    L.append("")
    if apex(host) != host and any(str(f.get("id", "")).startswith(("spf", "dmarc", "dkim", "caa")) for f in findings):
        L.append("ملاحظة: الدومين الأساسي " + apex(host) + " مش بتاعك (استضافة مشتركة)، فبنود SPF/DMARC عليه "
                 "مسؤولية المنصة — المطلوب منك تطبقها على دومينك انت لو عندك.")
        L.append("")
    L.append("٣) النتايج مرتّبة بالخطورة")
    if not findings:
        L.append("لا توجد مخاطر (عالية/متوسطة/منخفضة) في نطاق الفحص.")
    for i, f in enumerate(findings, 1):
        L.append(str(i) + ". " + SEV_LABEL.get(f.get("severity"), "?") + " — " + f["title"]
                 + "  [" + f.get("source", "") + "]")
        L.append("   الوصف: " + str(f.get("detail", ""))[:400])
        L.append("   الإصلاح: " + str(f.get("fix", ""))[:300])
    L.append("")
    if notes:
        L.append("")
        L.append("٣-ب) فحوصات تمت بنجاح / معلوماتية")
        for f in notes[:8]:
            L.append("- " + f["title"] + ": " + str(f.get("detail", ""))[:160])
    L.append("")
    L.append("٤) خطة الإصلاح بالأولوية")
    now, week, month = plan_by_priority(findings)
    L.append("خلال ٢٤ ساعة: " + ("؛ ".join(now) if now else "مفيش بنود حرجة."))
    L.append("خلال أسبوع: " + ("؛ ".join(week) if week else "مفيش بنود متوسطة."))
    L.append("خلال شهر: " + ("؛ ".join(month) if month else "مفيش تحسينات مؤجلة."))
    L.append("")
    L.append("٥) التحصين الجاهز")
    L.append("الأوامر والإعدادات الجاهزة للنسخ تُطلب بـ: /harden " + host)
    L.append("(nginx / apache / .htaccess / سجلات DNS / أمر تحقق بعد التطبيق)")
    dl = diff_lines(prev, passive, active)
    if dl:
        L.append("")
        L.append("٦) مقارنة بالفحص السابق")
        L.extend(dl)
    L.append("")
    L.append("٧) حدود التقرير")
    L.append("التقرير مبني على فحص آلي من خارج الموقع ولا يغني عن مراجعة كود أو اختبار اختراق كامل عند الحاجة. "
             "الدرجة مؤشر نسبي للمقارنة مع الوقت، مش شهادة امتثال لأي معيار.")
    return "\n".join(L)


def to_pdf_spec(host, passive, active, prev=None, client_name=""):
    """spec جاهز لـ gen_files.build (PDF عربي)."""
    all_findings = _uniq(passive, active)
    findings, notes = _split_notes(all_findings)
    score = combined_score(all_findings)
    grade = grade_for(score)
    c = counts(all_findings)
    blocks = [{"type": "kv", "pairs": [
        ["النطاق", host],
        ["تاريخ التقرير", datetime.date.today().strftime("%d/%m/%Y")],
        ["الدرجة الإجمالية", str(score) + "/100 — تقدير " + grade],
        ["النتايج", "عالية: %d | متوسطة: %d | منخفضة: %d" % (c["high"], c["medium"], c["low"])],
    ]}]
    if client_name:
        blocks[0]["pairs"].insert(0, ["العميل", client_name])
    blocks.append({"type": "heading", "text": "الملخص التنفيذي"})
    blocks.append({"type": "para", "text": GRADE_WORD.get(grade, "")})
    blocks.append({"type": "heading", "text": "النتايج مرتّبة بالخطورة"})
    if findings:
        rows = [[SEV_AR.get(f.get("severity"), "?"), f["title"], str(f.get("fix", ""))[:90]] for f in findings[:20]]
        blocks.append({"type": "table", "columns": ["الخطورة", "النتيجة", "الإصلاح"], "rows": rows})
    else:
        blocks.append({"type": "para", "text": "لا توجد نتائج سلبية في نطاق الفحص."})
    if notes:
        blocks.append({"type": "heading", "text": "فحوصات تمت بنجاح"})
        blocks.append({"type": "bullets", "items": [f["title"] + ": " + str(f.get("detail", ""))[:120] for f in notes[:6]]})
    blocks.append({"type": "heading", "text": "خطة الإصلاح"})
    now, week, month = plan_by_priority(findings)
    blocks.append({"type": "bullets", "items": [
        "خلال ٢٤ ساعة: " + ("؛ ".join(now) if now else "لا يوجد بنود حرجة"),
        "خلال أسبوع: " + ("؛ ".join(week) if week else "لا يوجد بنود متوسطة"),
        "خلال شهر: " + ("؛ ".join(month) if month else "لا يوجد تحسينات مؤجلة"),
    ]})
    blocks.append({"type": "heading", "text": "المنهجية وحدود التقرير"})
    blocks.append({"type": "para", "text":
                   "فحص دفاعي (هيدرز، TLS، DNS، مسارات مكشوفة) وفحص نشط غير مدمّر (منافذ، بانرات، طرق HTTP). "
                   "لم يُستخدم أي استغلال ثغرات أو تخمين كلمات مرور أو تعديل بيانات. "
                   "الدرجة مؤشر نسبي وليست شهادة امتثال."})
    return {"kind": "pdf", "title": "تقرير أمني: " + host, "blocks": blocks}
