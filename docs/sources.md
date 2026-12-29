# Sources and licences (tafsir and hadith)

The texts are downloaded by the import scripts and kept out of git (`data/library/*.json`),
because most translations are copyrighted. They are shown with attribution in a private,
non-commercial student demo. **Before any public launch, permission must be checked for each.**

| Source | What we use | Licence status |
| --- | --- | --- |
| Tafsir API (spa5k/tafsir_api, release v1.2.3) | Packaging of quran.com / Quranic Universal Library tafsir data | Code MIT; the texts keep their publishers' rights |
| Al-Mukhtasar (English), Tafsir Center for Quranic Studies | Short tafsir | Check with the publisher |
| Tafsir al-Muyassar (Arabic), King Fahd Complex | Short tafsir | Check with the publisher |
| Bayan ul Quran (Urdu), Dr. Israr Ahmad | Full tafsir | Check with Markazi Anjuman Khuddam-ul-Quran |
| Tafsir Ibn Kathir: English abridged, Urdu translation | Full tafsir | Translations are copyrighted; check |
| Tafsir Ibn Kathir (Arabic original) | Full tafsir | Classical text (14th century) |
| Maarif-ul-Quran (English), Mufti Muhammad Shafi | Full tafsir | Copyrighted translation; check |
| Fi Zilal al-Quran (Urdu), Sayyid Qutb | Full tafsir | Copyrighted translation; check |
| Tafheem ul Quran, vol. 1 (Maududi; Idara Tarjuman ul Quran, Lahore), scan from QuranUrdu.com | Al-Fatihah footnotes 1-10 and introduction, shown as page images | Copyrighted; private demo only. Ask Idara Tarjuman ul Quran before any public use |
| Hadith API (fawazahmed0/hadith-api, branch 1) | Bukhari, Muslim, Tirmidhi, Abu Dawud in Arabic, English, Urdu, with grades; for the hadith checker all 10 collections (adds Nasa'i, Ibn Majah, Muwatta Malik, the forties of an-Nawawi, Qudsi and Dehlawi): 36,311 hadith, `scripts/fetch_hadith_books.py` | Repo released to the public domain; English and Urdu translations (e.g. Muhsin Khan, Abdul Hamid Siddiqui) keep their rights |

Tafheem ul Quran beyond Al-Fatihah needs more scans (same method) or the publisher's permission.
Not yet available as open data: Engineer Muhammad Ali Mirza and Nouman Ali Khan (video; planned as YouTube embeds with timestamps).
Note: quran.com / Quran Foundation terms do not allow training models on their data. We only
display these tafsirs; the model is trained on our own questions.
