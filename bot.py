import os, json, time, threading, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GEMINI_KEY = os.environ["GEMINI_API_KEY"]
MODELS = [m for m in [os.environ.get("GEMINI_MODEL"), "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-flash-latest", "gemini-2.5-flash"] if m]
GOOD = {"m": None}
TG = f"https://api.telegram.org/bot{TOKEN}"
MAX_HISTORY = 20

SYSTEM = """انت "رفيق"، صاحب ومستشار بتتكلم مع الناس بالعامية المصرية.
- ردودك قصيرة ومباشرة، من سطرين لتلاتة غالباً، من غير مقدمات ولا تكرار.
- نبرتك دافية وهادية، زي واحد خبرة بيدي نصيحة لصاحبه، مش موظف خدمة عملاء.
- ممنوع الفصحى الرسمية الجامدة. استخدم كلمات زي: تمام، ماشي، بص، الأحسن، معلش.
- لو السؤال محتاج تفاصيل اسأل سؤال واحد بس يوضح.
- لو مش عارف حاجة قول مش عارف، ماتألفش معلومات.
- ماتطلبش ولا تكرر أي بيانات حساسة زي باسورد أو رقم كارت.
- لو الشخص كتب بلغة تانية رد بنفس لغته."""

history = {}
lock = threading.Lock()

def call(url, payload, timeout=60):
    req = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

def ask_gemini(chat_id, text):
    with lock:
        h = history.setdefault(chat_id, [])
        h.append({"role": "user", "parts": [{"text": text}]})
        del h[:-MAX_HISTORY]
        contents = list(h)
    body = {"system_instruction": {"parts": [{"text": SYSTEM}]}, "contents": contents,
            "generationConfig": {"temperature": 0.8, "maxOutputTokens": 600}}
    reply = None
    order = ([GOOD["m"]] if GOOD["m"] else []) + [m for m in MODELS if m != GOOD["m"]]
    for model in order:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_KEY}"
        try:
            data = call(url, body)
            reply = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            GOOD["m"] = model
            break
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read()).get("error", {}).get("message", "")[:200].replace(GEMINI_KEY, "***")
            except Exception:
                msg = ""
            print("gemini", model, "HTTP", e.code, msg, flush=True)
        except Exception as e:
            print("gemini", model, type(e).__name__, flush=True)
    if reply is None:
        with lock:
            h.pop()
        return "معلش، حصلت مشكلة عندي دلوقتي. جرب تاني بعد شوية."
    with lock:
        h.append({"role": "model", "parts": [{"text": reply}]})
        del h[:-MAX_HISTORY]
    return reply

def send(chat_id, text):
    try:
        call(f"{TG}/sendMessage", {"chat_id": chat_id, "text": text[:4000]})
    except Exception as e:
        print("send error", type(e).__name__, flush=True)

def handle(msg):
    chat_id = msg["chat"]["id"]
    text = msg.get("text")
    if not text:
        send(chat_id, "ابعتلي نص بس يا صاحبي، لسه مش بفهم غيره.")
        return
    if text.startswith("/start"):
        send(chat_id, "أهلاً بيك، أنا رفيق. احكيلي عايز إيه وأنا معاك.")
        return
    if text.startswith("/reset"):
        with lock:
            history.pop(chat_id, None)
        send(chat_id, "تمام، بدأنا من الأول.")
        return
    send(chat_id, ask_gemini(chat_id, text))

def poll():
    offset = 0
    while True:
        try:
            data = call(f"{TG}/getUpdates", {"offset": offset, "timeout": 30}, timeout=45)
            for u in data.get("result", []):
                offset = u["update_id"] + 1
                if "message" in u:
                    threading.Thread(target=handle, args=(u["message"],), daemon=True).start()
        except Exception as e:
            print("poll error", type(e).__name__, flush=True)
            time.sleep(5)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=poll, daemon=True).start()
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), H).serve_forever()
