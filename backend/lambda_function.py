import json
import os
import sys

# allow importing matcher from bundled core/ or same dir
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "core"), "/opt/python"):
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    from matcher import Matcher, load_faqs
except ImportError:
    # fallback: load from /var/task
    sys.path.insert(0, "/var/task")
    from matcher import Matcher, load_faqs

_MATCHER = None


def get_matcher():
    global _MATCHER
    if _MATCHER is None:
        data_path = None
        for c in (os.path.join(HERE, "faq_data.json"),
                  "/var/task/faq_data.json",
                  os.path.join(os.getcwd(), "faq_data.json")):
            if os.path.exists(c):
                data_path = c
                break
        data = load_faqs(data_path)
        _MATCHER = Matcher(data)
    return _MATCHER


def _cors_headers():
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type,Authorization",
        "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        "Content-Type": "application/json",
    }


def lambda_handler(event, context):
    # Handle API Gateway HTTP API (v2) and REST API (v1) shapes
    method = (event.get("requestContext", {}).get("http", {}).get("method")
              or event.get("httpMethod")
              or "GET")
    path = (event.get("rawPath") or event.get("path") or "/")

    if method == "OPTIONS":
        return {"statusCode": 204, "headers": _cors_headers(), "body": ""}

    m = get_matcher()

    if path.endswith("/health") or path == "/":
        body = {"status": "ok", "bot": m.data.get("bot_name", "FAQ Assistant"),
                "faqs": len(m.faqs)}
        return {"statusCode": 200, "headers": _cors_headers(), "body": json.dumps(body)}

    if path.endswith("/topics"):
        return {"statusCode": 200, "headers": _cors_headers(),
                "body": json.dumps({"topics": m.topics()})}

    # chat endpoint
    raw = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        import base64
        raw = base64.b64decode(raw).decode("utf-8")
    try:
        payload = json.loads(raw) if raw else {}
    except Exception:
        payload = {}
    message = payload.get("message") or payload.get("q") or payload.get("text") or ""
    if not message and method == "GET":
        qs = event.get("queryStringParameters") or {}
        message = qs.get("q") or qs.get("message") or ""

    if not message.strip():
        resp = {"reply": m.greeting_reply, "suggestions": m._topic_list(),
                "matched_id": None, "score": 0, "type": "greeting"}
    else:
        resp = m.ask(message)

    return {"statusCode": 200, "headers": _cors_headers(), "body": json.dumps(resp)}