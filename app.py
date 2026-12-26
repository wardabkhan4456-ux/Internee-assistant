import os
import secrets
from datetime import datetime
from flask import Flask, jsonify, render_template, request
from admin import admin
from chatbot import answer, load_knowledge
from storage import LOCK, LOG, read_log, save

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
app.register_blueprint(admin)


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/faqs")
def faqs():
    return jsonify([{"category": e["category"], "question": e["question"]} for e in load_knowledge()])


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message or len(message) > 500:
        return jsonify(error="Type a question of 1 to 500 characters."), 400
    history = data.get("history")
    result = answer(message, history[-6:] if isinstance(history, list) else [])
    with LOCK:
        row = {"time": datetime.now().strftime("%d %b %H:%M"), "question": message, **result}
        save(LOG, (read_log() + [row])[-200:])
    return jsonify(result)


if __name__ == "__main__":
    app.run(port=5000)
