# AWS Group Chatbot (prototype)

A one-page FAQ chatbot for the AWS Student Group at GNDEC Bidar.
It needs no backend: the FAQ matching runs in the browser and the site is hosted on S3.
You can also connect it to StudentAI so it uses AI when the FAQ has no answer.

## Files
- `index.html`: the whole chat UI and the matcher
- `faq.js`: the questions, answers and keywords, plus the AI settings (edit this file)
- `deploy_s3.py`: creates or updates the S3 website, and deletes it with `--delete`

## 1. Try it locally
Double-click `index.html`. No server is needed.

## 2. Deploy to AWS (about 2 minutes)
```powershell
cd "D:\AWS chatbot\prototype"
pip install boto3
aws configure          # only needed once: access key, secret, region ap-south-1
python deploy_s3.py
```
The script prints a `http://...s3-website.ap-south-1.amazonaws.com` link. Share that link in WhatsApp.
After you edit `faq.js`, run `python deploy_s3.py` again to update the same site.
To remove the site, run `python deploy_s3.py --delete`.

Your AWS user needs S3 permissions (`s3:*`). The Bedrock-only profile is not enough.

## 3. Add AI (StudentAI key)
1. Open the site and tap **🔑 AI key**.
2. Paste your `sk-stu-...` key, choose a model, and tap **Save**.
3. Ask something that isn't in the FAQ. The reply is marked **✨ AI**.

The key is stored only in that visitor's browser (localStorage) and is never uploaded.
Never put a real key in `faq.js`, because that file is public once deployed.

> The browser calls `https://studentai.duckdns.org/v1/chat/completions` directly, so the gateway
> must allow CORS (`Access-Control-Allow-Origin` and the `Authorization` header) and answer `OPTIONS` requests.
> If AI replies show "AI unavailable: Failed to fetch", CORS on the gateway is the cause.

## How matching works
Each FAQ scores **2 points per keyword hit** plus **1 point per word shared with the question**,
ignoring common words. If the best score is at least `threshold` (2), the bot gives that answer.
Otherwise it asks the AI if a key is connected, or shows the fallback message if not.
