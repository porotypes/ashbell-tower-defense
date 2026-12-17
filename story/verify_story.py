#!/usr/bin/env python3
"""Static narrative cross-checks. No engine, network or project writes."""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEVELS = json.loads((HERE.parent / "levels" / "Campaign.json").read_text(encoding="utf-8"))["levels"]
DOC = (HERE / "02-script.md").read_text(encoding="utf-8")
CAST = ("HZ SA", "RE DA", "MI AN", "SE NU", "LE GO", "IV PE")
ROLES = set((" ".join(CAST) + " HU VO").split())
RETRY = {f"L{n:02d}": f"E{n:02d}" for n in (5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17, 18)}
ERR = []

def check(condition, issue):
    if not condition:
        ERR.append(issue)

with (HERE / "dialogue.csv").open(encoding="utf-8-sig", newline="") as f:
    lines = list(csv.DictReader(f))
check([s["id"] for s in LEVELS] == [f"L{n:02d}" for n in range(1,19)], "campaign IDs")
check(len(lines) == len(set(row["line_id"] for row in lines)), "duplicate line_id")
check(set(row["speaker_id"] for row in lines) == ROLES, "unmapped or missing voice")
check(set(row["level_id"] for row in lines) == {s["id"] for s in LEVELS}, "wrong scene keys")
doc_keys = re.findall(r"^\|\x60(L\d{2}\.\w+\.\d{2})\x60\|", DOC, flags=re.M)
check(doc_keys == [r["line_id"] for r in lines], "Markdown and CSV key order/content")
doc_rows = {line.split("|")[1].strip(chr(96)):line for line in DOC.splitlines() if line.startswith("|"+chr(96)+"L")}

for i, scene in enumerate(LEVELS):
    key, waves = scene["id"], scene["waves"]
    markers = Counter()
    check("### {} {} · {} 波".format(key, scene["name"], len(waves)) in DOC, key+" title or wave count")
    check(bool(scene.get("optional", {}).get("test")), key+" missing optional condition")
    for row in (r for r in lines if r["level_id"] == key):
        line_id, actor = row["line_id"], row["speaker_id"]
        event, text = row["trigger"], row["text_zh"]
        markers[event] += 1
        check(actor in (CAST[i//3]+" HU VO").split(), line_id+" wrong cast")
        check(line_id == f"{key}.{event}.{markers[event]:02d}", line_id+" wrong cue")
        check(bool(text.strip()) and len(text) <= 32, line_id+" text length")
        check(doc_rows.get(line_id, "").endswith("|"+text+"|"), line_id+" prose drift")
        duration = max(1800, ((500+170*len(text)+99)//100)*100)
        check(int(row["hold_ms"]) == duration, line_id+" duration")
        if event.startswith("CLEAR"):
            valid = re.fullmatch(r"CLEAR([1-9][0-9]*)", event)
            check(bool(valid) and int(valid.group(1)) < len(waves) and markers[event]==1, line_id+" invalid inter-wave cue")
        else:
            check(event in {"OPEN","WON","LOST","BONUS","RETRY","CODA"}, line_id+" unknown cue")
        if event == "RETRY" and key in RETRY:
            eid = RETRY[key]
            check(eid in doc_rows.get(line_id, ""), key+" guard text")
            check(any(g["enemy"]==eid for w in waves for g in w["groups"]), key+" guard unreachable")
    check(markers["OPEN"] >= 2 and markers["WON"] >= 2, key+" missing scene")
    check(all(markers[k]==1 for k in ("LOST","RETRY","BONUS")), key+" branch cardinality")
    check(bool(markers["CODA"]) == ((i+1)%3==0), key+" chapter coda")
    if key == "L12":
        check(set(k for k in markers if k.startswith("CLEAR")) == {f"CLEAR{w}" for w in range(1,8)}, "L12 seven markers")
        check(waves[-1]["groups"][0]["enemy"] == "E12", "L12 abbey finale")
    if (i+1)%3 == 0:
        groups = waves[-1]["groups"]
        check(len(groups)==1 and groups[0]["count"]==1 and groups[0]["enemy"]=="E"+key[1:], key+" chapter boss")
counts = Counter("CLEAR" if r["trigger"].startswith("CLEAR") else r["trigger"] for r in lines)
for msg in ERR:
    print("FAIL", msg)
print(f"{len(LEVELS)} missions, {sum(len(l['waves']) for l in LEVELS)} waves, {len(ROLES)} voices, {len(lines)} text cues, {dict(counts)}, errors={len(ERR)}")
raise SystemExit(1 if ERR else 0)
