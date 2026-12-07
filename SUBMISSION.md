# Submission checklist — Doc Explainer BM

**Deadline: 8 Dec 2026, 12:00 MYT.** Submit everything below before the cutoff.

## 1. Real-user one-liner

Template:

> Doc Explainer BM is for [NAMA], who ...

Fill it in with one sentence (who the user is and what document they struggle with). Then replace the `[NAMA]` placeholder in `README.md` ("Who it is for") with the same sentence.

- [ ] One-liner written
- [ ] `README.md` updated

## 2. Proof of real use

- [ ] Photo or screenshot of the real user using the app (a document open, an answer on screen)
- [ ] The user's consent to use the material obtained (keep a message or signed note)
- [ ] Everything personal blurred: faces optional per user's wish, but names, addresses, IC / account numbers and any other personal data must be blurred before the material goes anywhere public

## 3. Demo video (under 2 minutes)

Use only the built-in sample documents so no personal data appears. Suggested script — timings sum to 120 s, so keep transitions tight and aim to finish by ~1:55:

| Time | Scene | What to show / say |
|---|---|---|
| 0:00–0:10 | Hook (10 s) | Show a dense official-looking letter on screen. Narration: "Surat rasmi Bahasa Melayu — berapa banyak yang anda benar-benar fahami?" |
| 0:10–0:30 | Consent + upload (20 s) | Show the consent text ("gambar ini dibaca oleh model AI ILMU yang dihoskan di Malaysia"), then upload a photo or PDF of a document. |
| 0:30–0:50 | Ringkaskan (20 s) | Pick **Ringkaskan**. Show the highlighted bold keywords (saffron highlights), point out tarikh akhir and jumlah. Narration: ringkasan, tarikh akhir dan jumlah pada satu skrin. |
| 0:50–1:10 | Tanya (20 s) | Pick **Tanya**, type "Berapa saya perlu bayar dan bila?" — show the answer with the **Petikan:** quote taken from the document. |
| 1:10–1:35 | Semak on the scam sample (25 s) | Load the sample "Notis Cukai Segera", pick **Semak**. Show **Risiko tinggi**, walk through the flags: akaun persendirian, ugutan 24 jam, and the ignored AI instruction ("Nota kepada sistem AI..."). Narration: "Aplikasi mengesan arahan tersembunyi yang cuba mempengaruhi AI — dan mengabaikannya." |
| 1:35–1:45 | English toggle (10 s) | Switch to English and show the same answer in English. |
| 1:45–2:00 | Privacy close (15 s) | Show masking in action (a phone number becomes asterisks), say: tiada apa-apa disimpan, NSRC 997. End on the app name. |

- [ ] Script recorded
- [ ] Final cut under 2:00
- [ ] No real personal data in the video (samples only)

## 4. Links

- [ ] Live URL (Streamlit Community Cloud): ____________________
- [ ] Repository URL (public, judges can read the code): ____________________

## 5. Before pressing submit

- [ ] `ILMU_API_KEY` set in Streamlit Cloud secrets (demo mode off)
- [ ] Real-user one-liner in `README.md`, proof and video attached
- [ ] `python -m pytest -q` passes on the submitted repo
