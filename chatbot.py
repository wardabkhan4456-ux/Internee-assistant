import json
import logging
import os
import re
from difflib import SequenceMatcher
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
KB = Path(__file__).with_name("knowledge.json")
UNKNOWN = "I don't have confirmed information about that. Please contact Internee.pk support."
KEY = os.getenv("GEMINI_API_KEY")
client = None
if KEY:
    from google import genai
    client = genai.Client(api_key=KEY)

WORDS = {"kab": "when", "kaise": "how", "kese": "how", "jama": "submit", "milega": "get",
         "certi": "certificate"}
SKIP = set("a an the is do i to my how can of for what when get on in me and it about "
           "kru karu karun hai hy ka ki ko mein main task".split())


def load_knowledge():
    return json.loads(KB.read_text(encoding="utf-8"))


def words(text):
    found = (WORDS.get(w, w) for w in re.findall(r"[a-z0-9]+", text.lower()))
    return [w for w in found if w not in SKIP]


def score(query, entry):
    q = words(query)
    target = words(entry["question"] + " " + " ".join(entry.get("keywords", [])))
    hits = sum(any(SequenceMatcher(None, w, t).ratio() >= 0.8 for t in target) for w in q)
    return hits / len(q) if q else 0


def models():
    """The model from .env first, then other text Flash models your key can use."""
    if os.getenv("GEMINI_MODEL"):
        yield os.getenv("GEMINI_MODEL")
    bad = ("image", "tts", "live", "audio", "embed")
    names = [m.name.removeprefix("models/") for m in client.models.list()
             if "generateContent" in (m.supported_actions or ["generateContent"])]
    names = [n for n in names if "flash" in n and not any(b in n for b in bad)]
    yield from sorted(names, reverse=True)[:4]


def ask_gemini(message, history, knowledge):
    prompt = (
        "You are Internee.pk Assistant. Answer ONLY from KNOWLEDGE. Understand typos and "
        "Roman Urdu. If the question is in Roman Urdu, reply in Roman Urdu, not English. Use HISTORY for follow-up questions. "
        "Never invent policies, dates or links. If an entry has verified=false, say it needs "
        f"confirmation. You may draw direct conclusions from KNOWLEDGE (after 4 tasks means not before 4). If the answer cannot be concluded, say: {UNKNOWN} Plain text, short.\n"
        f"KNOWLEDGE: {json.dumps(knowledge)}\nHISTORY: {json.dumps(history)}\n"
        f"QUESTION: {message}")
    for name in models():
        try:
            text = client.models.generate_content(model=name, contents=prompt).text
            if text:
                os.environ["GEMINI_MODEL"] = name  # remember the one that works
                return text.strip()
        except Exception as error:
            logging.warning("%s failed: %s", name, error)
    return None


def answer(message, history):
    knowledge = load_knowledge()
    if client:
        try:
            text = ask_gemini(message, history, knowledge)
            if text:
                return {"answer": text, "source": "Gemini AI"}
        except Exception:
            logging.exception("Gemini unavailable")
    query = message
    best = max(knowledge, key=lambda e: score(query, e))
    previous = [h["text"] for h in history if isinstance(h, dict) and h.get("role") == "user"]
    if score(query, best) < 0.5 and previous and len(message.split()) <= 4:
        query = f"{previous[-1]} {message}"
        best = max(knowledge, key=lambda e: score(query, e))
    if score(query, best) < 0.5:
        return {"answer": UNKNOWN, "source": "Offline answer"}
    note = "" if best.get("verified") else " (Please confirm this with support.)"
    return {"answer": best["answer"] + note, "source": "Offline answer"}
