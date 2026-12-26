# Internee.pk Assistant
Mobile-first GenAI chatbot: Flask, HTML, CSS, vanilla JavaScript and Google Gemini.

## Run (Windows, VS Code terminal)
    python -m venv venv
    venv\Scripts\python -m pip install -r requirements.txt
    venv\Scripts\python app.py
Put your key in `.env` first. Leave GEMINI_MODEL empty to pick a Flash model automatically.
Open http://127.0.0.1:5000

## How generative AI is used
The question, recent chat and `knowledge.json` go to Gemini, which handles typos, Roman Urdu
and follow-ups. If Gemini fails, a simple offline matcher answers. Each reply shows its source.

## Test
certificate kab milega / task submitt kaise karun / What is the stipend? (must not be invented)

## Deploy
On a host such as Render: build `pip install -r requirements.txt`, start `gunicorn app:app`,
and add GEMINI_API_KEY as an environment variable. Free services may sleep when idle.

## Knowledge base
Edit `knowledge.json`. `category` is `tasks` or `policies`. Replace EXAMPLE entries and set
`verified` to true only after checking with official information.

## Admin
Set ADMIN_USERNAME, ADMIN_PASSWORD (your own) and SECRET_KEY (any long random text) in `.env`,
restart, and open http://127.0.0.1:5000/admin.
Chats are stored in `history.json`, so users should not type personal details.
Free hosts may reset admin edits and history on restart.
