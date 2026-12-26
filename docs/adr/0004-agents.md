# ADR 0004: Agents that find passages, a checker that proves them

**Status:** accepted, 25 Dec 2026. **Context:** answers should come from the scholars' own words,
and the app must say which part of which tafsir answers the question, in four languages, also
offline on the phone.

## Decision
A team of small agents, each with its own library, typed with Pydantic (`src/pol/agents.py`)
and the same code in JavaScript for the phone (`app/js/pol-agents.js`):

| Agent | Library | Returns |
| --- | --- | --- |
| Router | the question model (Model A on the phone, Model D online) | ayah, whole surah, or Not in library; whether the agents run |
| Tafheem agent | Maududi's typed notes | his note on the chosen ayah, and any other note that answers |
| Tafsir agent | 8 tafsirs, cut into 478 sections | the best section of up to 3 different tafsirs |
| Hadith agent | the proved hadith links | linked hadith that match the question |
| Checker (code) | all of the above | removes any excerpt that is not exactly the stored text |

How a section is found: each tafsir training question names its passage; at build time it is
anchored to that passage's best section. A new question is matched with the sections directly
(same script) and with the training questions (any language), so an Arabic question can find an
English or Urdu section. Same numbers as Model A's TF-IDF; Python and JavaScript give identical
results (tested on 248 questions: 0 differences).

## The writer agent (added 25 Dec 2026)
- **LLM:** Gemini by default (`gemini-3.8-flash`, free key), or Claude (`claude-sonnet-5-6`,
  paid); Hussain first chose Claude, then Gemini because its key is free. Server only.
- **Linking each sentence to its passage:**
  - Gemini answers in a fixed JSON form (`GeminiAnswer`, a Pydantic schema sent with the
    request): each sentence with the passage numbers and the words copied from each passage.
  - Claude gets the passages as documents with citations on; the API returns, for each piece of
    the answer, the sentences it used. (The API does not allow citations and a JSON format
    together, so `pol/writer.py` turns the pieces into the same Pydantic models.)
- **Checker (same for both):** a sentence is kept only if it has at least one quote found in the
  passage it names. Gemini's copied words are matched allowing small copying differences (spaces,
  vowel marks, Arabic/Urdu letter forms such as ي/ی, ك/ک), and the app shows the stored words,
  not the model's copy. Sentences with no source and sentences with vocalised Arabic (a quote of
  the Qur'an or a hadith) are removed.
- **Trust:** the app sends only references (passage key and section, or hadith id); the server
  reads the texts from its own library.
- **Privacy:** questions are not stored, but the short answer sends the question and passages to
  Google or Anthropic; on Gemini's free tier Google may use them to improve its products. The
  Library page says so.

## The related-ayat agent (added 26 Dec 2026)
- **What:** ayat elsewhere in the Qur'an that explain the surah or one of its ayat (Al-Hijr 15:87
  for Al-Fatihah). Asked for by Hussain for answers and for the study of a surah.
- **Proof, not memory:** the ayat were found by matching every vocalised Arabic run in the
  tafsir passages against the whole Qur'an (letters only, so different printings match), plus
  the ayah numbers the English tafsirs give. A link is kept only when its quote is word for word
  in the passage and points at that ayah; `pol/related.py` checks this on every build.
- **Choosing:** the agent compares the question with each linked ayah's note and translations
  (char n-gram TF-IDF, like the other agents), plus a small push (0.015 for each extra tafsir that
  quotes it, up to 5). Comparing with the tafsir text around each quote was tried and made the
  choice worse (12 instead of 19 right first on 24 test questions). Python and the phone give the
  same picks (310 questions, 0 differences).
- **Texts:** Arabic from Tanzil when the library has the ayah (else quranenc via quran-json);
  Urdu Maududi and English Saheeh International via quran-json.

## The namaz agent (added 26 Dec 2026)
- **What:** for a question about namaz, up to 3 tafsir sections about Al-Fatihah in namaz (one per
  tafsir, not those the tafsir agent already brought), and the namaz hadith and related ayat
  first (+0.05). Asked for by Hussain, with Al-A'raf 7:204 as the example.
- **How it knows:** the build counts namaz words in each text (`pol/namaz.py`); the question is
  recognised by a pattern that is the same in Python and JavaScript. No model, no memory.
- **Care:** scholars differ on parts of this; every namaz box shows that, and that it is not a
  fatwa.

## Not yet
- **Sahaba agent:** needs a library of the Companions' lives (Seerah books with permission).

## Consequences
Every answer can show "best passages" with the scholar, the ayah and the exact words, and open
the full tafsir at that place. The passages are never written by AI; the only AI-written text is
the short answer, and each of its sentences links to its passage. Character TF-IDF still misses meaning
when wording differs a lot; Model D's embeddings (BGE-M3) can later score sections online.
