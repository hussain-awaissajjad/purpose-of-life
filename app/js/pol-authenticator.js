// Purpose of Life: the hadith authenticator, on the phone. Same steps and numbers as
// src/pol/authenticator.py (tests run both and compare). It finds a hadith in the 9 books and
// shows the grades the scholars gave it; it does not judge a hadith itself. The number out of
// 10 is only the scholars' agreement, counted from their recorded grades.
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.POLAuth = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const MARKS = /[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u08d3-\u08ff\u0640]/g;
  const FOLD = {
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ٲ": "ا", "ٳ": "ا", "ة": "ه", "ۃ": "ه", "ہ": "ه",
    "ھ": "ه", "ۀ": "ه", "ۂ": "ه", "ى": "ي", "ی": "ي", "ې": "ي", "ے": "ي", "ۓ": "ي", "ئ": "ي",
    "ؤ": "و", "ک": "ك", "ڪ": "ك", "ں": "ن", "’": "", "'": "", "`": "", "ʼ": "", "‘": "",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5", "٦": "6", "٧": "7", "٨": "8",
    "٩": "9", "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4", "۵": "5", "۶": "6", "۷": "7",
    "۸": "8", "۹": "9"};
  const OTHER = /[^a-z0-9\u0621-\u063a\u0641-\u064a\u0671-\u06d3]+/g;
  const ARABIC_LETTER = /[\u0621-\u063a\u0641-\u064a\u0671-\u06d3]/;
  const PROPHET = /(?:رسول الله|النبي|نبي الله)/;
  const NOT_ACCEPTED = ["daif", "da'if", "weak", "munkar", "shadh", "mawdu", "fabricat", "batil", "matruk", "maudu"];
  const ACCEPTED = ["sahih", "hasan", "authentic"];
  const NOT_PROPHET = ["mauquf", "muquf", "mawquf", "maqtu"];

  const fold = s => { let o = ""; for (const c of s) o += (c in FOLD) ? FOLD[c] : c; return o; };
  const tokens = t => fold(t.toLowerCase().replace(MARKS, "")).replace(OTHER, " ").split(" ").filter(w => w);
  const words = t => tokens(t).filter(w => w.length > 1);
  const bitLength = x => 32 - Math.clz32(x);
  const weight = df => Math.max(1, 18 - bitLength(df + 1));  // as weight() in Python
  const rounded = (hw, tw) => Math.floor((hw * 20000 + tw) / (2 * tw)) / 10000;

  // Sound: Arabic or Urdu written in Roman letters (as roman_sound() in Python). The letters and
  // two-letter sounds come from index.json, so both sides use one table.
  function romanSound(text, lang, S) {
    const t = text.toLowerCase().normalize("NFKD").replace(/-/g, " ").replace(/[^a-z ]/g, "");
    const ws = [];
    for (let w of t.split(" ")) {
      if (!w) continue;
      for (const [a, b] of S.pairs[lang]) w = w.split(a).join(b);
      if (lang === "ur") w = w.replace(/([bptdkgjr])h/g, "$1").replace(/([aeiou])h$/, "$1");
      ws.push(w);
    }
    let out = "";
    for (const c of ws.join("").replace(/(.)\1+/g, "$1")) out += Object.prototype.hasOwnProperty.call(S.letters, c) ? S.letters[c] : "";
    return out;
  }
  function edits(q, t) {  // the fewest changes that make q a part of t
    let prev = new Int32Array(t.length + 1), cur = new Int32Array(t.length + 1);
    for (let i = 1; i <= q.length; i++) {
      cur[0] = i;
      const qc = q.charCodeAt(i - 1);
      for (let j = 1; j <= t.length; j++) {
        const a = prev[j - 1] + (qc === t.charCodeAt(j - 1) ? 0 : 1), b = prev[j] + 1, c = cur[j - 1] + 1;
        cur[j] = a < b ? (a < c ? a : c) : (b < c ? b : c);
      }
      [prev, cur] = [cur, prev];
    }
    let m = prev[0];
    for (let j = 1; j <= t.length; j++) if (prev[j] < m) m = prev[j];
    return m;
  }
  function soundGrams(s, n) {
    const out = [], seen = new Set();
    for (let i = 0; i + n <= s.length; i++) { const g = s.slice(i, i + n); if (!seen.has(g)) { seen.add(g); out.push(g); } }
    return out;
  }

  function gradeKind(grade) {
    const g = grade.toLowerCase().replace(/ʿ/g, "'");
    if (NOT_ACCEPTED.some(k => g.includes(k))) return "not";
    if (ACCEPTED.some(k => g.includes(k))) return "accepted";
    return "other";
  }
  function count(rows) {
    const yes = rows.filter(r => r.kind === "accepted").length, no = rows.filter(r => r.kind === "not").length;
    const n = yes + no;
    const tenths = n ? Math.floor((100 * yes + Math.floor(n / 2)) / n) : null;
    const verdict = !n ? "none" : yes === n ? "accept" : no === n ? "weak" : "differ";
    return {accepted: yes, not: no, counted: n, score: tenths === null ? null : tenths / 10, verdict};
  }
  function agreement(rec, book) {
    const rows = [];
    if (book.sahih) rows.push({name: book.name, grade: "Sahih (in the book itself)", kind: "accepted", book: true});
    for (const [name, grade] of rec.grades) rows.push({name, grade, kind: gradeKind(grade), book: false});
    const notes = [];
    const low = rec.grades.map(([, g]) => g).join(" ").toLowerCase();
    if (NOT_PROPHET.some(k => low.includes(k))) notes.push("companion");
    if (low.includes("isnaad") || low.includes("isnad") || low.includes("sanad")) notes.push("chain");
    if (rows.some(r => r.kind === "other")) notes.push("other");
    return {rows, ...count(rows), notes};
  }
  function matn(ar) {
    let t = ar.replace(MARKS, "");
    const m = PROPHET.exec(t);
    if (!m) return "";
    t = t.slice(m.index);
    const end = t.indexOf(" رواه ");
    return end > 40 ? t.slice(0, end) : t;
  }
  function final(results, also) {
    const copies = results.concat(also.filter(x => x.same));
    if (!copies.length) return null;
    const rows = copies.flatMap(c => c.agreement.rows);
    const books = [...new Set(copies.map(c => c.book_name))];
    return {...count(rows), copies: copies.length, books, refs: copies.map(c => `${c.book_name} ${c.display}`)};
  }

  // load(name) gives the JSON of app/data/books/<name> (fetch in the app, a file in tests).
  class Authenticator {
    constructor(load) {
      this.load = load;
      this.fields = {};
      this.df = {};
      this.chunks = new Map();
    }
    async open() {
      if (this.books) return this;
      const ix = await this.load("index.json");
      this.meta = ix;
      this.set = ix.settings;
      this.STOP = new Set(ix.stop);
      this.books = ix.books;
      this.where = [];  // record -> [book number, place in the book]
      this.byRef = new Map();
      this.ids = new Map();
      const names = [];
      for (let b = 0; b < this.books.length; b++) {
        const bk = this.books[b];
        bk.meta = await this.load(`${bk.slug}-meta.json`);
        bk.meta.d.forEach((d, j) => {
          this.ids.set(`${bk.slug}:${bk.meta.n[j]}`, this.where.length);
          const k = bk.slug + "\u0000" + d;
          if (!this.byRef.has(k)) this.byRef.set(k, []);
          this.byRef.get(k).push(this.where.length);
          this.where.push([b, j]);
        });
        for (const n of bk.names) names.push([n, bk.slug]);
      }
      const seen = new Set();
      this.names = names.filter(([n, s]) => { const k = n + "\u0000" + s; if (seen.has(k)) return false; seen.add(k); return true; })
        .sort((x, y) => (y[0].length - x[0].length) || (x[0] < y[0] ? -1 : x[0] > y[0] ? 1 : 0) || (x[1] < y[1] ? -1 : x[1] > y[1] ? 1 : 0));
      return this;
    }
    async field(f) {  // the search text of one language for all books, and its word counts
      if (this.fields[f]) return this.fields[f];
      const all = [];
      for (const bk of this.books) {
        if (bk.langs.includes(f)) all.push(...await this.load(`${bk.slug}-${f}.json`));
        else for (let j = 0; j < bk.count; j++) all.push("");
      }
      const df = new Map();
      for (const t of all) {
        if (!t) continue;
        for (const w of new Set(t.split(" "))) if (w) df.set(w, (df.get(w) || 0) + 1);
      }
      this.fields[f] = all; this.df[f] = df;
      return all;
    }
    async sounds() {  // each hadith's sounds and how many hadith have each sound-four
      if (this.snd) return this.snd;
      const text = {ar: [], ur: []};
      for (const bk of this.books) {
        const s = bk.sound ? await this.load(`${bk.slug}-snd.json`) : null;
        for (const f of ["ar", "ur"]) {
          if (s) text[f].push(...s[f]);
          else for (let j = 0; j < bk.count; j++) text[f].push("");
        }
      }
      const df = {}, n = this.meta.sound.gram;
      for (const f of ["ar", "ur"]) {
        const c = new Map();
        for (const t of text[f]) for (const g of soundGrams(t, n)) c.set(g, (c.get(g) || 0) + 1);
        df[f] = c;
      }
      this.snd = {text, df};
      return this.snd;
    }
    // The hadith that sound like a query in Roman letters (as find_sound in Python); null when
    // the query has too few sounds to pick one hadith.
    async findSound(query, n = null) {
      n = n === null ? this.set.max_results : n;
      const S = this.meta.sound;
      if (!S) return [];
      const qs = {ar: romanSound(query, "ar", S), ur: romanSound(query, "ur", S)};
      if (Math.max(qs.ar.length, qs.ur.length) < S.min) return null;
      const snd = await this.sounds();
      const pool = [];
      ["ar", "ur"].forEach((f, fo) => {
        const q = qs[f];
        if (q.length < S.min) return;
        const gs = soundGrams(q, S.gram), df = snd.df[f];
        const ws = gs.map(g => weight(df.get(g) || 0));
        const tw = ws.reduce((a, b) => a + b, 0);
        const anchors = gs.filter(g => (df.get(g) || 0) > 0).map((g, k) => [g, df.get(g), gs.indexOf(g)])
          .sort((x, y) => (x[1] - y[1]) || (x[2] - y[2])).slice(0, this.set.anchors).map(x => x[0]);
        const texts = snd.text[f];
        for (let i = 0; i < texts.length; i++) {
          const t = texts[i];
          if (!t || !anchors.some(a => t.includes(a))) continue;
          let hw = 0;
          for (let g = 0; g < gs.length; g++) if (t.includes(gs[g])) hw += ws[g];
          if (hw * 100 >= tw * S.share) pool.push([rounded(hw, tw), fo, i, f]);
        }
      });
      pool.sort((x, y) => (y[0] - x[0]) || (x[1] - y[1]) || (x[2] - y[2]));
      const cmp = (x, y) => { for (let k = 0; k < 4; k++) if (x[k] !== y[k]) return x[k] < y[k] ? -1 : 1; return 0; };
      const best = new Map();
      for (const [share, fo, i, f] of pool.slice(0, S.pool)) {
        const q = qs[f], d = edits(q, snd.text[f][i]);
        if (q.length >= S.min && d * 100 <= S.edits * (q.length - S.exact)) {
          const sc = rounded(q.length - d, q.length), key = [-sc, -share, fo, i];
          if (!best.has(i) || cmp(key, best.get(i)[0]) < 0) best.set(i, [key, sc, f]);
        }
      }
      return [...best.values()].sort((x, y) => cmp(x[0], y[0])).slice(0, n).map(([key, sc, f]) => [sc, key[3], f]);
    }

    async record(i) {  // one hadith, from its file of 500
      const [b, j] = this.where[i], bk = this.books[b];
      const c = Math.floor(j / bk.chunk), key = `${bk.slug}-c${c}`;
      if (!this.chunks.has(key)) this.chunks.set(key, await this.load(`${key}.json`));
      return {...this.chunks.get(key)[j % bk.chunk], book: bk.slug, bookInfo: bk};
    }

    parseReference(query) {
      const ws = tokens(query.replace(/:/g, " "));
      if (!ws.length || ws.length > 8) return null;
      const text = " " + ws.join(" ") + " ";
      const nums = ws.filter(w => /^\d+(?:\.\d+)?$/.test(w));
      if (nums.length !== 1) return null;
      for (const [name, slug] of this.names) if (name && text.includes(" " + name + " ")) return [slug, nums[0]];
      return null;
    }

    prepare(query) {
      const STOP = this.STOP;
      const ws = words(query).slice(0, this.set.max_words);
      if (!ws.length) return null;
      const fields = ws.some(w => ARABIC_LETTER.test(w)) ? ["ar", "ur"] : ["en"];
      let grams = [];
      const seenG = new Set();
      for (let i = 0; i + 1 < ws.length; i++) {
        const a = ws[i], b = ws[i + 1];
        if (STOP.has(a) && STOP.has(b)) continue;
        const k = a + " " + b;
        if (!seenG.has(k)) { seenG.add(k); grams.push([a, b]); }
      }
      if (!grams.length) {
        const content = ws.filter(w => !STOP.has(w));
        grams = [...new Set(content.length ? content : ws)].map(w => [w]);
      }
      const keys = grams.map(g => " " + g.join(" ") + " ");
      const weights = {}, anchors = {};
      const uniqC = [...new Set(ws.filter(w => !STOP.has(w)))];
      const uniq = uniqC.length ? uniqC : [...new Set(ws)];
      const k = Math.max(this.set.anchors, Math.floor(uniq.length / 4));
      for (const f of fields) {
        const df = this.df[f];
        weights[f] = grams.map(g => Math.max(...g.map(w => weight(df.get(w) || 0))));
        const known = uniq.filter(w => (df.get(w) || 0) > 0);
        anchors[f] = known.map(w => [w, df.get(w), uniq.indexOf(w)])
          .sort((x, y) => (x[1] - y[1]) || (x[2] - y[2])).slice(0, k).map(x => " " + x[0] + " ");
      }
      return {fields, keys, weights, anchors};
    }

    score(prep, i, anchored = true) {
      let best = 0, lang = "", hwB = 0, twB = 1;
      const keys = prep.keys;
      for (const f of prep.fields) {
        const t = this.fields[f][i];
        if (!t || (anchored && !prep.anchors[f].some(a => t.includes(a)))) continue;
        const got = keys.map(key => t.includes(key));
        if (got.filter(Boolean).length < Math.min(2, keys.length)) continue;
        const wf = prep.weights[f];
        let hw = 0, tw = 0;
        for (let g = 0; g < wf.length; g++) { tw += wf[g]; if (got[g]) hw += wf[g]; }
        if (hw / tw > best) { best = hw / tw; lang = f; hwB = hw; twB = tw; }
      }
      return [best, lang, hwB, twB];
    }

    async fieldsFor(query) {
      const ws = words(query);
      for (const f of (ws.some(w => ARABIC_LETTER.test(w)) ? ["ar", "ur"] : ["en"])) await this.field(f);
    }

    async find(query, skip = null, n = null, minimum = null) {
      n = n === null ? this.set.max_results : n;
      minimum = minimum === null ? this.set.min_match : minimum;
      await this.fieldsFor(query);
      const prep = this.prepare(query);
      if (!prep) return [];
      const found = [];
      const total = this.where.length;
      for (let i = 0; i < total; i++) {
        if (skip && skip.has(i)) continue;
        const [best, lang, hw, tw] = this.score(prep, i);
        if (best >= minimum) found.push([rounded(hw, tw), i, lang]);
      }
      found.sort((x, y) => (y[0] - x[0]) || (x[1] - y[1]));
      return found.slice(0, n);
    }

    // Is hadith j the same as hadith i both ways? (A longer hadith that only contains it is not.)
    async same(i, j) {
      const r = await this.record(j);
      const text = matn(r.ar) || r.en;
      await this.fieldsFor(text);
      const prep = this.prepare(text);
      if (!prep) return false;
      const [, , hw, tw] = this.score(prep, i, false);
      return hw > 0 && rounded(hw, tw) >= this.set.strong;
    }
    async markSame(i, also) {
      for (const x of also) x.same = Boolean(x.match !== null && x.match >= this.set.strong && await this.same(i, this.ids.get(x.id)));
    }

    async result(i, score, lang) {
      const r = await this.record(i), bk = r.bookInfo;
      return {id: `${bk.slug}:${r.number}`, book: bk.slug, book_name: bk.name, number: r.number,
        display: r.display, chapter: r.chapter, section: r.section, in_book: r.in_book,
        match: score, language: lang, agreement: agreement(r, bk), chain: r.chain,
        texts: {ar: r.ar, en: r.en, ur: r.ur}};
    }

    async also(hits) {
      const r = await this.record(hits[0]);
      const text = matn(r.ar) || r.en;
      const found = await this.find(text, new Set(hits), 12, 0.5);
      const out = [], seen = new Set();
      for (const [s, i, lang] of found) {
        const [b, j] = this.where[i], bk = this.books[b];
        const d = bk.meta.d[j];
        if (bk.slug === r.book && d === r.display) continue;
        const key = bk.slug + "\u0000" + d;
        if (seen.has(key)) continue;
        seen.add(key);
        out.push(await this.result(i, s, lang));
      }
      return out.slice(0, this.set.max_also);
    }

    // The authenticator's answer (as Authenticator.check in Python).
    async check(query) {
      await this.open();
      const ref = this.parseReference(query);
      if (ref) {
        const hits = this.byRef.get(ref[0] + "\u0000" + ref[1]) || [];
        if (hits.length) {
          const main = [];
          for (const i of hits) main.push(await this.result(i, null, ""));
          const also = await this.also(hits);
          await this.markSame(hits[0], also);
          return {query, kind: "reference", results: main, also, final: final(main, also)};
        }
        return {query, kind: "none", reference: ref, results: [], also: [], final: null};
      }
      if (new Set(words(query).filter(w => !this.STOP.has(w))).size < this.set.min_words)
        return {query, kind: "short", results: [], also: [], final: null};
      let found = await this.find(query), by = "words";
      if (!found.length && !words(query).some(w => ARABIC_LETTER.test(w))) {
        found = await this.findSound(query); by = "sound";  // Arabic or Urdu in Roman letters?
        if (found === null) return {query, kind: "short", results: [], also: [], final: null};
      }
      if (!found.length) return {query, kind: "none", results: [], also: [], final: null};
      const top = found[0];
      const main = [await this.result(top[1], top[0], top[2])];
      const also = await this.also([top[1]]);
      const seen = new Set(also.map(x => x.book + "\u0000" + x.display));
      seen.add(main[0].book + "\u0000" + main[0].display);
      for (const [s, i, lang] of found.slice(1)) {
        const [b, j] = this.where[i], bk = this.books[b];
        const key = bk.slug + "\u0000" + bk.meta.d[j];
        if (s >= 0.5 && !seen.has(key) && also.length < this.set.max_also) {
          seen.add(key);
          also.push(await this.result(i, s, lang));
        }
      }
      await this.markSame(top[1], also);
      return {query, kind: "text", by, results: main, also, final: final(main, also)};
    }
  }

  return {Authenticator, words, gradeKind, weight};
});
