# FAQ Chatbot (Rule-Based, Serverless on AWS)

A lightweight, **no-LLM, rule-based FAQ chatbot** for your WhatsApp group. Members tap a shared link, type a question, and get an instant answer from a keyword/intent matcher running on AWS Lambda.

- **No API keys / no LLM costs** — pure rule-based matching.
- **Serverless** — AWS Lambda + API Gateway + S3 static site.
- **Runs on your laptop too** — for local testing/offline use.
- **Mobile-friendly** — designed to be opened from WhatsApp on a phone.

## Project structure

```
AWS chatbot/
├── core/matcher.py          # rule-based matching engine (shared)
├── faq_data.json            # your FAQ knowledge base (edit this!)
├── backend/lambda_function.py
├── frontend/                # chat UI (index.html, styles.css, app.js, config.js)
├── local/server.py          # run on laptop (Flask)
├── deploy.py                # deploy to AWS
├── teardown.py              # remove AWS resources
└── README.md
```

## 1. Run locally (on your laptop)

```powershell
cd "C:\Users\shiva\Downloads\AWS chatbot"
python local/server.py
```

Open http://localhost:5000 in your browser. Edit `faq_data.json` and restart to see changes.

Requirements: Python 3.10+, Flask (`pip install flask`).

## 2. Customize FAQs

Edit `faq_data.json`. Each entry:

```json
{
  "id": "unique_id",
  "category": "Category name",
  "question": "Canonical question",
  "answer": "Answer text (use \\n for new lines)",
  "keywords": ["word1", "word2"],
  "patterns": ["regex pattern", "another regex"]
}
```

- `keywords`: words that boost matching.
- `patterns`: regex matched against the user's message (case-insensitive).
- `threshold`: minimum score to accept a match (default 12). Lower = more lenient.

## 3. Deploy to AWS (serverless)

### Prerequisites
- AWS CLI configured with credentials that have permissions for: `lambda:*`, `apigateway:*`, `s3:*`, `iam:CreateRole`/`iam:PassRole`, `iam:AttachRolePolicy`.
- The default CLI profile in this environment (`BedrockAPIKey-0ghl`) is **Bedrock-only** and lacks these permissions. Configure an admin profile first:
  ```powershell
  aws configure   # enter admin access key/secret
  ```

Minimum IAM policy for a deploy user:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["lambda:*","apigateway:*","s3:*","iam:CreateRole","iam:DeleteRole","iam:AttachRolePolicy","iam:DetachRolePolicy","iam:PassRole","iam:GetRole","sts:GetCallerIdentity"], "Resource": "*" }
  ]
}
```
  or set env vars `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`.

### Deploy
```powershell
cd "C:\Users\shiva\Downloads\AWS chatbot"
python deploy.py
```

The script prints a **Frontend URL** (S3 static site) — share that link in your WhatsApp group. It also saves `deploy_outputs.json`.

### Cost
Lambda + HTTP API + S3 static hosting are essentially free at this scale (within free tier). Your 200 credits are more than enough.

### Remove everything
```powershell
python teardown.py
```

## 4. How matching works (no LLM)

1. Normalize input (lowercase, strip punctuation).
2. Tokenize, drop stopwords.
3. Score each FAQ by: exact match, regex patterns, keyword overlap (idf-weighted), phrase/substring, fuzzy similarity, category boost.
4. Return best match if score ≥ threshold; otherwise fallback with suggestions.
5. Greetings/thanks/help handled specially.

## 5. Troubleshooting

- **CORS errors in browser**: ensure API Gateway CORS is configured (deploy.py does this).
- **"couldn't reach server"**: check `frontend/config.js` `CHATBOT_API` points to your API endpoint.
- **Wrong answers**: add keywords/patterns to the relevant FAQ, or lower `threshold`.
- **Cold start latency**: Lambda cold start ~1-2s; acceptable for FAQ use.

## 6. Free hosting without AWS (recommended: static mode)

The chatbot now runs **entirely in the browser** — no backend, no server, no AWS needed. Just host the `frontend/` folder on any static host (GitHub Pages, Netlify, Vercel, Cloudflare Pages) or even open `index.html` locally.

1. Keep `frontend/config.js` with `CHATBOT_API = ""` (static mode).
2. Upload the `frontend/` folder to your static host.
3. Share the link in your WhatsApp group. Done — $0 cost.

Steps for GitHub Pages:
1. Create a new GitHub repo and push this project.
2. Repo Settings → Pages → source = `frontend/` folder.
3. Site URL: `https://<user>.github.io/<repo>/`.

The rule-based matcher is ported to JavaScript (`frontend/matcher.js`) and loads `faq_data.json` in the browser. Edit `faq_data.json` and re-upload to update answers.

## 7. Collect unanswered questions (Google Form / Sheet)

Simplest way to "take the questions and store them":

1. Create a Google Form with fields: Name, Question, Category.
2. Get the form's "viewform" link and paste into `frontend/config.js` as `GOOGLE_FORM_URL`.
3. Responses auto-collect in a linked Google Sheet (Excel-like).
4. The chatbot shows a "📝 Submit your question" button whenever it can't answer.

Alternative: use a Google Apps Script web app to append rows to a Sheet directly from the chatbot (no AWS). Ask if you want that integration.

## 8. Optional: WhatsApp Cloud API bot

Not included (web chat only). To reply inside WhatsApp itself you'd add a Meta Cloud API webhook Lambda — requires a verified Meta Business account and a phone number. Ask if you want this added.
```

Let me also test frontend loads. Quick check: open local server and fetch index. Already tested API. Good.

Let me also verify deploy.py handles missing bucket list permission gracefully? It already catches. Fine.

One more: in deploy.py create_bucket, I check existing buckets via list_buckets which may be denied. If denied, it proceeds to create (may fail if no permission). Fine.

Let me also add a simple test script maybe not needed.

Let me also double-check the frontend config injection: deploy writes config.js with CHATBOT_API. Good. But note: frontend app.js uses window.CHATBOT_API. Good.

Let me verify local run of frontend via server returns index.<|end|><|start|>assist to=shell<|channel|>analysis <|constrain|>xml<|message|><rfl:parameter name="command">
Set-Location "C:\Users\shiva\Downloads\AWS chatbot"; $env:PYTHONIOENCODING='utf-8'; Start-Process -FilePath python -ArgumentList "local/server.py" -WorkingDirectory "C:\Users\shiva\Downloads\AWS chatbot" -PassThru | Out-Null; Start-Sleep -Seconds 3; try { $r = Invoke-WebRequest -Uri "http://localhost:5000/" -UseBasicParsing; Write-Output ("status=" + $r.StatusCode + " len=" + $r.Content.Length) } catch { $_.Exception.Message }; Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force