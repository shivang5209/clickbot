"""Local dev server: runs the FAQ chatbot on your laptop (http://localhost:5000)."""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CORE = os.path.join(ROOT, "core")
if CORE not in sys.path:
    sys.path.insert(0, CORE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from flask import Flask, request, jsonify, send_from_directory
from matcher import Matcher, load_faqs

app = Flask(__name__, static_folder=os.path.join(ROOT, "frontend"), static_url_path="")

DATA_PATH = os.path.join(ROOT, "faq_data.json")
matcher = Matcher(load_faqs(DATA_PATH))


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/<path:path>")
def static_files(path):
    full = os.path.join(app.static_folder, path)
    if os.path.isfile(full):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/chat", methods=["POST", "GET", "OPTIONS"])
def chat():
    if request.method == "OPTIONS":
        return ("", 204)
    if request.method == "GET":
        msg = request.args.get("q") or request.args.get("message") or ""
    else:
        data = request.get_json(silent=True) or {}
        msg = data.get("message") or data.get("q") or data.get("text") or ""
    if not msg.strip():
        resp = {"reply": matcher.greeting_reply, "suggestions": matcher._topic_list(),
                "matched_id": None, "score": 0, "type": "greeting"}
    else:
        resp = matcher.ask(msg)
    return jsonify(resp)


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "bot": matcher.data.get("bot_name"), "faqs": len(matcher.faqs)})


@app.route("/api/topics")
def topics():
    return jsonify({"topics": matcher.topics()})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"FAQ chatbot running at http://localhost:{port}")
    print("Press Ctrl+C to stop.")
    app.run(host="0.0.0.0", port=port, debug=True)