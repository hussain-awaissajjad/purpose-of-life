// Purpose of Life: the agents, on the phone. Same steps and numbers as src/pol/agents.py
// (tests run both and compare). Each agent searches its own library and returns exact
// passages; nothing here writes text. Uses Model A's TF-IDF (POLCore.ModelA.vector).
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.POLAgents = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const W_DIRECT = 0.45, W_BANK = 0.55, W_ROUTER = 0.10, W_LANG = 0.03;
  const MIN_SCORE = 0.18, RELATIVE = 0.6, MIN_HADITH = 0.20, ALSO_SEE = 0.15;
  const MAX_RELATED = 3;  // related ayat shown with an answer; the details show all of them
  const W_PROOF = 0.015, MAX_PROOFS = 5;  // a related ayah more tafsirs quote comes a little first
  // The namaz agent (src/pol/namaz.py): sections, hadith and related ayat about Al-Fatihah in namaz.
  const MAX_NAMAZ = 3, W_NAMAZ = 0.01, W_NAMAZ_HADITH = 0.05;
  const MARKS = /[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u08d3-\u08ff\u0640]/g;
  const NAMAZ_Q = new RegExp(
    "(?<![a-z])(?:namaa?z|nimaa?z|namaz[a-z]*|salaa?h|salaa?t|rak[`'’]?a+[`'’]?a*h?t?s?|imam|" +
    "jamaa?t|jamaah|jama'at|congregation|sajdah?|sajood|sujood|ruku|muqtadi|takbee?r|" +
    "pray(?! for)|praying|prays|(?<!a )prayers?(?! for)|behind the imam)" +
    "(?![a-z])|نماز|رکعت|امام|مقتدی|جماعت|سجد|رکوع|تکبیر|صلاة|صلاه|الصلوات|ركعة|" +
    "ركعات|الإمام|الامام|المأموم|جماعة|السجود|الركوع");
  const isNamazQuestion = q => NAMAZ_Q.test(q.toLowerCase().replace(MARKS, ""));
  const surahOf = label => parseInt(label.replace(/^[SQ]+/, "").split(":")[0], 10);

  function cosine(a, b) {
    if (a.size > b.size) [a, b] = [b, a];
    let s = 0;
    for (const [i, x] of a) { const y = b.get(i); if (y !== undefined) s += x * y; }
    return s;
  }
  // Python sorts (score, (key, index), matched) tuples, highest first; this is the same order.
  function byScore(x, y) {
    if (x.score !== y.score) return y.score - x.score;
    if (x.key !== y.key) return x.key < y.key ? 1 : -1;
    if (x.index !== y.index) return y.index - x.index;
    return x.matched === y.matched ? 0 : (x.matched < y.matched ? 1 : -1);
  }
  const round4 = x => Math.round(x * 1e4) / 1e4;

  class Library {
    // details = details.json, agents = agents.json, model = a POLCore.ModelA,
    // related = related.json (other ayat of the Quran linked to these, with proof), if built
    constructor(details, agents, model, related) {
      this.related = related || {links: [], ayat: {}};
      this.model = model;
      this.notInLibrary = model.notInLibrary;
      this.texts = Object.assign({}, details.passages);
      for (const [part, t] of Object.entries(agents.tafheem || {})) this.texts["tafheem|" + part] = t.text;
      this.meta = agents.passages;
      this.topics = agents.topics;
      this.bankRaw = agents.bank;
      this.hadith = details.hadith;
      this.links = Object.assign({}, details.ayat, details.surahs || {});
      const nz = agents.namaz || {};
      this.namazSections = new Map((nz.sections || []).map(([k, i, s]) => [k + "\u0000" + i, s]));
      this.namazHadith = new Set((nz.hadith || []).map(([h]) => h));
      this.ready = false;
    }

    // Vectors are made on the first question (a fraction of a second), not at start-up.
    prepare() {
      if (this.ready) return;
      this.sections = [];
      for (const [key, m] of Object.entries(this.meta)) {
        const text = this.texts[key];
        m.sections.forEach(([a, b], index) => this.sections.push({key, index, vec: this.model.vector(text.slice(a, b))}));
      }
      this.bank = this.bankRaw.map(([text, topic]) => ({text, topic, vec: this.model.vector(text)}));
      this.relatedVecs = this.related.links.map(x => this.model.vector(this.relatedText(x)));
      this.ready = true;
    }

    // What a related ayah is compared with: why it is related, and its translations.
    relatedText(link) {
      const parts = [link.note];
      for (let a = link.first; a <= link.last; a++) {
        const t = this.related.ayat[`${link.surah}:${a}`];
        parts.push(t.en, t.ur);
      }
      return parts.join(" ");
    }

    // The related-ayat agent: ayat elsewhere in the Quran linked (with proof) to this ayah or
    // surah, closest to the question first. Their texts are pasted from the library.
    // For a question about namaz, the surah's related ayat about namaz come in too, a little first.
    relatedAgent(question, label, n = MAX_RELATED, namaz = false) {
      this.prepare();
      const q = this.model.vector(question);
      const found = [], surah = surahOf(label);
      this.related.links.forEach((x, i) => {
        const about = namaz && (x.topics || []).includes("namaz") && surahOf(x.target) === surah;
        if (x.target === label || about) {
          const s = cosine(q, this.relatedVecs[i]) + W_PROOF * (Math.min(x.proofs.length, MAX_PROOFS) - 1);
          found.push([round4(s + (about ? W_NAMAZ_HADITH : 0)), i]);
        }
      });
      found.sort((a, b) => (b[0] - a[0]) || (a[1] - b[1]));
      return found.slice(0, n).map(([score, i]) => ({...this.related.links[i], score}));
    }

    route(top, minConfidence) {
      const [label0, score] = [top[0].label, top[0].score];
      const label = score < minConfidence ? this.notInLibrary : label0;
      const kind = label === this.notInLibrary ? "none"
        : label.startsWith("Course:") ? "course" : (label.startsWith("S") ? "surah" : "ayah");
      // A study course is a page of its own: the agents search only for questions.
      const search = (kind === "ayah" || kind === "surah") ? [label] : [];
      if (search.length && top.length > 1 && top[1].score >= ALSO_SEE && top[1].label !== this.notInLibrary && !top[1].label.startsWith("Course:")) search.push(top[1].label);
      return {label, kind, confidence: score, top: top.slice(0, 3), search};
    }

    scores(question, search, lang) {
      this.prepare();
      const q = this.model.vector(question);
      const via = new Map();
      for (const b of this.bank) {
        const t = this.topics[b.topic];
        const k = t.p + "\u0000" + t.s;
        const s = cosine(q, b.vec);
        if (s > (via.get(k) || [0, ""])[0]) via.set(k, [s, b.text]);
      }
      const out = [];
      for (const sec of this.sections) {
        const m = this.meta[sec.key];
        const [bank, matched] = via.get(sec.key + "\u0000" + sec.index) || [0, ""];
        const about = m.covers.concat(m.also || []);
        const push = search.some(l => about.includes(l)) ? W_ROUTER : 0;
        const same = m.language === lang ? W_LANG : 0;
        out.push({key: sec.key, index: sec.index, matched,
          score: W_DIRECT * cosine(q, sec.vec) + W_BANK * bank + push + same});
      }
      return out;
    }

    excerpt(agent, r) {
      const m = this.meta[r.key];
      const [a, b] = m.sections[r.index];
      return {agent, source: r.key, name: m.name, scholar: m.scholar, language: m.language,
        covers: m.covers, also: m.also || [], section: r.index, start: a, end: b,
        text: this.texts[r.key].slice(a, b), score: round4(r.score), matched: r.matched};
    }

    static cutoff(all) {
      let best = 0;
      for (const r of all) if (r.score > best) best = r.score;
      return Math.max(MIN_SCORE, RELATIVE * best);
    }

    tafheemAgent(all, search) {
      const ranked = all.filter(r => r.key.startsWith("tafheem|")).sort(byScore);
      const cut = Library.cutoff(all);
      const own = ranked.find(r => search.some(l => this.meta[r.key].covers.includes(l)));
      let picked = own ? [own] : [];
      picked = picked.concat(ranked.filter(r => r !== own && r.score >= cut).slice(0, 2 - picked.length));
      picked.sort(byScore);
      const items = picked.map(r => this.excerpt("tafheem", r));
      return {agent: "tafheem", items, note: items.length ? "" : "No note of Maududi clearly answers this."};
    }

    tafsirAgent(all, n = 3) {
      const ranked = all.filter(r => !r.key.startsWith("tafheem|")).sort(byScore);
      const cut = Library.cutoff(all);
      const items = [], seen = new Set();
      for (const r of ranked) {
        const slug = r.key.split("|")[0];
        if (r.score < cut || items.length === n) break;
        if (seen.has(slug)) continue;
        seen.add(slug);
        items.push(this.excerpt("tafsir", r));
      }
      return {agent: "tafsir", items, note: items.length ? "" : "No tafsir section clearly answers this."};
    }

    hadithAgent(question, search, n = 2, namaz = false) {
      const q = this.model.vector(question);
      const found = new Map();
      for (const lab of search) {
        for (const link of ((this.links[lab] || {}).hadith || [])) {
          const h = this.hadith[link.id];
          let s = 0;
          for (const t of Object.values(h.texts)) if (t) s = Math.max(s, cosine(q, this.model.vector(t)));
          if (namaz && this.namazHadith.has(link.id)) s += W_NAMAZ_HADITH;
          if (!("ar" in h.texts)) continue;
          if (s > (found.get(link.id) || [-1])[0]) found.set(link.id, [s, h, link]);
        }
      }
      // For a question about namaz, the hadith about namaz stay even when the words differ.
      const ranked = [...found.entries()].filter(([i, f]) => f[0] >= MIN_HADITH || (namaz && this.namazHadith.has(i))).map(([, f]) => f)
        .sort((x, y) => ((x[2].level !== "ayah") - (y[2].level !== "ayah")) || (y[0] - x[0])).slice(0, n);
      const items = ranked.map(([s, h, link]) => ({agent: "hadith", source: h.id,
        name: `${h.collection_name} ${h.display_number}`, scholar: "", language: "ar",
        covers: search.slice(0, 1), section: 0, start: 0, end: h.texts.ar.length,
        text: h.texts.ar, score: round4(s), matched: link.why, level: link.level}));
      return {agent: "hadith", items, note: items.length ? "" : "No hadith is linked to this yet."};
    }

    // The namaz agent: the tafsir sections about Al-Fatihah in namaz (marked by the build from the
    // words in them) that answer the question best, one per tafsir, not those the tafsir agent brought.
    namazAgent(all, skip, n = MAX_NAMAZ) {
      const ranked = all.filter(r => this.namazSections.has(r.key + "\u0000" + r.index) && !skip.has(r.key + "\u0000" + r.index))
        .map(r => ({...r, score: r.score + W_NAMAZ * Math.min(this.namazSections.get(r.key + "\u0000" + r.index), 6)}))
        .sort(byScore);
      const items = [], seen = new Set();
      for (const r of ranked) {
        const slug = r.key.split("|")[0];
        if (items.length === n) break;
        if (seen.has(slug)) continue;
        seen.add(slug);
        items.push(this.excerpt("namaz", r));
      }
      return {agent: "namaz", items, note: items.length ? "" : "No tafsir section about namaz is in this build."};
    }

    // The checker: an excerpt stays only if it is exactly the stored text at the stored place.
    check(results) {
      const problems = [];
      const out = results.map(r => ({...r, items: r.items.filter(e => {
        const ok = e.agent === "hadith"
          ? (this.hadith[e.source] && this.hadith[e.source].texts.ar === e.text)
          : (this.meta[e.source] && this.texts[e.source] && this.texts[e.source].slice(e.start, e.end) === e.text);
        if (!ok) problems.push(`${e.agent}: ${e.source} removed`);
        return ok;
      })}));
      return [out, problems];
    }

    answer(question, top, minConfidence, lang) {
      const core = typeof POLCore !== "undefined" ? POLCore : (typeof require === "function" ? require("./pol-core.js") : null);
      if (core) top = core.studyRule(question, top, this.model.studyCues);
      const router = this.route(top, minConfidence);
      let results = [];
      const asked = router.kind === "ayah" || router.kind === "surah";
      const namaz = asked && this.namazSections.size > 0 && isNamazQuestion(question);
      if (asked) {
        const all = this.scores(question, router.search, lang);
        const tafsir = this.tafsirAgent(all);
        results = [this.tafheemAgent(all, router.search), tafsir];
        if (namaz) results.push(this.namazAgent(all, new Set(tafsir.items.map(e => e.source + "\u0000" + e.section))));
        let search = router.search;
        const s = "S" + surahOf(router.label);
        if (namaz && !search.includes(s)) search = search.concat([s]);  // namaz hadith are the surah's
        results.push(this.hadithAgent(question, search, 2, namaz));
      }
      const [checked, problems] = this.check(results);
      const related = asked ? this.relatedAgent(question, router.label, MAX_RELATED, namaz) : [];
      return {question, router, results: checked, problems, related, namaz};
    }
  }

  return {Library, cosine, isNamazQuestion};
});
