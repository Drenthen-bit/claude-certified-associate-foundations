# CCAO-F Prep Arcade

A gamified study app for the Claude Certified Associate – Foundations exam (CCAO-F), built from the content in this repository and in the CLAUDE-CERTIFICATIONS repository.

## What it does

| Area | Details |
|---|---|
| Learn | Every module lesson and notes page, grouped by official exam domain, plus the cheat sheets, glossary, and commonly-confused concepts. Mark lessons complete for XP. |
| Flashcards | 270 cards (domain flashcards, lesson knowledge checks, exam facts) on an SM-2-style spaced-repetition schedule. |
| Practice | 238 unique questions (12 multiple-response) with rationales. Smart practice weights picks by blueprint weight × weakness, plus a speed round, a mistakes review and a multi-select drill. |
| Mock exams | A freshly drawn 60-question, 120-minute blueprint simulation, plus the 6 fixed exams from both repos. Results come as a score report with the domain breakdown. |
| Progress | Predicted scaled score with an 80% range, pass probability, per-domain mastery, mock trend, streaks, XP, levels and badges. |

## How the score estimate works

Each domain's mastery is a Beta-posterior estimate (prior 55%, strength 4). A question's first attempt counts fully. A repeat counts 0.5 if it comes 20 or more hours later, and 0.2 if sooner. Evidence older than 14 days is weighted at half. The domains are combined with the official weights (14/21/12/16/12/15/10), and the variance of a 60-item form is added. Anthropic does not publish the raw-to-scaled conversion, so the app maps an assumed raw cut (70% by default, adjustable) to 720.

## Run it

- Offline: open `standalone.html` in a browser. Progress is saved in that browser.
- Served: run `python -m http.server` in this folder and open `index.html`. It loads `data.json`.
- Rebuild the data after content changes: `python study-app/build_data.py`. It expects CLAUDE-CERTIFICATIONS to be a sibling checkout, or you can pass `--certs PATH`.

All items are original, unofficial practice material. None are live exam questions.
