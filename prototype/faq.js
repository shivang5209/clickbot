// FAQ knowledge base. Edit questions/answers/keywords here, then re-run deploy_s3.py.
// keywords: words that should point to this answer (lowercase).
// Lines marked [EDIT] are placeholders. Replace them with your group's real details.
window.FAQ = {
  botName: "AWS Group Assistant",
  greeting: "Hi! 👋 I'm the AWS Student Group assistant for GNDEC Bidar. Ask me anything, or tap a question below.",
  fallback: "Sorry, I don't have an answer for that yet. 🤔 Try other words, or ask an admin in the WhatsApp group.",
  threshold: 2,
  // Optional AI fallback (StudentAI, OpenAI-compatible). Visitors paste their own key in the 🔑 box.
  // Never put a real key in this file: it's public once deployed.
  ai: {
    baseUrl: "https://studentai.duckdns.org/v1",
    model: "gpt-oss:120b",   // [EDIT] any model ID your gateway serves
    systemPrompt: "You are the friendly assistant for the AWS Student Group at GNDEC Bidar. Answer briefly and clearly. Prefer the group FAQ when relevant. If you don't know a group-specific detail, say to ask an admin."
  },
  faqs: [
    {
      q: "What is the AWS student group?",
      a: "We're a student community at Guru Nanak Dev Engineering College, Bidar for learning AWS and cloud computing together through sessions, hands-on labs and certification prep.",
      k: ["group", "about", "community", "what", "club", "purpose"]
    },
    {
      q: "Who can join the group?",
      a: "Any GNDEC Bidar student who wants to learn cloud computing can join, from any branch or year. You don't need any prior AWS experience.",
      k: ["join", "who", "eligible", "member", "membership", "branch", "year"]
    },
    {
      q: "Is it free to join?",
      a: "Yes, joining the group is completely free.",
      k: ["free", "fee", "fees", "cost", "pay", "charge", "price"]
    },
    {
      q: "Who are the admins / whom do I contact?",
      a: "[EDIT] Message the group admins listed in the WhatsApp group description.",
      k: ["admin", "admins", "contact", "lead", "leader", "coordinator", "whom"]
    },
    {
      q: "When are the sessions or meetings?",
      a: "[EDIT] Session dates and times are announced in the WhatsApp group. Check the pinned message for the next one.",
      k: ["session", "sessions", "meeting", "meet", "event", "events", "schedule", "when", "time", "workshop"]
    },
    {
      q: "What is AWS?",
      a: "AWS (Amazon Web Services) is Amazon's cloud platform. It offers on-demand services such as servers (EC2), storage (S3), serverless functions (Lambda) and databases, all paid for as you use them.",
      k: ["aws", "amazon", "cloud", "what", "services"]
    },
    {
      q: "How do I start learning AWS?",
      a: "1) Take the free courses on AWS Skill Builder (skillbuilder.aws).\n2) Start with 'AWS Cloud Practitioner Essentials'.\n3) Practice by hosting a static website on S3.\n4) Join our sessions and ask doubts here.",
      k: ["start", "learn", "learning", "begin", "beginner", "roadmap", "course", "courses", "resources", "study"]
    },
    {
      q: "Which AWS certification should I do first?",
      a: "Start with AWS Certified Cloud Practitioner. It's the foundational exam and needs no technical background. After that, Solutions Architect – Associate is the usual next step.",
      k: ["certification", "certificate", "certified", "exam", "practitioner", "associate", "first"]
    },
    {
      q: "Do I need a credit card for an AWS account?",
      a: "Yes, signing up for a normal AWS account asks for a card for verification. If you don't have one, you can still learn with the free labs on AWS Skill Builder and AWS Educate, which don't need a card.",
      k: ["account", "card", "credit", "debit", "signup", "sign", "register", "create"]
    },
    {
      q: "How do I avoid an unexpected AWS bill?",
      a: "1) Create a budget alert in AWS Billing → Budgets.\n2) Stop or terminate EC2 instances when you're done.\n3) Delete resources you aren't using.\n4) Check the Billing dashboard regularly.",
      k: ["bill", "billing", "charge", "charged", "money", "budget", "avoid", "cost", "free", "tier"]
    },
    {
      q: "What is EC2?",
      a: "EC2 (Elastic Compute Cloud) gives you virtual servers in the cloud. You choose the OS and size, pay only while the server runs, and can stop it at any time.",
      k: ["ec2", "server", "instance", "virtual", "machine", "vm", "compute"]
    },
    {
      q: "What is S3?",
      a: "S3 (Simple Storage Service) is object storage for files of any size. It can also host static websites, which is how this chatbot is hosted!",
      k: ["s3", "storage", "bucket", "file", "files", "upload", "static", "website", "host"]
    },
    {
      q: "What is Lambda?",
      a: "AWS Lambda runs your code without you managing servers. You upload a function, it runs when triggered (for example by an API call), and you pay only per request and per millisecond of run time.",
      k: ["lambda", "serverless", "function", "functions"]
    }
  ]
};
