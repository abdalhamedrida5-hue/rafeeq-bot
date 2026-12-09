"""قاعدة المعرفة الأمنية لرفيق — مرجع منظّم بيتقرأ وقت الحاجة (مش محشو في البرومبت).

كل موضوع فيه: نقاط عملية، منهجية لو الموضوع منهجي، ومصادر رسمية.
الدالة pick() بتختار أقرب موضوعين للسؤال وترجّعهم كنص قصير يتInject في الطلب.
"""

TOPICS = [
    {
        "id": "owasp",
        "title": "OWASP Top 10 (2021) — أشهر 10 مخاطر لتطبيقات الويب",
        "keys": ["owasp", "top 10", "توب تن", "أشهر المخاطر", "a01", "a03", "مخاطر الويب"],
        "points": [
            "A01 كسر صلاحيات الوصول: كل طلب لازم يتحقق من صلاحية المستخدم على العنصر نفسه (IDOR)، مش بس إنه مسجل دخول.",
            "A02 فشل التشفير: TLS 1.2+ بس، من غير تشفير ضعيف، ومفيش بيانات حساسة في اللوجز أو الـ URLs.",
            "A03 الحقن (SQL/NoSQL/OS/LDAP): استعلامات مُعاملة (prepared statements) وفصل الأوامر عن البيانات، ومنع تنفيذ أوامر نظام من مدخلات المستخدم.",
            "A04 تصميم غير آمن: حدّد قواعد العمل وحدود المعدل ومسار الموافقة من أول التصميم، وافترض إن المستخدم هيحاول يتحايل.",
            "A05 إعداد خاطئ: اقفل الصفحات الافتراضية، شيل الحسابات الافتراضية، امنع عرض المجلدات، وفعّل الهيدرز.",
            "A06 مكونات قديمة/غير آمنة: راقب إصدارات المكتبات (SCA) وحدّث، ومتستخدمش نسخة مش مدعومة.",
            "A07 فشل المصادقة: كلمات سر قوية + هاش Argon2/bcrypt، MFA، حد للمحاولات، ومنع تخمين الحسابات.",
            "A08 فشل سلامة البيانات/السوفتوير: تحقق من التوقيعات والـ lockfiles، ومنع التحديث من مصدر غير موثوق.",
            "A09 فشل اللوجز والمراقبة: سجّل أحداث الدخول والتغييرات الحساسة، وراقب، وخزّن اللوجز بره السيرفر.",
            "A10 SSRF: أي طلب خارجي من السيرفر لازم يتحقق من العنوان (امنع العناوين الداخلية والميتاداتا 169.254.169.254).",
        ],
        "steps": [
            "ابدأ بتقييم المخاطر على الأصول الحقيقية، بعدين اختار الضوابط من OWASP ASVS كقائمة تحقق قابلة للقياس.",
        ],
        "sources": [("OWASP Top 10", "https://owasp.org/Top10/"),
                    ("OWASP ASVS", "https://owasp.org/www-project-application-security-verification-standard/")],
    },
    {
        "id": "injection_xss",
        "title": "الحقن و XSS (SQLi / XSS مخزن ومنعكس و DOM)",
        "keys": ["sql", "injection", "حقن", "xss", "سكربت", "cross site", "csrf", "ssrf", "idor",
                 "مخزن", "منعكس", "dom", "input", "مدخلات"],
        "points": [
            "SQLi: استخدم Prepared Statements/Parameterized Queries (PDO أو MySQLi) وامنع تركيب الاستعلام بالنص. مفيش حل بديل كامل غير ده.",
            "كمان: صلاحيات قاعدة البيانات بأقل حد (مفيش DROP/GRANT للتطبيق)، ورسائل خطأ عامة للمستخدم، و ORM مش بديل آمن لوحده لو بتكتب استعلام خام.",
            "XSS المخزن: السكربت بيتحفظ في السيرفر (تعليق/بروفايل) وبيتنفذ عند كل زائر — أخطر نوع لأنه دائم وبيصيب كل الناس.",
            "XSS المنعكس: السكربت جاي في الطلب نفسه (لينك) وبيرجع في الرد — بيستهدف شخص معين عن طريق لينك مسموم.",
            "XSS في DOM: الخطأ في جافاسكريبت في المتصفح (innerHTML مع بيانات المستخدم) — مفيش حاجة بترجع من السيرفر أصلاً.",
            "المنع: ترميز المخرجات حسب السياق (HTML/attribute/JS/URL)، وContent-Security-Policy صارمة كطبقة تانية، وHttpOnly للكوكيز، وتنقية HTML بأداة معروفة لو لازم تسمح بماركب.",
            "CSRF: توكن لكل فورم + SameSite=Lax/Strict للكوكيز + تحقق من Origin.",
            "SSRF: allowlist للنطاقات المسموحة، ورفض العناوين الداخلية والميتاداتا، وعدم اتباع redirects تلقائيًا.",
        ],
        "steps": [
            "اختبر كل مدخل: (1) هل بيتحقق من النوع والطول؟ (2) هل بيتعمله ترميز عند العرض؟ (3) هل بيوصل لاستعلام/أمر؟",
        ],
        "sources": [("OWASP SQL Injection Prevention", "https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html"),
                    ("OWASP XSS Prevention", "https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html")],
    },
    {
        "id": "headers_csp",
        "title": "هيدرز الأمان و CSP",
        "keys": ["header", "headers", "هيدر", "هيدرز", "csp", "content security", "hsts", "x-frame",
                 "nosniff", "referrer", "permissions-policy", "same-origin"],
        "points": [
            "Strict-Transport-Security: max-age=31536000; includeSubDomains; preload — يجبر المتصفح على HTTPS سنة كاملة.",
            "Content-Security-Policy: default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self' — بيمنع XSS وحقن السكربتات من مصادر غريبة.",
            "X-Frame-Options: DENY (أو frame-ancestors 'none' في CSP) — بيمنع Clickjacking.",
            "X-Content-Type-Options: nosniff — بيمنع المتصفح يخمّن نوع الملف.",
            "Referrer-Policy: strict-origin-when-cross-origin — بيمنع تسريب مسارات داخلية لمواقع تانية.",
            "Permissions-Policy: camera=(), microphone=(), geolocation=() — يقفل صلاحيات مش مستخدمة.",
            "CSP بالتدريج: ابدأ بـ Content-Security-Policy-Report-Only وشوف التقرير، بعدين اقفل. استخدم nonce أو hash بدل unsafe-inline.",
            "الهيدرز دي مش بديل عن ترميز المخرجات: هي طبقة دفاع في العمق.",
        ],
        "steps": [
            "افحص الهيدرز الحالية (curl -I)، حدد الناقص، ضيفه في السيرفر أو الـ CDN، وأعد الفحص.",
        ],
        "sources": [("MDN: CSP", "https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP"),
                    ("OWASP Secure Headers", "https://owasp.org/www-project-secure-headers/")],
    },
    {
        "id": "tls",
        "title": "TLS والشهادات",
        "keys": ["tls", "ssl", "شهادة", "certificate", "https", "تشفير", "hsts", "cipher", "lets encrypt"],
        "points": [
            "TLS 1.2 كحد أدنى، و TLS 1.3 مفضّل. اقفل SSLv3 و TLS 1.0/1.1 تمامًا.",
            "الشهادة: صلاحية متجددة تلقائيًا (Let's Encrypt/ACME)، والاسم لازم يطابق الدومين، وسلسلة الشهادة كاملة.",
            "أقوى تشفير: مجموعات ECDHE مع AES-GCM أو CHACHA20، ومنع RC4/3DES/CBC القديمة.",
            "HSTS بعد ما تتأكد إن كل المسارات على HTTPS، و includeSubDomains، وبعدها preload لو مستقر.",
            "اختبر الدرجة على SSL Labs واستهدف A أو A+.",
        ],
        "steps": ["اختبر بـ openssl s_client أو SSL Labs، صلّح، وأعد الاختبار."],
        "sources": [("Mozilla SSL Configuration Generator", "https://ssl-config.mozilla.org/"),
                    ("Qualys SSL Labs", "https://www.ssllabs.com/ssltest/")],
    },
    {
        "id": "secrets",
        "title": "إدارة الأسرار (مفاتيح API وباسوردات)",
        "keys": ["secret", "secrets", "api key", "مفاتيح", "مفتاح", "باسورد", "password", "token", "env",
                 "متغيرات البيئة", "أسرار", "كريدنشال"],
        "points": [
            "ممنوع أي سر في الكود أو في Git. حتى لو مسحته، هو موجود في تاريخ الكوميتات — لازم تعمل rotate للمفتاح.",
            "التخزين: متغيرات بيئة في منصة الاستضافة، أو مدير أسرار (Vault / AWS Secrets Manager / 1Password).",
            "كل سر بأقل صلاحية ممكنة، ومفتاح لكل بيئة (dev/staging/prod) ومفتاح لكل خدمة.",
            "خطة تدوير (rotation): مفتاح له عمر محدد + إجراء تدوير مكتوب، ولو حصل تسريب التدوير فورًا.",
            "امنع التسريب: gitleaks/trufflehog في الـ CI، و.gitignore لملفات .env، ومراجعة قبل النشر.",
            "متسجلش الأسرار في اللوجز ولا في رسائل الخطأ ولا في التتبع.",
            "مفاتيح العميل (frontend) مكشوفة بطبيعتها: أي مفتاح في المتصفح اعتبره عام، وحدد له صلاحيات وحدود استخدام.",
        ],
        "steps": ["جرد الأسرار → مكان التخزين → الصلاحيات → التدوير → المراقبة."],
        "sources": [("OWASP Secrets Management", "https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html")],
    },
    {
        "id": "auth",
        "title": "المصادقة والجلسات",
        "keys": ["login", "تسجيل الدخول", "مصادقة", "auth", "session", "جلسة", "jwt", "mfa", "2fa",
                 "كلمة السر", "باسورد", "otp", "reset"],
        "points": [
            "تخزين كلمات السر: Argon2id أو bcrypt بتكلفة مناسبة، مع salt لكل مستخدم. مفيش MD5/SHA1 أبدًا.",
            "MFA (TOTP أو Passkeys) للحسابات الإدارية أولاً، وبعدها للكل.",
            "كوكيز الجلسة: HttpOnly + Secure + SameSite، وعمر قصير، وتجديد عند تسجيل الدخول، وإلغاء الجلسات عند تغيير الباسورد.",
            "حد لمحاولات الدخول + تأخير تدريجي + قفل مؤقت، ورسائل خطأ عامة (مفيش تفريق بين مستخدم موجود وغير موجود).",
            "استعادة كلمة السر: توكن عشوائي قصير العمر (15-30 دقيقة) يستخدم مرة واحدة، ومفيش كشف للحساب.",
            "JWT: تحقق من التوقيع والخوارزمية (منع none)، ومتخزنش بيانات حساسة، واستخدم عمر قصير + refresh.",
        ],
        "steps": ["راجع كل مسار مصادقة: تسجيل، دخول، استعادة، تغيير باسورد، إلغاء جلسة."],
        "sources": [("OWASP Authentication Cheat Sheet", "https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html"),
                    ("OWASP Session Management", "https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html")],
    },
    {
        "id": "risk",
        "title": "منهجية تقييم المخاطر",
        "keys": ["risk", "مخاطر", "تقييم", "احتمالية", "أثر", "impact", "likelihood", "risk matrix",
                 "معالجة", "residual", "iso 31000", "nist 800-30"],
        "points": [
            "١) حصر الأصول: إيه اللي لو اتضرب نخسر (بيانات، سمعة، إيراد، خدمة) وقيمته.",
            "٢) تحديد التهديدات: مين ممكن يهاجم وليه (داخل/خارج، دافع مالي، عابر سبيل).",
            "٣) تحديد الثغرات: اللي اتكشف بالفحص + الضوابط الناقصة (تقني، إداري، بشري).",
            "٤) الاحتمالية (Likelihood) ١-٥: بناءً على سهولة الاستغلال، إن الثغرة مكشوفة، وجود ضوابط، وتاريخ الحوادث.",
            "٥) الأثر (Impact) ١-٥: سرية البيانات، سلامتها، توقف الخدمة، قانوني/تعاقدي، سمعة.",
            "٦) درجة المخاطر = الاحتمالية × الأثر (١-٢٥): ٢٠-٢٥ حرج، ١٢-١٦ عالي، ٦-١٠ متوسط، ١-٥ منخفض.",
            "٧) المعالجة: تخفيف (control)، نقل (تأمين/طرف تالت)، تجنّب (إلغاء الخدمة)، قبول (موثّق بتوقيع المسؤول).",
            "٨) المخاطر المتبقية بعد المعالجة، ومالك لكل خطر، وتاريخ مراجعة، ومؤشرات متابعة.",
            "المنهجيات المرجعية: NIST SP 800-30 للخطوات، ISO 27005 لربطها بنظام إدارة أمن المعلومات، OWASP Risk Rating لتصنيف تطبيقات الويب.",
        ],
        "steps": ["سجل مخاطر (Register): الأصل، التهديد، الثغرة، الاحتمالية، الأثر، الدرجة، المعالجة، المالك، الحالة، المراجعة."],
        "sources": [("NIST SP 800-30 Rev.1", "https://csrc.nist.gov/pubs/sp/800/30/r1/final"),
                    ("OWASP Risk Rating Methodology", "https://owasp.org/www-community/OWASP_Risk_Rating_Methodology")],
    },
    {
        "id": "incident",
        "title": "الاستجابة للحوادث — أول ساعة",
        "keys": ["incident", "حادث", "اتخترق", "اختراق", "استجابة", "response", "forensics", "تحقيق",
                 "تسريب", "ransomware", "فدية", "أول ساعة"],
        "points": [
            "١) لا تمسح ومتعملش restart: الأدلة في الذاكرة والملفات بتضيع. صوّر الحالة الأول (snapshot) لو ممكن.",
            "٢) اعزل مش تمسح: افصل الشبكة/غيّر الـ security group، وسيب السيرفر شغال لو تقدر تصوره.",
            "٣) غيّر الأسرار فورًا: كل باسوردات الإدارة، مفاتيح API، توكنات النشر، جلسات المستخدمين — من جهاز نضيف.",
            "٤) حدد النطاق: إيه اللي اتأثر؟ سجلات الدخول، الحسابات الجديدة، المهام المجدولة، الـ cron، مفاتيح SSH المضافة.",
            "٥) ابحث عن الثبات (persistence): مستخدمين جداد، مفاتيح authorized_keys، خدمات/كرون، ويب شل في مجلدات الرفع.",
            "٦) بلّغ: صاحب القرار + فريق الاستضافة + الجهة القانونية لو بيانات شخصية، والالتزام بمدة الإبلاغ القانونية.",
            "٧) تواصل خارجي محسوب: رسالة واحدة موحدة، مفيش تفاصيل تقنية تشجّع المهاجم، ومفيش وعود غير مؤكدة.",
            "٨) التعافي: استعادة من نسخة احتياطية نضيفة (قبل الاختراق)، وتغيير كل الأسرار قبل الرجوع للخدمة.",
            "٩) بعد الحادث: جذر السبب، الضابط اللي كان ناقص، مهمة إصلاح بتاريخ ومالك، وتحديث سجل المخاطر.",
            "مرجع المنهجية: NIST SP 800-61 (تحضير، اكتشاف وتحليل، احتواء واستئصال وتعافي، درس مستفاد).",
        ],
        "steps": ["الترتيب في أول ساعة: احتفظ بالأدلة → اعزل → غيّر الأسرار → حدد النطاق → ابحث عن الثبات → بلّغ → استعد نسخة نضيفة."],
        "sources": [("NIST SP 800-61r2", "https://csrc.nist.gov/pubs/sp/800/61/r2/final")],
    },
    {
        "id": "hardening_site",
        "title": "checklist تأمين موقع",
        "keys": ["تأمين موقع", "hardening", "checklist", "تشيك ليست", "موقعي", "حماية الموقع", "waf", "سيرفر ويب"],
        "points": [
            "الهيدرز الستة + CSP صارمة، وHTTPS إجباري مع HSTS.",
            "شيل الملفات الخطرة من الويب رووت: .git، .env، نسخ احتياطية، db.sql، phpinfo، ملفات الإعداد.",
            "حدّث السيرفر والـ CMS والإضافات، وشيل أي إضافة مش مستخدمة.",
            "لوحة الإدارة: مسار غير معروف + IP مسموح + MFA + حد للمحاولات.",
            "نسخ احتياطي يومي، مشترك في مكان تاني، ومجرّب استرجاعه فعليًا.",
            "لوجز ومراقبة: محاولات دخول فاشلة، أخطاء 5xx، تغيير ملفات، وصول لمسارات حساسة.",
            "WAF/حماية DDoS عند الـ CDN، وحدود معدل على الـ API والفورم.",
            "صلاحيات الملفات: 644 للملفات و755 للمجلدات، ومفيش كتابة في مجلدات الكود.",
            "مفيش رسائل خطأ تفصيلية للمستخدم في الإنتاج (stack trace مكشوف = خريطة للسيرفر).",
        ],
        "steps": ["راجع كل بند وحدد: متوفر / ناقص / مش منطبق، وبعدين أولويات: أسبوع / شهر / ربع سنة."],
        "sources": [("OWASP Cheat Sheet Series", "https://cheatsheetseries.owasp.org/"),
                    ("CIS Benchmarks", "https://www.cisecurity.org/cis-benchmarks")],
    },
    {
        "id": "hardening_server",
        "title": "checklist تأمين سيرفر لينكس (أهم 5 خطوات وأكتر)",
        "keys": ["سيرفر", "server", "linux", "لينكس", "ssh", "vps", "root", "firewall", "جدار ناري",
                 "fail2ban", "updates", "تحديثات"],
        "points": [
            "١) SSH: مفاتيح بس (PasswordAuthentication no)، منع دخول root مباشرة، ومنفذ/قيود IP لو ممكن.",
            "٢) جدار ناري افتراضيًا رافض: اسمح بس 22/80/443 (وبورت الإدارة لو لازم) — ufw أو nftables.",
            "٣) تحديثات أمنية تلقائية (unattended-upgrades) + إعادة تشغيل مجدولة، ومتابعة نهاية دعم الإصدار.",
            "٤) أقل صلاحيات: التطبيق بيشتغل بمستخدم غير root، وكل خدمة بمستخدمها، و sudo محدود ومسجّل.",
            "٥) حماية من التخمين: fail2ban على SSH وخدمات الدخول، ومنع تسجيل الدخول بالباسورد أصلاً.",
            "٦) اقفل كل خدمة مش محتاجة (netstat/ss -tulpn) وشيل الحزم الزيادة.",
            "٧) لوجز مركزية بره السيرفر (rsyslog/agent)، ومراقبة الملفات الحساسة (auditd).",
            "٨) نسخ احتياطي 3-2-1: 3 نسخ، 2 وسيطين، 1 بره المكان، وواحدة offline/immutable ضد الفدية.",
            "٩) تشفير القرص لو البيانات حساسة، وإدارة الأسرار بره الملفات (مدير أسرار).",
        ],
        "steps": ["نفّذ 1-5 في أول ساعة، وبعدين 6-9 كخطة أسبوعية، وأعد الفحص من برّه (منافذ مفتوحة + بانرات)."],
        "sources": [("CIS Benchmarks", "https://www.cisecurity.org/cis-benchmarks"),
                    ("NIST SP 800-123 (Server Security)", "https://csrc.nist.gov/pubs/sp/800/123/final")],
    },
    {
        "id": "logging_backup",
        "title": "اللوجز والمراقبة والنسخ الاحتياطي",
        "keys": ["log", "logs", "لوج", "سجل", "مراقبة", "monitoring", "siem", "backup", "نسخ احتياطي",
                 "استرجاع", "rpo", "rto"],
        "points": [
            "سجّل: تسجيل الدخول (نجاح وفشل)، تغيير الصلاحيات، تغيير الإعدادات، العمليات الحساسة، والأخطاء 5xx.",
            "متحطش أسرار ولا بيانات بطاقات في اللوجز، وحدد مدة احتفاظ (٣٠-٩٠ يوم على الأقل، وأطول للامتثال).",
            "اللوجز تتبعت لمكان تاني (السيرفر المخترق مش هيسجّل اختراقه).",
            "تنبيهات عملية: دخول من دولة جديدة، فشل دخول متكرر، إنشاء مستخدم admin، تغيير مفاتيح، نسخة احتياطية فشلت.",
            "نسخ احتياطي 3-2-1 + نسخة offline/immutable، وتشفير النسخ، ومفاتيح النسخ محفوظة لوحدها.",
            "جرّب الاسترجاع فعليًا كل ربع سنة — نسخة مش مجرّبة = مفيش نسخة.",
            "حدد RPO (كام داتا نقدر نخسر) و RTO (كام وقت نقدر نوقف) وده اللي يحدد تكرار النسخ.",
        ],
        "steps": ["اختار الأدوات → حدد الأحداث → تنبيه → تجربة استرجاع موثقة."],
        "sources": [("NIST SP 800-92 (Log Management)", "https://csrc.nist.gov/pubs/sp/800/92/final"),
                    ("NIST SP 800-34 (Contingency Planning)", "https://csrc.nist.gov/pubs/sp/800/34/r1/upd1/final")],
    },
    {
        "id": "supply_chain",
        "title": "سلسلة التوريد والاعتماديات",
        "keys": ["dependency", "dependencies", "اعتماديات", "مكتبات", "npm", "pip", "supply chain",
                 "lockfile", "cve", "تحديث", "مكونات"],
        "points": [
            "ثبّت الإصدارات (lockfile) ومتسيبش نطاقات مفتوحة في الإنتاج.",
            "افحص الاعتماديات بأداة SCA (npm audit / pip-audit / Dependabot) وشوف CVEs المعروفة.",
            "متحمّلش حزم من مصادر غريبة، وتحقق من التوقيع/الـ hash عند الإمكان.",
            "حدّث بانتظام، واختبر على staging قبل الإنتاج، وخليك على إصدارات مدعومة (EOL = خطر).",
            "توكنات الـ CI بأقل صلاحية، ومنفصلة عن حسابك الشخصي، ومفيش أسرار في الـ workflow logs.",
        ],
        "steps": ["جرد الاعتماديات → فحص CVEs → تحديث/استبدال → إعادة فحص في CI."],
        "sources": [("OWASP Dependency-Check", "https://owasp.org/www-project-dependency-check/"),
                    ("CISA SBOM", "https://www.cisa.gov/sbom")],
    },
    {
        "id": "tools_pentest",
        "title": "أدوات الاختبار الأمني: كل أداة بتعمل إيه، امتى تستخدمها، وإزاي تقرا نتيجتها",
        "keys": ["nmap", "burp", "burpsuite", "sqlmap", "zap", "owasp zap", "ffuf", "gobuster", "nuclei",
                 "nikto", "hydra", "metasploit", "msfconsole", "wireshark", "tshark", "أدوات الاختراق",
                 "أدوات الفحص", "أدوات البنتست", "wordlist", "fuzz", "سكان بورتات"],
        "points": [
            "nmap — استطلاع الشبكة والمنافذ. البداية: nmap -sn (مين شغال)، بعدين nmap -sV -p- --min-rate 500 الهدف. -sV بيجيب إصدار الخدمة، وده اللي بيوصلنا لثغرات معروفة (CVE). --script safe/default يجيب معلومات إضافية، و--script vuln ممكن يبقى مزعج فمتشغلهوش على إنتاج. اقرا النتيجة: open = خدمة مكشوفة، filtered = فيه جدار ناري، closed = مقفول. سجّل الإصدارات بالظبط.",
            "Burp Suite — بروكسي اعتراضي لتحليل الويب. تخلّي المتصفح يعدي عليه فتشوف كل طلب ورد، تعدّله في Repeater، وتكرره. Intruder للتخمين (بمعدل محدود)، Scanner (نسخة Pro) للفحص الآلي، Decoder للمفاتيح، وAutorize للتحقق من IDOR. اقرا: الفرق بين الطلب والرد، وهل التعديل اتقبل ولا السيرفر رفضه.",
            "sqlmap — إثبات حقن SQL. البداية الآمنة: sqlmap -u 'https://target/page?id=1' --batch --level 2 --risk 1 (كشف بس). لو ظهرت عبارة parameter appears to be injectable يبقى فيه حقن، و--dbs و--tables للاستكشاف. أما --dump و--os-shell فبيسحبوا بيانات أو ينفذوا أوامر، ودول بره أي فحص دفاعي وممنوعين تماماً في شغلنا.",
            "OWASP ZAP — بديل مفتوح المصدر لـ Burp. Spider وAJAX Spider للزحف، Passive Scan (آمن، بيقرا الردود بس)، Active Scan (بيبعت هجمات فعلية ومتشغلهوش غير على هدف مصرّح). بيشتغل من واجهة أو Docker/API (zap-cli) فالمناسب للأتمتة. اقرا التنبيهات بـ Risk وConfidence، ومعاها الـ evidence (الطلب والرد) قبل ما تصدق أي تنبيه.",
            "ffuf و gobuster — اكتشاف المسارات والأسماء المخفية. ffuf -w wordlist.txt -u https://target/FUZZ -mc 200,204,301,302,403 وفلترة الحجم بـ -fs. gobuster dir -u الرابط -w القائمة -x php,txt,bak. وكمان vhost fuzzing بـ -H 'Host: FUZZ.target'. اقرا: 200 = موجود، 301/302 = تحويل وغالباً مسار حقيقي، 403 = موجود بس ممنوع (مهم جداً)، 401 = محتاج تسجيل دخول. لو كل النتائج بنفس الحجم يبقى السيرفر بيرد صفحة واحدة = مفيش نتيجة.",
            "nuclei — فحص بكشوف جاهزة (templates) وسريع. nuclei -u https://target -severity critical,high -rl 50. كل نتيجة بتقولك template id وmatched-at ومرجع CVE. ميزته إنه محدّث باستمرار، وعيبه إنه بيعتمد على مطابقة بصمة، فلازم تتأكد يدوياً قبل ما تكتبه في تقرير.",
            "nikto — فحص سريع لأخطاء إعداد سيرفر الويب. nikto -h https://target -ssl. بيطلع ملفات مكشوفة، إصدارات قديمة، هيدرز ناقصة. صوته عالي (false positives) فكل نتيجة لازم تتأكد منها بطلب واحد.",
            "hydra — تخمين كلمات السر أونلاين (ssh, ftp, http-post-form). ده أخطر أداة في القائمة: بيقفل الحسابات، وبيتشاف على أي مراقبة، ومحتاج نطاق مكتوب صريح. لو اشتغل: -t 4 بمعدل بطيء، ومتستخدمهوش على حسابات حقيقية لناس. الأفضل منه في شغلنا: تقييم سياسة الباسورد وحد المحاولات بالسؤال والمراجعة، مش بالتخمين.",
            "Metasploit — منصة استغلال. المفيد منه في التقييم: auxiliary/scanner (portscan, http_version, ssh_version) وcheck على وحدة معينة (check مش exploit، يعني فحص بدون تنفيذ). أما exploit/run فبيفتح جلسة على الهدف = تعديل على نظام شغال، وممنوع في أي فحص دفاعي أو على إنتاج.",
            "Wireshark وtshark — تحليل الترافيك. Capture filter وقت التسجيل (host 10.0.0.5 and port 80)، وDisplay filter بعد كده (http.request, tls.handshake, dns). Follow TCP Stream يوريك المحادثة كاملة. tshark -r file.pcap -Y http.request للتحليل من سطر أوامر. الفايدة الأمنية: كشف بيانات سايرة بدون تشفير (باسورد HTTP/FTP/Telnet) وإصدارات TLS قديمة.",
            "القاعدة الحاكمة: المعرفة بالأدوات دي متاحة لأي حد يسأل، لكن التشغيل الفعلي على هدف بيتم لصاحب الخدمة بس وعلى هدف هو بيحدده. أي أداة بتسحب بيانات أو بتنفذ كود أو بتخمّن باسورد = بره نطاق أي فحص بنعمله.",
        ],
        "steps": [
            "ابدأ دايماً بأقل تدخل: بصمة ومعلومات عامة، بعدين فحص سلبي، وبعدين بس لو النطاق بيسمح: فحص نشط محدود بمعدل.",
        ],
        "sources": [("nmap book", "https://nmap.org/book/"),
                    ("PortSwigger Web Security Academy", "https://portswigger.net/web-security"),
                    ("OWASP ZAP", "https://www.zaproxy.org/docs/"),
                    ("nuclei templates", "https://github.com/projectdiscovery/nuclei-templates")],
    },
    {
        "id": "pentest_method",
        "title": "منهجية الاختبار المصرّح به وتقرير النتيجة (من النطاق لإعادة الاختبار)",
        "keys": ["منهجية", "pentest", "اختبار اختراق", "تقرير أمني", "تقرير اختبار", "cvss", "خطورة",
                 "إعادة اختبار", "retest", "scope", "نطاق العمل", "تصريح", "إذن مكتوب", "إثبات المشكلة"],
        "points": [
            "1) النطاق والتصريح: مين الهدف بالظبط (دومين/تطبيق)، إيه المسموح (فحص سلبي؟ نشط؟)، إيه الممنوع (حجب خدمة، سحب بيانات، تعديل)، ومين نقطة الاتصال ووقت النافذة. من غير ده مفيش اختبار.",
            "2) استطلاع: DNS، whois، شهادات SSL (crt.sh) لاكتشاف النطاقات الفرعية، بصمة التقنيات (هيدرز، أسماء الملفات، إصدارات)، وملفات robots.txt وsitemap.",
            "3) تعداد: المسارات والأسماء المخفية، النطاقات الفرعية، نقاط الـ API من ملفات الجافاسكريبت، وحسابات اختبار بصلاحيات مختلفة.",
            "4) تحليل: اربط كل ملاحظة بمخاطر معروفة (OWASP Top 10 / WSTG)، وحدد هل هي مشكلة حقيقية ولا إعداد مقصود.",
            "5) إثبات المشكلة: أقل دليل ممكن، طلب واحد ورد واحد يوضحوا المشكلة. ممنوع تسحب بيانات حقيقية أو تعرض ناس للخطر. سكرين شوت أو نسخة الطلب كافية.",
            "6) ترتيب الخطورة: CVSS 3.1 (AV/AC/PR/UI/S/C/I/A) مع تعديل حسب أثر الشغل الحقيقي. مثال: XSS مخزن على لوحة إدارة أخطر بكتير من نفس الثغرة على صفحة ثابتة.",
            "7) الإصلاح: خطوة محددة قابلة للتنفيذ، هيدر معين، إعداد سيرفر، تعديل كود، أو قاعدة WAF مؤقتة. مش كلام عام زي حسّن الأمان.",
            "8) إعادة الاختبار: نفس الطلب بعد الإصلاح، وقارن قبل/بعد. التقرير بيقفل لما إعادة الاختبار تنجح، مش لما الإصلاح يتقال إنه اتعمل.",
            "شكل التقرير لكل مشكلة: العنوان، الخطورة (CVSS وليه)، المكان (الرابط أو الپارامتر)، الدليل (طلب ورد مختصر)، الأثر على الشغل، الإصلاح خطوة بخطوة، نتيجة إعادة الاختبار. وفي الأول ملخص تنفيذي: كام مشكلة، كام خطيرة، وإيه أول 3 حاجات تتعمل.",
            "الأدوات مش هي التقرير: العميل بيدفع مقابل مشكلة مفهومة وإصلاح واضح، مش قائمة أوامر اتشغلت.",
        ],
        "steps": [
            "النطاق ثم استطلاع ثم تعداد ثم تحليل ثم إثبات ثم خطورة ثم إصلاح ثم إعادة اختبار. أي خطوة تتخطى، التقرير بيبقى ناقص.",
        ],
        "sources": [("PTES", "http://www.pentest-standard.org/"),
                    ("OWASP WSTG", "https://owasp.org/www-project-web-security-testing-guide/"),
                    ("CVSS v3.1", "https://www.first.org/cvss/v3-1/specification-document")],
    },
]

# كلمات بتقول إن السؤال أمني (بتستخدمها bot.py قبل ما تسأل القاعدة)
QUESTION_WORDS = [
    "أمن", "امن", "أمان", "امان", "سيكيوريتي", "security", "اختراق", "اتخترق", "ثغرة", "ثغرات", "vulnerab", "exploit",
    "استغلال", "حماية", "تأمين", "تامين", "hardening", "owasp", "xss", "sql injection", "حقن", "csrf", "ssrf",
    "هيدر", "header", "csp", "tls", "ssl", "شهادة", "تشفير", "encrypt", "باسورد", "password", "مصادقة",
    "auth", "mfa", "2fa", "session", "جلسة", "مفتاح", "مفاتيح", "api key", "secret", "أسرار", "اسرار", "token",
    "مخاطر", "risk", "احتمالية", "أثر", "حادث", "incident", "اخترقوا", "تسريب", "leak", "فدية", "ransomware",
    "لوج", "log", "مراقبة", "monitoring", "نسخ احتياطي", "backup", "سيرفر", "server", "ssh", "firewall",
    "جدار ناري", "waf", "ddos", "penetration", "pentest", "فحص أمني", "سكان", "malware", "فيروس",
    "phishing", "تصيد", "خصوصية", "gdpr", "تشفير البيانات", "صلاحيات", "permissions", "idor",
    "nmap", "burp", "sqlmap", "zap", "ffuf", "gobuster", "nuclei", "nikto", "hydra", "metasploit",
    "wireshark", "أدوات الاختراق", "منهجية", "cvss", "إعادة اختبار", "retest", "تقرير أمني",
]


# واجهة العقل (الراوتر بيستخدمها)
keys = QUESTION_WORDS
points = [t["title"] for t in TOPICS]
TITLE = "الأمن السيبراني"
READY = True


def is_question(text):
    t = (text or "").lower()
    if not t.strip() or len(t) < 8:
        return False
    if any(w in t for w in QUESTION_WORDS):
        return True
    # لو مفيش كلمة مفتاحية صريحة، نجرب مطابقة موضوع كامل
    return bool(topics_for(t, limit=1, min_score=4))


def score_topic(topic, text):
    t = (text or "").lower()
    s = 0
    for k in topic["keys"]:
        if k in t:
            s += 3 if len(k) > 4 else 2
    for p in topic["points"][:4]:
        for w in set(p.lower().split()):
            if len(w) > 5 and w in t:
                s += 1
    return s


def topics_for(text, limit=2, min_score=2):
    scored = [(score_topic(tp, text), i, tp) for i, tp in enumerate(TOPICS)]
    scored = [x for x in scored if x[0] >= min_score]
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [x[2] for x in scored[:limit]]


def render(topic, max_points=8):
    lines = ["### " + topic["title"]]
    for p in topic["points"][:max_points]:
        lines.append("- " + p)
    if topic.get("steps"):
        lines.append("المنهجية: " + " ".join(topic["steps"]))
    if topic.get("sources"):
        lines.append("المصادر: " + " ، ".join(n + " " + u for n, u in topic["sources"]))
    return "\n".join(lines)


def pick(text, max_chars=2200, limit=2):
    """نص مرجعي مختصر يتInject في الطلب. بيرجع "" لو السؤال مش أمني."""
    if not is_question(text):
        return ""
    tps = topics_for(text, limit=limit)
    if not tps:
        return ""
    out = []
    used = 0
    for tp in tps:
        block = render(tp)
        if used + len(block) > max_chars and out:
            break
        out.append(block)
        used += len(block)
    return "\n\n".join(out)[:max_chars]


def get(topic_id):
    for tp in TOPICS:
        if tp["id"] == topic_id:
            return tp
    return None


def listing():
    return "\n".join("- /kb " + tp["id"] + " — " + tp["title"] for tp in TOPICS)
