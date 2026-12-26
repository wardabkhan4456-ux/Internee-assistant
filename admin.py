import hmac
import os
import secrets
import time
from collections import Counter
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from chatbot import KB, load_knowledge
from storage import LOCK, read_log, save

admin = Blueprint("admin", __name__, url_prefix="/admin")


def same(sent, name):
    real = os.getenv(name, "")
    return bool(real) and hmac.compare_digest(sent.encode(), real.encode())


@admin.before_request
def guard():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
        abort(400)
    if request.endpoint != "admin.login" and not session.get("admin"):
        return redirect(url_for("admin.login"))


@admin.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user_ok = same(request.form.get("username", "").strip(), "ADMIN_USERNAME")
        pass_ok = same(request.form.get("password", ""), "ADMIN_PASSWORD")
        if user_ok and pass_ok:
            session["admin"] = True
            return redirect(url_for("admin.dashboard"))
        time.sleep(1)
        flash("Wrong username or password. Check your .env file.")
    return render_template("admin/login.html")


@admin.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("admin.login"))


@admin.get("/")
def dashboard():
    chats = read_log()
    days = Counter(c["time"][:6] for c in chats)
    ai = sum(c["source"] == "Gemini AI" for c in chats)
    return render_template("admin/dashboard.html", total=len(chats), ai=ai,
                           offline=len(chats) - ai, entries=len(load_knowledge()),
                           days=list(days.items())[-7:], peak=max(days.values(), default=1),
                           top=Counter(c["question"] for c in chats).most_common(5))


@admin.get("/chats")
def chats():
    return render_template("admin/chats.html", chats=read_log()[::-1])


@admin.route("/answers", methods=["GET", "POST"])
def answers():
    if request.method == "POST":
        with LOCK:
            items = load_knowledge()
            old = request.form.get("old", "")
            if "delete" in request.form:
                if len(items) > 1:
                    save(KB, [e for e in items if e["question"] != old])
                    flash("Answer deleted.")
                else:
                    flash("Keep at least one answer.")
            else:
                question = request.form.get("question", "").strip()
                text = request.form.get("answer", "").strip()
                category = request.form.get("category")
                if question and text and category in ("tasks", "policies"):
                    keep = [e for e in items if e["question"] not in (old, question)]
                    words = next((e.get("keywords", []) for e in items if e["question"] == old), [])
                    keep.append({"category": category, "question": question, "answer": text,
                                 "keywords": words, "verified": "verified" in request.form})
                    save(KB, keep)
                    flash("Answer saved.")
                else:
                    flash("Fill in the question and answer.")
        return redirect(url_for("admin.answers"))
    items = load_knowledge()
    edit = next((e for e in items if e["question"] == request.args.get("edit")), {})
    return render_template("admin/answers.html", items=items, edit=edit)
