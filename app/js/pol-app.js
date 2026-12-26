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
  const [s, a] = label.slice(1).split(":"); location.hash = `#/read/${s}/${a}`;
}
// "Q1:3" -> "Q1:3"; "S1" -> "Al-Fatihah (whole surah)"
function labelText(label) {
  if (!isSurahLabel(label)) return label;
  const s = DATA.surahOf("Q" + label.slice(1) + ":1");
  return s ? `${s.name} (whole surah)` : label;
}
function suggestButton(t) {
  const b = el("button", null, `${labelText(t.label)} (${Math.round(t.score * 100)}%)`); b.type = "button";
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
  if (low) out.push(el("p", "chip off", `Not sure: the model gives this answer only ${Math.round(data.confidence * 100)}%. Check that it answers your question.`));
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

// The agents' best passages, then every tafsir and hadith for the answer.
// In the chat the full list stays folded until asked for, so the thread stays readable.
function allDetails(card, data, id, folded) {
  const det = el("div", "det"), lang = langOf(data.question);
  const best = bestPassages(data, det); if (best) card.appendChild(best);
  const rel = data.agents && data.agents.related || [];
  if (rel.length) {
    const all = relatedFor(id).length;
    const box = relatedSection(rel, lang, pr => openProof(det, id, lang, pr), 0, "Related ayat in the Quran",
      `Picked by the related-ayat agent from the ${all} ayat the tafsirs quote to explain ${isSurahLabel(id) ? "this surah" : "this ayah"}. Each shows where a tafsir quotes it.`);
    box.classList.add("agent-rel");
    card.appendChild(box);
  }
  if (!folded) { card.appendChild(det); renderDetails(id, det, lang); return; }
  const what = isSurahLabel(id) ? "the surah" : "this ayah";
  const open = el("button", "dbtn", `All tafsirs and hadith for ${what} ▾`); open.type = "button";
  const setLabel = () => { open.textContent = det.hidden ? `All tafsirs and hadith for ${what} ▾` : "Hide the tafsirs and hadith ▴"; };
  det.hidden = true;
  open.onclick = () => {
    if (det.hidden && !det.childNodes.length) renderDetails(id, det, lang);
    det.hidden = !det.hidden; setLabel();
  };
  det.addEventListener("opened", setLabel);
  card.append(open, det);
}

function answerCard(data, inChat) {
  const card = el("div", "card answer");
  if (!inChat) card.appendChild(el("p", "q", data.question));
  if (data.surahLabel && data.surah) {
    // A question about the whole surah: its introduction in the tafsirs and its hadith.
    const s = data.surah;
    card.appendChild(el("span", "badge", `Surah ${s.name} · the whole surah · ${data.surahLabel}`));
    const head = el("div", "surah-ans");
    head.append(el("div", "ar", s.arabic_name), el("p", "en", `${s.number}. ${s.name} · ${s.meaning} · ${s.ayat} ayat`));
    const read = el("button", "more", "Read the surah"); read.type = "button";
    read.onclick = () => jumpTo(data.surahLabel);
    head.appendChild(read);
    card.appendChild(head);
    if (data.summary) card.appendChild(summaryBox(data));
    card.appendChild(confBar(data.confidence));
    card.append(...alsoSee(data));
    card.appendChild(el("p", "src", "The model chose: a question about the whole surah. Below are the surah's introduction in each tafsir and the hadith about it, pasted from the library."));
    card.appendChild(modelChip(data));
    allDetails(card, data, data.surahLabel, inChat);
  } else if (!data.ayah) {
    card.classList.add("none");
    const names = DATA.pack.surahs.map(s => "Surah " + s.name);
    card.appendChild(el("p", null, names.length === 1
      ? `Not in our library yet. ${names[0]}, the surah in the app so far, does not answer this question.`
      : "Not in our library yet. The surahs in the app do not answer this question."));
    const near = (data.top || []).filter(t => t.label !== data.not_in_library && !t.label.startsWith("Course:") && t.score >= 0.1);
    if (near.length) {
      const p = el("p", "also", "Closest answers (the model is not sure): ");
      for (const t of near) p.append(suggestButton(t), " ");
      card.appendChild(p);
    }
    card.appendChild(el("p", "note", "More surahs are coming. For questions about your own situation, ask a qualified scholar."));
    card.appendChild(modelChip(data));
  } else {
    card.appendChild(el("span", "badge", `${data.surah.name} · Ayah ${ayahNo(data.ayah.id)} · ${data.ayah.id}`));
    card.appendChild(ayahBlock(data.ayah, true));
    if (data.summary) card.appendChild(summaryBox(data));
    card.appendChild(confBar(data.confidence));
    card.append(...alsoSee(data));
    card.appendChild(el("p", "src", "The model chose the ayah. The text is pasted from the library: Arabic from Tanzil, Urdu by Maududi, English by Saheeh International."));
    card.appendChild(modelChip(data));
    allDetails(card, data, data.ayah.id, inChat);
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
  head.append(el("span", "agent " + e.agent, e.agent === "tafheem" ? "Tafheem" : "Tafsir"), " ", el("strong", null, e.name), " · " + e.scholar + " · on " + aboutText(e));
  c.append(head, clipped(e.text, e.language));
  const open = el("button", "more", "Open in the full tafsir ▸"); open.type = "button";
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
    if (ayah) body.appendChild(ayahBlock(ayah, true));
    const scan = detailsFor(lesson.target).tafsir.find(t => t.kind === "scan");
    const notes = scan ? (scan.notes || []).filter(x => x.paragraphs) : [];
    if (notes.length) {
      body.appendChild(el("h4", null, notes.length > 1 ? "Maulana Maududi's notes" : "Maulana Maududi's note"));
      notes.forEach(x => body.appendChild(typedNote(x)));
    }
    const det = el("div", "det"); det.hidden = true;
    const openDet = () => { det.hidden = false; detBtn.textContent = "Hide the tafsirs and hadith ▴"; };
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
        const more = el("button", "more", `Show all ${lesson.questions.length} questions ▾`); more.type = "button";
        more.onclick = () => { list.querySelectorAll(".qitem").forEach(x => { x.hidden = false; }); more.remove(); };
        list.appendChild(more);
      }
      body.appendChild(list);
      body.appendChild(el("p", "src", "The questions guide your study. Each answer is the scholar's own words, from the stored text."));
    }
    const detBtn = el("button", "more", "All tafsirs and hadith for this lesson ▾"); detBtn.type = "button";
    detBtn.onclick = () => {
      if (!det.hidden) { det.hidden = true; detBtn.textContent = "All tafsirs and hadith for this lesson ▾"; return; }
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
  const box = el("div", "course-hadith");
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
  card.appendChild(el("p", "meta", `${c.lessons} lessons: the introduction, then one lesson for each ayah · ${c.tafsirs} tafsirs · ${c.hadith} hadith · ${c.questions} questions the tafsirs answer` + (nRel ? ` · ${nRel} related ayat` : "")));
  const done = loadProgress(label);
  const prog = el("div", "progress"); const bar = el("span", "bar"); const fillBar = el("i"); bar.appendChild(fillBar);
  const progText = el("span");
  const update = () => { fillBar.style.width = Math.round(100 * done.size / c.lessons) + "%"; progText.textContent = `${done.size} of ${c.lessons} lessons studied`; };
  prog.append(progText, bar); card.appendChild(prog); update();
  if (mode === "tafsir") {
    card.appendChild(el("h3", null, "The tafsirs in this course"));
    const chips = el("div", "tafsir-list");
    course.tafsirs.forEach(t => chips.appendChild(el("span", "tchip", `${t.name} · ${t.scholar} · ${LANG_LABEL[t.language]}`)));
    card.appendChild(chips);
  }
  if (mode === "hadith") card.appendChild(hadithSection(course, lang));
  if (mode === "related") card.appendChild(relatedCourse(course, lang));
  if (mode === "namaz") card.appendChild(namazCourse(course, lang));
  card.appendChild(el("h3", null, "Lessons"));
  const firstUndone = course.lessons.findIndex(l => !done.has(l.id));
  course.lessons.forEach((lesson, i) => {
    const open = (mode === "hadith" || mode === "related" || mode === "namaz") ? false : (i === Math.max(0, firstUndone) ? (mode === "tafsir" ? "tafsir" : true) : false);
    card.appendChild(lessonView(course, lesson, i, lang, rlang, done, update, open));
  });
  if (mode !== "hadith" && mode !== "namaz") card.appendChild(hadithSection(course, lang));
  card.appendChild(el("p", "src", "Everything in this course is pasted from the library: the Qur'an from Tanzil, translations, tafsirs and hadith exactly as stored. Not written by AI."));
  return card;
}

// The course's "Related ayat" view: for the surah and for each ayah, the ayat elsewhere in the
// Quran that the tafsirs quote to explain it.
function relatedCourse(course, lang) {
  const box = el("div", "related-course");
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
  const box = el("div", "namaz-course"), nz = namazData();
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
    const label = `${m0.name} (${LANG_LABEL[m0.language] || m0.language}) · ${g.items.length} section${g.items.length > 1 ? "s" : ""}`;
    const b = el("button", "more", label + " ▾"); b.type = "button";
    b.setAttribute("aria-expanded", "false");
    const body = el("div"); body.hidden = true;
    b.onclick = () => {
      body.hidden = !body.hidden; b.setAttribute("aria-expanded", String(!body.hidden));
      b.textContent = label + (body.hidden ? " ▾" : " ▴");
      if (body.childNodes.length) return;
      for (const [key, i] of g.items) {
        const m = DATA.agents.passages[key], [a, z] = m.sections[i];
        const piece = el("div", "nz-piece");
        piece.appendChild(el("p", "meta", `${m.name} · ${m.scholar} · on ${m.covers.map(c => "ayah " + c.split(":")[1]).join(", ")}`));
        piece.appendChild(clipped(DATA.details.passages[key].slice(a, z), m.language));
        const det = el("div", "det"); det.hidden = true;
        const open = el("button", "more", "Open in the full tafsir ▸"); open.type = "button";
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
  const card = el("div", "card answer");
  card.appendChild(el("span", "badge", `${COURSE_TITLE[mode] || "Study course"} · Surah ${course ? course.name : ""}`));
  if (course) {
    const c = course.counts;
    card.appendChild(el("p", null, `This is a request to study, so the answer is a whole course: ${c.lessons} lessons (the introduction, then one for each ayah), ${c.tafsirs} tafsirs, ${c.hadith} hadith and ${c.questions} questions the tafsirs answer.`));
    if (!isSurahLabel(mode)) card.appendChild(el("p", "note", `The app grows surah by surah, so the course starts with Surah ${course.name}.`));
    const go = el("a", "btn", mode === "tafsir" ? "Open the tafsir course" : mode === "hadith" ? "Open the hadith course" : "Open the course");
    go.href = `#/study/${label}${mode === "tafsir" || mode === "hadith" ? "/" + mode : ""}`;
    go.onclick = () => { STUDY_Q = data.question; };
    card.appendChild(go);
  } else card.appendChild(el("p", "note", "The study course is not in this build. On the laptop run: python scripts/build_mobile.py"));
  card.appendChild(modelChip(data));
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

async function requestSummary(data) {
  const sources = bestItems(data).map(e => ({agent: e.agent, source: e.source, section: e.section}));
  try {
    const r = await getJSON(SERVER.url + "/summary", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({question: data.question, sources})}, 200000);  // two models can be tried
    data.summary = {state: "done", ...r};
  } catch (e) { data.summary = {state: "error"}; }
  document.getElementById("sum-" + data.uid)?.replaceWith(summaryBox(data));
}

function summaryBox(data) {
  const s = data.summary;
  const box = el("section", "short"); box.id = "sum-" + data.uid;
  box.appendChild(el("h3", null, "Short answer"));
  if (s.state === "pending") {
    box.appendChild(el("p", "typing", `${writerName()} is writing a short answer from the passages below…`));
    return box;
  }
  if (s.state === "error" || !s.sentences.length) {
    box.appendChild(el("p", "note", s.state === "error"
      ? "The short answer could not be written just now. The passages below answer your question."
      : s.note));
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
  box.appendChild(el("p", "src", `Written by ${writerName(s.provider)} only from the passages below. Each number opens the passage the sentence comes from; a checker removed anything without a source.`));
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
  const e = bestItems(data)[n - 1];
  const tx = card.querySelector(".tx");
  let target = card;
  if (e && tx && e.agent !== "hadith") {
    const quotes = sentence.quotes.filter(q => q.n === n).map(q => q.text);
    if (markWords(tx, e.text, quotes)) {
      if (tx.classList.contains("clip")) {  // open a long passage so the marked words show
        tx.classList.remove("clip");
        const more = tx.nextElementSibling; if (more && more.classList.contains("more")) more.textContent = "Show less ▴";
      }
      target = tx.querySelector("mark.used");
    }
  }
  card.classList.remove("flash"); void card.offsetWidth; card.classList.add("flash");
  target.scrollIntoView({behavior: "smooth", block: "center"});
}

function bestPassages(data, det) {
  const ag = data.agents;
  if (!ag) return null;
  const items = ag.results.flatMap(r => r.items);
  if (!items.length) return null;
  const lang = langOf(data.question);
  const answerLabel = data.surahLabel || (data.ayah && data.ayah.id);
  const box = el("div", "best");
  box.appendChild(el("h3", null, "Best passages for your question"));
  box.appendChild(el("p", "meta", "Found by the app's agents: one searches Maududi's Tafheem, one the other tafsirs, one the linked hadith." + (ag.namaz ? " Your question is about namaz, so the namaz agent adds the tafsirs' sections about Al-Fatihah in namaz." : "")));
  if (ag.namaz) {
    const n = el("p", "note namaz-note", NAMAZ_NOTE + " ");
    const go = el("a", null, "See everything about namaz"); go.href = `#/study/S${(answerLabel || "S1").replace(/^[SQ]/, "").split(":")[0]}/namaz`;
    n.appendChild(go); box.appendChild(n);
  }
  for (const [i, e] of items.entries()) {
    const card = el("div", "bp"); card.id = `bp-${data.uid}-${i + 1}`;
    const head = el("p", "bp-head");
    head.append(el("span", "num", String(i + 1)), el("span", "agent " + e.agent, AGENT_NAME[e.agent]), " ", el("strong", null, e.name),
      e.scholar ? " · " + e.scholar : "", " · on " + aboutText(e));
    card.appendChild(head);
    if (e.agent === "hadith") {
      card.appendChild(el("p", "why", "Why it's here: " + e.matched));
      const slot = el("div"); const b = el("button", "more", "Read the hadith ▾"); b.type = "button";
      b.onclick = () => {
        if (slot.childNodes.length) { slot.replaceChildren(); b.textContent = "Read the hadith ▾"; return; }
        slot.appendChild(hadithCard({...DATA.details.hadith[e.source], why: e.matched, level: e.level}, lang));
        b.textContent = "Hide ▴";
      };
      card.append(b, slot);
    } else {
      card.appendChild(clipped(e.text, e.language));
      if (e.matched) card.appendChild(el("p", "why", "Answers questions like: «" + e.matched + "»"));
      const open = el("button", "more", "Open in the full tafsir ▸"); open.type = "button";
      open.onclick = () => {
        det.hidden = false; renderDetails(targetFor(e, answerLabel), det, lang, e); det.dispatchEvent(new Event("opened"));
        (det.querySelector("mark") || det.querySelector(".note-piece.focus") || det).scrollIntoView({behavior: "smooth", block: "center"});
      };
      card.appendChild(open);
    }
    box.appendChild(card);
  }
  box.appendChild(el("p", "src", "The agents only point to passages. A checker confirms each one is exactly the stored text; nothing here is written by AI."));
  return box;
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
function clipped(text, lang) {
  const wrap = document.createDocumentFragment();
  const tx = el("div", "tx " + dirClass(lang), text);
  wrap.appendChild(tx);
  if (text.length > 600) {
    tx.classList.add("clip");
    const b = el("button", "more", "Read all ▾"); b.type = "button";
    b.onclick = () => { const open = tx.classList.toggle("clip"); b.textContent = open ? "Read all ▾" : "Show less ▴"; };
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
  card.append(top, el("p", "why", "Why it's here: " + h.why));
  const body = el("div"); card.appendChild(body);
  const draw = l => {
    const text = h.texts[l];
    body.replaceChildren();
    if (!text) { body.appendChild(el("p", "meta", `No ${LANG_NAME[l]} text in the source for this hadith.`)); return; }
    body.appendChild(clipped(text, l));
    sw.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", b.dataset.l === l));
  };
  for (const l of ["en", "ur", "ar"]) {
    const b = el("button", null, LANG_LABEL[l]); b.type = "button"; b.dataset.l = l; b.onclick = () => draw(l); sw.appendChild(b);
  }
  card.appendChild(el("p", "meta", `Book ${h.book}: ${h.book_name} · hadith ${h.in_book} in that book`));
  draw(h.texts[lang] ? lang : "en");
  if (h.quoted_by && h.quoted_by.length) card.append(...hadithQuotes(h));
  return card;
}
// Where the tafsirs quote this hadith: the passage itself, with the quoted words marked.
function hadithQuotes(h) {
  const chips = el("div", "rel-proofs"), slot = el("div");
  chips.appendChild(el("span", "meta", h.quoted_by.length > 1 ? `Quoted in ${h.quoted_by.length} tafsir passages:` : "Quoted in the tafsir:"));
  h.quoted_by.forEach(q => {
    const where = q.covers.map(c => "ayah " + c.split(":")[1]).join(", ");
    const b = el("button", "chip-btn", `${q.name} (${LANG_LABEL[q.language] || q.language}) · show where`); b.type = "button";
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
      box.append(tx, el("p", "src", "Pasted from the tafsir exactly as stored. The marked words are found letter by letter in this hadith's Arabic."));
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
  const box = el("div"); const b = el("button", "more", label + " ▾"); b.type = "button";
  b.onclick = () => {
    if (box.childNodes.length) { box.replaceChildren(); b.textContent = label + " ▾"; }
    else { images.forEach(img => box.appendChild(figure(img))); b.textContent = "Hide the page ▴"; }
  };
  return [b, box];
}
function typedNote(n) {
  // Text typed from the printed page; the page itself is one tap away to compare.
  const wrap = el("div", "note-piece");
  const head = el("p", "meta", `${n.label} · page ${n.pages}`);
  if (n.on && String(n.part || "").startsWith("fn")) { head.append(" · on "); head.appendChild(el("span", "ur-inline", "«" + n.on + "»")); }
  wrap.appendChild(head);
  n.paragraphs.forEach(par => wrap.appendChild(el("p", "tx ur", par)));
  wrap.appendChild(el("p", "chip " + (n.checked ? "on" : "off"),
    n.checked ? `Checked against the book by ${n.checked}` : "Typed from the book, not checked yet: compare with the page"));
  wrap.append(...pageToggle(n.images, "Show the printed page"));
  return wrap;
}
function scanView(t, focusPart) {
  const out = [el("p", "meta", t.scholar)];
  const typed = (t.notes || []).filter(n => n.paragraphs);
  if (typed.length) typed.forEach(n => { const w = typedNote(n); if (n.part === focusPart) w.classList.add("focus"); out.push(w); });
  else if (t.images.length) { out.push(el("p", "meta", "Scanned page of the printed book (tap to enlarge)")); t.images.forEach(img => out.push(figure(img))); }
  else out.push(el("p", "note", "No footnote on this ayah in Tafheem ul Quran."));
  const intro = t.intro_note;
  if (intro) {
    const box = el("div");
    const b = el("button", "more", "Maududi's introduction to the surah ▾"); b.type = "button";
    b.onclick = () => {
      if (box.childNodes.length) { box.replaceChildren(); b.textContent = "Maududi's introduction to the surah ▾"; return; }
      b.textContent = "Hide introduction ▴";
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
  if (sm.meaning) head.appendChild(el("span", "meta", " · " + sm.meaning));
  card.appendChild(head);
  let tanzil = true;
  for (let a = x.first; a <= x.last; a++) {
    const t = DATA.related.ayat[`${x.surah}:${a}`];
    if (t.ar_source !== "Tanzil") tanzil = false;
    const ar = el("div", "ar rel-ar", t.ar); ar.appendChild(el("span", "num", AR(a)));
    const ur = el("p", "ur", t.ur), en = el("p", "en", (x.first !== x.last ? a + ". " : "") + t.en);
    card.append(ar, ...(lang === "ur" ? [ur, en] : [en, ur]));
  }
  card.appendChild(el("p", "why", "Why it is related: " + x.note));
  const proofs = el("div", "rel-proofs");
  proofs.appendChild(el("span", "meta", x.proofs.length > 1 ? `Cited by ${x.proofs.length} tafsirs:` : "Cited by:"));
  x.proofs.forEach(pr => {
    const b = el("button", "chip-btn", `${pr.name} (${LANG_LABEL[pr.language] || pr.language}) · show where`); b.type = "button";
    b.title = `${pr.scholar}: where this tafsir quotes ${refText(x)}`;
    b.onclick = () => showProof(pr, x);
    proofs.appendChild(b);
  });
  card.appendChild(proofs);
  card.appendChild(el("p", "src", `Arabic: ${tanzil ? "Tanzil" : "The Noble Qur'an Encyclopedia (quranenc)"}. Urdu: Maulana Maududi. English: Saheeh International.`));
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
    const more = el("button", "more", `Show all ${list.length} related ayat ▾`); more.type = "button";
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
  mount.replaceChildren();
  if (focus) mount.appendChild(el("p", "sublabel", `Tafsir and hadith of ${isSurahLabel(ayahId) ? labelText(ayahId) : "ayah " + ayahId}`));
  // Tafsir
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
      const meta = el("p", "meta", t.scholar + (t.covers.length > 1 ? ` · explains ${coversLabel(t.covers)} together` : ""));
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
      const b = el("button", null, `${t.name} · ${LANG_LABEL[t.language]}`); b.type = "button"; b.dataset.slug = t.slug;
      b.setAttribute("role", "tab"); b.onclick = () => pick(t); tabs.appendChild(b);
    }
    const wanted = focus && d.tafsir.find(t => focus.agent === "tafheem" ? t.kind === "scan" : tabKey(t) === focus.source);
    pick(wanted || d.tafsir.find(t => t.language === lang) || d.tafsir[0]);
    if (!d.available.tafsir) mount.appendChild(el("p", "chip off", "Only Tafheem ul Quran is in this build. The other 8 tafsirs (Ibn Kathir, Maarif-ul-Quran, Bayan ul Quran, Fi Zilal and more) are not installed: on the laptop run python scripts/import_tafsir.py, then python scripts/build_mobile.py"));
    mount.appendChild(el("p", "src", "Typed tafsir texts are pasted from the Tafsir API (quran.com and Quranic Universal Library data). Not written by AI."));
  }
  // Hadith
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
  // Related ayat: here the whole list; "show where" opens the tafsir above at the quote.
  const rel = relatedFor(ayahId);
  if (rel.length) mount.appendChild(relatedSection(rel, lang, pr => openProof(mount, ayahId, lang, pr), 3));
}

// ---- The Ask page: a chat. Questions stay in this page's memory only (never saved or logged) ----
const CHAT = [];
let BUSY = false, PENDING_Q = null, STUDY_Q = null, ANSWER_UID = 0;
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
  const note = el("p", "note", "Not a fatwa service: for your own situation, ask a qualified scholar. Questions are not saved.");
  const ex = el("div", "examples");
  for (const t of EXAMPLES) { const b = el("button", scriptClass(t), t); b.type = "button"; b.dir = "auto"; b.onclick = () => ask(t); ex.appendChild(b); }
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
  if (PENDING_Q) { const q = PENDING_Q; PENDING_Q = null; setTimeout(() => ask(q), 0); }
  else if (CHAT.length) thread.lastElementChild?.scrollIntoView({block: "end"});
  else ta.focus({preventScroll: true});
}

// ---- The Read page: the surahs, then one surah ayah by ayah ----
function renderRead(rest) {
  const all = DATA.pack.surahs;
  const s = all.find(x => x.number === Number(rest[0]));
  if (!s) {
    VIEW.append(el("h2", "page-h", "Read the Qur'an"),
      el("p", "lede", "Arabic from Tanzil, with the Urdu translation of Maulana Maududi and the English of Saheeh International. Each ayah opens its tafsirs and hadith."));
    const list = el("div", "surah-list");
    for (const x of all) {
      const a = el("a", "surah-row"); a.href = "#/read/" + x.number;
      a.append(el("span", "snum", String(x.number)), el("span", "sname", x.name), el("span", "ar sar", x.arabic_name),
        el("span", "smeta", `${x.meaning}, ${x.ayat.length} ayat`));
      list.appendChild(a);
    }
    VIEW.append(list, el("p", "note", "The app grows surah by surah. More surahs will be added one by one."));
    return;
  }
  const top = el("div", "reader-head");
  const back = el("a", "back", "All surahs"); back.href = "#/read";
  const h = el("h2", null, `${s.number}. ${s.name}`); h.appendChild(el("span", "ar", s.arabic_name));
  top.append(back, h, el("p", "sub", `${s.meaning}, ${s.ayat.length} ayat`));
  if (DATA.study && DATA.study.surahs["S" + s.number]) {
    const go = el("a", "btn ghost", "Study this surah"); go.href = "#/study/S" + s.number; top.appendChild(go);
  }
  VIEW.appendChild(top);
  const bism = all.find(x => x.number === 1)?.ayat[0]?.arabic;  // the Bismillah, from the library
  if (s.number !== 1 && s.number !== 9 && bism) VIEW.appendChild(el("p", "ar bism", bism));
  const list = el("div", "read");
  for (const ay of s.ayat) {
    const row = el("div", "ayah"); row.id = "a-" + ay.id.replace(":", "-"); row.appendChild(ayahBlock(ay, false));
    const b = el("button", "dbtn", "Tafsir & hadith ▾"); b.type = "button"; const det = el("div");
    b.onclick = () => {
      if (det.childNodes.length) { det.replaceChildren(); det.className = ""; b.textContent = "Tafsir & hadith ▾"; return; }
      det.className = "det"; b.textContent = "Hide ▴"; renderDetails(ay.id, det, "en");
    };
    row.append(b, det); list.appendChild(row);
  }
  VIEW.appendChild(list);
  VIEW.appendChild(el("p", "src", "Arabic from Tanzil (Uthmani text). Urdu: Maulana Maududi. English: Saheeh International."));
  if (rest[1]) {
    const id = `Q${s.number}:${rest[1]}`; highlight(id);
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
    VIEW.append(back, h, el("p", "sub", `${course.meaning}, ${course.ayat} ayat`), modes, courseView(label, mode, STUDY_Q));
    STUDY_Q = null;
    return;
  }
  VIEW.append(el("h2", "page-h", "Courses"),
    el("p", "lede", "A course for each surah: first the introduction, then one lesson for every ayah, with Maududi's notes, the other tafsirs, the hadith and the questions they answer."));
  for (const [id, c] of Object.entries((DATA.study || {surahs: {}}).surahs)) {
    const done = loadProgress(id);
    const tile = el("div", "course-tile");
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
  const sec = (title, ...kids) => { const s = el("section", "lib"); s.append(el("h3", null, title), ...kids); VIEW.appendChild(s); };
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
    el("p", "chip " + (writerReady() ? "on" : "off"), writerReady() ? `Short answers are on: ${writerName()} (${w.model}).`
      : SERVER ? `Short answers are off on this server (${w ? w.why : "an older server"}).` : "Short answers are off: the app is not connected to the server."),
    el("p", "meta", "Not a fatwa service. The app shows what the Qur'an and the scholars say; for your own situation, ask a qualified scholar."));
  const m = el("p", "meta"); m.id = "model";
  sec("This build", m);
  showStatus();
}

// ---- The Home page ----
function renderHome() {
  const hero = el("section", "hero");
  hero.innerHTML = '<svg aria-hidden="true"><defs><pattern id="st" width="64" height="64" patternUnits="userSpaceOnUse"><g fill="none" stroke="#d4a24a" stroke-width="1.2"><rect x="16" y="16" width="32" height="32"/><rect x="16" y="16" width="32" height="32" transform="rotate(45 32 32)"/><circle cx="32" cy="32" r="6"/></g></pattern></defs><rect width="100%" height="100%" fill="url(#st)"/></svg>';
  const inner = el("div", "hero-in");
  const bism = DATA.ayahById["Q1:1"]?.arabic;  // the Bismillah, from the library
  if (bism) inner.appendChild(el("p", "ar hero-bism", bism));
  inner.append(el("h1", null, "Purpose of Life"),
    el("p", null, "Ask, study and read the Qur'an with its tafsir and hadith, every answer linked to its source."));
  const form = el("form", "quick");
  const inp = el("input"); inp.type = "text"; inp.placeholder = "Ask a question"; inp.dir = "auto"; inp.setAttribute("aria-label", "Ask a question");
  const go = el("button", "send"); go.type = "submit"; go.setAttribute("aria-label", "Ask"); go.innerHTML = SEND_ICON;
  form.append(inp, go); form.addEventListener("submit", e => { e.preventDefault(); ask(inp.value); });
  inner.appendChild(form);
  hero.appendChild(inner);
  VIEW.appendChild(hero);
  const course = DATA.study && Object.entries(DATA.study.surahs)[0];
  const done = course ? loadProgress(course[0]).size : 0;
  const entries = [
    ["ask", "Ask", "Ask in Urdu, Roman Urdu, English or Arabic. You get the ayah and the scholars' own words."],
    ["study", "Study", course ? `Surah ${course[1].name}, lesson by lesson. ${done} of ${course[1].counts.lessons} lessons studied.` : "Courses, lesson by lesson."],
    ["read", "Read", "The Qur'an with Urdu and English, each ayah with its tafsirs and hadith."],
    ["library", "Library", "The tafsirs, hadith and translations in the app, and how answers are made."],
  ];
  const list = el("nav", "entries"); list.setAttribute("aria-label", "Sections");
  for (const [page, t, d] of entries) {
    const a = el("a", "entry"); a.href = "#/" + page;
    const txt = el("span", "e-txt"); txt.append(el("span", "e-t", t), el("span", "e-d", d));
    a.append(icon(page), txt);
    list.appendChild(a);
  }
  VIEW.appendChild(list);
  VIEW.appendChild(el("p", "note", "Beta: the app grows surah by surah, and Surah Al-Fatihah is the first."));
}

// ---- Pages ----
const ICONS = {
  home: '<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>',
  ask: '<path d="M4 5h16v11H9l-5 4z"/>',
  study: '<path d="M3 8l9-4 9 4-9 4zM7 10v5c3 2 7 2 10 0v-5"/>',
  read: '<path d="M12 6c-2-1.5-5-2-8-1v13c3-1 6-.5 8 1 2-1.5 5-2 8-1V5c-3-1-6-.5-8 1zM12 6v13"/>',
  library: '<path d="M5 4h3v16H5zM10 4h3v16h-3zM15 5l3-1 3 15-3 1z"/>',
};
function icon(name) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); s.classList.add("ic");
  s.innerHTML = ICONS[name] || ""; return s;
}
const PAGES = {home: ["", renderHome], ask: ["Ask", renderAsk], study: ["Study", renderStudy], read: ["Read", renderRead], library: ["Library", renderLibrary]};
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
    if (!r.ok) throw new Error(url + " answered " + r.status);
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

async function findServer() {
  clearTimeout(FIND_TIMER);
  const candidates = [];
  if (!isNativeApp() && /^https?:$/.test(location.protocol)) candidates.push(location.origin);
  // Opened from a file or another local address (VS Code Live Server and the like): serve.py's own.
  if (!isNativeApp() && (location.protocol === "file:" || /^(localhost|127\.0\.0\.1)$/.test(location.hostname)))
    candidates.push("http://127.0.0.1:8000");
  try { Object.assign(CFG, await getJSON("config.json", {}, 3000)); } catch (e) { /* defaults */ }
  if (CFG.server_config_url) {
    try { const r = await getJSON(CFG.server_config_url + "?t=" + Date.now(), {cache: "no-store"}, 4000); if (r.server_url) candidates.push(r.server_url); } catch (e) { /* offline */ }
  }
  if (CFG.server_url) candidates.push(CFG.server_url);
  SERVER = null;
  for (const url of [...new Set(candidates.map(u => u.replace(/\/$/, "")))]) {
    try {
      const h = await getJSON(url + "/health", {}, 5000);
      if (h.status === "ok") { SERVER = {url, model: h.model, writer: h.writer || null}; break; }
    } catch (e) { /* try the next one */ }
  }
  showStatus();
  if (document.body.dataset.page === "library") route();  // it says whether short answers are on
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
  const f = $("model");
  if (f && DATA) f.textContent = `Data built ${DATA.build.built.slice(0, 10)}: ${DATA.build.ayat} ayat, ${DATA.build.passages} tafsir passages, ${DATA.build.hadith} hadith. Model A on this device, trained on ${DATA.model.trained_on} questions. ` + (SERVER ? `Online: ${SERVER.model}.` : "No server reached: the app answers on this device.");
}

function modelChip(data) {
  if (!data.model) return el("p", "chip off", "Opened from the reading list");
  return el("p", "chip " + (data.where === "online" ? "on" : "off"),
    data.where === "online" ? `Answered by ${data.model} · online` : `Answered by ${data.model} · on this phone, no internet needed`);
}

async function start() {
  VIEW = $("view");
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
