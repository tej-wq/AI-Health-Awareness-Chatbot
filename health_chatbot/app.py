"""Flask app: chat API, feedback, seasonal banner and admin dashboard."""
import uuid
from functools import wraps
from flask import Flask, request, jsonify, render_template, session, redirect, url_for

import config, db
from nlp_engine import HealthBot, new_state, SEASON_BY_MONTH
from translator import translate
import datetime

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
bot = HealthBot()


@app.route("/")
def index():
    return render_template("index.html", langs=config.SUPPORTED_LANGS)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    msg = (data.get("message") or "").strip()[:500]
    lang = data.get("lang", "en")
    if lang not in config.SUPPORTED_LANGS:
        lang = "en"
    if not msg:
        return jsonify({"error": "Empty message"}), 400

    session.setdefault("sid", uuid.uuid4().hex)
    state = session.get("state") or new_state()

    en_msg = msg if (lang == "en" or data.get("raw")) else translate(msg, lang, "en")
    res = bot.respond(en_msg, state)
    session["state"] = res["state"]

    reply = translate(res["reply"], "en", lang)
    quick = [{"label": translate(l, "en", lang), "value": v} for l, v in res["quick_replies"]]

    chat_id = db.query(
        "INSERT INTO chat_logs (session_id,user_message,lang,intent,disease,bot_response) VALUES (%s,%s,%s,%s,%s,%s)",
        (session["sid"], msg, lang, res["intent"], res["disease"], res["reply"]), commit=True)

    return jsonify({"reply": reply, "intent": res["intent"], "emergency": res["emergency"],
                    "quick_replies": quick, "chat_id": chat_id})


@app.route("/feedback", methods=["POST"])
def feedback():
    d = request.get_json(silent=True) or {}
    rating = 1 if d.get("rating") == 1 else -1
    if d.get("chat_id"):
        db.query("INSERT INTO feedback (chat_id,rating) VALUES (%s,%s)", (d["chat_id"], rating), commit=True)
    return jsonify({"ok": True})


@app.route("/season")
def season():
    s = SEASON_BY_MONTH[datetime.date.today().month]
    names = [d["name"] for d in bot.diseases.values() if d["season"] == s]
    return jsonify({"season": s, "diseases": names})


# ------------------------------------------------------------------ admin
def admin_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return f(*a, **k)
    return wrapper


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        if request.form.get("password") == config.ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin"))
        error = "Wrong password"
    return render_template("login.html", error=error)


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin():
    return render_template("admin.html")


@app.route("/admin/stats")
@admin_required
def admin_stats():
    q = db.query
    stats = {
        "total": q("SELECT COUNT(*) AS c FROM chat_logs")[0]["c"],
        "today": q("SELECT COUNT(*) AS c FROM chat_logs WHERE DATE(created_at)=CURRENT_DATE")[0]["c"],
        "intents": q("SELECT intent AS label, COUNT(*) AS c FROM chat_logs GROUP BY intent ORDER BY c DESC"),
        "diseases": q("SELECT disease AS label, COUNT(*) AS c FROM chat_logs WHERE disease IS NOT NULL "
                      "GROUP BY disease ORDER BY c DESC LIMIT 8"),
        "daily": q("SELECT DATE(created_at) AS label, COUNT(*) AS c FROM chat_logs GROUP BY DATE(created_at) "
                   "ORDER BY label DESC LIMIT 7"),
        "langs": q("SELECT lang AS label, COUNT(*) AS c FROM chat_logs GROUP BY lang"),
        "feedback": q("SELECT rating AS label, COUNT(*) AS c FROM feedback GROUP BY rating"),
        "unanswered": q("SELECT user_message, created_at FROM chat_logs WHERE intent='unanswered' ORDER BY id DESC LIMIT 10"),
    }
    for k in ("daily", "unanswered"):
        for row in stats[k]:
            for key, val in row.items():
                row[key] = str(val)
    stats["daily"].reverse()
    return jsonify(stats)


if __name__ == "__main__":
    app.run(debug=True)
