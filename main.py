import os, itertools, string, tempfile, threading
from flask import Flask
import telebot, pyzipper

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
PORT = int(os.environ.get("PORT", "10000"))
app = Flask(__name__)
bot = telebot.TeleBot(BOT_TOKEN) if BOT_TOKEN else None

state = {}

def charset_of(mode):
    if mode == "num": return string.digits
    if mode == "letters": return string.ascii_letters
    if mode == "alnum": return string.ascii_letters + string.digits
    return string.ascii_letters + string.digits + string.punctuation

def crack(zip_path, L, mode):
    chars = charset_of(mode)
    try:
        with pyzipper.AESZipFile(zip_path, 'r') as zf:
            first = zf.namelist()[0]
            for i, t in enumerate(itertools.product(chars, repeat=L)):
                pw = "".join(t)
                try:
                    zf.setpassword(pw.encode())
                    zf.read(first)
                    return pw
                except Exception:
                    pass
    except Exception:
        return None
    return None

@bot.message_handler(commands=['start'])
def s(m):
    bot.reply_to(m, "ارسل ملف ZIP مشفر. بعدها اكتب طول الباسورد ونوع المحارف:\nمثال: 4 all  •  6 num  •  3 letters")

@bot.message_handler(content_types=['document'])
def d(m):
    fn = m.document.file_name or "f.zip"
    if not fn.lower().endswith(".zip"):
        bot.reply_to(m, "لازم .zip"); return
    fi = bot.get_file(m.document.file_id)
    path = os.path.join(tempfile.gettempdir(), f"{m.chat.id}_{fn}")
    with open(path, "wb") as f: f.write(bot.download_file(fi.file_path))
    state[m.chat.id] = path
    bot.reply_to(m, "وصل. اكتب: 4 all")

@bot.message_handler(func=lambda m: True)
def t(m):
    path = state.get(m.chat.id)
    if not path: bot.reply_to(m, "ارسل ZIP أولاً."); return
    p = (m.text or "").split()
    if not p or not p[0].isdigit():
        bot.reply_to(m, "الصيغة: 4 all"); return
    L = int(p[0]); mode = p[1] if len(p) > 1 else "all"
    bot.reply_to(m, f"بديت: طول {L} — {mode}")
    def run():
        pw = crack(path, L, mode)
        bot.send_message(m.chat.id, f"الباسورد: `{pw}`" if pw else "ما لقيت.")
    threading.Thread(target=run, daemon=True).start()

@app.route("/")
def home(): return "ok"

def run_bot():
    bot.infinity_polling(timeout=20)

if __name__ == "__main__":
    if bot: threading.Thread(target=run_bot, daemon=True).start()
    app.run(host="0.0.0.0", port=PORT)
