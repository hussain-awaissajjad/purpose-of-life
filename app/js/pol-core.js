// Purpose of Life: the parts that must give exactly the same results as the Python code.
//   normalize(text)   = pol/textnorm.py normalize()
//   ModelA            = Model A from pol/models.py (sklearn TfidfVectorizer char_wb + LogisticRegression)
// Works in the browser (window.POLCore) and in Node (require), so tests can compare it with Python.
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.POLCore = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const MARKS = /[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g;
  const LETTERS = {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ي": "ی", "ى": "ی", "ك": "ک",
    "ه": "ہ", "ة": "ہ", "ۃ": "ہ", "ؤ": "و"};
  const LETTER_RE = /[أإآٱيىكهةۃؤ]/g;
  const PUNCT = /["'`“”‘’?!.,;:()[\]{}\-–—_/\\|؟،؛۔]+/g;

  function normalize(text) {
    let t = String(text).normalize("NFKC").replace(MARKS, "");
    t = t.replace(LETTER_RE, c => LETTERS[c]).toLowerCase();
    return t.replace(PUNCT, " ").replace(/\s+/g, " ").trim();
  }

  // sklearn's _char_wb_ngrams: pieces of each word padded with one space on each side.
  function charWbNgrams(text, minN, maxN) {
    const out = [];
    for (const word of text.replace(/\s\s+/g, " ").split(/\s+/).filter(Boolean)) {
      const w = Array.from(" " + word + " ");
      for (let n = minN; n <= maxN; n++) {
        let offset = 0;
        out.push(w.slice(offset, offset + n).join(""));
        while (offset + n < w.length) {
          offset += 1;
          out.push(w.slice(offset, offset + n).join(""));
        }
        if (offset === 0) break; // a short word is counted only once
      }
    }
    return out;
  }

  function decodeF32(b64) {
    let bytes;
    if (typeof Buffer !== "undefined") bytes = Uint8Array.from(Buffer.from(b64, "base64"));
    else bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
    return new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4);
  }

  class ModelA {
    constructor(spec) {
      this.name = spec.name;
      this.classes = spec.classes;
      this.minN = spec.ngram_range[0];
      this.maxN = spec.ngram_range[1];
      this.index = new Map(spec.vocab.map((g, i) => [g, i]));
      this.idf = decodeF32(spec.idf);
      this.coef = decodeF32(spec.coef);
      this.intercept = spec.intercept;
      this.nFeatures = spec.vocab.length;
      this.minConfidence = spec.min_confidence;
      this.notInLibrary = spec.not_in_library;
      this.studyCues = spec.study_cues || [];
    }

    // TF-IDF vector as a sparse {index: value} map (sublinear tf, then l2 norm), like sklearn.
    vector(text) {
      const counts = new Map();
      for (const g of charWbNgrams(normalize(text), this.minN, this.maxN)) {
        const i = this.index.get(g);
        if (i !== undefined) counts.set(i, (counts.get(i) || 0) + 1);
      }
      const v = new Map();
      let sq = 0;
      for (const [i, c] of counts) {
        const x = (Math.log(c) + 1) * this.idf[i];
        v.set(i, x); sq += x * x;
      }
      const norm = Math.sqrt(sq);
      if (norm > 0) for (const [i, x] of v) v.set(i, x / norm);
      return v;
    }

    // [{label, score}] best first, scores are softmax probabilities.
    rank(text) {
      const v = this.vector(text);
      const logits = this.classes.map((_, k) => {
        let s = this.intercept[k];
        const row = k * this.nFeatures;
        for (const [i, x] of v) s += this.coef[row + i] * x;
        return s;
      });
      const m = Math.max(...logits);
      const e = logits.map(z => Math.exp(z - m));
      const sum = e.reduce((a, b) => a + b, 0);
      return this.classes.map((label, k) => ({label, score: e[k] / sum}))
        .sort((a, b) => b.score - a.score);
    }
  }

  // Same rule as pol/questions.py apply_study_rule: a course only for a request to study.
  function studyRule(question, top, cues) {
    if (!top.length || !top[0].label.startsWith("Course:")) return top;
    const q = normalize(question);
    if ((cues || []).some(c => q.includes(c))) return top;
    // As apply_study_rule in Python: a surah's course gives its score to the whole surah.
    const merged = new Map();
    for (const t of top) {
      let label = t.label;
      if (label.startsWith("Course:")) { const m = /^Course:(S\d+)$/.exec(label); if (!m) continue; label = m[1]; }
      merged.set(label, (merged.get(label) || 0) + t.score);
    }
    return [...merged].map(([label, score]) => ({label, score})).sort((a, b) => b.score - a.score);
  }

  // Same rule as pol/answering.py: a low score means "not sure", so say "Not in library".
  function decide(top, minConfidence, notInLibrary) {
    const best = top[0];
    const label = best.score < minConfidence ? notInLibrary : best.label;
    return {label, confidence: best.score, top: top.slice(0, 3)};
  }

  return {normalize, charWbNgrams, ModelA, decide, studyRule};
});
