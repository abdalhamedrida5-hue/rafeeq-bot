"""صفحة الهبوط على نمط ZayaBot — معاينة على مسار /demo، مش بديل للصفحة الحالية.

GET /demo  → الصفحة
POST /demo → تسجيل طلب عرض تجريبي في demo_leads + تنبيه المالك على تليجرام
"""
import html as _html
import re as _re


def _page(inner):
    return ("<!doctype html><html lang=\"ar\" dir=\"rtl\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>رفيق — عرض تجريبي</title>"
            "<link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">"
            "<link rel=\"preconnect\" href=\"https://fonts.gstatic.com\" crossorigin>"
            "<link rel=\"stylesheet\" href=\"https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800;900&family=IBM+Plex+Sans+Arabic:wght@300;400;500;600;700&display=swap\">"
            "</head><body style=\"margin:0\">"
            + inner + "</body></html>")


BODY = r"""<div id="zf" dir="rtl">
<style>
@import url("https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800;900&family=Cairo:wght@400;500;600;700;800;900&family=IBM+Plex+Sans+Arabic:wght@300;400;500;600;700&display=swap");
#zf{--pur:#b23a0b;--pur2:#d1460b;--grn:#2fbf8f;--ink:#1c1a2e;--mut:#6b6880;--bg:#fff;font-family:"Cairo","IBM Plex Sans Arabic","Segoe UI",Tahoma,Arial,sans-serif;color:var(--ink);background:var(--bg);margin:0;padding:0;font-size:17px;line-height:1.75;-webkit-font-smoothing:antialiased}
#zf *{box-sizing:border-box}
#zf .hero{position:relative;background:linear-gradient(160deg,#9E3309 0%,#b23a0b 45%,#c2440c 100%);color:#fff;padding:22px 18px 26px;overflow:hidden}
#zf .hero:before,#zf .hero:after{content:"";position:absolute;border-radius:50%;background:rgba(255,255,255,.06)}
#zf .hero:before{width:420px;height:420px;left:-140px;top:-120px}
#zf .hero:after{width:300px;height:300px;right:-90px;bottom:-140px}
#zf .brand{display:flex;align-items:center;justify-content:space-between;position:relative;z-index:2;margin-bottom:18px}
#zf .logo{display:flex;align-items:center;gap:10px;font-weight:800;font-size:19px;letter-spacing:.2px}
#zf .logo i{display:inline-flex;width:34px;height:34px;border-radius:11px;background:rgba(255,255,255,.16);align-items:center;justify-content:center;font-style:normal;font-size:17px}
#zf .pill{border:1px solid rgba(255,255,255,.5);border-radius:999px;padding:6px 14px;font-size:13px;opacity:.95;font-weight:400}
#zf .stage{position:relative;z-index:2;display:grid;grid-template-columns:1fr;gap:18px}
#zf .eyebrow{font-size:15px;opacity:.95;margin:0 0 12px;font-weight:600;letter-spacing:.2px}
#zf h1{font-size:30px;line-height:1.32;margin:0 0 16px;font-weight:900;letter-spacing:-.3px;text-wrap:balance}
#zf h1 em{font-style:normal;color:#FFD79A;display:block;font-weight:900;margin-top:2px}
#zf .sub{font-size:16.5px;line-height:1.85;opacity:.97;margin:0 0 24px;font-weight:600}
#zf .stats{display:flex;flex-direction:column;gap:14px;margin:0 0 24px}
#zf .stat{display:flex;align-items:center;gap:12px;font-size:16px;line-height:1.7;font-weight:500}
#zf .stat b{color:#FFE1C2;font-size:20px;min-width:62px;direction:rtl;unicode-bidi:isolate;white-space:nowrap;font-weight:800}
#zf .stat span{opacity:.94;font-weight:500}
#zf .chips{display:flex;flex-wrap:wrap;gap:10px;margin-top:10px}
#zf .chip{border:1px solid rgba(255,255,255,.38);border-radius:999px;padding:8px 14px;font-size:14px;background:rgba(255,255,255,.07);font-weight:600;line-height:1.6}
#zf .phone{position:relative;margin:0 auto;width:280px;max-width:88vw}
#zf .phone .glass{background:#f4f2ff;border-radius:26px;padding:10px 8px 8px;box-shadow:0 24px 60px rgba(20,10,80,.38);border:7px solid #241f4d}
#zf .topbar{display:flex;align-items:center;gap:8px;background:var(--pur);color:#fff;border-radius:16px 16px 6px 6px;padding:8px 10px;font-size:12px}
#zf .topbar .av{width:26px;height:26px;border-radius:50%;background:rgba(255,255,255,.22);display:flex;align-items:center;justify-content:center;font-size:12px}
#zf .topbar .on{font-size:10px;opacity:.9;display:block}
#zf .msgs{background:#FFF3E9;padding:10px 8px;min-height:210px;display:flex;flex-direction:column;gap:7px}
#zf .bub{max-width:82%;background:#fff;border-radius:12px 12px 12px 4px;padding:9px 11px;font-size:12px;line-height:1.75;color:#2b2745;box-shadow:0 1px 2px rgba(30,20,80,.07);font-weight:400}
#zf .bub.me{align-self:flex-start;background:#FBDCC4;border-radius:12px 12px 4px 12px}
#zf .card-b{border-radius:12px;overflow:hidden;background:#fff;box-shadow:0 2px 8px rgba(30,20,80,.1);font-size:10.5px}
#zf .card-b .hd{background:linear-gradient(90deg,#b23a0b,#d1460b);height:34px;display:flex;align-items:center;justify-content:center;color:#fff;font-size:10px}
#zf .card-b .bd{padding:8px 9px}
#zf .card-b .cta{display:block;background:var(--grn);color:#fff;text-align:center;border-radius:8px;padding:8px;margin-top:8px;font-size:11px;font-weight:600}
#zf .voice{display:flex;align-items:center;gap:7px;background:#FBE3D0;border-radius:12px;padding:7px 9px;font-size:10px;color:#7a3a12}
#zf .wave{display:flex;align-items:flex-end;gap:2px;height:14px}
#zf .wave i{display:block;width:2px;background:#b23a0b;border-radius:2px}
#zf .typing{display:flex;gap:4px;background:#fff;border-radius:12px;padding:7px 9px;width:44px}
#zf .typing i{width:6px;height:6px;border-radius:50%;background:#e8bfa5}
#zf .mic{position:absolute;left:-14px;bottom:26px;width:54px;height:54px;border-radius:50%;background:linear-gradient(150deg,#b23a0b,#d1460b);display:flex;align-items:center;justify-content:center;color:#fff;box-shadow:0 10px 24px rgba(150,60,10,.4);font-size:22px;border:3px solid rgba(255,255,255,.5)}
#zf .cta-bar{position:sticky;bottom:0;background:#fff;border-top:1px solid #eceaf6;padding:12px 16px;display:flex;align-items:center;gap:14px;justify-content:space-between;z-index:5}
#zf .cta-bar .powered{font-size:12px;color:var(--mut);font-weight:400}
#zf .btn-g{background:var(--grn);color:#fff;border:0;border-radius:12px;padding:14px 24px;font-size:16px;font-weight:800;cursor:pointer;box-shadow:0 8px 20px rgba(47,191,143,.3);font-family:inherit}
#zf .formwrap{background:#FFF8F2;padding:26px 16px 34px}
#zf .form{max-width:620px;margin:0 auto;background:#fff;border:1px solid #f2ddcd;border-radius:16px;padding:20px 16px;box-shadow:0 12px 30px rgba(40,25,120,.07)}
#zf .form h2{font-size:23px;margin:0 0 8px;letter-spacing:-.2px;font-weight:800;line-height:1.4}
#zf .form h2 em{font-style:normal;color:#b23a0b}
#zf .form p.hint{margin:0 0 22px;color:var(--mut);font-size:15px;line-height:1.7;font-weight:500}
#zf .row{display:grid;grid-template-columns:1fr;gap:12px;margin-bottom:12px}
#zf .field{display:flex;align-items:center;gap:10px;border:1px solid #f0d8c8;border-radius:12px;padding:14px 14px;background:#fff}
#zf .field span{color:#a49fc4;font-size:15px;width:18px;text-align:center}
#zf .field input,#zf .field select{border:0;outline:0;font:inherit;font-size:16px;width:100%;background:transparent;color:var(--ink);font-weight:500;line-height:1.6}
#zf .field input::placeholder{color:#a9a4c2}
#zf .req{color:var(--grn)}
#zf .submit{width:100%;margin-top:10px;background:#fff;border:2px solid var(--grn);color:#1f9c76;border-radius:12px;padding:15px;font-size:16px;font-weight:800;cursor:pointer;letter-spacing:.2px;font-family:inherit}
#zf .foot{padding:22px 16px 30px;text-align:center;color:var(--mut);font-size:13px;line-height:1.9;font-weight:400}
#zf .foot a{color:#b23a0b;text-decoration:none}
@media(min-width:900px){
  #zf .hero{padding:30px 54px 46px}
  #zf .stage{grid-template-columns:1.05fr .95fr;align-items:center;gap:36px}
  #zf h1{font-size:46px;line-height:1.24;letter-spacing:-.6px}
  #zf .sub{font-size:18px;max-width:560px;line-height:1.85;font-weight:600}
  #zf .phone{width:330px}
  #zf .stats{flex-direction:row;gap:26px;margin:0 0 22px}
  #zf .stat{flex-direction:column;align-items:flex-start;gap:2px;font-size:14px}
  #zf .row.two{grid-template-columns:1fr 1fr}
  #zf .form{padding:28px}
  #zf .form h2{font-size:26px}
}
</style>

<div class="hero">
  <div class="brand">
    <div class="logo"><i>ر</i> رفيق</div>
    <div class="pill">عرض تجريبي مجاني</div>
  </div>
  <div class="stage">
    <div>
      <p class="eyebrow">شات بوت عربي لشغلك</p>
      <h1>متخسرش شغل تاني<em>الساعة ٣ بالليل.</em></h1>
      <p class="sub">رفيق بيرد على عملائك على واتساب وانستجرام وماسنجر وشات موقعك، بالعربي، ٢٤ ساعة — بأسعارك ومواعيدك هو، ومن غير ما تسيب شغلك.</p>
      <div class="stats">
        <div class="stat"><b>١ ث</b><span>رد على كل رسالة عميل</span></div>
        <div class="stat"><b>+٣٠</b><span>لهجة ولغة، والعربي ببلاش</span></div>
        <div class="stat"><b>٤٨ س</b><span>ونبدأ — من غير مرمّجين</span></div>
      </div>
      <div class="chips">
        <span class="chip">واتساب</span><span class="chip">انستجرام</span><span class="chip">ماسنجر</span>
        <span class="chip">شات الموقع</span><span class="chip">🎙 صوت</span>
      </div>
    </div>
    <div class="phone">
      <div class="glass">
        <div class="topbar"><div class="av">ر</div><div>نشاطك<span class="on">متصل الآن</span></div></div>
        <div class="msgs">
          <div class="bub me">عندكم غرفة فاضية بكرة؟</div>
          <div class="bub">أكيد، عندنا غرفة بسرير كبير بـ٦٥٠ جنيه، وفطار الصبح.</div>
          <div class="card-b"><div class="hd">تفاصيل الحجز</div><div class="bd">غرفة ديلوكس — سرير كبير<br>الإجمالي ٦٥٠ جنيه<a class="cta">أكد الحجز</a></div></div>
          <div class="voice"><span>▶</span><span class="wave"><i style="height:5px"></i><i style="height:9px"></i><i style="height:13px"></i><i style="height:8px"></i><i style="height:11px"></i><i style="height:6px"></i><i style="height:12px"></i><i style="height:7px"></i></span> ٠:٠٤</div>
          <div class="typing"><i></i><i></i><i></i></div>
        </div>
      </div>
      <div class="mic">🎙</div>
    </div>
  </div>
</div>

<div class="cta-bar">
  <button class="btn-g" onclick="document.getElementById('demo-form').scrollIntoView({behavior:'smooth'})">احجز عرضًا تجريبيًا مجانًا</button>
  <span class="powered">Powered by Rafeeq</span>
</div>

<div class="formwrap" id="demo-form">
  <form class="form" method="POST" action="/demo">
    <h2>اطلب <em>عرضك التجريبي</em></h2>
    <p class="hint">خمس حقول وبس، وهنكلمك في نفس اليوم.</p>
    <div class="row">
      <label class="field"><span>👤</span><input name="name" placeholder="الاسم بالكامل *" required></label>
    </div>
    <div class="row">
      <label class="field"><span>✉</span><input name="email" type="email" placeholder="إيميل الشغل *" required></label>
    </div>
    <div class="row two">
      <label class="field"><span>📞</span><input name="phone" placeholder="رقم التليفون *" required></label>
      <label class="field"><span>💼</span><input name="role" placeholder="دورك في النشاط *" required></label>
    </div>
    <div class="row two">
      <label class="field"><span>🏢</span><input name="business" placeholder="اسم النشاط *" required></label>
      <label class="field"><span>🧾</span><input name="size" placeholder="عدد الأقسام أو الموظفين *" required></label>
    </div>
    <button class="submit" type="submit">ابدأ دلوقتي ←</button>
  </form>
</div>

<div class="foot">رفيق · مساعد رقمي للأعمال · من تطوير Abdalhmed Rida<br><a href="/privacy">الخصوصية</a> · <a href="/terms">الشروط</a></div>
</div>
"""


def render(tok=None, ok=False):
    """الصفحة كاملة. لو ok=True بنعرض رسالة شكر مكان الفورم."""
    inner = BODY
    if ok:
        inner = _re.sub(r'<form class="form".*?</form>',
                        '<div class="form" style="text-align:center"><h2>وصلنا طلبك <em>يا فندم</em></h2>'
                        '<p class="hint">هنكلمك على نفس الرقم في نفس اليوم إن شاء الله.</p>'
                        '<p style="margin:16px 0 0"><a class="submit" style="display:inline-block;text-decoration:none;padding:12px 22px" href="/">رجوع للصفحة</a></p></div>',
                        inner, flags=_re.S)
    return _page(inner)


_FIELDS = (("name", "الاسم"), ("email", "الإيميل"), ("phone", "التليفون"),
           ("role", "الدور"), ("business", "اسم النشاط"), ("size", "عدد الأقسام/الموظفين"))


def save(form, db_q=None, notify=None):
    """يحفظ الطلب في demo_leads ويبعت تنبيه للمالك. بيرجع True لو اتحفظ."""
    data = {k: str((form or {}).get(k) or "").strip()[:200] for k, _ in _FIELDS}
    if not data.get("name") or not (data.get("phone") or data.get("email")):
        return False
    saved = False
    if db_q is not None:
        try:
            db_q("CREATE TABLE IF NOT EXISTS demo_leads (id BIGSERIAL PRIMARY KEY, name TEXT, email TEXT, "
                 "phone TEXT, role TEXT, business TEXT, size TEXT, created_at TIMESTAMPTZ DEFAULT NOW())", ())
            db_q("INSERT INTO demo_leads (name,email,phone,role,business,size) VALUES (%s,%s,%s,%s,%s,%s)",
                 (data["name"], data["email"], data["phone"], data["role"], data["business"], data["size"]))
            saved = True
        except Exception as e:
            print("demo lead save error", type(e).__name__, str(e)[:120], flush=True)
    if notify is not None:
        try:
            lines = ["🆕 طلب عرض تجريبي من صفحة رفيق:"]
            for k, label in _FIELDS:
                if data.get(k):
                    lines.append("• " + label + ": " + data[k])
            notify("\n".join(lines))
        except Exception as e:
            print("demo notify error", type(e).__name__, str(e)[:120], flush=True)
    return saved


def clean(form):
    return {k: _html.escape(str((form or {}).get(k) or "")[:200]) for k, _ in _FIELDS}
