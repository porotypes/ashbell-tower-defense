#!/usr/bin/env python3
"""Static narrative cross-checks. No engine, network or project writes."""
import csv
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEVELS = json.loads((HERE.parent / "levels" / "Campaign.json").read_text(encoding="utf-8"))["levels"]
DOC = (HERE / "02-script.md").read_text(encoding="utf-8")
CAST = ("HZ SA", "RE DA", "MI AN", "SE NU", "LE GO", "IV PE")
ROLES = set((" ".join(CAST) + " HU VO").split())
NAMES = dict(zip("HZ SA RE DA MI AN SE NU LE GO IV PE HU VO".split(),
                 "榛 盐叔 苇 达娅 弥迦 阿杏 瑟芙 纽恩 蕾娜 戈德 伊文 佩 噤王 河谷旧谣".split()))
LABEL = dict(OPEN="开场", WON="胜利", BONUS="可选达成", LOST="失守", RETRY="重试", CODA="章尾")
ERR = []

def check(condition, issue):
    if not condition:
        ERR.append(issue)

with (HERE / "dialogue.csv").open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    check(reader.fieldnames == "line_id,level_id,trigger,speaker_id,text_zh,hold_ms".split(","), "dialogue header")
    lines = list(reader)
with (HERE / "cue-rules.csv").open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    check(reader.fieldnames == "line_id,relation,enemy_any,route_all,route_none".split(","), "rules header")
    specs = list(reader)
with (HERE.parent / "systems" / "enemies.csv").open(encoding="utf-8-sig", newline="") as f:
    leaks = {r["id"]: int(r["leak"]) for r in csv.DictReader(f)}

def tokens(value):
    return value.split(";") if value else []

def matches(rule, wave):
    enemies = {g["enemy"] for g in wave["groups"] if g["count"] > 0}
    roads = {g["route"] for g in wave["groups"] if g["count"] > 0}
    any_of = set(tokens(rule["enemy_any"]))
    return bool((not any_of or any_of & enemies)
                and set(tokens(rule["route_all"])) <= roads
                and not set(tokens(rule["route_none"])) & roads)

by_id = {row["line_id"]:row for row in lines}
rules = {r["line_id"]:r for r in specs}
check(len(specs) == len(rules), "duplicated cue rule")
check(set(rules) <= set(by_id), "orphan cue rule")
check({k for k,r in rules.items() if r["relation"] == "RETRY"}
      == {k for k,r in by_id.items() if r["trigger"] == "RETRY"}, "RETRY rule coverage")
check("L10.CLEAR3.01" not in by_id and "L10.CLEAR2.01" in by_id, "retired L10 preview")
# Content floor: deleting a guard must not silently turn a fact into unconditional narration.
required = {
    "L02": [3], "L03": [4], "L04": [1], "L05": [2], "L06": [5], "L07": [2],
    "L08": [2], "L09": [2,6], "L10": [1,2], "L11": [1,3], "L12": [3], "L13": [1],
    "L14": [1,2], "L15": [2,4,7], "L16": [1,3,5], "L17": [1,2], "L18": [5,8],
}
for k, numbers in required.items():
    for n in numbers:
        check(f"{k}.CLEAR{n}.01" in rules, f"{k}/W{n} missing guard")
retry_eligible = {}
guard_counts = Counter()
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
        display = "灰里的声音" if actor == "HU" and key < "L12" else NAMES.get(actor)
        title = LABEL.get(event, "第 "+event[5:]+" 波后")
        rule = rules.get(line_id)
        if rule:
            rel = rule["relation"]
            guard = tokens(rule["enemy_any"])
            guard_counts[rel] += 1
            check(None not in row and None not in rule, line_id+" extra column")
            check(set(guard) <= set(leaks), line_id+" bad enemy filter")
            allowed = set(scene["routes"])
            check(set(tokens(rule["route_all"])+tokens(rule["route_none"])) <= allowed, line_id+" bad route")
            if rel == "RETRY":
                check(event == "RETRY", line_id+" not retry")
                if guard:
                    title += " · " + " 或 ".join(guard)
                retry_eligible[key] = [w["wave"] for w in waves if matches(rule,w)]
                check(bool(retry_eligible[key]), key+" unreachable retry")
            else:
                check(rel in ("CLEARED","NEXT") and event.startswith("CLEAR"), line_id+" bad relation")
                check(bool(guard or rule["route_all"] or rule["route_none"]), line_id+" empty guard")
                if re.fullmatch(r"CLEAR[1-9][0-9]*", event):
                    pos = int(event[5:]) - (rel == "CLEARED")
                    check(0 <= pos < len(waves) and matches(rule,waves[pos]), line_id+" wrong wave for cue")
        check(doc_rows.get(line_id) == f"|`{line_id}`|{title}|{display}|{text}|", line_id+" text/speaker/timing drift")
        duration = max(1800, ((500+170*len(text)+99)//100)*100)
        check(int(row["hold_ms"]) == duration, line_id+" duration")
        if event.startswith("CLEAR"):
            valid = re.fullmatch(r"CLEAR([1-9][0-9]*)", event)
            check(bool(valid) and int(valid.group(1)) < len(waves) and markers[event]==1, line_id+" invalid inter-wave cue")
        else:
            check(event in {"OPEN","WON","LOST","BONUS","RETRY","CODA"}, line_id+" unknown cue")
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
# Editorial guards and ST-03: static potential leaks, never fabricated deaths.
for key, expected in {"L06":[6],"L09":[7],"L11":[2,3,4,5,7],"L12":[8],"L18":[9]}.items():
    check(retry_eligible.get(key) == expected, key+" wrong retry window")
for key,wno,damage in [("L06",1,21),("L09",1,18),("L09",2,22),("L18",1,32),
                       ("L06",6,20),("L09",7,20),("L18",9,20)]:
    wave = LEVELS[int(key[1:])-1]["waves"][wno-1]
    check(sum(leaks[g["enemy"]] * g["count"] for g in wave["groups"]) == damage, f"ST-03 {key} W{wno}")
# Chinese cue minima must fit each reserved shot at 1x; dubbing or accessible modes can extend it.
for ids,window in [
    (["L01.OPEN.01","L01.OPEN.02"],6000), (["L01.OPEN.03","L01.OPEN.04"],6000),
    (["L18.WON.01"],5000), (["L18.WON.02","L18.WON.03","L18.WON.04"],6000),
    (["L18.CODA.01"],5000), (["L18.CODA.02"],5000-3000), (["L18.CODA.03"],5000),
]:
    check(all(k in by_id for k in ids) and sum(int(by_id[k]["hold_ms"]) for k in ids) <= window,
          "shot too short "+str(ids))
print(f"cue rules={dict(guard_counts)}, retry wave filters={sum(len(s['waves']) for s in LEVELS)},"
      f" eligible={sum(map(len,retry_eligible.values()))}, all optional paths included hold_ms={sum(int(r['hold_ms']) for r in lines)}")
for msg in ERR:
    print("FAIL", msg)
print(f"{len(LEVELS)} missions, {sum(len(l['waves']) for l in LEVELS)} waves, {len(ROLES)} voices, {len(lines)} text cues, {dict(counts)}, errors={len(ERR)}")
raise SystemExit(1 if ERR else 0)
