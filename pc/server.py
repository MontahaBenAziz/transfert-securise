import os
import time
import hmac
from flask import Flask, request, jsonify, send_file

from encryption import load_key, api_token, BASE_DIR
from receiver import process_received_packet

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

INBOX = os.path.join(BASE_DIR, "inbox")
OUTBOX = os.path.join(BASE_DIR, "outbox")
os.makedirs(INBOX, exist_ok=True)
os.makedirs(OUTBOX, exist_ok=True)

TOKEN = api_token(load_key())


@app.before_request
def check_token():
    if request.path == "/ping":
        return None
    received = request.headers.get("X-Token", "")
    if not hmac.compare_digest(received.encode(), TOKEN.encode()):
        return "interdit", 403


@app.get("/ping")
def ping():
    return "ok"


@app.post("/upload")
def upload():
    try:
        filename, data = process_received_packet(request.get_data())
        clean = os.path.basename(filename.replace("\\", "/"))
        saved = f"{int(time.time())}_{clean}"
        with open(os.path.join(INBOX, saved), "wb") as f:
            f.write(data)
        print("Reçu et vérifié :", saved)
        return jsonify(ok=True, name=saved)
    except Exception as e:
        print("Rejeté :", e)
        return jsonify(ok=False, error=str(e)), 400


@app.get("/outbox")
def list_outbox():
    return jsonify(sorted(os.listdir(OUTBOX)))


@app.get("/download/<name>")
def download(name):
    path = os.path.join(OUTBOX, os.path.basename(name))
    if not os.path.exists(path):
        return "introuvable", 404
    return send_file(path, mimetype="application/octet-stream")


@app.post("/done/<name>")
def done(name):
    path = os.path.join(OUTBOX, os.path.basename(name))
    if os.path.exists(path):
        os.remove(path)
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))