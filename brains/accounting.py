"""عقل المحاسبة والميزانيات — معرفة + حسابات فعلية ومخرجات Excel/PDF."""
TITLE = "محاسبة وميزانيات"
READY = True
keys = ["محاسبة", "ميزانية", "قيود", "دفتر", "ضريبة", "ضرائب", "فاتورة", "فواتير", "ربح", "خسارة",
        "ميزان مراجعة", "cash flow", "التدفق النقدي", "أصول", "التزامات", "قائمة الدخل", "تكلفة",
        "break even", "نقطة التعادل", "vat", "إهلاك", "استهلاك", "هامش", "مصروفات", "إيرادات"]
points = [
    "القيد المزدوج أساس كل حاجة: كل عملية لها طرفان متساويان (مدين = دائن).",
    "افصل الحساب البنكي عن الكاش، ومصاريف البيت عن مصاريف النشاط.",
    "الفاتورة لازم فيها: رقم تسلسلي، تاريخ، بيانات الطرفين، البنود، والضريبة بالنسبة السارية وقت الفاتورة.",
    "الاستحقاق مش الكاش: الإيراد يتسجل لما الخدمة تُقدَّم، والاتنين بيتقروا مع بعض.",
    "مؤشرات شهرية: هامش الربح الإجمالي، المصاريف الثابتة، نقطة التعادل، عمر الذمم المدينة.",
    "أدوات: /budget إيرادات= | تكلفة_مبيعات= | مصاريف= [| ضريبة=] — بتطلع قائمة دخل + Excel.",
    "ونقطة التعادل: /be ثابت= | سعر= | متغير=",
]
sources = []


def income_statement(revenue, cogs, opex, tax_rate=0.0):
    gross = revenue - cogs
    ebit = gross - opex
    tax = max(0.0, ebit) * (tax_rate / 100.0)
    net = ebit - tax
    return {"الإيرادات": round(revenue, 2), "تكلفة المبيعات": round(cogs, 2),
            "الربح الإجمالي": round(gross, 2),
            "هامش الربح الإجمالي %": round((gross / revenue * 100), 2) if revenue else 0.0,
            "المصاريف التشغيلية": round(opex, 2), "الربح التشغيلي": round(ebit, 2),
            "الضريبة": round(tax, 2), "صافي الربح": round(net, 2),
            "هامش صافي الربح %": round((net / revenue * 100), 2) if revenue else 0.0}


def break_even(fixed, price, var):
    margin = price - var
    if margin <= 0:
        return {"خطأ": "سعر البيع لازم يكون أكبر من التكلفة المتغيرة", "هامش المساهمة": round(margin, 2)}
    units = fixed / margin
    return {"هامش المساهمة للوحدة": round(margin, 2),
            "نقطة التعادل (وحدات)": int(units) + (1 if units % 1 else 0),
            "نقطة التعادل (إيراد)": round(units * price, 2),
            "عدد الوحدات بالضبط": round(units, 2)}


def balance_check(assets, liabilities, equity):
    diff = assets - (liabilities + equity)
    return {"الأصول": round(assets, 2), "الالتزامات + حقوق الملكية": round(liabilities + equity, 2),
            "الفرق": round(diff, 2), "متوازن": abs(diff) < 0.01}


def vat(amount, rate):
    v = amount * rate / 100.0
    return {"المبلغ قبل الضريبة": round(amount, 2), "نسبة الضريبة %": rate,
            "قيمة الضريبة": round(v, 2), "الإجمالي": round(amount + v, 2)}


def xlsx_spec(rows, title="قائمة الدخل"):
    return {"kind": "xlsx", "title": title, "blocks": [
        {"type": "heading", "text": title},
        {"type": "table", "columns": ["البند", "القيمة"], "rows": [[k, str(v)] for k, v in rows.items()]}]}


def pdf_spec(rows, title="قائمة الدخل"):
    return {"kind": "pdf", "title": title, "blocks": [
        {"type": "table", "columns": ["البند", "القيمة"], "rows": [[k, str(v)] for k, v in rows.items()]},
        {"type": "para", "text": "الأرقام محسوبة من المدخلات اللي اتبعتت، وراجعها مع مستنداتك قبل أي استخدام رسمي."}]}


def pick(text):
    t = (text or "").lower()
    if not any(k in t for k in keys):
        return ""
    return "### " + TITLE + "\n" + "\n".join("- " + p for p in points)
