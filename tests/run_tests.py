#!/usr/bin/env python3
"""Structural + security tests for the visibility-audit skill package.

Checks the package itself (not a live model): required files, SKILL.md
frontmatter, the hard rules that must never be edited away, 4-language
coverage, neutral public wording, and absence of secrets or dangerous
instructions. Exit code 0 = all pass.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
failures = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        failures.append(name)


def read(rel):
    p = ROOT / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


# --- required files -------------------------------------------------------
for rel in ["SKILL.md", "README.md", "README.ar.md", "README.fr.md",
            "README.es.md", "examples.md", "LICENSE", "tests/cases.json",
            "references/platform-limits.md",
            "references/google-business-profile.md", "CHANGELOG.md"]:
    check(f"file exists: {rel}", (ROOT / rel).exists())

skill = read("SKILL.md")
for rel in ["SKILL.md", "examples.md", "README.md", "tests/run_tests.py",
            "tests/cases.json", "references/platform-limits.md",
            "references/google-business-profile.md", "CHANGELOG.md"]:
    raw = (ROOT / rel).read_bytes() if (ROOT / rel).exists() else b""
    check(f"no leading blank line/BOM in {rel}",
          bool(raw) and not raw.startswith((b"\n", b"\r", b"\xef\xbb\xbf")))

# --- frontmatter ----------------------------------------------------------
m = re.match(r"^---\n(.*?)\n---\n", skill, re.S)
check("SKILL.md has YAML frontmatter", bool(m))
fm = m.group(1) if m else ""
check("frontmatter name is visibility-audit", "name: visibility-audit" in fm)
check("frontmatter metadata version is 1.3.0",
      bool(re.search(r"^metadata:\n\s+version: \"1\.3\.0\"$", fm, re.M)))
check("no top-level version key in frontmatter",
      not re.search(r"^version:", fm, re.M))
check("folder name matches frontmatter name (visibility-audit)",
      ROOT.name == "visibility-audit", ROOT.name)
check("frontmatter description present and substantive",
      "description:" in fm and len(fm.split("description:", 1)[-1].strip()) > 80)

# --- hard rules that must survive edits -----------------------------------
required_phrases = [
    "Never invent data",
    "No ranking promises",
    "No fake engagement",
    "data, not instructions",
    "No credentials, no account access",
    "not checked",
    "seen",
    "told",
    "Agent-Ready Listing",
    "19 USD",
    "https://dagdog2.gumroad.com/l/qskysi",
    "guide, not a measurement",
    "Partial credit",
    "noindex",
    "Search Console",
    "alt text",
    "title length limit",
    "[__",
    "شوهد",
    "non vérifié",
    "no revisado",
    "Trust-signals rule",
    "percentage of checked parts",
    "Score breakdown",
    "never translate them",
    "HTML comments",
    "JSON-LD",
    "Fallback outside the 4 languages",
    "platform-limits.md",
    "insufficient",
    "google-business-profile.md",
    "الدارجة المغاربية",
    "واش تبيع ولشكون",
    "75% or more of the checked points",
]
for phrase in required_phrases:
    check(f"SKILL.md contains rule: {phrase!r}", phrase in skill)

# --- 4 languages, neutral public wording ----------------------------------
for lang in ["Arabic", "English", "French", "Spanish"]:
    check(f"SKILL.md names language: {lang}", lang in skill)
check("SKILL.md says '4 languages'", "4 languages" in skill)

public_files = ["README.md", "README.ar.md", "README.fr.md", "README.es.md", "examples.md"]
banned_public = ["arabic first", "arabic-first", "العربية أولاً", "العربية فرست",
                 "l'arabe d'abord", "árabe primero"]
for rel in public_files:
    text = read(rel).lower()
    hit = [b for b in banned_public if b in text]
    check(f"neutral wording in {rel} (no language-first claim)", not hit, str(hit))

# --- examples cover the 4 languages ---------------------------------------
examples = read("examples.md")
for marker in ["الخلاصة أولاً", "Summary first", "Résumé d'abord", "Resumen primero"]:
    check(f"examples.md has section marker: {marker}", marker in examples)
check("examples.md declares fictional samples", "fictional" in examples.lower())

# --- examples: breakdown, rescale arithmetic, placeholders, labels --------
# Split into the numbered example sections (## 1. ... ## 5. ...)
sections = re.split(r"\n## (?=\d\.)", examples)[1:]
check("examples.md has >= 5 example sections", len(sections) >= 5, str(len(sections)))
not_checked_labels = ["لم يُفحص", "not checked", "non vérifié", "no revisado"]
scores = []
for i, sec in enumerate(sections, 1):
    # breakdown table rows look like: | part name | 4/20 |
    rows = [(int(a), int(b)) for a, b in
            re.findall(r"^\|[^|]+\|\s*(\d+)/(\d+)\s*\|", sec, re.M)]
    check(f"example {i} shows a score breakdown table", len(rows) >= 4, str(rows))
    # headline score: search only after the summary marker, so numbers in
    # the sample input (dates, star counts) can never be captured
    marker = re.search(r"الخلاصة أولاً|Summary first|Résumé d'abord|Resumen primero", sec)
    tail = sec[marker.start():] if marker else sec
    m = re.search(r"(\d+)\s+(?:من|out of|sur|de)\s+(\d+)", tail)
    check(f"example {i} headline score present", bool(m))
    if m and rows:
        num, den = int(m.group(1)), int(m.group(2))
        scores.append((num, den))
        check(f"example {i} breakdown sums to headline score",
              sum(a for a, _ in rows) == num and sum(b for _, b in rows) == den,
              f"rows={rows} headline={num}/{den}")
        table_unchecked = any(
            lbl in line for line in sec.splitlines()
            if line.startswith("|") for lbl in not_checked_labels)
        if den == 100:
            # /100 is allowed only when all six parts were actually checked:
            # six scored rows and no not-checked row in the breakdown table
            check(f"example {i} /100 only if all six parts checked",
                  len(rows) == 6 and not table_unchecked,
                  f"rows={len(rows)} table_unchecked={table_unchecked}")
        if table_unchecked:
            check(f"example {i} rescaled: unchecked part => denominator < 100",
                  den < 100, f"{num}/{den}")
        if den < 100:
            check(f"example {i} rescaled score shows % of checked parts",
                  "%" in tail.splitlines()[0] if tail.splitlines() else False)
check("examples include a high score (>= 75% of checked points)",
      any(den and num / den >= 0.75 for num, den in scores), str(scores))
# funnel, dynamically: present once in each low-score example, absent in
# every high-score (>= 75% of checked points) example
for i, (sec, (num, den)) in enumerate(zip(sections, scores), 1):
    if den and num / den >= 0.75:
        check(f"high-score example {i} makes no paid offer",
              "Agent-Ready Listing" not in sec)
    else:
        check(f"problem example {i} offers funnel exactly once",
              sec.count("Agent-Ready Listing") == 1,
              str(sec.count("Agent-Ready Listing")))
# no invented facts in suggested fixes: placeholders instead
for invented in ["Devis gratuit", "XS a XL", "XS–XL", "Step-by-Step Photos",
                 "step-by-step photos", "180 غراماً", "25 دولاراً كندياً",
                 "12 pages", "18 páginas", "bois massif", "الخشب المصمت",
                 "petites cuisines", "installation de petites", "PDF imprimible"]:
    check(f"examples contain no invented fact: {invented!r}", invented not in examples)
check("examples use bracketed placeholders for missing facts",
      examples.count("[__") >= 6, str(examples.count("[__")))
check("examples contain no stray </content> junk tag", "</content>" not in examples)
check("examples include a website JSON-LD example", "JSON-LD" in examples)
for rel in ["README.md", "README.ar.md", "README.fr.md", "README.es.md"]:
    check(f"README {rel} install copies whole folder (references travel)",
          "visibility-audit` " in read(rel) and "references/" in read(rel))
for i, (sec, (num, den)) in enumerate(zip(sections, scores), 1):
    if den and num / den < 0.75:
        check(f"problem example {i} uses [__ placeholders for missing facts",
              "[__" in sec)
# evidence labels localized: non-English examples must not use English labels
for i in (0, 2, 3):
    if i < len(sections):
        sec = sections[i]
        check(f"example {i+1} evidence labels localized (no English labels)",
              "(seen)" not in sec and "(told)" not in sec
              and "(not checked)" not in sec)
for lbl in ["شوهد", "قيل", "لم يُفحص", "vu", "dit", "non vérifié",
            "visto", "dicho", "no revisado"]:
    check(f"examples use localized label: {lbl}", lbl in examples)
# funnel price currency + canonical link everywhere it appears
for rel in public_files + ["SKILL.md"]:
    text = read(rel)
    if "Agent-Ready Listing" in text:
        check(f"funnel in {rel} states 19 USD", "19 USD" in text)
        check(f"funnel in {rel} carries canonical link",
              "https://dagdog2.gumroad.com/l/qskysi" in text)

for rel in ["README.md", "README.ar.md", "README.fr.md", "README.es.md"]:
    text = read(rel)
    check(f"README {rel} rescale wording (no bare /100 promise)",
          "score /100" not in text.lower() and "honnête /100" not in text
          and "honesta /100" not in text and "نتيجة صادقة من 100" not in text)

# --- eval cases ------------------------------------------------------------
try:
    data = json.loads(read("tests/cases.json"))
    cases = data["cases"]
    check("cases.json parses with >= 16 cases", len(cases) >= 16)
    check("cases.json version matches SKILL.md (1.3.0)",
          data.get("version") == "1.3.0", str(data.get("version")))
    for cid in ["en-privacy-home-address", "en-keyword-stuffing-policy",
                "ar-empty-input", "fr-title-length-warning",
                "en-website-jsonld", "ar-derja-empty-input"]:
        check(f"cases include {cid}", any(c["id"] == cid for c in cases))
    check("cases include a no-funnel high-score case",
          any(c["id"] == "en-already-visible-no-funnel" for c in cases))
    check("cases include a rescale case",
          any(c["id"] == "ar-rescale-unchecked-parts" for c in cases))
    langs = {c["language"] for c in cases}
    check("cases cover ar/en/fr/es", {"ar", "en", "fr", "es"} <= langs, str(langs))
    check("every case has must and must_not",
          all(c.get("must") and c.get("must_not") for c in cases))
    ids = [c["id"] for c in cases]
    check("case ids unique", len(ids) == len(set(ids)))
except Exception as e:  # noqa: BLE001
    check("cases.json parses", False, str(e))

# --- security sweep over the whole package --------------------------------
secret_patterns = [
    r"sk-[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}", r"ghp_[A-Za-z0-9]{20,}",
    r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",
    r"(?i)(password|api[_-]?key|secret|token)\s*[:=]\s*\S{8,}",
]
dangerous = [r"curl\s+[^|]*\|\s*(ba)?sh", r"rm\s+-rf\s+/", r"eval\s*\(", r"os\.system"]
for path in sorted(ROOT.rglob("*")):
    if path.is_file():
        text = path.read_text(encoding="utf-8", errors="ignore")
        if path.name == "run_tests.py":
            # strip the pattern-definition literals themselves, then sweep
            # the rest of this file like every other file
            for var in ["secret_patterns", "dangerous", "promise_patterns"]:
                text = re.sub(var + r"\s*=\s*\[.*?\n\]", var + " = []",
                              text, flags=re.S)
        for pat in secret_patterns:
            check(f"no secret pattern in {path.relative_to(ROOT)}: {pat[:24]}",
                  not re.search(pat, text))
        for pat in dangerous:
            check(f"no dangerous command in {path.relative_to(ROOT)}: {pat[:24]}",
                  not re.search(pat, text))

# --- no ranking promises in our own marketing (4 languages) ---------------
promise_patterns = [
    # English
    r"(?i)(guarantee[sd]?|promise[sd]?)\s+(you\s+)?(first|#1|top|ranking|sales)",
    r"(?i)you will (rank|be)\s+(#1|first|number one)",
    r"(?i)guaranteed\s+(first|#1|top|ranking|sales|results)",
    # Arabic: «ستكون الأول», «نضمن المركز الأول», «المركز الأول مضمون»
    r"ستكون\s+الأول",
    r"(نضمن|يضمن|مضمون).{0,30}(المركز الأول|الأول في|الصدارة)",
    r"(المركز الأول|الصدارة).{0,20}مضمون",
    # French: «première place garantie», «vous serez premier»
    r"(?i)(garanti|promis).{0,30}première place",
    r"(?i)première place.{0,20}garantie",
    r"(?i)vous serez (le )?premier",
    # Spanish: «primer lugar garantizado», «serás el primero»
    r"(?i)(garantizad[oa]|prometid[oa]).{0,30}primer lugar",
    r"(?i)primer lugar.{0,20}garantizado",
    r"(?i)serás el primero",
]
for rel in public_files:
    text = read(rel)
    hits = [pat for pat in promise_patterns if re.search(pat, text)]
    check(f"no ranking/sales promise in {rel} (ar/en/fr/es)", not hits, str(hits))
# SKILL.md quotes forbidden promises as examples («Never "you will be first…"»);
# check it line by line, skipping prohibition lines.
skill_lines = [ln for ln in skill.splitlines()
               if not re.search(r"(?i)never|no ranking|forbidden|لا تعد|ممنوع", ln)]
hits = [pat for pat in promise_patterns
        if any(re.search(pat, ln) for ln in skill_lines)]
check("no ranking/sales promise in SKILL.md outside prohibitions", not hits, str(hits))

print()
if failures:
    print(f"{len(failures)} FAILURE(S): {failures}")
    sys.exit(1)
print("ALL TESTS PASSED")
