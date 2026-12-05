"""Rule-based FAQ matcher. No LLM, no external deps (stdlib only)."""
import json
import re
import os
from difflib import SequenceMatcher

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "i", "you", "he", "she", "it", "we", "they", "me", "him", "her", "us",
    "them", "my", "your", "his", "its", "our", "their", "this", "that",
    "these", "those", "what", "which", "who", "whom", "whose", "when",
    "where", "why", "how", "do", "does", "did", "can", "could", "will",
    "would", "shall", "should", "may", "might", "must", "to", "of", "in",
    "on", "at", "by", "for", "with", "about", "as", "into", "through",
    "from", "up", "down", "out", "off", "over", "under", "again", "then",
    "once", "here", "there", "all", "any", "both", "each", "few", "more",
    "most", "other", "some", "such", "no", "nor", "not", "only", "own",
    "same", "so", "than", "too", "very", "just", "and", "or", "but", "if",
    "because", "while", "although", "please", "tell", "me", "give", "want",
    "know", "need", "get", "like", "hi", "hello", "hey", "thanks", "thank",
}

GREETINGS = {"hi", "hello", "hey", "hola", "namaste", "good", "morning",
             "afternoon", "evening", "yo"}
THANKS = {"thanks", "thank", "thx", "ty", "appreciate"}


def normalize(text):
    text = (text or "").lower().strip()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text):
    norm = normalize(text)
    return [w for w in norm.split() if w and w not in STOPWORDS]


def load_faqs(path=None):
    if path is None:
        # search common locations
        candidates = [
            os.path.join(os.path.dirname(__file__), "..", "faq_data.json"),
            os.path.join(os.getcwd(), "faq_data.json"),
            "/var/task/faq_data.json",
        ]
        for c in candidates:
            if os.path.exists(c):
                path = c
                break
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # normalize entries
    for e in data.get("faqs", []):
        e.setdefault("keywords", [])
        e.setdefault("patterns", [])
        e.setdefault("synonyms", {})
        e["_kw_set"] = set(k.lower() for k in e["keywords"])
        e["_tokens"] = set(tokenize(e.get("question", "")))
    return data


class Matcher:
    def __init__(self, data):
        self.data = data
        self.faqs = data.get("faqs", [])
        self.fallback = data.get("fallback", "I'm not sure about that. Try asking differently, or pick a topic below.")
        self.greeting_reply = data.get("greeting", "Hi! 👋 I'm the FAQ assistant. Ask me anything, or tap a topic below.")
        self.thanks_reply = data.get("thanks", "You're welcome! 😊 Anything else I can help with?")
        self.help_reply = data.get("help", "Here are topics I can help with:")
        # build idf-ish weights
        self._doc_freq = {}
        n = len(self.faqs)
        for e in self.faqs:
            for w in e["_kw_set"] | e["_tokens"]:
                self._doc_freq[w] = self._doc_freq.get(w, 0) + 1
        self._idf = {w: (n / (1 + df)) for w, df in self._doc_freq.items()}

    def _expand_synonyms(self, tokens):
        out = list(tokens)
        for e in self.faqs:
            syn = e.get("synonyms", {})
            for t in tokens:
                if t in syn:
                    out.extend(syn[t] if isinstance(syn[t], list) else [syn[t]])
        return out

    def _score(self, query, entry):
        qnorm = normalize(query)
        qtokens = tokenize(query)
        qtokens_exp = self._expand_synonyms(qtokens)
        qset = set(qtokens_exp)

        score = 0.0
        matched = []

        # 1. exact normalized question match
        if qnorm and qnorm == normalize(entry.get("question", "")):
            score += 100
            matched.append("exact")

        # 2. regex patterns
        for pat in entry.get("patterns", []):
            try:
                if re.search(pat, query, re.IGNORECASE):
                    score += 80
                    matched.append("pattern")
                    break
            except re.error:
                pass

        # 3. keyword overlap with idf weights
        kw = entry["_kw_set"]
        hits = qset & kw
        for w in hits:
            score += 5 + (self._idf.get(w, 1.0))
            matched.append(f"kw:{w}")

        # also match question tokens
        qt = entry["_tokens"]
        qhits = qset & qt
        for w in qhits:
            score += 3 + (self._idf.get(w, 1.0) * 0.5)
            matched.append(f"qt:{w}")

        # 4. substring phrase match in answer/question
        qstr = qnorm
        if qstr and len(qstr) > 4:
            if qstr in normalize(entry.get("question", "")):
                score += 25
            if qstr in normalize(entry.get("answer", "")):
                score += 10

        # 5. fuzzy similarity between full query and canonical question
        sim = SequenceMatcher(None, qnorm, normalize(entry.get("question", ""))).ratio()
        if sim >= 0.6:
            score += sim * 30

        # 6. category boost if query mentions category
        cat = entry.get("category", "")
        if cat and normalize(cat) in qnorm:
            score += 15

        return score, matched

    def ask(self, query):
        qnorm = normalize(query)
        qtokens = tokenize(query)
        raw_tokens = qnorm.split()

        # greetings
        rset = set(raw_tokens)
        if raw_tokens and (rset <= GREETINGS or (bool(rset & GREETINGS) and len(raw_tokens) <= 2 and not (rset - GREETINGS))):
            return {"reply": self.greeting_reply, "suggestions": self._topic_list(),
                    "matched_id": None, "score": 0, "type": "greeting"}

        # thanks
        if raw_tokens and (rset & THANKS) and len(raw_tokens) <= 3:
            return {"reply": self.thanks_reply, "suggestions": self._topic_list(),
                    "matched_id": None, "score": 0, "type": "thanks"}

        # help / topics
        if qnorm in ("help", "topics", "menu", "options", "what can you do", "commands"):
            return {"reply": self.help_reply, "suggestions": self._topic_list(),
                    "matched_id": None, "score": 0, "type": "help"}

        # score all
        scored = []
        for e in self.faqs:
            s, m = self._score(query, e)
            scored.append((s, e, m))
        scored.sort(key=lambda x: x[0], reverse=True)

        best_score, best_entry, best_matched = scored[0] if scored else (0, None, [])

        threshold = self.data.get("threshold", 12)
        if best_entry is not None and best_score >= threshold:
            reply = best_entry["answer"]
            # append related
            related = [e["question"] for e in self.faqs
                       if e.get("category") == best_entry.get("category")
                       and e["id"] != best_entry["id"]][:3]
            return {
                "reply": reply,
                "suggestions": related if related else self._topic_list()[:4],
                "matched_id": best_entry["id"],
                "matched_question": best_entry["question"],
                "score": round(best_score, 2),
                "type": "answer",
            }

        # fallback: suggest closest
        suggestions = [e["question"] for e, _ in [(s[1], s[0]) for s in scored[:3]]]
        # ensure unique
        seen = set()
        uniq = []
        for q in suggestions:
            if q not in seen:
                seen.add(q)
                uniq.append(q)
        return {
            "reply": self.fallback,
            "suggestions": uniq if uniq else self._topic_list()[:4],
            "matched_id": None,
            "score": round(best_score, 2) if best_entry else 0,
            "type": "fallback",
        }

    def _topic_list(self):
        # unique questions grouped, capped
        seen = set()
        out = []
        for e in self.faqs:
            q = e["question"]
            if q not in seen:
                seen.add(q)
                out.append(q)
            if len(out) >= 8:
                break
        return out

    def topics(self):
        cats = {}
        for e in self.faqs:
            cats.setdefault(e.get("category", "General"), []).append(e["question"])
        return cats