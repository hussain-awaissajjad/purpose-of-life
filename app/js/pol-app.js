// Purpose of Life app: one script for the laptop server, the website and the Android app.
// All texts come from the offline bundle in data/ (built by scripts/build_mobile.py).
// Questions go to Model D on the server when it can be reached, otherwise to Model A on the
// phone (pol-core.js). Either way the model only picks a label; the text comes from the bundle.
(function () {
"use strict";
const $ = id => document.getElementById(id);
const AR = n => String(n).replace(/\d/g, d => "٠١٢٣٤٥٦٧٨٩"[d]);
const ayahNo = id => Number(id.split(":")[1]);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };

function ayahBlock(a, big) {
  const frag = document.createDocumentFragment();
  const ar = el("div", "ar", a.arabic);
  const num = el("span", "num", AR(ayahNo(a.id)));
  ar.appendChild(num);
  frag.append(ar, el("p", "ur", a.urdu), el("p", "en", (big ? "" : ayahNo(a.id) + ". ") + a.english));
  return frag;
}

// The frame: Qur'an text inside a ruled border, like a printed Mushaf page. Its reference opens
// the ayah on the Read page.
// ---- Art, drawn in code (no photos): the mihrab arch in light, the lattice, an olive sprig ----
let ART_N = 0;
const ARCH = "M84,430 V196 C84,124 142,80 200,40 C258,80 316,124 316,196 V430";
const ARCH_IN = "M104,430 V202 C104,138 152,100 200,66 C248,100 296,138 296,202 V430";
function archArt(fit = "xMidYMid") {
  const id = "art" + (++ART_N);
  return `<svg class="art" viewBox="0 0 400 400" preserveAspectRatio="${fit} slice" aria-hidden="true"><defs>
<radialGradient id="${id}g" cx="50%" cy="34%" r="62%"><stop offset="0" style="stop-color:var(--glow);stop-opacity:.3"/><stop offset=".55" style="stop-color:var(--glow);stop-opacity:.07"/><stop offset="1" style="stop-color:var(--glow);stop-opacity:0"/></radialGradient>
<linearGradient id="${id}b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" style="stop-color:var(--beam);stop-opacity:.2"/><stop offset=".7" style="stop-color:var(--beam);stop-opacity:0"/></linearGradient>
<pattern id="${id}p" width="34" height="34" patternUnits="userSpaceOnUse"><g fill="none" style="stroke:var(--gold)" stroke-width=".6"><rect x="10" y="10" width="14" height="14"/><rect x="10" y="10" width="14" height="14" transform="rotate(45 17 17)"/></g></pattern>
<clipPath id="${id}c"><path d="${ARCH}"/></clipPath></defs>
<rect width="400" height="400" fill="url(#${id}b)"/>
<g clip-path="url(#${id}c)"><rect width="400" height="400" fill="url(#${id}g)"/><rect width="400" height="400" fill="url(#${id}p)" opacity=".22"/></g>
<path d="${ARCH}" fill="none" style="stroke:var(--gold)" stroke-width="1.3" opacity=".5"/>
<path d="${ARCH_IN}" fill="none" style="stroke:var(--gold)" stroke-width=".7" opacity=".28"/></svg>`;
}
// An olive branch ("a blessed olive tree", An-Nur 24:35): leaves along a curved stem, three olives.
function oliveSprig() {
  const id = "ol" + (++ART_N);
  const P = t => [(1 - t) ** 2 * 262 + 2 * (1 - t) * t * 186 + t * t * 64, (1 - t) ** 2 * 318 + 2 * (1 - t) * t * 178 + t * t * 34];
  const ang = t => Math.atan2(2 * (1 - t) * (178 - 318) + 2 * t * (34 - 178), 2 * (1 - t) * (186 - 262) + 2 * t * (64 - 186)) * 180 / Math.PI;
  let leaves = "";
  [.1, .19, .28, .37, .46, .55, .64, .73, .82, .91].forEach((t, i) => {
    const [x, y] = P(t), side = i % 2 ? 1 : -1, L = 78 - t * 34, w = L * .17;
    const a = ang(t) + side * (34 + (i % 3) * 6), back = i % 3 === 1;
    const blur = i >= 8 ? ` filter="url(#${id}f)"` : "";
    leaves += `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${a.toFixed(1)})"${blur}><path d="M0 0C${L * .25} ${-w} ${L * .68} ${-w * 1.08} ${L} 0C${L * .68} ${w * 1.08} ${L * .25} ${w} 0 0Z" fill="url(#${id}${back ? "u" : "l"})"/><path d="M2 0H${(L * .9).toFixed(1)}" stroke="#e8edd8" stroke-opacity=".28" stroke-width=".8"/></g>`;
  });
  const olive = (t, dx, dy, r) => { const [x, y] = P(t); return `<g transform="translate(${(x + dx).toFixed(1)} ${(y + dy).toFixed(1)})"><path d="M0 -4V-${r * 1.6}" stroke="#5d6a45" stroke-width="1.2"/><ellipse rx="${r * .78}" ry="${r}" fill="url(#${id}o)"/><ellipse cx="${-r * .28}" cy="${-r * .38}" rx="${r * .2}" ry="${r * .3}" fill="#fff" opacity=".22"/></g>`; };
  return `<svg class="sprig" viewBox="0 0 300 340" aria-hidden="true"><defs>
<linearGradient id="${id}l" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7e8a66"/><stop offset=".6" stop-color="#a7b18c"/><stop offset="1" stop-color="#c5cca9"/></linearGradient>
<linearGradient id="${id}u" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9aa38a"/><stop offset="1" stop-color="#d4d8c4"/></linearGradient>
<radialGradient id="${id}o" cx="35%" cy="30%" r="80%"><stop offset="0" stop-color="#6d7a48"/><stop offset=".55" stop-color="#3b4524"/><stop offset="1" stop-color="#1e2412"/></radialGradient>
<filter id="${id}f" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1.6"/></filter></defs>
<path d="M262 318Q186 178 64 34" fill="none" stroke="#6f7b55" stroke-width="2.4" stroke-linecap="round"/>${leaves}${olive(.33, 16, 14, 10)}${olive(.5, -18, 8, 9)}${olive(.42, 10, 26, 8)}</svg>`;
}
// A small picture for a list row: the eight-pointed star in light, a different dawn for each.
function thumbArt(i) {
  const id = "th" + (++ART_N), hue = [38, 78, 55, 95, 28, 66][i % 6];
  return `<svg viewBox="0 0 54 54" aria-hidden="true"><defs><radialGradient id="${id}" cx="30%" cy="20%" r="90%"><stop offset="0" stop-color="hsl(${hue} 38% 72%)"/><stop offset=".55" stop-color="hsl(${hue + 20} 14% 34%)"/><stop offset="1" stop-color="hsl(${hue + 30} 16% 16%)"/></radialGradient></defs><rect width="54" height="54" fill="url(#${id})"/><g fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1"><rect x="19" y="19" width="16" height="16"/><rect x="19" y="19" width="16" height="16" transform="rotate(45 27 27)"/></g></svg>`;
}

function ayahFrame(a, label, fit = "xMidYMin") {
  const f = el("figure", "frame");
  f.insertAdjacentHTML("afterbegin", archArt(fit));
  const ar = el("div", "frame-ar", a.arabic); ar.appendChild(el("span", "num", AR(ayahNo(a.id))));
  const s = DATA.surahOf(a.id);
  const ref = el("a", "frame-ref", label || `${s ? s.name + " " : ""}${a.id.slice(1)}`);
  ref.href = `#/read/${a.id.slice(1).replace(":", "/")}`;
  f.append(ar, ref);
  return f;
}
function surahFrame(s, href, label, tag = "p") {
  const f = el("figure", "frame surah");
  f.insertAdjacentHTML("afterbegin", archArt("xMidYMin"));
  f.append(el("div", "frame-ar", s.arabic_name), el(tag, "frame-sub", `${s.number}. ${s.name}, ${s.meaning}${s.ayat ? `, ${s.ayat} ayat` : ""}`));
  const ref = el(href ? "a" : "span", "frame-ref", label || `Surah ${s.name}`); if (href) ref.href = href;
  f.appendChild(ref);
  return f;
}
// The two translations; the reader's language first (Urdu for Urdu and Roman Urdu questions).
function translations(a, q) {
  const box = el("div", "tr"), rl = q ? readerLang(q) : "en";
  const ur = el("p", "ur", a.urdu), en = el("p", "en", a.english);
  const urFirst = rl === "ur" || rl === "ru";
  (urFirst ? en : ur).classList.add("second");
  box.append(...(urFirst ? [ur, en] : [en, ur]));
  return box;
}

const isSurahLabel = label => /^S\d+$/.test(label);
const rowId = label => isSurahLabel(label) ? "s-" + label.slice(1) : "a-" + label.replace(":", "-");
function highlight(id) {
  document.querySelectorAll(".ayah.hl").forEach(x => x.classList.remove("hl"));
  const row = document.getElementById(rowId(id));
  if (row && !isSurahLabel(id)) row.classList.add("hl");
}
// "Also see" and "Read the surah" open the Read page at that ayah.
function jumpTo(label) {
  if (isSurahLabel(label)) { location.hash = "#/read/" + label.slice(1); return; }
  const [s, a] = label.slice(1).split(":"); location.hash = `#/read/${s}/${a}`;  // the player
}
// "Q1:3" -> "Q1:3"; "S1" -> "Al-Fatihah (whole surah)"
function labelText(label) {
  if (!isSurahLabel(label)) { const s = DATA.surahOf(label); return s ? `${s.name} ${label.slice(1)}` : label; }
  const s = DATA.surahOf("Q" + label.slice(1) + ":1");
  return s ? `${s.name} (whole surah)` : label;
}
function suggestButton(t) {
  const b = el("button", null, `${labelText(t.label)}, ${Math.round(t.score * 100)}%`); b.type = "button";
  b.onclick = () => jumpTo(t.label);
  return b;
}

// Below this the answer is still shown (the model's own "not sure" line is lower), but the
// card says plainly that the model is unsure and offers the next best answers.
const LOW_CONFIDENCE = 0.40;
function alsoSee(data) {
  const low = data.confidence < LOW_CONFIDENCE;
  const others = data.top.slice(1).filter(t => t.label !== data.not_in_library && !t.label.startsWith("Course:") && t.score >= (low ? 0.05 : 0.15));
  const out = [];
  if (low) out.push(el("p", "unsure", `Not sure: the model gives this answer only ${Math.round(data.confidence * 100)}%. Check that it answers your question.`));
  if (others.length) {
    const also = el("p", "also", "Also see: ");
    for (const t of (low ? others : others.slice(0, 1))) also.append(suggestButton(t), " ");
    out.push(also);
  }
  return out;
}
function confBar(confidence) {
  const conf = el("div", "conf");
  const bar = el("span", "bar"); const fill = el("i"); fill.style.width = Math.round(confidence * 100) + "%";
  bar.appendChild(fill);
  conf.append(el("span", null, "Model confidence"), bar, el("strong", null, Math.round(confidence * 100) + "%"));
  return conf;
}

// ---- An answer: the ayah in its frame, the best passage, then tabs; the machinery folded ----
const ANSWER_TABS = {};  // uid -> the answer's tabs, so a cited number can open the right one
function tabSet(panes, uid) {
  const bar = el("div", "ans-tabs"); bar.setAttribute("role", "tablist");
  const box = el("div", "ans-panes"), btns = {};
  const show = key => {
    for (const p of panes) { const on = p.key === key; btns[p.key].setAttribute("aria-selected", String(on)); p.node.hidden = !on; }
  };
  panes.forEach((p, i) => {
    const b = el("button", null, p.label); b.type = "button"; b.setAttribute("role", "tab");
    b.id = `tab-${uid}-${p.key}`; p.node.id = `pane-${uid}-${p.key}`;
    b.setAttribute("aria-controls", p.node.id); p.node.setAttribute("aria-labelledby", b.id);
    if (p.count != null) b.appendChild(el("span", "n", String(p.count)));
    b.onclick = () => show(p.key);
    p.node.classList.add("pane"); p.node.dataset.key = p.key; p.node.setAttribute("role", "tabpanel");
    btns[p.key] = b; bar.appendChild(b); box.appendChild(p.node);
  });
  show(panes[0].key);
  return {bar, box, show};
}
const fromLine = e => {
  const p = el("p", "from"); p.append(el("strong", null, e.name.replace(" · ", ", ")));
  if (e.scholar) p.append(", " + e.scholar);
  return p;
};
const relKey = x => `${x.surah}:${x.first}-${x.last}`;

function answerBody(card, data, id) {
  const lang = langOf(data.question), items = bestItems(data), ag = data.agents;
  const d = detailsFor(id);
  // The full tafsir view, opened inside the Tafsir tab ("Read the full passage", a cited quote).
  const det = el("div", "det"); det.hidden = true; det.dataset.parts = "tafsir";
  let tabs = null;
  const openFull = e => {
    tabs && tabs.show("tafsir");
    det.hidden = false; renderDetails(targetFor(e, id), det, lang, e); det.dispatchEvent(new Event("opened"));
    (det.querySelector("mark") || det.querySelector(".note-piece.focus") || det).scrollIntoView({behavior: "smooth", block: "center"});
  };
  if (ag && ag.namaz) {
    const n = el("p", "namaz-note", NAMAZ_NOTE + " ");
    const go = el("a", null, "Everything about namaz"); go.href = `#/study/S${(id || "S1").replace(/^[SQ]/, "").split(":")[0]}/namaz`;
    n.appendChild(go); card.appendChild(n);
  }
  // The best passage: the first tafsir passage the agents found
  const bestN = items.findIndex(e => e.agent !== "hadith");
  if (bestN >= 0) {
    const e = items[bestN];
    const box = el("section", "best bp"); box.id = `bp-${data.uid}-${bestN + 1}`;
    box.append(fromLine(e), clipped(e.text, e.language, 7));
    const open = el("button", "link", "Read it in the full tafsir"); open.type = "button"; open.onclick = () => openFull(e);
    box.appendChild(open);
    card.appendChild(box);
  }
  // Tafsir: the agents' other passages, then every tafsir of the ayah
  const tafsirPane = el("div");
  items.forEach((e, i) => {
    if (e.agent === "hadith" || i === bestN) return;
    const it = el("div", "item bp"); it.id = `bp-${data.uid}-${i + 1}`;
    it.append(fromLine(e), clipped(e.text, e.language, 4));
    const open = el("button", "link", "Read it in the full tafsir"); open.type = "button"; open.onclick = () => openFull(e);
    it.appendChild(open); tafsirPane.appendChild(it);
  });
  const what = isSurahLabel(id) ? "the surah" : "this ayah";
  const allBtn = el("button", "dbtn", `Every tafsir on ${what} (${d.tafsir.length})`); allBtn.type = "button";
  allBtn.setAttribute("aria-expanded", "false");
  allBtn.onclick = () => {
    if (det.hidden) { if (!det.childNodes.length) renderDetails(id, det, lang); det.hidden = false; }
    else det.hidden = true;
    allBtn.setAttribute("aria-expanded", String(!det.hidden));
  };
  det.addEventListener("opened", () => allBtn.setAttribute("aria-expanded", "true"));
  if (d.tafsir.length) tafsirPane.append(allBtn, det);
  if (!tafsirPane.querySelector(".item") && d.tafsir.length) { renderDetails(id, det, lang); det.hidden = false; allBtn.setAttribute("aria-expanded", "true"); }
  // Hadith: the agents' first, then the other hadith linked to the ayah
  const hadithPane = el("div"), seen = new Set();
  items.forEach((e, i) => {
    if (e.agent !== "hadith" || !DATA.details.hadith[e.source]) return;
    const c = hadithCard({...DATA.details.hadith[e.source], why: e.matched, level: e.level}, lang);
    c.id = `bp-${data.uid}-${i + 1}`; c.classList.add("bp"); hadithPane.appendChild(c); seen.add(e.source);
  });
  d.hadith.forEach(h => { if (!seen.has(h.id)) { hadithPane.appendChild(hadithCard(h, lang)); seen.add(h.id); } });
  // Related ayat: the agent's picks first
  const relPane = el("div"), rel = [], rseen = new Set();
  for (const x of [...((ag && ag.related) || []), ...relatedFor(id)]) if (!rseen.has(relKey(x))) { rseen.add(relKey(x)); rel.push(x); }
  rel.forEach(x => relPane.appendChild(relatedCard(x, lang, pr => openProof(det, id, lang, pr, () => tabs.show("tafsir")))));
  const panes = [];
  if (d.tafsir.length || tafsirPane.childNodes.length) panes.push({key: "tafsir", label: "Tafsir", count: d.tafsir.length, node: tafsirPane});
  if (seen.size) panes.push({key: "hadith", label: "Hadith", count: seen.size, node: hadithPane});
  if (rel.length) panes.push({key: "related", label: "Related ayat", count: rel.length, node: relPane});
  if (!panes.length) return;
  tabs = tabSet(panes, data.uid); ANSWER_TABS[data.uid] = tabs;
  card.append(tabs.bar, tabs.box);
}

// How this answer was found: the model, its confidence, the agents and the sources, one tap away.
function howFound(data, id) {
  const box = el("details", "found");
  box.appendChild(el("summary", null, "How this answer was found"));
  if (data.confidence != null) box.appendChild(confBar(data.confidence));
  box.appendChild(el("p", null, modelLine(data)));
  if (data.course) box.appendChild(el("p", null, "The model read this as a request to study, so the answer is the study course."));
  else if (!id) box.appendChild(el("p", null, "The model found no ayah in the app that answers this question."));
  else box.appendChild(el("p", null, isSurahLabel(id)
    ? "The model chose: a question about the whole surah. Below it are the surah's introduction in each tafsir and the hadith about it."
    : `The model chose ayah ${id.slice(1)}. It only picks the ayah: every text is pasted from the library.`));
  const items = bestItems(data);
  if (items.length) {
    box.appendChild(el("p", null, "Then the app's agents picked the passages: one searches Maududi's Tafheem, one the other tafsirs, one the linked hadith"
      + (data.agents.namaz ? ", and the namaz agent adds the tafsirs' sections about Al-Fatihah in namaz" : "") + "."));
    const ol = el("ol");
    items.forEach(e => {
      const li = el("li"); li.append(el("strong", "q-like", e.name));
      if (e.matched) li.append(e.agent === "hadith" ? `: ${e.matched}` : `, answers questions like «${e.matched}»`);
      ol.appendChild(li);
    });
    box.appendChild(ol);
    box.appendChild(el("p", null, "A checker keeps a passage only if it is exactly the stored text. Nothing here is written by AI."));
  }
  const rel = data.agents && data.agents.related || [];
  if (rel.length) box.appendChild(el("p", null, `Related ayat: picked by the related-ayat agent from the ${relatedFor(id).length} ayat the tafsirs quote to explain ${isSurahLabel(id) ? "this surah" : "this ayah"}.`));
  if (data.summary && data.summary.state === "done" && data.summary.sentences && data.summary.sentences.length)
    box.appendChild(el("p", null, `The short answer is written by ${writerName(data.summary.provider)} only from these passages. Each number opens the passage its sentence comes from, and a checker removed anything without a source.`));
  if (id) box.appendChild(el("p", null, "Sources: Arabic from Tanzil; Urdu by Maulana Maududi; English by Saheeh International; the tafsirs from the Tafsir API; the hadith and their grades from the Hadith API."));
  return box;
}

function answerCard(data, inChat) {
  const card = el("article", "answer glass");
  if (!inChat) card.appendChild(el("p", "q", data.question));
  if (data.surahLabel && data.surah) {
    card.appendChild(surahFrame(data.surah, "#/read/" + data.surah.number, "Read the surah"));
    if (data.summary) card.appendChild(summaryBox(data));
    else { const off = summaryOff(data); if (off) card.appendChild(off); }
    card.append(...alsoSee(data));
    answerBody(card, data, data.surahLabel);
    card.appendChild(howFound(data, data.surahLabel));
  } else if (!data.ayah) {
    const box = el("section", "notice");
    const names = DATA.pack.surahs.map(s => "Surah " + s.name);
    box.appendChild(el("h3", null, "Not in the library yet"));
    box.appendChild(el("p", null, names.length === 1
      ? `${names[0]}, the surah in the app so far, does not answer this question.`
      : "The surahs in the app do not answer this question."));
    const near = (data.top || []).filter(t => t.label !== data.not_in_library && !t.label.startsWith("Course:") && t.score >= 0.1);
    if (near.length) {
      const p = el("p", "also", "Closest answers, though the model is not sure: ");
      near.forEach((t, i) => { if (i) p.append(", "); p.append(suggestButton(t)); });
      box.appendChild(p);
    }
    box.appendChild(el("p", "meta", "More surahs are coming. For questions about your own situation, ask a qualified scholar."));
    card.append(box, howFound(data, null));
  } else {
    card.appendChild(ayahFrame(data.ayah));
    card.appendChild(translations(data.ayah, data.question));
    if (data.summary) card.appendChild(summaryBox(data));
    else { const off = summaryOff(data); if (off) card.appendChild(off); }
    card.append(...alsoSee(data));
    answerBody(card, data, data.ayah.id);
    card.appendChild(howFound(data, data.ayah.id));
  }
  return card;
}

// ---- Study courses (study.json): every lesson points at texts already in the library ----
const COURSE_TITLE = {quran: "Study the Qur'an", tafsir: "Study tafsir", hadith: "Study hadith"};
const RU_WORDS = /\b(hai|hain|kya|kyun|kyu|mujhe|mein|ka|ki|ke|nahi|karna|chahta|chahti|karun|batao|sikhao|parhni|parhna|samjhao)\b/i;
function readerLang(q) { const l = langOf(q); return l === "en" && RU_WORDS.test(q) ? "ru" : l; }
function loadProgress(id) { try { return new Set(JSON.parse(localStorage.getItem("pol.study." + id) || "[]")); } catch (e) { return new Set(); } }
function saveProgress(id, set) { try { localStorage.setItem("pol.study." + id, JSON.stringify([...set])); } catch (e) { /* private mode: progress only for this visit */ } }
function topicQuestion(i, rlang) {
  const q = DATA.study.topics[i].q;
  return q[rlang] || q.en || q.ur || q.ru || q.ar || Object.values(q)[0];
}
function topicExcerpt(i) {
  const t = DATA.agents.topics[i];
  return AGENTS.excerpt(t.p.startsWith("tafheem|") ? "tafheem" : "tafsir", {key: t.p, index: t.s, score: 1, matched: ""});
}
function excerptCard(e, lessonTarget, det, lang, openDet) {
  const c = el("div", "bp");
  const head = el("p", "bp-head");
  head.append(el("strong", null, e.name), `, ${e.scholar}, on ${aboutText(e)}`);
  c.append(head, clipped(e.text, e.language, 6));
  const open = el("button", "link", "Read it in the full tafsir"); open.type = "button";
  open.onclick = () => { openDet(); renderDetails(targetFor(e, lessonTarget), det, lang, e); (det.querySelector("mark") || det.querySelector(".note-piece.focus") || det).scrollIntoView({behavior: "smooth", block: "center"}); };
  c.appendChild(open);
  return c;
}

function lessonView(course, lesson, n, lang, rlang, done, update, startOpen) {
  const wrap = el("div", "lesson" + (done.has(lesson.id) ? " done" : ""));
  const ayah = DATA.ayahById[lesson.target];
  const head = el("button", "lesson-head"); head.type = "button";
  const tick = el("span", "ltick", done.has(lesson.id) ? "✓" : "");
  head.append(el("span", "lnum", String(n)), el("span", "ltitle", lesson.title), tick);
  if (ayah) head.appendChild(el("span", "ar lar", ayah.arabic));
  const body = el("div", "lesson-body"); body.hidden = true;
  let filled = false;
  const fill = () => {
    filled = true;
    if (ayah) body.append(ayahFrame(ayah), translations(ayah, STUDY_LANG_Q));
    const scan = detailsFor(lesson.target).tafsir.find(t => t.kind === "scan");
    const notes = scan ? (scan.notes || []).filter(x => x.paragraphs) : [];
    if (notes.length) {
      body.appendChild(el("h4", null, notes.length > 1 ? "Maulana Maududi's notes" : "Maulana Maududi's note"));
      notes.forEach(x => body.appendChild(typedNote(x)));
    }
    const det = el("div", "det"); det.hidden = true;
    const openDet = () => { det.hidden = false; detBtn.setAttribute("aria-expanded", "true"); };
    const rel = relatedFor(lesson.target);
    if (rel.length) {
      const box = relatedSection(rel, lang, pr => openProof(det, lesson.target, lang, pr, openDet), 2,
        `Related ayat in the Quran`, `Ayat elsewhere in the Quran that the tafsirs quote to explain ${ayah ? "this ayah" : "the surah"}.`);
      body.appendChild(box);
    }
    if (lesson.questions.length && AGENTS) {
      body.appendChild(el("h4", null, `Questions this ${ayah ? "ayah" : "surah"} answers (${lesson.questions.length})`));
      const list = el("div", "qlist");
      lesson.questions.forEach((ti, k) => {
        const item = el("div", "qitem"); if (k >= 8) item.hidden = true;
        const b = el("button", "qbtn", topicQuestion(ti, rlang)); b.type = "button";
        if (/[\u0600-\u06FF]/.test(b.textContent)) b.classList.add("rtl");
        const slot = el("div");
        b.onclick = () => {
          if (slot.childNodes.length) { slot.replaceChildren(); b.classList.remove("on"); return; }
          slot.appendChild(excerptCard(topicExcerpt(ti), lesson.target, det, lang, openDet)); b.classList.add("on");
        };
        item.append(b, slot); list.appendChild(item);
      });
      if (lesson.questions.length > 8) {
        const more = el("button", "more", `Show all ${lesson.questions.length} questions`); more.type = "button";
        more.onclick = () => { list.querySelectorAll(".qitem").forEach(x => { x.hidden = false; }); more.remove(); };
        list.appendChild(more);
      }
      body.appendChild(list);
      body.appendChild(el("p", "src", "The questions guide your study. Each answer is the scholar's own words, from the stored text."));
    }
    const detBtn = el("button", "dbtn", "Every tafsir and hadith for this lesson"); detBtn.type = "button"; detBtn.setAttribute("aria-expanded", "false");
    detBtn.onclick = () => {
      if (!det.hidden) { det.hidden = true; detBtn.setAttribute("aria-expanded", "false"); return; }
      renderDetails(lesson.target, det, lang); openDet();
    };
    const mark = el("button", "mark-done", done.has(lesson.id) ? "Studied ✓ (tap to undo)" : "Mark this lesson as studied"); mark.type = "button";
    mark.onclick = () => {
      if (done.has(lesson.id)) done.delete(lesson.id); else done.add(lesson.id);
      saveProgress("S" + course.number, done);
      const on = done.has(lesson.id);
      wrap.classList.toggle("done", on); tick.textContent = on ? "✓" : "";
      mark.textContent = on ? "Studied ✓ (tap to undo)" : "Mark this lesson as studied"; update();
    };
    body.append(detBtn, det, mark);
    if (startOpen === "tafsir") { renderDetails(lesson.target, det, lang); openDet(); }
  };
  head.onclick = () => { if (!filled) fill(); body.hidden = !body.hidden; wrap.classList.toggle("open", !body.hidden); };
  wrap.append(head, body);
  if (startOpen) { fill(); body.hidden = false; wrap.classList.add("open"); }
  return wrap;
}

function hadithSection(course, lang) {
  const box = el("div", "course-hadith glass panel");
  box.appendChild(el("h3", null, `Hadith in this course (${course.hadith.length})`));
  for (const h of course.hadith) {
    const where = h.targets.map(t => isSurahLabel(t) ? "the whole surah" : "ayah " + t.split(":")[1]).join(", ");
    box.appendChild(el("p", "sublabel", "About " + where));
    box.appendChild(hadithCard({...DATA.details.hadith[h.id], why: h.why}, lang));
  }
  box.appendChild(el("p", "src", "Hadith text pasted from the Hadith API (Bukhari, Muslim, Tirmidhi, Abu Dawud) with its grades. Each link has a checked reason."));
  return box;
}

// mode: "S1" (the whole course), "tafsir", "hadith" or "quran"; q: the request, if there was one.
function courseView(label, mode, q) {
  const course = DATA.study && DATA.study.surahs[label];
  const card = el("div", "course");
  if (!course) {
    card.appendChild(el("p", "note", "The study course is not in this build. On the laptop run: python scripts/build_mobile.py"));
    return card;
  }
  const lang = q ? langOf(q) : "en", rlang = q ? readerLang(q) : "en";
  if (!isSurahLabel(mode)) card.appendChild(el("p", "note", `The app grows surah by surah, and Surah ${course.name} is its first complete surah, so the course starts here. More surahs will be added one by one.`));
  const c = course.counts;
  const nRel = course.lessons.reduce((n, l) => n + relatedFor(l.target).length, 0);
  card.appendChild(el("p", "meta", `${c.lessons} lessons (the introduction, then one for each ayah), ${c.tafsirs} tafsirs, ${c.hadith} hadith, ${c.questions} questions the tafsirs answer` + (nRel ? ` and ${nRel} related ayat.` : ".")));
  const done = loadProgress(label);
  const prog = el("div", "progress"); const bar = el("span", "bar"); const fillBar = el("i"); bar.appendChild(fillBar);
  const progText = el("span");
  const update = () => { fillBar.style.width = Math.round(100 * done.size / c.lessons) + "%"; progText.textContent = `${done.size} of ${c.lessons} lessons studied`; };
  prog.append(progText, bar); card.appendChild(prog); update();
  if (mode === "tafsir") {
    card.appendChild(el("h3", null, "The tafsirs in this course"));
    const chips = el("div", "tafsir-list");
    course.tafsirs.forEach(t => chips.appendChild(el("span", "tchip", `${t.name}, ${t.scholar} (${LANG_LABEL[t.language]})`)));
    card.appendChild(chips);
  }
  if (mode === "hadith") card.appendChild(hadithSection(course, lang));
  if (mode === "related") card.appendChild(relatedCourse(course, lang));
  if (mode === "namaz") card.appendChild(namazCourse(course, lang));
  card.appendChild(el("h3", null, "Lessons"));
  const firstUndone = course.lessons.findIndex(l => !done.has(l.id));
  const lessons = el("div", "lessons glass");
  course.lessons.forEach((lesson, i) => {
    const open = (mode === "hadith" || mode === "related" || mode === "namaz") ? false : (i === Math.max(0, firstUndone) ? (mode === "tafsir" ? "tafsir" : true) : false);
    lessons.appendChild(lessonView(course, lesson, i, lang, rlang, done, update, open));
  });
  card.appendChild(lessons);
  if (mode !== "hadith" && mode !== "namaz") card.appendChild(hadithSection(course, lang));
  card.appendChild(el("p", "src", "Everything in this course is pasted from the library: the Qur'an from Tanzil, translations, tafsirs and hadith exactly as stored. Not written by AI."));
  return card;
}

// The course's "Related ayat" view: for the surah and for each ayah, the ayat elsewhere in the
// Quran that the tafsirs quote to explain it.
function relatedCourse(course, lang) {
  const box = el("div", "related-course glass panel");
  const total = course.lessons.reduce((n, l) => n + relatedFor(l.target).length, 0);
  box.appendChild(el("h3", null, `Related ayat in the Quran (${total})`));
  box.appendChild(el("p", "meta", `Ayat from ${new Set(course.lessons.flatMap(l => relatedFor(l.target).map(x => x.surah))).size} other surahs that the tafsirs quote while they explain Surah ${course.name}. Each one shows where a tafsir quotes it.`));
  course.lessons.forEach(l => {
    const list = relatedFor(l.target);
    if (!list.length) return;
    const sec = el("section", "rel-lesson");
    sec.appendChild(el("h4", null, l.title));
    const det = el("div", "det"); det.hidden = true;
    sec.append(relatedSection(list, lang, pr => openProof(det, l.target, lang, pr), 0, null), det);
    box.appendChild(sec);
  });
  return box;
}

// ---- Namaz: what the Qur'an, hadith and tafsirs in this app say about the surah in namaz ----
// The build marks them by the words in each text (src/pol/namaz.py); nothing here is written.
const NAMAZ_NOTE = "Scholars differ on some points of namaz, such as reciting Al-Fatihah behind the imam, saying Bismillah aloud and saying Amin aloud. Each tafsir below gives its own view, in its own words. This is not a fatwa: for your own namaz, follow a qualified scholar.";
const namazData = () => (DATA.agents && DATA.agents.namaz) || null;
function namazRelated() {
  return ((DATA.related && DATA.related.links) || []).filter(x => (x.topics || []).includes("namaz"));
}
function namazCourse(course, lang) {
  const box = el("div", "namaz-course glass panel"), nz = namazData();
  box.appendChild(el("h3", null, `Surah ${course.name} in namaz`));
  if (!nz) { box.appendChild(el("p", "note", "Not in this build. On the laptop run: python scripts/build_mobile.py")); return box; }
  box.appendChild(el("p", "meta", `Al-Fatihah is recited in every rak'ah. Here is what this app's Quran, hadith and ${course.counts.tafsirs} tafsirs say about it in namaz, each pasted from its source.`));
  box.appendChild(el("p", "note namaz-note", NAMAZ_NOTE));
  // Ayat about namaz, like Al-A'raf 7:204
  const rel = namazRelated();
  if (rel.length) {
    const det = el("div", "det"); det.hidden = true;
    box.append(relatedSection(rel, lang, (pr, x) => openProof(det, x.target, lang, pr), rel.length, "Ayat about namaz",
      "Ayat elsewhere in the Quran that the tafsirs quote about Al-Fatihah in namaz, like Al-A'raf 7:204: when the Quran is recited, listen to it and be silent."), det);
  }
  // Hadith about namaz
  const why = Object.fromEntries(course.hadith.map(h => [h.id, h.why]));
  const hs = nz.hadith.map(([id]) => id).filter(id => DATA.details.hadith[id]);
  if (hs.length) {
    const hh = el("h3", null, "Hadith about namaz"); hh.appendChild(el("small", null, String(hs.length)));
    box.appendChild(hh);
    hs.forEach(id => box.appendChild(hadithCard({...DATA.details.hadith[id], why: why[id] || "It is about Al-Fatihah in namaz"}, lang)));
  }
  // The tafsirs' sections about namaz, by tafsir
  const by = new Map();
  for (const [key, i, s] of nz.study) {
    const slug = key.split("|")[0];
    if (!by.has(slug)) by.set(slug, {total: 0, items: []});
    const g = by.get(slug); g.total += s; g.items.push([key, i]);
  }
  const ts = el("h3", null, "What the tafsirs say"); ts.appendChild(el("small", null, `${nz.study.length} sections`));
  box.append(ts, el("p", "meta", "The sections of each tafsir that speak about namaz: found by the words in them (نماز، رکعت، مقتدی، الصلاة، salah, rak'ah, \"in the prayer\"), not chosen by AI. Tap a tafsir to read them."));
  [...by.entries()].sort((a, b) => b[1].total - a[1].total).forEach(([slug, g]) => {
    const m0 = DATA.agents.passages[g.items[0][0]];
    const wrap = el("div", "nz-tafsir");
    const label = `${m0.name} (${LANG_LABEL[m0.language] || m0.language}), ${g.items.length} section${g.items.length > 1 ? "s" : ""}`;
    const b = el("button", "more", label); b.type = "button";
    b.setAttribute("aria-expanded", "false");
    const body = el("div"); body.hidden = true;
    b.onclick = () => {
      body.hidden = !body.hidden; b.setAttribute("aria-expanded", String(!body.hidden));
      if (body.childNodes.length) return;
      for (const [key, i] of g.items) {
        const m = DATA.agents.passages[key], [a, z] = m.sections[i];
        const piece = el("div", "nz-piece");
        piece.appendChild(el("p", "from", `${m.name}, ${m.scholar}, on ${m.covers.map(c => "ayah " + c.split(":")[1]).join(", ")}`));
        piece.appendChild(clipped(DATA.details.passages[key].slice(a, z), m.language));
        const det = el("div", "det"); det.hidden = true;
        const open = el("button", "link", "Read it in the full tafsir"); open.type = "button";
        const focus = {agent: "tafsir", source: key, start: a, end: z, covers: m.covers, also: m.also || []};
        open.onclick = () => {
          det.hidden = false; renderDetails(targetFor(focus, m.covers[0]), det, lang, focus);
          (det.querySelector("mark") || det).scrollIntoView({behavior: "smooth", block: "center"});
        };
        piece.append(open, det);
        body.appendChild(piece);
      }
    };
    wrap.append(b, body); box.appendChild(wrap);
  });
  return box;
}

// In the chat, a request to study gets a short reply that opens the course on the Study page.
function courseInvite(data) {
  const mode = data.answer.slice("Course:".length);
  const label = isSurahLabel(mode) ? mode : "S" + DATA.pack.surahs[0].number;
  const course = DATA.study && DATA.study.surahs[label];
  const card = el("article", "answer glass");
  if (course) {
    const c = course.counts;
    card.appendChild(surahFrame({number: course.number, name: course.name, arabic_name: course.arabic_name, meaning: course.meaning, ayat: course.ayat}, null, COURSE_TITLE[mode] || "Study course"));
    card.appendChild(el("p", null, `This is a request to study, so the answer is a whole course: ${c.lessons} lessons (the introduction, then one for each ayah), ${c.tafsirs} tafsirs, ${c.hadith} hadith and ${c.questions} questions the tafsirs answer.`));
    if (!isSurahLabel(mode)) card.appendChild(el("p", "meta", `The app grows surah by surah, so the course starts with Surah ${course.name}.`));
    const go = el("a", "btn", mode === "tafsir" ? "Open the tafsir course" : mode === "hadith" ? "Open the hadith course" : "Open the course");
    go.href = `#/study/${label}${mode === "tafsir" || mode === "hadith" ? "/" + mode : ""}`;
    go.style.marginTop = "12px";
    go.onclick = () => { STUDY_Q = data.question; };
    card.appendChild(go);
  } else card.appendChild(el("p", "note", "The study course is not in this build. On the laptop run: python scripts/build_mobile.py"));
  card.appendChild(howFound(data, null));
  return card;
}

// ---- The agents' best passages (app/js/pol-agents.js): exact excerpts, nothing written ----
const AGENT_NAME = {tafheem: "Tafheem agent", tafsir: "Tafsir agent", hadith: "Hadith agent", namaz: "Namaz agent"};
function aboutText(e) {
  return e.covers.map(c => isSurahLabel(c) ? "the whole surah" : "ayah " + c.slice(1)).join(", ");
}
function targetFor(e, answerLabel) {
  if (answerLabel && (e.covers.includes(answerLabel) || (e.also || []).includes(answerLabel))) return answerLabel;
  return e.covers[0];
}
// ---- The short answer: written by Gemini or Claude from the best passages, every sentence linked ----
const bestItems = data => data.agents ? data.agents.results.flatMap(r => r.items) : [];
const writerReady = () => !!(SERVER && SERVER.writer && SERVER.writer.ready);
const WRITER = {gemini: ["Gemini", "Google"], claude: ["Claude", "Anthropic"]};
const writerName = p => (WRITER[p || (SERVER && SERVER.writer && SERVER.writer.provider)] || ["an AI model"])[0];
const writerCompany = p => (WRITER[p || (SERVER && SERVER.writer && SERVER.writer.provider)] || [, "the model's company"])[1];
const canSummarise = data => writerReady() && !data.course && bestItems(data).length > 0;
// The laptop answers but cannot write short answers (no key, no package): the answer says why.
function summaryOff(data) {
  if (!SERVER || writerReady() || data.course || !bestItems(data).length) return null;
  const w = SERVER.writer;
  return el("p", "short-off", "No short answer: " + (w && w.why ? w.why : "this server is older than short answers; restart it with the new files") + ".");
}

async function requestSummary(data) {
  const sources = bestItems(data).map(e => ({agent: e.agent, source: e.source, section: e.section}));
  try {
    const r = await getJSON(SERVER.url + "/summary", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({question: data.question, sources})}, 200000);  // two models can be tried
    data.summary = {state: "done", ...r};
  } catch (e) {
    data.summary = {state: "error", why: e.name === "AbortError" ? "the laptop took too long to answer" : (e.message || "")};
  }
  document.getElementById("sum-" + data.uid)?.replaceWith(summaryBox(data));
}

function summaryBox(data) {
  const s = data.summary;
  const box = el("section", "short"); box.id = "sum-" + data.uid;
  box.appendChild(el("h3", null, "Short answer"));
  if (s.state === "pending") {
    box.appendChild(el("p", "typing", `${writerName()} is writing a short answer from the passages below`));
    return box;
  }
  if (s.state === "error" || !s.sentences.length) {
    box.appendChild(el("p", "note", s.state === "error"
      ? "The short answer could not be written just now. The passages below answer your question."
      : s.note));
    if (s.state === "error" && s.why) box.appendChild(el("p", "meta", "Why: " + s.why));
    return box;
  }
  const p = el("p", "short-text " + (scriptClass(data.question) || "")); p.dir = "auto";
  for (const x of s.sentences) {
    p.append(x.text);
    for (const n of x.cites) {
      const b = el("button", "cite", String(n)); b.type = "button";
      const e = bestItems(data)[n - 1];
      b.setAttribute("aria-label", `Source ${n}${e ? ": " + e.name : ""}`);
      b.onclick = () => showSource(data, n, x);
      p.append(" ", b);
    }
    p.append(" ");
  }
  box.appendChild(p);
  box.appendChild(el("p", "src", `Written by ${writerName(s.provider)} from the passages below. Each number opens its passage.`));
  return box;
}

// Tapping a number: the passage it comes from, with the words the sentence rests on marked.
function markWords(tx, text, quotes) {
  const spans = [];
  for (const q of quotes) { const i = text.indexOf(q); if (i >= 0) spans.push([i, i + q.length]); }
  spans.sort((a, b) => a[0] - b[0]);
  const parts = []; let at = 0;
  for (const [a, b] of spans) {
    if (a < at) continue;
    parts.push(text.slice(at, a)); const m = el("mark", "used", text.slice(a, b)); parts.push(m); at = b;
  }
  parts.push(text.slice(at));
  tx.replaceChildren(...parts);
  return spans.length > 0;
}
function showSource(data, n, sentence) {
  const card = document.getElementById(`bp-${data.uid}-${n}`); if (!card) return;
  const pane = card.closest(".pane"); if (pane && ANSWER_TABS[data.uid]) ANSWER_TABS[data.uid].show(pane.dataset.key);
  const e = bestItems(data)[n - 1];
  const tx = card.querySelector(".tx");
  let target = card;
  if (e && tx && e.agent !== "hadith") {
    const quotes = sentence.quotes.filter(q => q.n === n).map(q => q.text);
    if (markWords(tx, e.text, quotes)) {
      if (tx.classList.contains("clip")) {  // open a long passage so the marked words show
        tx.classList.remove("clip");
        const more = tx.nextElementSibling; if (more && more.classList.contains("more")) { more.textContent = "Show less"; more.setAttribute("aria-expanded", "true"); }
      }
      target = tx.querySelector("mark.used");
    }
  }
  card.classList.remove("flash"); void card.offsetWidth; card.classList.add("flash");
  target.scrollIntoView({behavior: "smooth", block: "center"});
}

// ---- Tafsir and hadith: every text below is pasted from its source, never written here ----
const LANG_LABEL = {en: "EN", ur: "اردو", ar: "عربی"};
const LANG_NAME = {en: "English", ur: "Urdu", ar: "Arabic"};
function langOf(q) {
  if (!/[\u0600-\u06FF]/.test(q)) return "en";
  return /[ٹڈڑںےگپچژھہیک]/.test(q) ? "ur" : "ar";
}
const dirClass = lang => lang === "en" ? "en" : lang;
// Short text in Urdu or Arabic gets that script's font (chat bubbles, example questions).
const scriptClass = t => ({ur: "t-ur", ar: "t-ar"})[langOf(t)] || null;
function coversLabel(ids) {
  const by = {};
  for (const id of ids) { const [s, a] = id.slice(1).split(":"); (by[s] ||= []).push(Number(a)); }
  return Object.entries(by).map(([s, a]) => a.length > 1 ? `${s}:${a[0]}–${a[a.length - 1]}` : `${s}:${a[0]}`).join(" and ");
}
// A long text shows its first lines; "Read more" opens it.
function clipped(text, lang, lines = 6) {
  const wrap = document.createDocumentFragment();
  const tx = el("div", "tx " + dirClass(lang), text);
  wrap.appendChild(tx);
  if (text.length > lines * (lang === "en" ? 58 : 46)) {
    tx.classList.add("clip"); tx.style.setProperty("--lines", lines);
    const b = el("button", "more", "Read more"); b.type = "button"; b.setAttribute("aria-expanded", "false");
    b.onclick = () => { const shut = tx.classList.toggle("clip"); b.textContent = shut ? "Read more" : "Show less"; b.setAttribute("aria-expanded", String(!shut)); };
    wrap.appendChild(b);
  }
  return wrap;
}
function gradeChips(h) {
  const out = [];
  if (!h.grades.length && (h.collection === "bukhari" || h.collection === "muslim")) out.push(el("span", "grade", "Sahih collection"));
  for (const g of h.grades) {
    const weak = /da.?if|munkar|mawdu|fabricated/i.test(g.grade);
    out.push(el("span", "grade" + (weak ? " weak" : ""), `${g.name}: ${g.grade}`));
  }
  return out;
}
function hadithCard(h, lang) {
  const card = el("div", "hd");
  const top = el("div", "top");
  top.append(el("span", "ref", `${h.collection_name} ${h.display_number}`), ...gradeChips(h));
  const sw = el("div", "lang"); top.appendChild(sw);
  card.appendChild(top);
  if (h.why) card.appendChild(el("p", "why", h.why));
  const body = el("div"); card.appendChild(body);
  const draw = l => {
    const text = h.texts[l];
    body.replaceChildren();
    if (!text) { body.appendChild(el("p", "meta", `No ${LANG_NAME[l]} text in the source for this hadith.`)); return; }
    body.appendChild(clipped(text, l, 5));
    sw.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.l === l)));
  };
  for (const l of ["en", "ur", "ar"]) {
    const b = el("button", null, LANG_LABEL[l]); b.type = "button"; b.dataset.l = l; b.onclick = () => draw(l);
    b.setAttribute("aria-label", `Read it in ${LANG_NAME[l]}`); sw.appendChild(b);
  }
  card.appendChild(el("p", "meta", `Book ${h.book}: ${h.book_name}, hadith ${h.in_book} in that book`));
  draw(h.texts[lang] ? lang : "en");
  const acts = el("div", "hd-acts");
  if (h.quoted_by && h.quoted_by.length) {
    const [chips, slot] = hadithQuotes(h);
    const fold = el("div", "quotes"); fold.hidden = true; fold.append(chips, slot);
    const b = el("button", "more", h.quoted_by.length > 1 ? `Quoted in ${h.quoted_by.length} tafsir passages` : "Quoted in the tafsir"); b.type = "button";
    b.setAttribute("aria-expanded", "false");
    b.onclick = () => { fold.hidden = !fold.hidden; b.setAttribute("aria-expanded", String(!fold.hidden)); };
    acts.appendChild(b);
    if (!h.noCheck) { const c = el("a", "check-link", "Check in the 9 books"); c.href = "#/check/" + encodeURIComponent(`${h.collection_name} ${h.display_number}`); acts.appendChild(c); }
    card.append(acts, fold);
  } else if (!h.noCheck) {
    const c = el("a", "check-link", "Check in the 9 books"); c.href = "#/check/" + encodeURIComponent(`${h.collection_name} ${h.display_number}`);
    acts.appendChild(c); card.appendChild(acts);
  }
  return card;
}
// Where the tafsirs quote this hadith: the passage itself, with the quoted words marked.
function hadithQuotes(h) {
  const chips = el("div", "rel-proofs"), slot = el("div");
  h.quoted_by.forEach(q => {
    const where = q.covers.map(c => "ayah " + c.split(":")[1]).join(", ");
    const b = el("button", "chip-btn", `${q.name} (${LANG_LABEL[q.language] || q.language})`); b.type = "button";
    b.title = `${q.scholar}: where this tafsir quotes ${h.collection_name} ${h.display_number}`;
    b.setAttribute("aria-expanded", "false");
    b.onclick = () => {
      const open = slot.dataset.p === q.passage;
      chips.querySelectorAll("button").forEach(x => x.setAttribute("aria-expanded", "false"));
      slot.replaceChildren(); delete slot.dataset.p;
      if (open) return;
      slot.dataset.p = q.passage; b.setAttribute("aria-expanded", "true");
      const text = (DATA.details.passages || {})[q.passage] || "";
      let a = Math.max(0, q.start16 - 280), z = Math.min(text.length, q.end16 + 280);
      if (a > 0) a = Math.min(q.start16, text.indexOf(" ", a) + 1 || q.start16);
      if (z < text.length) z = Math.max(q.end16, text.lastIndexOf(" ", z));
      const box = el("div", "hq-ex");
      box.appendChild(el("p", "meta", `${q.name}, on ${where}`));
      const tx = el("div", "tx " + dirClass(q.language));
      tx.append((a > 0 ? "… " : "") + text.slice(a, q.start16), el("mark", null, text.slice(q.start16, q.end16)),
        text.slice(q.end16, z) + (z < text.length ? " …" : ""));
      box.append(tx, el("p", "src", "The marked words are found letter by letter in this hadith's Arabic."));
      slot.appendChild(box);
      box.scrollIntoView({behavior: "smooth", block: "nearest"});
    };
    chips.appendChild(b);
  });
  return [chips, slot];
}
// Tafheem ul Quran: the printed page itself (cut from the scan), so not one word is retyped.
function figure(img) {
  const f = el("figure", "scan");
  const a = el("a"); a.href = img.src; a.target = "_blank"; a.rel = "noopener";
  const i = el("img"); i.src = img.src; i.loading = "lazy"; i.width = img.width; i.height = img.height;
  i.alt = "Scanned page of Tafheem ul Quran: " + img.caption;
  a.appendChild(i); f.append(a, el("figcaption", null, img.caption));
  return f;
}
function pageToggle(images, label) {
  const box = el("div"); const b = el("button", "more", label); b.type = "button"; b.setAttribute("aria-expanded", "false");
  b.onclick = () => {
    if (box.childNodes.length) { box.replaceChildren(); b.textContent = label; b.setAttribute("aria-expanded", "false"); }
    else { images.forEach(img => box.appendChild(figure(img))); b.textContent = "Hide the page"; b.setAttribute("aria-expanded", "true"); }
  };
  return [b, box];
}
function typedNote(n) {
  // Text typed from the printed page; the page itself is one tap away to compare.
  const wrap = el("div", "note-piece");
  const head = el("p", "meta", `${n.label}, page ${n.pages}`);
  if (n.on && String(n.part || "").startsWith("fn")) { head.append(", on "); head.appendChild(el("span", "ur-inline", "«" + n.on + "»")); }
  wrap.appendChild(head);
  wrap.appendChild(clipped(n.paragraphs.join("\n\n"), "ur", 8));
  wrap.appendChild(el("p", "ok-line" + (n.checked ? "" : " not"),
    n.checked ? `Checked against the printed book by ${n.checked}` : "Typed from the book, not checked yet: compare with the page"));
  wrap.append(...pageToggle(n.images, "Show the printed page"));
  return wrap;
}
function scanView(t, focusPart) {
  const out = [el("p", "meta", t.scholar)];
  const typed = (t.notes || []).filter(n => n.paragraphs);
  if (typed.length) typed.forEach(n => {
    const w = typedNote(n);
    if (n.part === focusPart) {  // the note the agent found: shown whole
      w.classList.add("focus"); w.querySelector(".tx.clip")?.classList.remove("clip");
      const b = w.querySelector(".tx + .more"); if (b) { b.textContent = "Show less"; b.setAttribute("aria-expanded", "true"); }
    }
    out.push(w);
  });
  else if (t.images.length) { out.push(el("p", "meta", "Scanned page of the printed book (tap to enlarge)")); t.images.forEach(img => out.push(figure(img))); }
  else out.push(el("p", "note", "No footnote on this ayah in Tafheem ul Quran."));
  const intro = t.intro_note;
  if (intro) {
    const box = el("div");
    const b = el("button", "more", "Maududi's introduction to the surah"); b.type = "button"; b.setAttribute("aria-expanded", "false");
    b.onclick = () => {
      if (box.childNodes.length) { box.replaceChildren(); b.textContent = "Maududi's introduction to the surah"; b.setAttribute("aria-expanded", "false"); return; }
      b.textContent = "Hide the introduction"; b.setAttribute("aria-expanded", "true");
      if (intro.paragraphs) box.appendChild(typedNote(intro));
      else intro.images.forEach(img => box.appendChild(figure(img)));
    };
    out.push(b, box);
    if (focusPart === "intro") b.click();
  }
  out.push(el("p", "src", t.source + (typed.length ? ". Text typed from the printed page; the page is shown to compare." : ". Shown as images of the page, not retyped.")));
  return out;
}

function detailsFor(id) {
  const surahQ = isSurahLabel(id);
  const d = (surahQ ? (DATA.details.surahs || {})[id] : DATA.details.ayat[id]) || {tafsir: [], hadith: []};
  return {
    surahQ, surah: DATA.surahOf(surahQ ? "Q" + id.slice(1) + ":1" : id), available: DATA.details.available,
    tafsir: d.tafsir.map(t => t.kind === "scan" ? t : {...t, text: DATA.details.passages[t.t]}),
    hadith: d.hadith.map(h => ({...DATA.details.hadith[h.id], ...h})),
  };
}

// focus: an excerpt from the agents; its tafsir tab opens with the passage highlighted.
const tabKey = t => t.kind === "scan" ? null : `${t.slug}|${t.covers[0]}`;
// ---- Related ayat: other ayat of the Quran a tafsir uses to explain this surah or ayah ----
// Each link has proof: the tafsir passage that quotes the ayah, word for word.
function relatedFor(label) {
  const links = (DATA.related && DATA.related.links) || [];
  return links.filter(x => x.target === label);
}
const surahMeta = n => (DATA.related && DATA.related.surahs[String(n)]) || {name: "Surah " + n, arabic_name: ""};
const refText = x => `${surahMeta(x.surah).name} ${x.ref}`;
// A proof as the details expect a focus: the passage and the quote's place in it.
const proofFocus = p => ({agent: "tafsir", source: p.passage, start: p.start16, end: p.end16, covers: p.covers,
  also: (AGENTS && AGENTS.meta[p.passage] && AGENTS.meta[p.passage].also) || []});

function relatedCard(x, lang, showProof) {
  const card = el("div", "rel");
  const head = el("p", "rel-head");
  const sm = surahMeta(x.surah);
  head.append(el("strong", null, refText(x)), el("span", "ar rel-sname", sm.arabic_name));
  if (sm.meaning) head.appendChild(el("span", null, sm.meaning));
  card.appendChild(head);
  for (let a = x.first; a <= x.last; a++) {
    const t = DATA.related.ayat[`${x.surah}:${a}`];
    const ar = el("div", "ar rel-ar", t.ar); ar.appendChild(el("span", "num", AR(a)));
    card.append(ar, lang === "ur" ? el("p", "ur", t.ur) : el("p", "en", (x.first !== x.last ? a + ". " : "") + t.en));
  }
  card.appendChild(el("p", "why", x.note));
  const proofs = el("div", "rel-proofs"); proofs.hidden = true;
  x.proofs.forEach(pr => {
    const b = el("button", "chip-btn", `${pr.name} (${LANG_LABEL[pr.language] || pr.language})`); b.type = "button";
    b.title = `${pr.scholar}: where this tafsir quotes ${refText(x)}`;
    b.onclick = () => showProof(pr, x);
    proofs.appendChild(b);
  });
  const t = el("button", "more", x.proofs.length > 1 ? `Where ${x.proofs.length} tafsirs quote it` : "Where the tafsir quotes it"); t.type = "button";
  t.setAttribute("aria-expanded", "false");
  t.onclick = () => { proofs.hidden = !proofs.hidden; t.setAttribute("aria-expanded", String(!proofs.hidden)); };
  card.append(t, proofs);
  return card;
}

// A titled list of related ayat; the first `first` are shown, the rest behind a button.
function relatedSection(list, lang, showProof, first, title, sub) {
  const box = el("div", "related");
  if (title !== null) {  // null: a bare list, under a heading of the caller's
    const h = el("h3", null, title || "Related ayat in the Quran"); h.appendChild(el("small", null, `${list.length}`));
    box.appendChild(h);
    box.appendChild(el("p", "meta", sub || "Ayat elsewhere in the Quran that the tafsirs quote to explain this. Each one shows where a tafsir quotes it."));
  }
  list.forEach((x, i) => {
    const c = relatedCard(x, lang, showProof);
    if (first && i >= first) c.hidden = true;
    box.appendChild(c);
  });
  if (first && list.length > first) {
    const more = el("button", "more", `Show all ${list.length} related ayat`); more.type = "button";
    more.onclick = () => { box.querySelectorAll(".rel").forEach(c => { c.hidden = false; }); more.remove(); };
    box.appendChild(more);
  }
  return box;
}

// Show where a tafsir quotes the ayah: its full passage in the details, with the quote marked.
function openProof(det, label, lang, pr, onOpen) {
  const f = proofFocus(pr);
  det.hidden = false;
  renderDetails(targetFor(f, label), det, lang, f);
  if (onOpen) onOpen();
  det.dispatchEvent(new Event("opened"));
  setTimeout(() => (det.querySelector(".tx mark") || det).scrollIntoView({behavior: "smooth", block: "center"}), 0);
}

function renderDetails(ayahId, mount, lang, focus) {
  const d = detailsFor(ayahId);
  const parts = (mount.dataset.parts || "tafsir,hadith,related").split(",");
  mount.replaceChildren();
  if (focus && parts.length > 1) mount.appendChild(el("p", "sublabel", `Tafsir and hadith of ${isSurahLabel(ayahId) ? labelText(ayahId) : "ayah " + ayahId}`));
  if (parts.includes("tafsir")) renderTafsirs(d, mount, lang, focus);
  if (parts.includes("hadith")) renderHadithList(d, mount, lang);
  if (parts.includes("related")) {
    const rel = relatedFor(ayahId);
    if (rel.length) mount.appendChild(relatedSection(rel, lang, pr => openProof(mount._proofMount || mount, ayahId, lang, pr, mount._onProof), 3));
  }
}
function renderTafsirs(d, mount, lang, focus) {
  const th = el("h3", null, d.surahQ ? "Tafsir: introduction to the surah" : "Tafsir"); th.appendChild(el("small", null, `${d.tafsir.length} scholars`));
  mount.appendChild(th);
  if (d.surahQ && d.tafsir.length) mount.appendChild(el("p", "meta", "Each tafsir's opening passage on this surah, where it introduces the surah or explains it as a whole."));
  if (!d.tafsir.length) {
    mount.appendChild(el("p", "note", d.available.tafsir ? (d.surahQ ? "No introduction to this surah in our tafsirs yet." : "No tafsir for this ayah yet.") : "Tafsir not installed. Run: python scripts/import_tafsir.py"));
  } else {
    const tabs = el("div", "tabs"); tabs.setAttribute("role", "tablist");
    const pane = el("div"); mount.append(tabs, pane);
    const pick = t => {
      tabs.querySelectorAll("button").forEach(b => b.setAttribute("aria-selected", b.dataset.slug === t.slug));
      if (t.kind === "scan") { pane.replaceChildren(...scanView(t, focus && focus.agent === "tafheem" ? focus.source.split("|")[1] : null)); return; }
      const meta = el("p", "meta", t.scholar + (t.covers.length > 1 ? `, who explains ${coversLabel(t.covers)} together` : ""));
      if (focus && (focus.agent === "tafsir" || focus.agent === "namaz") && tabKey(t) === focus.source) {
        // The whole passage, with the agent's section marked: the reader sees where it sits.
        const tx = el("div", "tx " + dirClass(t.language));
        tx.append(t.text.slice(0, focus.start), el("mark", null, t.text.slice(focus.start, focus.end)), t.text.slice(focus.end));
        pane.replaceChildren(meta, tx);
        return;
      }
      pane.replaceChildren(meta, clipped(t.text, t.language));
    };
    for (const t of d.tafsir) {
      const b = el("button", null, `${t.name} (${LANG_LABEL[t.language]})`); b.type = "button"; b.dataset.slug = t.slug;
      b.setAttribute("role", "tab"); b.onclick = () => pick(t); tabs.appendChild(b);
    }
    const wanted = focus && d.tafsir.find(t => focus.agent === "tafheem" ? t.kind === "scan" : tabKey(t) === focus.source);
    pick(wanted || d.tafsir.find(t => t.language === lang) || d.tafsir[0]);
    if (!d.available.tafsir) mount.appendChild(el("p", "chip off", "Only Tafheem ul Quran is in this build. The other 8 tafsirs (Ibn Kathir, Maarif-ul-Quran, Bayan ul Quran, Fi Zilal and more) are not installed: on the laptop run python scripts/import_tafsir.py, then python scripts/build_mobile.py"));
    mount.appendChild(el("p", "src", "Typed tafsir texts are pasted from the Tafsir API (quran.com and Quranic Universal Library data). Not written by AI."));
  }
}
function renderHadithList(d, mount, lang) {
  const hh = el("h3", null, "Hadith"); hh.appendChild(el("small", null, `${d.hadith.length} linked`));
  mount.appendChild(hh);
  if (!d.hadith.length) {
    mount.appendChild(el("p", "note", d.available.hadith ? "No hadith linked to this ayah yet." : "Hadith not installed. Run: python scripts/import_hadith.py"));
  } else {
    const ayahLevel = d.hadith.filter(h => h.level === "ayah"), surahLevel = d.hadith.filter(h => h.level === "surah");
    if (ayahLevel.length) { mount.appendChild(el("p", "sublabel", "About this ayah")); ayahLevel.forEach(h => mount.appendChild(hadithCard(h, lang))); }
    if (surahLevel.length) { mount.appendChild(el("p", "sublabel", `About Surah ${d.surah.name}`)); surahLevel.forEach(h => mount.appendChild(hadithCard(h, lang))); }
    mount.appendChild(el("p", "src", "Hadith text pasted from the Hadith API (Bukhari, Muslim, Tirmidhi, Abu Dawud) with its grades. Each link has a checked reason. Not a fatwa."));
  }
}

// ---- The Ask page: a chat. Questions stay in this page's memory only (never saved or logged) ----
const CHAT = [];
let BUSY = false, PENDING_Q = null, STUDY_Q = null, STUDY_LANG_Q = null, ANSWER_UID = 0;
const EXAMPLES = ["Rahman ke baad Raheem kyun?", "Why is ayah 7 needed after ayah 6?", "سورۃ الفاتحہ کو ام القرآن کیوں کہتے ہیں؟", "ما معنى آمين؟", "I want to study Surah Al-Fatihah"];

async function answerFor(q) {
  const r = await rankQuestion(q);
  // Each model has its own "not sure" line, learned from the training questions.
  const d = POLCore.decide(POLCore.studyRule(q, r.top, MODEL.studyCues), r.minConfidence ?? MODEL.minConfidence, MODEL.notInLibrary);
  if (d.label.startsWith("Course:"))  // "I want to study ...": the study course, not one ayah
    return {course: true, question: q, answer: d.label, confidence: d.confidence, model: r.model, where: r.where};
  const ayah = DATA.ayahById[d.label] || null;
  const surahLabel = isSurahLabel(d.label) ? d.label : null;
  const surah = ayah ? DATA.surahOf(ayah.id)
    : surahLabel ? (DATA.pack.surahs.find(s => s.number === Number(surahLabel.slice(1))) || null) : null;
  let agents = null;
  if (AGENTS && (ayah || surahLabel)) {
    try { agents = AGENTS.answer(q, d.top, r.minConfidence ?? MODEL.minConfidence, langOf(q)); } catch (e) { agents = null; }
  }
  return {uid: ++ANSWER_UID, question: q, answer: d.label, confidence: d.confidence, top: d.top, ayah, surahLabel, agents,
          surah: surah && {number: surah.number, name: surah.name, arabic_name: surah.arabic_name, meaning: surah.meaning, ayat: (surah.ayat || []).length || surah.ayat},
          not_in_library: MODEL.notInLibrary, model: r.model, where: r.where};
}

function messageView(m) {
  if (m.role === "user") {
    const b = el("div", "msg user"); const t = el("p", scriptClass(m.text), m.text); t.dir = "auto"; b.appendChild(t); return b;
  }
  const a = el("div", "msg bot");
  if (m.pending) a.appendChild(el("p", "typing", "Finding the ayah and the passages…"));
  else if (m.error) { const c = el("div", "card err"); c.appendChild(el("p", null, "Something went wrong: " + m.error)); a.appendChild(c); }
  else a.appendChild(m.data.course ? courseInvite(m.data) : answerCard(m.data, true));
  return a;
}

// Updated when the server is found: short answers exist only online.
const welcomeText = () => "Write in Urdu, Roman Urdu, English or Arabic. You get the ayah and the scholars' own words from the tafsirs and hadith"
  + (writerReady() ? `, with a short answer by ${writerName()} where every sentence links to its passage.` : ".");
function chatWelcome() {
  const w = el("div", "welcome");
  w.append(el("h2", null, "Ask about Surah Al-Fatihah"),
    el("p", null, welcomeText()));
  w.lastChild.id = "welcome-text";
  const net = el("p", "net"); net.id = "net"; w.appendChild(net);
  const note = el("p", "note", "Not a fatwa service: for your own situation, ask a qualified scholar. Questions are not saved.");
  const ex = questionRows(); ex.classList.add("examples");
  w.append(ex, note);
  return w;
}

async function ask(q) {
  q = (q || "").trim(); if (!q || !DATA || BUSY) return;
  if (document.body.dataset.page !== "ask") { PENDING_Q = q; location.hash = "#/ask"; return; }
  BUSY = true;
  const thread = $("thread"), input = $("q"), go = $("go");
  thread.querySelector(".welcome")?.remove();
  const um = {role: "user", text: q}; CHAT.push(um); thread.appendChild(messageView(um));
  const bm = {role: "bot", pending: true}; CHAT.push(bm);
  const node = messageView(bm); thread.appendChild(node);
  $("newchat").hidden = false;
  input.value = ""; autosize(input); go.disabled = true;
  node.scrollIntoView({behavior: "smooth", block: "end"});
  try { bm.data = await answerFor(q); } catch (e) { bm.error = e.message; }
  bm.pending = false;
  if (bm.data && canSummarise(bm.data)) { bm.data.summary = {state: "pending"}; requestSummary(bm.data); }
  if (document.contains(node)) {
    const fresh = messageView(bm); node.replaceWith(fresh);
    fresh.previousElementSibling?.scrollIntoView({behavior: "smooth", block: "start"});
  }
  BUSY = false;
  if (document.contains(go)) { go.disabled = false; input.focus({preventScroll: true}); }
}

function autosize(t) { t.style.height = "auto"; t.style.height = Math.min(t.scrollHeight, 160) + "px"; }

const SEND_ICON = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M4 12l15-7-5 15-3-6-7-2z" fill="currentColor"/></svg>';
function renderAsk() {
  const wrap = el("section", "chat");
  const thread = el("div", "thread"); thread.id = "thread"; thread.setAttribute("aria-live", "polite");
  if (!CHAT.length) thread.appendChild(chatWelcome());
  else CHAT.forEach(m => thread.appendChild(messageView(m)));
  const form = el("form", "composer");
  const ta = el("textarea"); ta.id = "q"; ta.rows = 1; ta.maxLength = 500; ta.dir = "auto";
  ta.placeholder = "Ask about Surah Al-Fatihah"; ta.setAttribute("aria-label", "Your question");
  const go = el("button", "send"); go.id = "go"; go.type = "submit"; go.setAttribute("aria-label", "Send"); go.innerHTML = SEND_ICON;
  ta.addEventListener("input", () => autosize(ta));
  ta.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); } });
  form.addEventListener("submit", e => { e.preventDefault(); ask(ta.value); });
  form.append(ta, go);
  wrap.append(thread, form);
  VIEW.appendChild(wrap);
  showStatus();
  if (PENDING_Q) { const q = PENDING_Q; PENDING_Q = null; setTimeout(() => ask(q), 0); }
  else if (CHAT.length) thread.lastElementChild?.scrollIntoView({block: "end"});
  else ta.focus({preventScroll: true});
}

// ---- The Read page: an ayah player (one ayah at a time), the whole surah, and a tafsir sheet ----
let PLAYER = null, SHEET = null;
function closeSheet() {
  if (!SHEET) return;
  const {sheet, scrim, esc, back} = SHEET; SHEET = null;
  sheet.classList.remove("open"); scrim.classList.remove("open");
  document.removeEventListener("keydown", esc);
  setTimeout(() => { sheet.remove(); scrim.remove(); }, 320);
  if (back && document.contains(back)) back.focus({preventScroll: true});
}
function openSheet(title, content) {
  closeSheet();
  const scrim = el("div", "scrim"), sheet = el("div", "sheet");
  sheet.setAttribute("role", "dialog"); sheet.setAttribute("aria-modal", "true"); sheet.setAttribute("aria-label", title);
  const head = el("div", "sheet-head"), x = el("button", "circle"); x.type = "button"; x.innerHTML = svgIcon("close"); x.setAttribute("aria-label", "Close");
  head.append(el("h2", null, title), x);
  const body = el("div", "sheet-body"); body.appendChild(content);
  sheet.append(head, body);
  x.onclick = closeSheet; scrim.onclick = closeSheet;
  const esc = e => { if (e.key === "Escape") closeSheet(); };
  document.addEventListener("keydown", esc);
  SHEET = {sheet, scrim, esc, back: document.activeElement};
  document.body.append(scrim, sheet);
  requestAnimationFrame(() => { scrim.classList.add("open"); sheet.classList.add("open"); x.focus({preventScroll: true}); });
}
// An ayah's tafsirs, hadith and related ayat, in tabs (a related ayah's quote opens the Tafsir tab)
function ayahTabs(id, lang) {
  const d = detailsFor(id), uid = "s" + (++ANSWER_UID);
  const taf = el("div", "det"), had = el("div", "det"), rel = el("div", "det");
  taf.dataset.parts = "tafsir"; had.dataset.parts = "hadith"; rel.dataset.parts = "related";
  let tabs = null;
  rel._proofMount = taf; rel._onProof = () => tabs.show("tafsir");
  [taf, had, rel].forEach(m => renderDetails(id, m, lang));
  const panes = [{key: "tafsir", label: "Tafsir", count: d.tafsir.length, node: taf}];
  if (d.hadith.length) panes.push({key: "hadith", label: "Hadith", count: d.hadith.length, node: had});
  const nRel = relatedFor(id).length; if (nRel) panes.push({key: "related", label: "Related ayat", count: nRel, node: rel});
  tabs = tabSet(panes, uid);
  const frag = document.createDocumentFragment(); frag.append(tabs.bar, tabs.box);
  return frag;
}
const openAyahSheet = (ay, s) => openSheet(`${s.name} ${ay.id.slice(1)}`, ayahTabs(ay.id, "en"));

function renderRead(rest) {
  const all = DATA.pack.surahs;
  const s = all.find(x => x.number === Number(rest[0]));
  if (!s) {
    VIEW.append(el("h2", "page-h", "Read the Qur'an"),
      el("p", "lede", "One ayah at a time, with the Urdu of Maulana Maududi and the English of Saheeh International. Each ayah opens its tafsirs and hadith."));
    const list = el("div", "surah-list rows glass");
    all.forEach((x, i) => {
      const a = el("a", "row"); a.href = "#/read/" + x.number;
      const th = el("span", "thumb"); th.innerHTML = thumbArt(i + 2);
      const txt = el("span", "r-txt"); txt.append(el("span", "r-t", `${x.number}. ${x.name}`), el("span", "r-d", `${x.meaning}, ${x.ayat.length} ayat`));
      const g = el("span", "go"); g.innerHTML = PLAY;
      a.append(th, txt, el("span", "ar sar", x.arabic_name), g); list.appendChild(a);
    });
    VIEW.append(list, el("p", "note", "The app grows surah by surah. More surahs will be added one by one."));
    return;
  }
  if (rest[1] === "all") { readList(s, rest[2]); return; }
  const total = s.ayat.length, n = Math.min(Math.max(1, Number(rest[1]) || 1), total);
  const ay = s.ayat[n - 1];
  const go = k => { if (k >= 1 && k <= total && k !== n) location.replace(`#/read/${s.number}/${k}`); };
  const wrap = el("section", "player");
  const art = el("figure", "frame" + (ay.arabic.length > 70 ? " long" : ""));
  art.insertAdjacentHTML("afterbegin", archArt("xMidYMid"));
  const ar = el("div", "frame-ar", ay.arabic); ar.appendChild(el("span", "num", AR(n)));
  art.appendChild(ar);
  let x0 = null;  // swipe: left for the next ayah, right for the one before
  art.addEventListener("touchstart", e => { x0 = e.touches[0].clientX; }, {passive: true});
  art.addEventListener("touchend", e => { if (x0 === null) return; const dx = e.changedTouches[0].clientX - x0; x0 = null; if (Math.abs(dx) > 50) go(dx < 0 ? n + 1 : n - 1); });
  const head = el("div", "p-head"), t = el("div");
  t.append(el("h2", "p-title", s.name), el("p", "p-sub", `${s.meaning}, ayah ${n} of ${total}`));
  const lst = el("a", "circle"); lst.href = `#/read/${s.number}/all`; lst.innerHTML = svgIcon("list"); lst.setAttribute("aria-label", "The whole surah"); lst.title = "The whole surah";
  head.append(t, lst);
  const tr = el("div", "p-tr"); tr.append(el("p", "en", ay.english), el("p", "ur second", ay.urdu));
  const sc = el("div", "scrub"), r = el("input");
  r.type = "range"; r.min = "1"; r.max = String(total); r.step = "1"; r.value = String(n); r.setAttribute("aria-label", "Ayah");
  const fill = v => r.style.setProperty("--fill", ((v - 1) / Math.max(1, total - 1) * 100) + "%");
  fill(n); r.oninput = () => fill(Number(r.value)); r.onchange = () => go(Number(r.value));
  const ends = el("div", "ends"); ends.append(el("span", null, `Ayah ${n}`), el("span", null, `${total} ayat`));
  sc.append(r, ends);
  const ctl = el("div", "controls");
  const lesson = el("a", "circle sm"); lesson.href = `#/study/S${s.number}`; lesson.innerHTML = svgIcon("cap"); lesson.setAttribute("aria-label", "Study this surah"); lesson.title = "Study this surah";
  const prev = el("button", "circle"); prev.type = "button"; prev.innerHTML = svgIcon("prev"); prev.setAttribute("aria-label", "The ayah before"); prev.disabled = n === 1; prev.onclick = () => go(n - 1);
  const big = el("button", "big"); big.type = "button"; big.innerHTML = svgIcon("study"); big.setAttribute("aria-label", "Tafsir and hadith of this ayah");
  big.onclick = () => openAyahSheet(ay, s);
  const next = el("button", "circle"); next.type = "button"; next.innerHTML = svgIcon("next"); next.setAttribute("aria-label", "The next ayah"); next.disabled = n === total; next.onclick = () => go(n + 1);
  const askB = el("a", "circle sm"); askB.href = "#/ask"; askB.innerHTML = svgIcon("ask"); askB.setAttribute("aria-label", "Ask a question"); askB.title = "Ask a question";
  ctl.append(lesson, prev, big, next, askB);
  wrap.append(art, head, tr, sc, ctl);
  VIEW.appendChild(wrap);
  PLAYER = {go, n};
  if (rest[2] === "tafsir") setTimeout(() => openAyahSheet(ay, s), 60);
}
document.addEventListener("keydown", e => {
  if (!PLAYER || SHEET || document.body.dataset.page !== "read" || /input|textarea/i.test(e.target.tagName)) return;
  if (e.key === "ArrowRight") PLAYER.go(PLAYER.n + 1);
  if (e.key === "ArrowLeft") PLAYER.go(PLAYER.n - 1);
});
// The whole surah, ayah by ayah; each ayah opens its tafsir sheet or the player.
function readList(s, mark) {
  const top = el("div", "reader-head");
  const back = el("a", "back", "One ayah at a time"); back.href = `#/read/${s.number}`;
  top.append(back, surahFrame({number: s.number, name: s.name, arabic_name: s.arabic_name, meaning: s.meaning, ayat: s.ayat.length}, null, `Surah ${s.name}`, "h2"));
  VIEW.appendChild(top);
  const all = DATA.pack.surahs;
  const bism = all.find(x => x.number === 1)?.ayat[0]?.arabic;  // the Bismillah, from the library
  if (s.number !== 1 && s.number !== 9 && bism) VIEW.appendChild(el("p", "ar bism", bism));
  const list = el("div", "ayah-list glass");
  for (const ay of s.ayat) {
    const row = el("div", "ayah"); row.id = "a-" + ay.id.replace(":", "-"); row.appendChild(ayahBlock(ay, false));
    const acts = el("div", "acts");
    const b = el("button", "dbtn", "Tafsir and hadith"); b.type = "button"; b.onclick = () => openAyahSheet(ay, s);
    const o = el("a", "link", "Open"); o.href = `#/read/${s.number}/${ayahNo(ay.id)}`;
    acts.append(b, o); row.appendChild(acts); list.appendChild(row);
  }
  VIEW.append(list, el("p", "src", "Arabic from Tanzil (Uthmani text). Urdu: Maulana Maududi. English: Saheeh International."));
  if (mark) {
    const id = `Q${s.number}:${mark}`; highlight(id);
    setTimeout(() => document.getElementById(rowId(id))?.scrollIntoView({block: "center"}), 0);
  }
}

// ---- The Study page: the courses, then one course ----
function renderStudy(rest) {
  const label = rest[0], mode = rest[1] || label;
  if (label && DATA.study && DATA.study.surahs[label]) {
    const course = DATA.study.surahs[label];
    const back = el("a", "back", "All courses"); back.href = "#/study";
    const modes = el("nav", "segmented"); modes.setAttribute("aria-label", "Course view");
    for (const [m, t] of [[label, "Lessons"], ["tafsir", "Tafsir"], ["hadith", "Hadith"], ["related", "Related ayat"], ["namaz", "Namaz"]]) {
      const a = el("a", null, t); a.href = `#/study/${label}${m === label ? "" : "/" + m}`;
      if (mode === m) a.setAttribute("aria-current", "page");
      modes.appendChild(a);
    }
    const h = el("h2", "page-h", `Study Surah ${course.name}`); h.appendChild(el("span", "ar", course.arabic_name));
    STUDY_LANG_Q = STUDY_Q;
    VIEW.append(back, h, el("p", "sub", `${course.meaning}, ${course.ayat} ayat`), modes, courseView(label, mode, STUDY_Q));
    STUDY_Q = null;
    return;
  }
  VIEW.append(el("h2", "page-h", "Courses"),
    el("p", "lede", "A course for each surah: first the introduction, then one lesson for every ayah, with Maududi's notes, the other tafsirs, the hadith and the questions they answer."));
  for (const [id, c] of Object.entries((DATA.study || {surahs: {}}).surahs)) {
    const done = loadProgress(id);
    const tile = el("div", "course-tile glass");
    tile.insertAdjacentHTML("afterbegin", archArt("xMaxYMid"));
    const prog = el("div", "progress");
    const bar = el("span", "bar"); const fill = el("i"); fill.style.width = Math.round(100 * done.size / c.counts.lessons) + "%"; bar.appendChild(fill);
    prog.append(el("span", null, `${done.size} of ${c.counts.lessons} lessons studied`), bar);
    const go = el("a", "btn", done.size ? "Continue the course" : "Start the course"); go.href = "#/study/" + id;
    const t = el("a", "btn ghost", "Tafsir"); t.href = `#/study/${id}/tafsir`;
    const h = el("a", "btn ghost", "Hadith"); h.href = `#/study/${id}/hadith`;
    const r = el("a", "btn ghost", "Related ayat"); r.href = `#/study/${id}/related`;
    const nz = el("a", "btn ghost", "Namaz"); nz.href = `#/study/${id}/namaz`;
    const acts = el("div", "acts"); acts.append(go, t, h, r, nz);
    tile.append(el("div", "ar tile-ar", c.arabic_name), el("h3", null, `Surah ${c.name}`),
      el("p", "meta", `${c.counts.lessons} lessons, ${c.counts.tafsirs} tafsirs, ${c.counts.hadith} hadith, ${c.counts.questions} questions`),
      prog, acts);
    VIEW.appendChild(tile);
  }
  VIEW.appendChild(el("p", "note", "The app grows surah by surah: the next surah gets its course when its tafsirs and questions are ready."));
}

// ---- The Library page: what the app holds and where it comes from ----
function renderLibrary() {
  VIEW.append(el("h2", "page-h", "What the app holds"),
    el("p", "lede", "Everything an answer shows comes from these sources, exactly as published. The model only chooses where to look."));
  const sec = (title, ...kids) => { const s = el("section", "lib glass"); s.append(el("h3", null, title), ...kids); VIEW.appendChild(s); };
  const rows = items => { const ul = el("ul", "lib-list"); items.forEach(([a, b]) => { const li = el("li"); li.append(el("strong", null, a), el("span", null, b)); ul.appendChild(li); }); return ul; };
  sec("The Qur'an", rows([["Arabic", "Tanzil, Uthmani text"], ["Urdu", "Maulana Syed Abul A'la Maududi, via Tanzil"], ["English", "Saheeh International, via Tanzil"]]));
  const tafsirs = (DATA.study && Object.values(DATA.study.surahs)[0]?.tafsirs) || [];
  sec(`Tafsirs (${tafsirs.length})`, rows(tafsirs.map(t => [t.name, `${t.scholar}, ${LANG_NAME[t.language]}`])),
    ...(DATA.details.available.tafsir ? [] : [el("p", "chip off", "Only Tafheem ul Quran is in this build. On the laptop run python scripts/import_tafsir.py, then python scripts/build_mobile.py")]));
  const hs = Object.values(DATA.details.hadith);
  const byColl = {}; hs.forEach(h => { (byColl[h.collection_name] ||= []).push(h.display_number); });
  sec(`Hadith (${hs.length})`, rows(Object.entries(byColl).map(([c, n]) => [c, n.join(", ")])),
    el("p", "meta", "A hadith is linked to an ayah or to the surah only with a checked proof: it quotes the ayah, names the surah, or a tafsir cites it."));
  const rl = (DATA.related && DATA.related.links) || [];
  if (rl.length) {
    const nProofs = rl.reduce((n, x) => n + x.proofs.length, 0);
    const bySrc = {}; rl.forEach(x => x.proofs.forEach(p => { bySrc[p.name] = (bySrc[p.name] || 0) + 1; }));
    sec(`Related ayat (${rl.length})`, el("p", "meta", `Ayat from ${Object.keys(DATA.related.surahs).length} other surahs that explain Al-Fatihah or one of its ayat, like Al-Hijr 15:87 on "the seven oft-repeated". A link is kept only when a tafsir in the library quotes or names the ayah while it explains Al-Fatihah: the quote must be word for word in the stored tafsir, and its Arabic must be in that ayah (or the tafsir gives the ayah's number). ${nProofs} such quotes.`),
      rows(Object.entries(bySrc).sort((a, b) => b[1] - a[1]).map(([k, v]) => [k, `${v} related ayat`])),
      el("p", "meta", "Their Arabic is from Tanzil (as for every ayah), the Urdu by Maulana Maududi and the English by Saheeh International."));
  }
  const bk = DATA.build && DATA.build.books;
  const chk = el("p", "meta", bk ? `${bk.count.toLocaleString("en")} hadith from ${bk.books} books (Bukhari, Muslim, Abu Dawud, Tirmidhi, Nasa'i, Ibn Majah, Muwatta Malik and three forties), in Arabic, English and Urdu, with the grades the scholars gave them. ` : "Not in this build: on the laptop run python scripts\\fetch_hadith_books.py, then build_mobile.py. ");
  if (bk) { const a = el("a", null, "Check a hadith"); a.href = "#/check"; chk.appendChild(a); }
  sec("Hadith checker", chk, el("p", "meta", "It finds a hadith and counts the scholars' recorded grades (Sahih or Hasan = accepted). It does not judge a hadith itself, and it does not rate narrators yet."));
  const nz = namazData();
  if (nz) {
    sec("Namaz", el("p", "meta", `What the app holds about Al-Fatihah in namaz: ${namazRelated().length} related ayat (like Al-A'raf 7:204), ${nz.hadith.length} hadith and ${nz.study.length} tafsir sections. They are found by the words in each text (نماز، رکعت، مقتدی، الصلاة، salah, rak'ah), not chosen by AI; the Topic column of the related-ayat file can mark more.`),
      el("p", "meta", NAMAZ_NOTE));
  }
  const how = el("ol", "how");
  ["The question model chooses the ayah, the whole surah or a study course, or says the app does not have it.",
   "Three agents bring the passages that answer it: one for Maududi's Tafheem, one for the other tafsirs, one for the hadith.",
   "The related-ayat agent adds ayat from elsewhere in the Quran that the tafsirs quote to explain that ayah or the surah, closest to the question first.",
   "For a question about namaz, the namaz agent adds the tafsirs' sections about Al-Fatihah in namaz, and the hadith and related ayat about namaz come first.",
   "A checker keeps a passage only if it is exactly the stored text.",
   "Online, an AI model (Gemini or Claude, whichever key the server has) writes a short answer from those passages only. Every sentence links to the passage it comes from, and a checker removes any sentence without a source and any quote of the Qur'an or a hadith."].forEach(t => how.appendChild(el("li", null, t)));
  const w = SERVER && SERVER.writer;
  sec("How an answer is made", how, el("p", "meta", "Questions are not saved or logged. The chat is forgotten when you close the app."),
    el("p", "meta", `For the short answer, your question and its passages are sent to ${writerCompany()}` + (w && w.provider === "gemini" ? ". With a free Gemini key, Google may use what is sent to improve its products." : ".")
      + " Offline, or without a key on the server, there is no short answer and nothing is sent."),
    Object.assign(el("p"), {id: "short-chip"}),
    el("p", "meta", "Not a fatwa service. The app shows what the Qur'an and the scholars say; for your own situation, ask a qualified scholar."));
  const row = el("div", "theme-row");
  for (const [t, label] of [["night", "Night"], ["day", "Day"], ["auto", "Same as the phone"]]) {
    const b = el("button", "chip-btn", label); b.type = "button"; b.dataset.t = t;
    b.setAttribute("aria-pressed", String(t === themeChoice())); b.onclick = () => setTheme(t); row.appendChild(b);
  }
  sec("Appearance", el("p", "meta", "Night is the app's own look: dawn light in a quiet room. The choice is saved on this device only."), row);
  // The laptop: short answers and the hadith microphone run there
  const inp = el("input", "lap-in"); inp.type = "url"; inp.inputMode = "url"; inp.placeholder = "https://….trycloudflare.com";
  inp.value = savedServer(); inp.setAttribute("aria-label", "The laptop's address");
  const con = el("button", "btn", "Connect"); con.type = "button";
  const st = el("p", "meta lap-st"); st.id = "lap-st"; st.setAttribute("aria-live", "polite");
  con.onclick = async () => {
    const u = inp.value.trim().replace(/\/+$/, "");
    if (u && !/^https?:\/\/[^\s/]+\.[^\s]+$/.test(u)) { LAP_NOTE = null; st.textContent = "Paste the whole address, starting with https://"; return; }
    try { if (u) localStorage.setItem("pol.server", u); else localStorage.removeItem("pol.server"); } catch (e) { /* private mode */ }
    if (!u) { LAP_NOTE = null; SERVER = null; showStatus(); return findServer(); }
    st.textContent = "Connecting… (up to 15 seconds)";
    con.disabled = true;
    const r = await probeServer(u);
    con.disabled = false;
    LAP_NOTE = r.ok ? null : {url: u, why: r.why};
    if (r.ok) { clearTimeout(FIND_TIMER); SERVER = serverFrom(u, r.h); }
    showStatus();
  };
  const lrow = el("div", "lap-row"); lrow.append(inp, con);
  sec("Your laptop", el("p", "meta", "Short answers and the hadith microphone run on your laptop. Start it there with python scripts/go_online.py. When it says ONLINE, paste the https address it prints here and tap Connect. Saved on this device only."), lrow, st);
  const m = el("p", "meta"); m.id = "model";
  sec("This build", m);
  showStatus();
}

// ---- The Home page ----

// ---- Check a hadith: the authenticator (app/js/pol-authenticator.js) ----
// It finds the hadith in the 9 books and shows how the scholars graded it. The number out of
// 10 is only their agreement, counted from the recorded grades; the app does not judge.
let AUTH = null, AUTH_ERR = "";
const CHECK_EXAMPLES = ["Abu Dawud 604", "لا صلاة لمن لم يقرأ بفاتحة الكتاب", "Actions are judged by intentions", "Tirmidhi 311", "حب الوطن من الإيمان"];
const VERDICT = {
  accept: "The scholars who graded it accept it (Sahih or Hasan).",
  weak: "The scholars who graded it do not accept it (weak).",
  differ: "The scholars differ about it.",
  none: "No grade for it is recorded in these books.",
};
const NOTE_TEXT = {
  companion: "Some grades say these are the words of a Companion or a Successor (mawquf, maqtu'), not of the Prophet ﷺ.",
  chain: "Some grades are about the chain (isnad) only.",
  other: "A grade the app does not count (such as Mursal) is shown but left out of the number.",
};
function scoreTone(s) { return s === null ? "none" : s >= 8 ? "good" : s >= 5 ? "mid" : "low"; }
function matchLabel(m, bySound = false) {
  if (m === null) return "Found by its reference";
  const p = Math.round(m * 100);
  if (bySound) return (m >= 0.99 ? "Sounds the same" : "Sounds close") + `, ${p}% of the sounds`;
  return (m >= 0.9 ? "Exact match" : m >= 0.6 ? "Close match" : "Partial match") + `, ${p}% of your words`;
}
const isRoman = q => /[a-z]/i.test(q) && !/[\u0600-\u06ff]/.test(q);
async function openAuth() {
  if (AUTH) return AUTH;
  const a = new POLAuth.Authenticator(name => getJSON(`data/books/${name}`, {}, 120000));
  await a.open();
  AUTH = a;
  return a;
}
function renderCheck(parts) {
  const q0 = parts.length ? decodeURIComponent(parts.join("/")) : "";
  const card = el("section", "card check");
  card.appendChild(el("h2", null, "Check a hadith"));
  card.appendChild(el("p", "meta", "Paste a hadith in Arabic, English or Urdu (also written in English letters, the way it sounds), or type a reference like \u201cAbu Dawud 604\u201d. The app finds it in the 9 books and shows how the scholars graded it."));
  const form = el("form", "check-form");
  const ta = el("textarea"); ta.rows = 3; ta.dir = "auto"; ta.placeholder = "Paste a hadith or type a reference"; ta.value = q0;
  ta.setAttribute("aria-label", "A hadith or a reference");
  const go = el("button", "btn", "Check"); go.type = "submit";
  const err = el("p", "field-err"); err.id = "check-err"; err.setAttribute("aria-live", "polite"); ta.setAttribute("aria-describedby", "check-err");
  const mic = el("button", "circle mic"); mic.type = "button"; mic.innerHTML = svgIcon("mic");
  mic.setAttribute("aria-label", "Listen to a hadith"); mic.title = "Listen to a hadith in a video";
  const row = el("div", "form-acts"); row.append(go, mic, el("span", "meta", "or listen to a video"));
  const panel = el("div", "listen"); panel.hidden = true; panel.setAttribute("aria-live", "polite");
  mic.onclick = () => listenFor(ta, panel, mic);
  form.append(ta, err, row, panel);
  form.addEventListener("submit", e => {
    e.preventDefault();
    const q = ta.value.trim();
    if (!q) { err.textContent = "Paste a hadith or type a reference first."; ta.focus(); return; }
    location.hash = "#/check/" + encodeURIComponent(q);
  });
  ta.addEventListener("input", () => { err.textContent = ""; });
  card.appendChild(form);
  if (q0 && HEARD && HEARD.text === q0) {
    form.appendChild(el("p", "heard", `Heard in ${HEARD.language_name} by ${HEARD.model} from ${HEARD.seconds} seconds of sound. If a word is wrong, correct it and press Check.`));
  }
  const ex = el("div", "chips"); ex.appendChild(el("span", "meta", "Try:"));
  for (const x of CHECK_EXAMPLES) { const a = el("a", "chip", x); a.href = "#/check/" + encodeURIComponent(x); a.dir = "auto"; ex.appendChild(a); }
  card.appendChild(ex);
  VIEW.appendChild(card);
  const out = el("div", "check-out"); VIEW.appendChild(out);
  if (q0) runCheck(q0, out);
  else out.appendChild(el("p", "note", "The app does not decide whether a hadith is authentic: grading is the work of the scholars of hadith. It finds the hadith and counts what they said."));
}
// ---- Listening: the microphone hears a hadith in a video; Whisper on the laptop writes it ----
// (pol/listen.py). The text goes into the box, where the person can correct it, then the
// checker looks it up. The sound goes to the laptop only and is not saved; nothing is kept.
let HEARD = null, RECORDING = null;
const LISTEN_SECONDS = 30;
const listenReady = () => !!(SERVER && SERVER.listen && SERVER.listen.ready);
function listenNote(panel, text, cls = "") {
  panel.hidden = false; panel.className = "listen " + cls; panel.replaceChildren(el("p", null, text));
}
async function listenFor(ta, panel, mic) {
  if (RECORDING) { RECORDING.stop(); return; }
  if (SERVER && !listenReady()) {  // Whisper may have finished loading since the app started
    try { const h = await getJSON(SERVER.url + "/health", {}, 5000); SERVER.listen = h.listen || null; } catch (e) { /* as before */ }
  }
  if (!listenReady()) {
    listenNote(panel, SERVER
      ? `Listening is off on the laptop: ${(SERVER.listen && SERVER.listen.why) || "an older server"}.`
      : "Listening runs on the laptop: start it there with python scripts/go_online.py (with Whisper: pip install faster-whisper \"av<19\"), then open the app again.", "off");
    return;
  }
  if (!navigator.mediaDevices || !window.MediaRecorder) {
    listenNote(panel, "This browser cannot use the microphone. Open the app from its https address, or in Chrome.", "off");
    return;
  }
  let stream;
  try {
    // No echo cancelling or noise removal: they treat a video's voice as noise.
    stream = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: false, noiseSuppression: false, autoGainControl: true}});
  } catch (e) {
    listenNote(panel, "The app may not use the microphone. Allow it for this app (in the phone's settings, or the browser's address bar), then try again.", "off");
    return;
  }
  const type = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"].find(t => MediaRecorder.isTypeSupported(t)) || "";
  const rec = new MediaRecorder(stream, type ? {mimeType: type} : undefined), chunks = [];
  RECORDING = rec;
  // The panel: a moving level, the time, and a button to stop
  panel.hidden = false; panel.className = "listen on";
  const meter = el("div", "meter"); for (let i = 0; i < 18; i++) meter.appendChild(el("i"));
  const time = el("span", "l-time", `0:00 / 0:${LISTEN_SECONDS}`);
  const stop = el("button", "btn", "Stop and check"); stop.type = "button"; stop.onclick = () => rec.stop();
  const cancel = el("button", "link", "Cancel"); cancel.type = "button"; cancel.onclick = () => { rec.cancelled = true; rec.stop(); };
  const acts = el("div", "form-acts"); acts.append(stop, cancel);
  panel.replaceChildren(el("p", "l-head", "Listening… play the video near the phone."), meter, time, acts,
    el("p", "meta", "Up to 30 seconds. The sound goes to your laptop only and is not saved."));
  mic.classList.add("rec"); mic.setAttribute("aria-label", "Stop listening");
  let ctx = null, raf = 0;
  try {
    ctx = new (window.AudioContext || window.webkitAudioContext)();
    const an = ctx.createAnalyser(); an.fftSize = 64; ctx.createMediaStreamSource(stream).connect(an);
    const buf = new Uint8Array(an.frequencyBinCount), bars = [...meter.children];
    const draw = () => { an.getByteFrequencyData(buf); bars.forEach((b, i) => { b.style.transform = `scaleY(${Math.max(.08, buf[i + 1] / 255)})`; }); raf = requestAnimationFrame(draw); };
    draw();
  } catch (e) { /* no level meter: the recording still works */ }
  const t0 = Date.now();
  const tick = setInterval(() => {
    const sec = Math.floor((Date.now() - t0) / 1000);
    time.textContent = `0:${String(sec).padStart(2, "0")} / 0:${LISTEN_SECONDS}`;
    if (sec >= LISTEN_SECONDS && rec.state === "recording") rec.stop();
  }, 250);
  rec.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); };
  rec.onstop = async () => {
    clearInterval(tick); cancelAnimationFrame(raf); if (ctx) ctx.close();
    stream.getTracks().forEach(t => t.stop());
    RECORDING = null; mic.classList.remove("rec"); mic.setAttribute("aria-label", "Listen to a hadith");
    if (rec.cancelled) { panel.hidden = true; return; }
    if (Date.now() - t0 < 1500 || !chunks.length) { listenNote(panel, "That was too short. Play the part where the hadith is said, then stop.", "off"); return; }
    const blob = new Blob(chunks, {type: rec.mimeType || type || "audio/webm"});
    listenNote(panel, "Turning the speech into text on the laptop…", "busy");
    let r;
    try {
      r = await getJSON(SERVER.url + "/transcribe", {method: "POST", headers: {"Content-Type": blob.type}, body: blob}, 180000);
    } catch (e) {
      listenNote(panel, "The laptop could not turn the sound into text just now. Try again, closer to the sound.", "off");
      return;
    }
    if (!r.text || r.text.trim().split(/\s+/).length < 2) {
      listenNote(panel, "Nothing clear was heard. Bring the phone closer to the sound, or turn it up, and try again.", "off");
      return;
    }
    HEARD = {...r, text: r.text.trim()};
    ta.value = HEARD.text;
    location.hash = "#/check/" + encodeURIComponent(HEARD.text);
  };
  rec.start(1000);
}

async function runCheck(q, out) {
  out.replaceChildren(el("p", "note", AUTH ? "Searching the 9 books…" : "Opening the 9 books… The first time takes a few seconds."));
  let r;
  try { r = await (await openAuth()).check(q); }
  catch (e) {
    out.replaceChildren(el("p", "note", "The 9 books are not in this build. On the laptop run: python scripts\\fetch_hadith_books.py, then python scripts\\build_mobile.py"));
    return;
  }
  if (location.hash !== "#/check/" + encodeURIComponent(q)) return;  // the person moved on
  out.replaceChildren();
  if (r.kind === "short") {
    out.appendChild(el("p", "note warn", "Paste more of the hadith: at least 3 words that are not very common, or a reference like \u201cBukhari 756\u201d."
      + (isRoman(q) ? " In English letters the app needs a longer part, because many hadith sound alike in a few words." : "")));
    return;
  }
  if (r.kind === "none") {
    const box = el("section", "card verdict none");
    box.appendChild(el("h3", null, "Not found in the 9 books"));
    if (r.reference) {
      const b = AUTH.books.find(x => x.slug === r.reference[0]);
      box.appendChild(el("p", null, `${b ? b.name : r.reference[0]} has no hadith ${r.reference[1]} in the numbering the app uses (the one sunnah.com uses).`));
    }
    box.appendChild(el("p", null, "That does not prove it is weak or made up: it may be in another book (Musnad Ahmad, Mustadrak al-Hakim, …), worded differently, or not a hadith at all. The app can't say. Ask a scholar before you share it as a hadith."));
    if (isRoman(q) && !r.reference) box.appendChild(el("p", "meta", "Written in English letters? The app compared how it sounds with the Arabic and the Urdu. A meaning in Roman Urdu is only found when it is close to the book's Urdu translation: try the Arabic, English or Urdu text."));
    out.appendChild(box);
    return;
  }
  if (r.by === "sound") out.appendChild(el("p", "note warn", "Found by how it sounds: you wrote it in English letters, so the app compared the sounds with the Arabic and Urdu texts. Read the hadith below and make sure it is the one you mean."));
  out.appendChild(finalCard(r));
  r.results.forEach((x, i) => out.appendChild(checkResult(x, i === 0 && r.results.length > 1 ? `${r.results.length} narrations have this number` : "", r.by === "sound")));
  if (r.also.length) {
    const h = el("h3", "also-h", "Also in these books"); h.appendChild(el("small", null, String(r.also.length)));
    out.append(h, el("p", "meta", "\u201cSame hadith\u201d: the texts match both ways, so its grades count in the number above. The others are similar or longer narrations, each with its own grades."));
    for (const x of r.also) out.appendChild(alsoRow(x));
  }
  out.appendChild(el("p", "note", "Not a ruling. The number only counts the grades recorded in the Hadith API (public domain). Ask a scholar before acting on a hadith."));
}
function finalCard(r) {
  const f = r.final, tone = scoreTone(f ? f.score : null);
  const box = el("section", "card verdict " + tone);
  const big = el("div", "score"); big.style.setProperty("--p", f && f.score !== null ? f.score * 10 : 0);
  big.append(el("strong", null, f && f.score !== null ? String(f.score).replace(/\.0$/, "") : "–"), el("span", null, "/10"));
  const txt = el("div", "v-txt");
  txt.append(el("p", "v-label", "Agreement of the scholars"), el("p", "v-line", VERDICT[f ? f.verdict : "none"]));
  if (f && f.counted) txt.appendChild(el("p", "meta", `${f.accepted} of ${f.counted} grades accept it, in ${f.books.join(", ")}.`));
  else if (f) txt.appendChild(el("p", "meta", "Look at the other books below: they may give grades."));
  const bar = el("div", "bar"); const fill = el("span"); fill.style.width = (f && f.score !== null ? f.score * 10 : 0) + "%"; bar.appendChild(fill);
  box.append(big, txt, bar);
  return box;
}
function checkResult(x, note, bySound = false) {
  const wrap = el("section", "card check-hit");
  const head = el("div", "hit-head");
  head.append(el("span", "match", matchLabel(x.match, bySound)));
  if (note) head.appendChild(el("span", "meta", note));
  wrap.appendChild(head);
  const h = {collection: x.book, collection_name: x.book_name, display_number: x.display,
    grades: x.agreement.rows.filter(r => !r.book).map(r => ({name: r.name, grade: r.grade})),
    book: x.chapter, book_name: x.section, in_book: x.in_book, texts: x.texts, noCheck: true};
  const card = hadithCard(h, x.language || "en");
  wrap.appendChild(card);
  const a = x.agreement;
  const g = el("div", "grades-list");
  g.appendChild(el("p", "v-label", a.score === null ? "Grades: none recorded" : `This narration: ${String(a.score).replace(/\.0$/, "")}/10 (${a.accepted} of ${a.counted} accept it)`));
  const ul = el("ul");
  for (const r0 of a.rows) {
    const li = el("li", "g-" + r0.kind);
    li.append(el("span", "g-mark", r0.kind === "accepted" ? "✓" : r0.kind === "not" ? "✗" : "–"), el("span", null, `${r0.name}: ${r0.grade}`));
    if (r0.book) li.appendChild(el("span", "meta", "(the scholars accept the hadith of this book as sahih)"));
    ul.appendChild(li);
  }
  g.appendChild(ul);
  for (const n of a.notes) g.appendChild(el("p", "meta", NOTE_TEXT[n]));
  wrap.appendChild(g);
  const c = x.chain;
  if (c.companion || c.narrators.length) {
    const nb = el("div", "chain");
    nb.appendChild(el("p", "v-label", "Who narrated it"));
    if (c.companion) nb.appendChild(el("p", null, "Narrated by: " + c.companion));
    if (c.narrators.length) {
      const ch = el("p", "ar chain-ar"); ch.dir = "rtl";
      ch.textContent = c.narrators.join(" ← ") + " ← " + "النبي ﷺ";
      nb.appendChild(ch);
    }
    nb.appendChild(el("p", "meta", "The chain as written in the hadith, read by the app (it may miss a name). The app does not rate narrators: that needs a narrator (rijal) source, which it does not have yet. The scholars' grades above already weigh the narrators."));
    wrap.appendChild(nb);
  }
  return wrap;
}
function alsoRow(x) {
  const row = el("div", "also-row");
  const b = el("button", "also-b"); b.type = "button"; b.setAttribute("aria-expanded", "false");
  const s = x.agreement.score;
  b.append(el("span", "ref", `${x.book_name} ${x.display}`), el("span", "meta", matchLabel(x.match)),
    el("span", "pill " + scoreTone(s), s === null ? "no grade" : `${String(s).replace(/\.0$/, "")}/10`));
  if (x.same) b.appendChild(el("span", "pill same", "same hadith"));
  const body = el("div"); body.hidden = true;
  b.onclick = () => {
    body.hidden = !body.hidden; b.setAttribute("aria-expanded", String(!body.hidden));
    if (!body.childNodes.length) body.appendChild(checkResult(x, ""));
  };
  row.append(b, body);
  return row;
}

// ---- Home: the day in the Hijri calendar, the ayah of the day, the way into each part ----
function hijriToday() {
  try {
    const f = new Intl.DateTimeFormat("en-u-ca-islamic-umalqura", {weekday: "long", day: "numeric", month: "long", year: "numeric"});
    if (f.resolvedOptions().calendar !== "islamic-umalqura") return null;
    const p = Object.fromEntries(f.formatToParts(new Date()).map(x => [x.type, x.value]));
    return `${p.weekday}, ${p.day} ${p.month} ${p.year} AH`;
  } catch (e) { return null; }
}
const LANG_WORD = {en: "English", ru: "Roman Urdu", ur: "Urdu", ar: "Arabic"};
// The example questions as rows: a small picture, the question, its language, a round button.
function questionRows() {
  const box = el("div", "rows glass");
  EXAMPLES.forEach((q, i) => {
    const b = el("button", "row"); b.type = "button";
    const th = el("span", "thumb"); th.innerHTML = thumbArt(i);
    const txt = el("span", "r-txt"); const t = el("span", "r-t " + (scriptClass(q) || ""), q); t.dir = "auto";
    txt.append(t, el("span", "r-d", LANG_WORD[readerLang(q)] || ""));
    const g = el("span", "go"); g.innerHTML = PLAY;
    b.append(th, txt, g); b.onclick = () => ask(q); box.appendChild(b);
  });
  return box;
}
function renderHome() {
  const hero = el("section", "home-hero");
  hero.insertAdjacentHTML("afterbegin", oliveSprig());
  const hj = hijriToday();
  if (hj) { const p = el("p", "hijri"); p.innerHTML = '<svg class="moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 3.5a8.5 8.5 0 1 0 5.5 14.5A7 7 0 0 1 15 3.5z"/></svg>'; p.append(hj); hero.appendChild(p); }
  hero.append(el("h1", null, "Assalamu alaikum"),
    el("p", null, "A quiet place to understand the Qur'an, in the scholars' own words."));
  VIEW.appendChild(hero);
  // The ayah of the day: one of the surah's ayat, a new one each day (from the library)
  const s = DATA.pack.surahs[0];
  const day = Math.floor((Date.now() - new Date().getTimezoneOffset() * 60000) / 86400000);
  const ay = s.ayat[day % s.ayat.length], n = ayahNo(ay.id), dd = detailsFor(ay.id);
  const fc = el("section", "feature glass");
  fc.insertAdjacentHTML("afterbegin", archArt("xMaxYMid"));
  const lab = el("p", "label"); const l1 = el("span"); l1.innerHTML = STAR; l1.append("Ayah of the day");
  const open = el("a"); open.href = `#/read/${s.number}/${n}`; open.innerHTML = svgIcon("arrow"); open.setAttribute("aria-label", "Open the ayah");
  lab.append(l1, open);
  const far = el("p", "f-ar", ay.arabic); far.appendChild(el("span", "num", AR(n)));
  const go = el("a", "btn"); go.href = `#/read/${s.number}/${n}/tafsir`; go.innerHTML = svgIcon("study"); go.append("Read its tafsir");
  fc.append(lab, far, el("p", "f-tr", ay.english),
    el("p", "f-meta", `${s.name} ${s.number}:${n}, with ${dd.tafsir.length} tafsirs` + (dd.hadith.length ? ` and ${dd.hadith.length} hadith` : "")), go);
  VIEW.appendChild(fc);
  // Ask straight away
  const form = el("form", "quick glass");
  const inp = el("input"); inp.type = "text"; inp.placeholder = `Ask about Surah ${s.name}`; inp.dir = "auto"; inp.setAttribute("aria-label", "Ask a question");
  const send = el("button", "send"); send.type = "submit"; send.setAttribute("aria-label", "Ask"); send.innerHTML = SEND_ICON;
  form.append(inp, send); form.addEventListener("submit", e => { e.preventDefault(); ask(inp.value); });
  VIEW.appendChild(form);
  // Continue the course
  const course = DATA.study && Object.entries(DATA.study.surahs)[0];
  if (course) {
    const [cid, c] = course, done = loadProgress(cid), total = c.counts.lessons;
    const nextL = c.lessons.find(l => !done.has(l.id));
    const h = el("div", "sec-h"); const ha = el("a", null, "All courses"); ha.href = "#/study";
    h.append(el("h2", null, "Continue studying"), ha);
    const box = el("div", "rows glass");
    const row = el("a", "row"); row.href = "#/study/" + cid;
    const ring = el("span", "ring"); ring.style.setProperty("--p", Math.round(100 * done.size / total)); ring.appendChild(el("span", null, `${done.size}/${total}`));
    const txt = el("span", "r-txt"); txt.append(el("span", "r-t", nextL ? `Surah ${c.name}: ${nextL.title}` : `Surah ${c.name}: every lesson studied`),
      el("span", "r-d", `${done.size} of ${total} lessons studied`));
    const g = el("span", "go"); g.innerHTML = PLAY;
    row.append(ring, txt, g); box.appendChild(row);
    VIEW.append(h, box);
  }
  // Questions to begin with
  const h2 = el("div", "sec-h"); h2.appendChild(el("h2", null, "Begin with a question"));
  VIEW.append(h2, questionRows(), el("p", "note", `The app grows surah by surah. Surah ${s.name} is the first.`));
}

// ---- Pages ----
const ICONS = {
  home: '<path d="M4 20.5V10.8L12 4l8 6.8v9.7h-5.2v-5.6H9.2v5.6z"/>',
  ask: '<path d="M4.5 6.8A2.8 2.8 0 0 1 7.3 4h9.4a2.8 2.8 0 0 1 2.8 2.8v6.4a2.8 2.8 0 0 1-2.8 2.8H11l-4.6 3.8V16A2.8 2.8 0 0 1 4.5 13.2z"/>',
  study: '<path d="M12 6.8c-2.2-1.6-5.3-2.1-8-1.6V18c2.7-.5 5.8 0 8 1.6 2.2-1.6 5.3-2.1 8-1.6V5.2c-2.7-.5-5.8 0-8 1.6zM12 6.8v12.8"/>',
  read: '<path d="M3.5 8.6c2.8-1.7 5.7-1.7 8.5 0 2.8-1.7 5.7-1.7 8.5 0M12 8.6v3.2"/><path d="M6.5 11.8 17.5 20.5M17.5 11.8 6.5 20.5"/>',
  check: '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
  namaz: '<path d="M6 21V9.6C6 7 8.6 4.9 12 3.5c3.4 1.4 6 3.5 6 6.1V21z"/><path d="M9.6 21v-5.4c0-1.4 1-2.5 2.4-3.1 1.4.6 2.4 1.7 2.4 3.1V21"/>',
  library: '<path d="M5 4.5h3v15H5zM10 4.5h3v15h-3zM15.2 5.3l2.9-.8 3.3 14.4-2.9.8z"/>',
  list: '<path d="M9 6.5h11M9 12h11M9 17.5h11M4.5 6.5h.01M4.5 12h.01M4.5 17.5h.01"/>',
  prev: '<path d="M17.5 6.5v11L9 12z" fill="currentColor" stroke="none"/><path d="M6.5 6v12"/>',
  next: '<path d="M6.5 6.5v11L15 12z" fill="currentColor" stroke="none"/><path d="M17.5 6v12"/>',
  close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
  arrow: '<path d="M5 12h14M13.5 6.5 19 12l-5.5 5.5"/>',
  cap: '<path d="M2.5 9 12 4.5 21.5 9 12 13.5zM6.5 11v5c3.4 2.4 7.6 2.4 11 0v-5"/>',
  mic: '<rect x="9" y="3.5" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v2.5M8.5 20.5h7"/>',
};
const svgIcon = name => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;
// The eight-pointed star (two squares), for small labels.
const STAR = (() => { let d = ""; for (let k = 0; k < 16; k++) { const a = (k * 22.5 - 90) * Math.PI / 180, r = k % 2 ? 6.4 : 10.5; d += (k ? "L" : "M") + (12 + r * Math.cos(a)).toFixed(2) + " " + (12 + r * Math.sin(a)).toFixed(2); } return `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}Z"/></svg>`; })();
const PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.5 6v12l9.5-6z"/></svg>';
function icon(name) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); s.classList.add("ic");
  s.innerHTML = ICONS[name] || ""; return s;
}
const PAGES = {home: ["", renderHome], ask: ["Ask", renderAsk], study: ["Study", renderStudy], read: ["Read", renderRead], check: ["Check a hadith", renderCheck], library: ["Library", renderLibrary]};
let VIEW = null;
function route() {
  const parts = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  const page = PAGES[parts[0]] ? parts[0] : "home";
  const [title, render] = PAGES[page];
  document.body.dataset.page = page;
  document.title = title ? `${title} · Purpose of Life` : "Purpose of Life";
  $("title").textContent = title;
  document.querySelectorAll(".tabbar a").forEach(a => {
    if (a.dataset.page === page) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  $("newchat").hidden = page !== "ask" || !CHAT.length;
  closeSheet(); PLAYER = null;
  if (RECORDING) { RECORDING.cancelled = true; RECORDING.stop(); }
  VIEW.replaceChildren();
  if (page !== "ask") window.scrollTo(0, 0);
  render(parts.slice(1));
}

// ---- Data bundle and models ----
let DATA = null, MODEL = null, SERVER = null, AGENTS = null;
const CFG = {server_url: "", server_config_url: "", timeout_ms: 6000};

async function getJSON(url, opts = {}, ms = 8000) {
  const ctl = new AbortController(); const timer = setTimeout(() => ctl.abort(), ms);
  try {
    const r = await fetch(url, {...opts, signal: ctl.signal});
    if (!r.ok) {  // the server says why in "detail"
      let why = `answered ${r.status}`;
      try { const j = await r.json(); if (j && j.detail) why = String(j.detail); } catch (e) { /* not JSON */ }
      throw new Error(why);
    }
    return await r.json();
  } finally { clearTimeout(timer); }
}

async function loadBundle() {
  const [pack, details, model, build] = await Promise.all(
    ["pack", "details", "model_a", "build"].map(n => getJSON(`data/${n}.json`, {}, 30000)));
  const ayahById = {}, surahByNo = {};
  for (const s of pack.surahs) { surahByNo[s.number] = s; for (const a of s.ayat) ayahById[a.id] = a; }
  const surahOf = id => { const s = surahByNo[Number(id.slice(1).split(":")[0])]; return s && {number: s.number, name: s.name, arabic_name: s.arabic_name, meaning: s.meaning}; };
  let agents = null, study = null, related = null;
  try { agents = await getJSON("data/agents.json", {}, 30000); } catch (e) { /* older bundle: no agents */ }
  try { study = await getJSON("data/study.json", {}, 30000); } catch (e) { /* older bundle: no courses */ }
  try { related = await getJSON("data/related.json", {}, 30000); } catch (e) { /* older bundle: no related ayat */ }
  return {pack, details, model, build, ayahById, surahOf, agents, study, related};
}

const isNativeApp = () => !!(window.Capacitor && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform());

// While the server cannot be reached, look again every 15 seconds: it may still be starting.
let FIND_TIMER = null;
function findLater(ms) { clearTimeout(FIND_TIMER); FIND_TIMER = setTimeout(findServer, ms); }

let LAP_NOTE = null;  // why the last Connect failed: {url, why}
const serverFrom = (url, h) => ({url, model: h.model, writer: h.writer || null, listen: h.listen || null});
// Does this address answer as the laptop's server? {ok, h} or {ok: false, why}
async function probeServer(url) {
  try {
    const h = await getJSON(url + "/health", {cache: "no-store"}, 15000);
    return h && h.status === "ok" ? {ok: true, h} : {ok: false, why: "it answered, but it is not the Purpose of Life server."};
  } catch (e) {
    if (e.name === "AbortError") return {ok: false, why: "no answer in 15 seconds."};
    return {ok: false, why: /^answered \d+/.test(e.message || "") ? `it ${e.message}.` : "no answer from this address."};
  }
}
// The laptop's address, pasted in Library (the https address go_online.py prints). On this device only.
const savedServer = () => { try { return localStorage.getItem("pol.server") || ""; } catch (e) { return ""; } };
async function findServer() {
  clearTimeout(FIND_TIMER);
  const candidates = [];
  if (isNativeApp() && savedServer()) candidates.push(savedServer());
  if (!isNativeApp() && /^https?:$/.test(location.protocol)) candidates.push(location.origin);
  // Opened from a file or another local address (VS Code Live Server and the like): serve.py's own.
  if (!isNativeApp() && (location.protocol === "file:" || /^(localhost|127\.0\.0\.1)$/.test(location.hostname)))
    candidates.push("http://127.0.0.1:8000");
  try { Object.assign(CFG, await getJSON("config.json", {}, 3000)); } catch (e) { /* defaults */ }
  if (CFG.server_config_url) {
    try { const r = await getJSON(CFG.server_config_url + "?t=" + Date.now(), {cache: "no-store"}, 4000); if (r.server_url) candidates.push(r.server_url); } catch (e) { /* offline */ }
  }
  if (CFG.server_url) candidates.push(CFG.server_url);
  if (!isNativeApp() && savedServer()) candidates.push(savedServer());
  SERVER = null;
  for (const url of [...new Set(candidates.map(u => u.replace(/\/$/, "")))]) {
    try {
      const h = await getJSON(url + "/health", {cache: "no-store"}, 10000);
      if (h.status === "ok") { SERVER = serverFrom(url, h); break; }
    } catch (e) { /* try the next one */ }
  }
  showStatus();  // also fills the Library's connection lines in place
  if (!SERVER) findLater(15000);
}

async function rankQuestion(q) {
  if (SERVER) {
    try {
      const r = await getJSON(SERVER.url + "/rank", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({question: q})}, CFG.timeout_ms);
      return {top: r.top, model: r.model, where: "online", minConfidence: r.min_confidence};
    } catch (e) {
      SERVER = null; showStatus(); findLater(30000);  // fall back now, retry later
    }
  }
  return {top: MODEL.rank(q), model: MODEL.name, where: "phone"};
}

function showStatus() {
  const s = $("status"); if (!s) return;
  s.className = "status " + (SERVER ? "on" : "off");
  // Short in the app bar; the model's name is in the tooltip and on the Library page.
  s.textContent = SERVER ? "Online" : (MODEL ? "On this phone" : "Loading…");
  s.title = SERVER ? `Answers from ${SERVER.model} on the server` + (writerReady() ? `, short answers by ${writerName()}` : "")
    : (MODEL ? `Answers from ${MODEL.name}, on this device` : "");
  const wt = $("welcome-text"); if (wt) wt.textContent = welcomeText();
  const nt = $("net"); if (nt) { nt.className = "net" + (SERVER ? " on" : ""); nt.textContent = SERVER ? (writerReady() ? `Online, with short answers by ${writerName()}` : "Online") : "On this phone, no internet needed"; }
  fillLibraryLive();
  const f = $("model");
  if (f && DATA) f.textContent = `Data built ${DATA.build.built.slice(0, 10)}: ${DATA.build.ayat} ayat, ${DATA.build.passages} tafsir passages, ${DATA.build.hadith} hadith. Model A on this device, trained on ${DATA.model.trained_on} questions. ` + (SERVER ? `Online: ${SERVER.model}.` : "No server reached: the app answers on this device.");
}

// The Library's parts that change with the connection, filled in place
function fillLibraryLive() {
  const sc = $("short-chip");
  if (sc) {
    const w = SERVER && SERVER.writer;
    sc.className = "chip " + (writerReady() ? "on" : "off");
    sc.textContent = writerReady() ? `Short answers are on: ${writerName()} (${w.model}).`
      : SERVER ? `Short answers are off on this server (${w ? w.why : "an older server"}).` : "Short answers are off: the app is not connected to the server.";
  }
  const st = $("lap-st"); if (!st) return;
  st.replaceChildren();
  if (SERVER) {
    const w = SERVER.writer;
    st.className = "meta lap-st ok";
    st.textContent = `Connected to ${SERVER.url}. ` + (writerReady() ? `Short answers by ${writerName()}` : `But short answers are off on the laptop: ${w ? w.why : "an older server"}`)
      + (listenReady() ? ", and the microphone." : ".");
  } else if (LAP_NOTE && LAP_NOTE.url === savedServer()) {
    st.className = "meta lap-st bad";
    const link = el("a", null, LAP_NOTE.url + "/health"); link.href = LAP_NOTE.url + "/health"; link.target = "_blank"; link.rel = "noopener";
    st.append(`Could not reach the laptop: ${LAP_NOTE.why} Check that go_online.py says ONLINE and that you pasted its newest address (it changes each time it starts). To test the address, open it in the phone's browser: `,
      link, ` It should show "status": "ok".`);
  } else {
    st.className = "meta lap-st";
    st.textContent = savedServer() ? "Not connected: is go_online.py still running on the laptop? Its address changes each time it starts." : "Not connected.";
  }
}

function modelLine(data) {
  if (!data.model) return "Opened from the reading list.";
  return data.where === "online" ? `Answered by ${data.model}, online.` : `Answered by ${data.model}, on this phone with no internet.`;
}

// ---- Night (the app's own look), day, or the phone's setting; saved on this device only ----
const MOON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>';
const SUN = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2.5 12h2M19.5 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>';
const themeChoice = () => { try { return localStorage.getItem("pol.theme") || "night"; } catch (e) { return "night"; } };
const resolveTheme = t => t === "auto" ? (matchMedia("(prefers-color-scheme: light)").matches ? "day" : "night") : (t === "day" ? "day" : "night");
const isDay = () => document.documentElement.dataset.theme === "day";
function applyTheme() {
  document.documentElement.dataset.theme = resolveTheme(themeChoice());
  drawThemeButton();
  document.querySelectorAll(".theme-row button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.t === themeChoice())));
  const m = document.querySelector('meta[name="theme-color"]'); if (m) m.content = isDay() ? "#f1ece2" : "#1a1e16";
}
function setTheme(t) { try { localStorage.setItem("pol.theme", t); } catch (e) { /* private mode */ } applyTheme(); }
function drawThemeButton() {
  const b = $("theme"); if (!b) return;
  b.innerHTML = isDay() ? MOON : SUN;
  b.setAttribute("aria-label", isDay() ? "Night" : "Day"); b.title = isDay() ? "Switch to night" : "Switch to day";
}

async function start() {
  VIEW = $("view");
  applyTheme();
  $("theme").onclick = () => setTheme(isDay() ? "night" : "day");
  matchMedia("(prefers-color-scheme: light)").addEventListener?.("change", () => { if (themeChoice() === "auto") applyTheme(); });
  const bar = $("appbar"); const onScroll = () => bar.classList.toggle("scrolled", window.scrollY > 6);
  window.addEventListener("scroll", onScroll, {passive: true});
  try {
    DATA = await loadBundle();
    MODEL = new POLCore.ModelA(DATA.model);
    AGENTS = DATA.agents && window.POLAgents ? new POLAgents.Library(DATA.details, DATA.agents, MODEL, DATA.related) : null;
  } catch (e) {
    const c = el("div", "card err");
    c.appendChild(el("p", null, "The app data is missing. On the laptop run: python scripts/build_mobile.py"));
    VIEW.replaceChildren(c); return;
  }
  document.querySelectorAll(".tabbar a").forEach(a => a.prepend(icon(a.dataset.page)));
  $("newchat").onclick = () => { CHAT.length = 0; route(); };
  window.addEventListener("hashchange", route);
  route();
  showStatus(); findServer();
  if (AGENTS) setTimeout(() => { try { AGENTS.prepare(); } catch (e) { /* agents stay off */ } }, 1200);
}
start();
})();
