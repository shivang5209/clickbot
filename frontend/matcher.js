// Browser-side rule-based FAQ matcher (port of core/matcher.py). No backend needed.
(function (global) {
  "use strict";

  const STOPWORDS = new Set([
    "a","an","the","is","are","was","were","be","been","being",
    "i","you","he","she","it","we","they","me","him","her","us",
    "them","my","your","his","its","our","their","this","that",
    "these","those","what","which","who","whom","whose","when",
    "where","why","how","do","does","did","can","could","will",
    "would","shall","should","may","might","must","to","of","in",
    "on","at","by","for","with","about","as","into","through",
    "from","up","down","out","off","over","under","again","then",
    "once","here","there","all","any","both","each","few","more",
    "most","other","some","such","no","nor","not","only","own",
    "same","so","than","too","very","just","and","or","but","if",
    "because","while","although","please","tell","me","give","want",
    "know","need","get","like","hi","hello","hey","thanks","thank",
  ]);
  const GREETINGS = new Set(["hi","hello","hey","hola","namaste","good","morning","afternoon","evening","yo"]);
  const THANKS = new Set(["thanks","thank","thx","ty","appreciate"]);

  function normalize(text) {
    return (text || "").toLowerCase().trim()
      .replace(/[^a-z0-9\s]/g, " ")
      .replace(/\s+/g, " ").trim();
  }

  function tokenize(text) {
    const norm = normalize(text);
    return norm.split(" ").filter(w => w && !STOPWORDS.has(w));
  }

  class Matcher {
    constructor(data) {
      this.data = data || {};
      this.faqs = (data.faqs || []).map(e => ({
        ...e,
        keywords: e.keywords || [],
        patterns: e.patterns || [],
        synonyms: e.synonyms || {},
        _kw_set: new Set((e.keywords || []).map(k => k.toLowerCase())),
        _tokens: new Set(tokenize(e.question || "")),
      }));
      this.fallback = data.fallback || "I'm not sure about that. Try rephrasing, or pick a topic below.";
      this.greeting_reply = data.greeting || "Hi! 👋 I'm the FAQ assistant.";
      this.thanks_reply = data.thanks || "You're welcome! 😊";
      this.help_reply = data.help || "Here are topics I can help with:";
      this.threshold = (typeof data.threshold === "number") ? data.threshold : 12;

      // idf
      this._doc_freq = {};
      const n = this.faqs.length;
      this.faqs.forEach(e => {
        const words = new Set([...e._kw_set, ...e._tokens]);
        words.forEach(w => { this._doc_freq[w] = (this._doc_freq[w] || 0) + 1; });
      });
      this._idf = {};
      Object.keys(this._doc_freq).forEach(w => {
        this._idf[w] = n / (1 + this._doc_freq[w]);
      });
    }

    _expandSynonyms(tokens) {
      const out = tokens.slice();
      this.faqs.forEach(e => {
        const syn = e.synonyms || {};
        tokens.forEach(t => {
          if (syn[t]) {
            const v = syn[t];
            if (Array.isArray(v)) out.push(...v); else out.push(v);
          }
        });
      });
      return out;
    }

    _score(query, entry) {
      const qnorm = normalize(query);
      const qtokens = tokenize(query);
      const qtokensExp = this._expandSynonyms(qtokens);
      const qset = new Set(qtokensExp);

      let score = 0;

      if (qnorm && qnorm === normalize(entry.question || "")) score += 100;

      for (const pat of (entry.patterns || [])) {
        try {
          const re = new RegExp(pat, "i");
          if (re.test(query)) { score += 80; break; }
        } catch (e) { /* ignore bad regex */ }
      }

      const kw = entry._kw_set;
      const hits = [...qset].filter(w => kw.has(w));
      hits.forEach(w => { score += 5 + (this._idf[w] || 1); });

      const qt = entry._tokens;
      const qhits = [...qset].filter(w => qt.has(w));
      qhits.forEach(w => { score += 3 + ((this._idf[w] || 1) * 0.5); });

      if (qnorm && qnorm.length > 4) {
        if (normalize(entry.question || "").includes(qnorm)) score += 25;
        if (normalize(entry.answer || "").includes(qnorm)) score += 10;
      }

      // fuzzy similarity
      const sim = this._similarity(qnorm, normalize(entry.question || ""));
      if (sim >= 0.6) score += sim * 30;

      const cat = entry.category || "";
      if (cat && normalize(cat) && qnorm.includes(normalize(cat))) score += 15;

      return score;
    }

    _similarity(a, b) {
      // SequenceMatcher-like rough ratio using LCS-ish; use simple approach
      if (!a || !b) return 0;
      if (a === b) return 1;
      // bigram dice coefficient
      const bigrams = (s) => {
        const set = new Map();
        for (let i = 0; i < s.length - 1; i++) {
          const bg = s.slice(i, i + 2);
          set.set(bg, (set.get(bg) || 0) + 1);
        }
        return set;
      };
      const A = bigrams(a), B = bigrams(b);
      let inter = 0;
      A.forEach((v, k) => { if (B.has(k)) inter += Math.min(v, B.get(k)); });
      const total = (a.length - 1) + (b.length - 1);
      if (total <= 0) return 0;
      return (2 * inter) / total;
    }

    _topicList() {
      const seen = new Set();
      const out = [];
      for (const e of this.faqs) {
        if (!seen.has(e.question)) { seen.add(e.question); out.push(e.question); }
        if (out.length >= 8) break;
      }
      return out;
    }

    ask(query) {
      const qnorm = normalize(query);
      const rawTokens = qnorm.split(" ").filter(Boolean);
      const rset = new Set(rawTokens);

      if (rawTokens.length && (isSubset(rset, GREETINGS) || (intersection(rset, GREETINGS).length > 0 && rawTokens.length <= 2 && difference(rset, GREETINGS).length === 0))) {
        return { reply: this.greeting_reply, suggestions: this._topicList(), matched_id: null, score: 0, type: "greeting" };
      }
      if (rawTokens.length && intersection(rset, THANKS).length > 0 && rawTokens.length <= 3) {
        return { reply: this.thanks_reply, suggestions: this._topicList(), matched_id: null, score: 0, type: "thanks" };
      }
      if (["help","topics","menu","options"].includes(qnorm) || qnorm === "what can you do" || qnorm === "commands") {
        return { reply: this.help_reply, suggestions: this._topicList(), matched_id: null, score: 0, type: "help" };
      }

      const scored = this.faqs.map(e => ({ score: this._score(query, e), entry: e }))
        .sort((a, b) => b.score - a.score);

      const best = scored[0];
      if (best && best.score >= this.threshold) {
        const related = this.faqs
          .filter(e => e.category === best.entry.category && e.id !== best.entry.id)
          .map(e => e.question).slice(0, 3);
        return {
          reply: best.entry.answer,
          suggestions: related.length ? related : this._topicList().slice(0, 4),
          matched_id: best.entry.id,
          matched_question: best.entry.question,
          score: Math.round(best.score * 100) / 100,
          type: "answer",
        };
      }

      const seen = new Set();
      const uniq = [];
      for (const s of scored.slice(0, 3)) {
        if (s && s.entry && !seen.has(s.entry.question)) {
          seen.add(s.entry.question);
          uniq.push(s.entry.question);
        }
      }
      return {
        reply: this.fallback,
        suggestions: uniq.length ? uniq : this._topicList().slice(0, 4),
        matched_id: null,
        score: best ? Math.round(best.score * 100) / 100 : 0,
        type: "fallback",
      };
    }

    topics() {
      const cats = {};
      this.faqs.forEach(e => {
        const c = e.category || "General";
        (cats[c] = cats[c] || []).push(e.question);
      });
      return cats;
    }
  }

  function isSubset(a, b) { for (const x of a) if (!b.has(x)) return false; return true; }
  function intersection(a, b) { const out = []; for (const x of a) if (b.has(x)) out.push(x); return out; }
  function difference(a, b) { const out = []; for (const x of a) if (!b.has(x)) out.push(x); return out; }

  global.FaqMatcher = { Matcher, normalize, tokenize };
})(window);