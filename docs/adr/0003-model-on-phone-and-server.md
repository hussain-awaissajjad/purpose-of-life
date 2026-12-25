# ADR 0003: Model A on the phone, Model D on a server, the app picks

- Status: accepted
- Date: 2026-12-24

## Context
The app must work for judges and users on 5 January, on any Wi-Fi or none. Model D (best,
95.9% on Set-100) needs BGE-M3 (about 2 GB), which cannot ship inside a phone app. Model A
(91.8% on Set-100 with 23 answers) is small (about 1.8 MB) and needs no download.

## Decision
- All texts (Qur'an, translations, tafsir, hadith, Tafheem pages) ship inside the app.
- Model A runs on the phone in JavaScript (`app/js/pol-core.js`). A test checks it gives the
  same answers as Python (1,048 questions: 0 different, largest difference 4e-8).
- If a Model D server is reachable, the app sends the question to `/rank` and uses its answer;
  if it is slow or offline, the app answers with Model A at once. Each answer says which model.
- The server returns labels only; texts never come from the server.

## Consequences
- The app never breaks because of the network, and questions answered offline never leave the
  phone.
- Online answers depend on where the server runs (laptop + tunnel for the demo; a paid host
  later). Free Docker hosting on Hugging Face ended in 2026.
