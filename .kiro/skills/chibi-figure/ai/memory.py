"""The memory of the generations: one card each in `memory/`, an index made from them, and a check that none is missing. Standard library only.

python3 ai/memory.py find WORD [WORD ...]   lines of the cards that hold every word (a symptom, a part, a character)
python3 ai/memory.py new GEN                an empty card for the folder references/GEN
python3 ai/memory.py index                  writes memory/INDEX.md from the cards
python3 ai/memory.py check                  a card for each folder of references/gen*, every heading filled, files and modules that exist, index up to date"""
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
FIELDS = ("id", "name", "date", "kind", "input", "module", "moves", "outline", "triposr", "colour", "start_from_it_when")
HEADINGS = ("Asked", "Do it again", "What worked", "What failed, and what fixed it", "Numbers to reuse", "Left")
LONGEST = 5200


def read(path):
    """A card: its fields and its sections."""
    text = path.read_text(encoding="utf-8")
    head = re.match(r"---\n(.*?)\n---\n", text, re.S)
    fields = dict(re.findall(r"^(\w+): *(.*)$", head[1], re.M)) if head else {}
    sections = {h: b.strip() for h, b in re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", text, re.S | re.M)}
    return {"path": path, "text": text, "fields": fields, "sections": sections}


def cards(skill=SKILL):
    found = [read(p) for p in (skill / "memory").glob("gen*.md")]
    return sorted(found, key=lambda c: [int(n) for n in re.findall(r"\d+", c["path"].stem)][:1] + [c["path"].stem])


def index(skill=SKILL):
    rows = ["| Card | Who | From | Outline (TripoSR) | Colour (TripoSR) | Moves | Start from it when |", "|---|---|---|---|---|---|---|"]
    for c in cards(skill):
        f = c["fields"]
        rows.append("| " + " | ".join((f"[{f['id']}]({c['path'].name})", f"{f['name']} ({f['kind']})", f["input"], f"{f['outline']} ({f['triposr'].split('/')[0].strip()})",
                                      f"{f['colour']} ({f['triposr'].split('/')[-1].strip()})", f["moves"], f["start_from_it_when"])) + " |")
    return ("# Index of the generations\n\nWritten by `python3 ai/memory.py index`; do not edit. Outline: overlap with the drawing, 1 is perfect. Colour: distance, 0 is perfect. `-`: not measured.\n"
            "Scores of generations 1 to 8 come from older rulers; compare only 3 (last), 5 (open) and 9 to 13 with each other.\n\n" + "\n".join(rows) + "\n")


def problems(skill=SKILL):
    out = []
    have = cards(skill)
    ids = {c["path"].stem for c in have}
    for d in sorted((skill / "references").glob("gen*")):
        if d.is_dir() and d.name not in ids:
            out.append(f"references/{d.name} has no card: python3 ai/memory.py new {d.name}")
    for c in have:
        name = c["path"].name
        for f in FIELDS:
            if not c["fields"].get(f):
                out.append(f"{name}: field `{f}` is empty")
        for h in HEADINGS:
            if len(c["sections"].get(h, "")) < 12 or "TODO" in c["sections"].get(h, ""):
                out.append(f"{name}: `## {h}` is empty")
        if len(c["text"]) > LONGEST:
            out.append(f"{name}: {len(c['text'])} characters, at most {LONGEST}: a card is what to reuse, the story goes to LOG.md")
        for m in re.findall(r"`(cast/\w+\.py)`", c["text"]):
            if not any((skill / where / m).exists() for where in ("ai/morpho", "../chibi-animate/motion")):
                out.append(f"{name}: names {m}, which does not exist")
        for m in re.findall(r"`(references/[\w./-]+)`", c["text"]):
            if not (skill / m).exists():
                out.append(f"{name}: names {m}, which does not exist")
    where = skill / "memory" / "INDEX.md"
    if not out and (not where.exists() or where.read_text(encoding="utf-8") != index(skill)):
        out.append("memory/INDEX.md is out of date: python3 ai/memory.py index")
    return out


def find(words, skill=SKILL):
    words = [w.lower() for w in words]
    files = [c["path"] for c in cards(skill)] + [skill / "memory/README.md", skill / "LOG.md"]
    hits = []
    for p in files:
        where = ""
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("#"):
                where = line.lstrip("# ")
            elif all(w in line.lower() for w in words):
                hits.append(f"{p.relative_to(skill)}:{n} [{where[:50]}] {line.strip()[:300]}")
    return hits


def new(gen, skill=SKILL):
    path = skill / "memory" / f"{gen}.md"
    if path.exists():
        raise SystemExit(f"{path} exists")
    path.write_text("---\n" + "".join(f"{f}: {gen if f == 'id' else ''}\n" for f in FIELDS) + "---\n\n" + "\n".join(f"## {h}\nTODO\n" for h in HEADINGS), encoding="utf-8")
    return path


def main(argv):
    if argv[:1] == ["find"] and argv[1:]:
        print("\n".join(find(argv[1:])) or "nothing")
    elif argv[:1] == ["new"] and len(argv) == 2:
        print(new(argv[1]))
    elif argv == ["index"]:
        (SKILL / "memory/INDEX.md").write_text(index(), encoding="utf-8")
        print(f"{len(cards())} cards")
    elif argv == ["check"]:
        bad = problems()
        print("\n".join(bad) or f"The memory is complete: {len(cards())} cards.")
        return bool(bad)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
