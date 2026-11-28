"""Build study-app/data.json from the study repositories.

Sources (all original, unofficial practice material):
  - claude-certified-associate-foundations: data/questions.json, data/flashcards.json,
    practice-exams/practice-exam-03-*, module lesson quizzes, knowledge checks, notes, lessons
  - CLAUDE-CERTIFICATIONS: question-bank.json (associate-foundations), flashcards json,
    associate-foundations notes/cheat sheet, guide/confusions.md
Usage: python study-app/build_data.py [--certs PATH]
"""
import json, re, glob, os, sys, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CERTS = os.path.join(os.path.dirname(ROOT), "CLAUDE-CERTIFICATIONS")
if "--certs" in sys.argv:
    CERTS = sys.argv[sys.argv.index("--certs") + 1]

DOMAINS = [
    (1, "Prompting and Task Execution", 14),
    (2, "Output Evaluation and Validation", 21),
    (3, "Product and Model Selection", 12),
    (4, "Workflow Integration and Solution Design", 16),
    (5, "Configuration and Knowledge Management", 12),
    (6, "Governance, Risk, and Responsible Use", 15),
    (7, "Troubleshooting and Optimization", 10),
]
NAME2D = {n.lower(): d for d, n, _ in DOMAINS}
MOD2D = {1: 3, 2: 1, 3: 2, 4: 4, 5: 5, 6: 6, 7: 7}  # repo module -> official domain


def rd(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()[:90]


questions, seen = [], {}


def add_q(q):
    key = norm(q["stem"])
    if key in seen:
        seen[key]["sources"].append(q["source"])
        return
    q["sources"] = [q.pop("source")]
    seen[key] = q
    questions.append(q)


# 1. foundations data/questions.json (also = module quiz.md and practice exams 1-2)
for x in json.load(open(os.path.join(ROOT, "data/questions.json"))):
    n = int(x["id"][1:x["id"].index("-")])
    exam = 1 if n <= 0 else None
    add_q({
        "id": x["id"], "domain": MOD2D[x["domain"]], "stem": x["scenario"],
        "options": x["options"], "answer": [x["answer"]],
        "rationale": x["rationale"], "distractors": x.get("distractor_rationales", {}),
        "difficulty": x.get("difficulty"), "objective": x.get("objective"),
        "ref": x.get("source"), "source": "Foundations repo · module quiz / practice exams 1–2",
    })

# 2. Practice exam 3 (blueprint weighted, multi-response)
pe_q = rd(os.path.join(ROOT, "practice-exams/practice-exam-03-blueprint-weighted.md"))
pe_a = rd(os.path.join(ROOT, "practice-exams/practice-exam-03-blueprint-weighted-answers.md"))
rats = {}
for m in re.finditer(r"^### (\d+)\. \*\*([A-D](?:(?:, and |, | and |,)[A-D])*) — (.+?)\*\*\s*\n(.*?)(?=^### \d+\.|\Z)", pe_a, re.M | re.S):
    rats[int(m.group(1))] = (re.findall(r"[A-D]", m.group(2)), m.group(3).strip(), m.group(4).strip())
pe3 = []
for m in re.finditer(r"^### (\d+)\. (.+?)\n(.*?)(?=^### \d+\.|^---|\Z)", pe_q, re.M | re.S):
    n = int(m.group(1)); stem = m.group(2).strip()
    opts = dict(re.findall(r"^- \*\*([A-E])\.\*\* (.+)$", m.group(3), re.M))
    extra = re.sub(r"^- \*\*[A-E]\.\*\* .+$", "", m.group(3), flags=re.M).strip()
    if extra:
        stem += "\n\n" + extra
    ans, dom, rat = rats[n]
    sel = re.search(r"\*\*Select (two|three|four)\.\*\*", stem)
    qid = f"PE3-Q{n:02d}"
    pe3.append(qid)
    add_q({"id": qid, "domain": NAME2D[dom.lower()], "stem": stem.replace("**", "") if sel else stem,
           "options": opts, "answer": ans, "rationale": rat, "distractors": {},
           "source": "Foundations repo · Practice Exam 3 (blueprint-weighted)"})

# 3. Lesson quizzes (titled "Question N: title") + knowledge checks (untitled) -> flashcards
flash = []
OPT = re.compile(r"^\s*(?:-\s*)?(?:\*\*)?([A-D])[.)](?:\*\*)?\s+(.+?)\s*$", re.M)
for f in sorted(glob.glob(os.path.join(ROOT, "modules/0[1-7]-*/lessons/*.md"))):
    mod = int(os.path.basename(os.path.dirname(os.path.dirname(f)))[:2]); dom = MOD2D[mod]
    s = rd(f)
    heads = list(re.finditer(r"^(#{1,4})\s+Question\s+(\d+)\s*(?:[:—–-]\s*(.*?))?\s*$", s, re.M))
    answers_sec = {int(a.group(1)): (a.group(2), a.end()) for a in re.finditer(
        r"^#{1,4}\s+Question\s+(\d+)\s+answer:\s*([A-D])\b.*$", s, re.M)}
    for i, h in enumerate(heads):
        lvl = len(h.group(1)); title = (h.group(3) or "").strip()
        if title.lower().startswith("answer"):
            continue
        nxt = re.compile(r"^#{1,%d}\s|^---\s*$" % lvl, re.M)
        mm = nxt.search(s, h.end()); body = s[h.end(): mm.start() if mm else len(s)].strip()
        if not title:
            a = re.search(r"\*\*Answer:\*\*\s*(.+)", body, re.S)
            front = body[:a.start()].strip() if a else ""
            if a and re.search(r"\b(the reflection|above|this lesson|this module)\b", front, re.I):
                a = None
            if a:
                back = a.group(1).strip()
                lm = re.match(r"\**([A-D])\b\**[.:]?\s*(.*)", back, re.S)
                fo = dict(OPT.findall(front))
                if lm and lm.group(1) in fo:
                    back = f"{lm.group(1)} — {fo[lm.group(1)]}" + ("\n\n" + lm.group(2) if lm.group(2) else "")
                flash.append({"id": "KC-" + hashlib.md5((f + h.group(2)).encode()).hexdigest()[:8],
                              "domain": dom, "front": front,
                              "back": back, "source": "Lesson knowledge check"})
            continue
        opts = OPT.findall(body)
        if len(opts) < 3:
            continue
        first = OPT.search(body); stem = body[:first.start()].strip()
        lastopt = list(OPT.finditer(body))[len(opts) - 1].end()
        after = body[lastopt:]
        am = re.search(r"(?:Best|Correct) answer[^A-D\n]*?\n*\s*\**\s*([A-D])\b", after, re.I)
        rat = ""
        if am:
            ans = am.group(1)
            rat = after[am.end():].strip()
        elif int(h.group(2)) in answers_sec:
            ans, pos = answers_sec[int(h.group(2))]
            mm2 = re.compile(r"^#{1,2}\s|^</details>", re.M).search(s, pos)
            rat = s[pos: mm2.start() if mm2 else len(s)].strip()
        else:
            print("no answer", f, h.group(0)); continue
        rat = re.sub(r"^[—–:\s]*[^\n]*?\*\*\s*\n", "", rat, count=1) if rat.startswith(("—", " —")) else rat
        rat = re.sub(r"^[\s*:—–-]+", "", rat)
        rat = re.sub(r"<details>.*?</summary>|</details>", "", rat, flags=re.S).strip()
        add_q({"id": f"L{mod}-{os.path.basename(f)[:3].strip('-')}-Q{h.group(2)}", "domain": dom,
               "stem": (title + "\n\n" if title else "") + stem, "options": dict(opts), "answer": [ans],
               "rationale": rat[:2500], "distractors": {}, "source": "Foundations repo · module lesson quiz"})

# 4. CLAUDE-CERTIFICATIONS question bank (associate-foundations)
cert_mocks = {}
qb = json.load(open(os.path.join(CERTS, "question-bank.json")))
for x in qb["questions"]:
    if x["exam"] != "associate-foundations":
        continue
    add_q({"id": "CC-" + x["id"].replace("associate-foundations-", ""), "domain": NAME2D[x["domain"].lower()],
           "stem": x["question"], "options": x["options"], "answer": list(x["answer"].replace(",", "").replace(" ", "")),
           "rationale": x["rationale"], "distractors": {},
           "source": "Certifications repo · " + ("practice questions" if x["source"] == "practice" else x["source"].replace("mock-", "mock exam "))})
    if x["source"].startswith("mock"):
        cert_mocks.setdefault(x["source"], []).append("CC-" + x["id"].replace("associate-foundations-", ""))

# Flashcards
for x in json.load(open(os.path.join(ROOT, "data/flashcards.json"))):
    flash.append({"id": x["id"], "domain": MOD2D[x["domain"]], "front": x["front"], "back": x["back"], "source": "Foundations flashcards"})
fc = json.load(open(os.path.join(CERTS, ".github/assets/flashcards.json")))
for i, c in enumerate(fc["cards"]):
    if "associate-foundations" in c.get("tags", []) or "general" in c.get("tags", []):
        flash.append({"id": f"CCF-{i}", "domain": 0, "front": c["front"], "back": c["back"], "source": "Certifications flashcards (exam facts)"})

# Learn content
learn = []
for d, name, w in DOMAINS:
    mod = [m for m, dd in MOD2D.items() if dd == d][0]
    mdir = glob.glob(os.path.join(ROOT, f"modules/0{mod}-*"))[0]
    items = [{"title": "Domain notes", "md": rd(os.path.join(mdir, "notes.md"))}]
    for lf in sorted(glob.glob(os.path.join(mdir, "lessons/*.md"))):
        t = re.search(r"^#\s+(.+)$", rd(lf), re.M)
        items.append({"title": t.group(1) if t else os.path.basename(lf), "md": rd(lf)})
    learn.append({"domain": d, "items": items})
general = [
    ("Master cheat sheet", os.path.join(ROOT, "docs/master-cheat-sheet.md")),
    ("Exam strategy", os.path.join(ROOT, "docs/exam-strategy.md")),
    ("Glossary", os.path.join(ROOT, "docs/glossary.md")),
    ("Associate cheat sheet (Certifications repo)", os.path.join(CERTS, "associate-foundations/cheat-sheet.md")),
    ("Associate notes (Certifications repo)", os.path.join(CERTS, "associate-foundations/notes.md")),
    ("Commonly confused concepts", os.path.join(CERTS, "guide/confusions.md")),
]
learn.insert(0, {"domain": 0, "items": [{"title": t, "md": rd(p)} for t, p in general if os.path.exists(p)]})

# Fixed mock exams (in original order)
pe12 = rd(os.path.join(ROOT, "practice-exams/practice-exam-01-answers.md")) + rd(os.path.join(ROOT, "practice-exams/practice-exam-02-answers.md"))
fixed = [{"name": "Practice Exam 3 · 60-question blueprint simulation", "minutes": 120, "ids": pe3}]
for k in sorted(cert_mocks):
    fixed.append({"name": "Certifications " + k.replace("mock-", "Mock ") + " · 15 questions", "minutes": 30, "ids": cert_mocks[k]})
for n in (1, 2):
    a = rd(os.path.join(ROOT, f"practice-exams/practice-exam-0{n}-answers.md"))
    ids = re.findall(r"\*\*Question ID:\*\* `([^`]+)`", a)
    fixed.append({"name": f"Foundations Practice Exam {n} · 28 questions", "minutes": 56, "ids": ids})

for q in questions:
    assert q["answer"] and all(a in q["options"] for a in q["answer"]), q["id"]
data = {"domains": [{"id": d, "name": n, "weight": w} for d, n, w in DOMAINS],
        "questions": questions, "flashcards": flash, "learn": learn, "mocks": fixed}
out = os.path.join(ROOT, "study-app/data.json")
json.dump(data, open(out, "w"), ensure_ascii=False)
from collections import Counter
print("questions", len(questions), sorted(Counter(q["domain"] for q in questions).items()))
print("multi", sum(len(q["answer"]) > 1 for q in questions), "flashcards", len(flash), sorted(Counter(c["domain"] for c in flash).items()))
print("mocks", [(m["name"], len(m["ids"])) for m in fixed])
print("bytes", os.path.getsize(out))

# Standalone offline file: page + embedded data (open directly in a browser)
page = rd(os.path.join(ROOT, "study-app/index.html"))
blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
standalone = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
              '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
              '<style>[hidden]{display:none!important}body{margin:0}img{max-width:100%}</style></head><body>'
              + "<script>window.STUDY_DATA=" + blob + "</script>\n" + page + "</body></html>")
with open(os.path.join(ROOT, "study-app/standalone.html"), "w", encoding="utf-8") as f:
    f.write(standalone)
print("standalone bytes", len(standalone.encode()))
