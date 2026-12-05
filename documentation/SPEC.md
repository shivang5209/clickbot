# Project Specification & Context Memory (`AWS chatbot`)

> **Purpose of this file:** Persistent context memory for Antigravity CLI (`agy`) and human contributors. Read this file before planning or making architectural changes.

---

## 1. Background & Goals
- **Origin:** Started as a hands-on personal chatbot project to understand the nuts and bolts of web + serverless architecture rather than relying on black-box generated code.
- **Primary Use Case:** A link-accessible FAQ and Q&A chatbot for the **AWS student group at Guru Nanak Dev Engineering College, Bidar** so members can quickly clear their doubts.
- **Secondary Goals:**
  1. **Academic (~10 marks):** AI course project (no strict algorithm required, but open to exploring NLP/IR techniques such as TF-IDF, cosine similarity, or evaluation benchmarks).
  2. **Infrastructure Learning:** Gain hands-on experience running and managing a self-hosted Python backend on AWS (skills that transfer directly to hosting a future e-commerce website on AWS).
  3. **Long-Term Vision (Open Source):** Evolve into an open-source, customizable chatbot framework where users can pick a bot style/persona, theme, and colors in a few clicks.

---

## 2. Current Codebase State
- `core/matcher.py`: Shared Python rule-based matching engine (normalization, stopwords, regex patterns, IDF-weighted keyword overlap, fuzzy similarity, category boost).
- `frontend/matcher.js`: JavaScript port of the rule-based matcher for static browser-only mode.
- `faq_data.json` & `frontend/faq_data.json`: FAQ knowledge base (currently duplicated in two locations).
- `backend/lambda_function.py`: AWS Lambda handler.
- `local/server.py`: Local Python (Flask) development server.
- `frontend/`: Static web UI (`index.html`, `styles.css`, `app.js`, `config.js`, `matcher.js`, `faq_data.json`).
- `deploy.py` & `teardown.py`: AWS deployment/teardown scripts (Lambda + API Gateway + S3).
- `README.md`: Project guide (currently has leftover raw text at lines 134–147 that needs cleanup).

---

## 3. Target Architecture & Constraints

### 3.1 Chatbot Modes (Configurable)
Support selectable/configurable operating modes:
1. **Rule-based / FAQ-based:** Deterministic, zero-cost matching via `core/matcher.py` (or `frontend/matcher.js` in static mode).
2. **AI-based:** Direct query to the configured LLM API.
3. **Hybrid ("Mix") Mode (Primary Target):**
   - Step 1: Run the rule/FAQ matcher first for fast, deterministic, free pre-understanding.
   - Step 2: If the match score falls below the confidence threshold (unknown question), automatically fall back to the AI API.

### 3.2 AI Provider Constraint
- **No AWS Bedrock:** The AWS account does not have a valid payment method for Bedrock. Do **not** depend on Bedrock APIs.
- **Ollama Cloud API (Ollama Pro / Usage Balance):**
  - Endpoint: `https://ollama.com/api/chat` (or OpenAI-compatible `https://ollama.com/v1`).
  - Auth: `Authorization: Bearer <OLLAMA_API_KEY>` via server-side environment variable `OLLAMA_API_KEY` (never hardcoded or exposed in `frontend/`).
  - Model: Configurable via `OLLAMA_MODEL` (Chinese model on Ollama Cloud).

### 3.3 Infrastructure & Hosting (\$200 AWS Credits)
- **Split Hosting (Preferred):**
  - **Frontend:** Hosted on **Netlify or Vercel** under the user's custom subdomain (or S3 static hosting as an alternative).
  - **Backend (Python) on AWS — two supported paths:**
    1. **Serverless:** AWS Lambda + API Gateway (already scaffolded in `deploy.py`).
    2. **Self-Managed Server (EC2):** Run the Python backend on an EC2 instance (process manager, reverse proxy/HTTPS, CORS) to practice real server/node administration for future e-commerce hosting.

### 3.4 Unanswered Questions & Open FAQ Loop
- **Open FAQ Seed:** Start with an open FAQ (`faq_data.json`) seeded with questions from the user and their friends so anyone in the student group can refer to it, and grow it over time.
- **v1 Unanswered Fallback:** Google Form / Google Sheet fallback (`GOOGLE_FORM_URL` in `frontend/config.js`) when the bot cannot answer.
- **Future Feedback Loop:** Design an automated or semi-automated loop where newly answered questions (from the Google Sheet / review queue) are fed back into `faq_data.json` so the chatbot updates itself over time.
- **Future Evaluation:** Compare Google Form/Sheet (zero backend maintenance, easy spreadsheet review, manual redirect) vs. AWS-native logging (DynamoDB or EC2 SQLite/JSON log, seamless in-chat capture, requires backend endpoint).

---

## 4. Phased Roadmap

### Phase 1: Cleanup & Baseline Verification
- Remove leftover raw text from `README.md` (lines 134–147).
- Deduplicate `faq_data.json` (single source of truth copied/served cleanly to `frontend/`).
- Verify `local/server.py` and static `frontend/` work cleanly end-to-end.

### Phase 2: Hybrid Engine (Rule/FAQ + Ollama API)
- Add configurable `CHATBOT_MODE` (`rule`, `ai`, `hybrid`) and Ollama API client in the Python backend (using env vars: `OLLAMA_API_KEY`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`).
- Implement hybrid fallback: return FAQ answer when `score >= threshold`; otherwise query Ollama API and return AI response (with clear source indicator in the UI).
- Ensure CORS and error handling work for split hosting (Netlify/Vercel frontend -> AWS backend).

### Phase 3: AWS Deployment (Lambda & EC2 Guides/Scripts)
- Update `deploy.py` / docs for split hosting (Netlify/Vercel frontend + AWS Lambda backend, building on the user's existing Lambda experience).
- Add EC2 deployment guide/setup (systemd/gunicorn + Nginx/Caddy + HTTPS + env vars) for hands-on server management toward future e-commerce hosting.
- Seed `faq_data.json` as an open FAQ with initial questions from the user and friends for the Guru Nanak Dev Engineering College, Bidar AWS student group.

### Phase 4: Future Enhancements (Deferred)
- **Automated FAQ Update Loop:** Pipeline/script to ingest approved answers from the Google Sheet / unanswered-question queue back into `faq_data.json`.
- **Visual Theme & Persona Customizer ("Few Clicks" Framework):** Config schema + UI picker for bot personas (e.g., Flutter, ChatGPT, Claude, cute/pet), themes, and color palettes.
- **AI Course Exploration:** Optional NLP/IR experiments (TF-IDF, cosine similarity, evaluation script) for the ~10-mark academic deliverable.
