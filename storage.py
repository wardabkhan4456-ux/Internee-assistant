import json
from pathlib import Path
from threading import Lock

LOG = Path(__file__).with_name("history.json")
LOCK = Lock()


def read_log():
    return json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
