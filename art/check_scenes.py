"""Ashbell 战术镜头静态复核。只读设计数据，不是游戏/渲染器/真人测试。Python 3.9+。"""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path
from fractions import Fraction

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--data", type=Path, default=HERE.parent, help="含 levels/、systems/ 的数据根目录")
args = ap.parse_args()


def require(ok, reason):
    if not ok:
        raise SystemExit("FAIL: " + reason)


def records(folder, name):
    with (folder / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def distance(p, a, b):
    # 路是有限折线，不能将线向端点以外延伸。
    x, y = b[0] - a[0], b[1] - a[1]
    length2 = x*x + y*y
    require(length2 > 0, f"zero-length edge {a}->{b}")
    u = min(1, max(0, ((p[0]-a[0])*x + (p[1]-a[1])*y)/length2))
    return math.dist(p, (a[0]+u*x, a[1]+u*y))


def guard_dist(p, routes, air):
    return min((distance(p, a, b) for key, route in routes.items() if (key == "F") == air
                for a, b in zip(route["xy"], route["xy"][1:])), default=math.inf)


spec = json.loads((args.data / "levels/Campaign.json").read_text(encoding="utf-8"))
require((spec["tickHz"], spec["gridMeters"], spec["extent"]) == (20, 2, [24, 20]), "time/space revision")
levels = spec["levels"]
sys = args.data / "systems"
towers = records(sys, "buildings")
actives = records(sys, "actives")
enemies = records(sys, "enemies")
rows = records(HERE, "effects")
document = (HERE / "effects.md").read_text(encoding="utf-8")
lighting = (HERE / "lighting.md").read_text(encoding="utf-8")
require(tuple(map(len, (levels, towers, actives, enemies, rows))) == (18, 18, 6, 18, 40), "manifest")
timing = {"FX_ENEMY_MELEE": ("ENEMY", 6, 0, 0), "FX_SYS_LEAD": ("SYS", 0, 0, 0)}
for src in towers + actives + enemies:
    name = src.get("effect_id") or src.get("skill_id")
    if name:
        require(name not in timing, f"duplicate system FX {name}")
        timing[name] = (src["id"], int(src["windup_t"]), int(src.get("travel_t", 0)), int(src["duration_t"]))
require(len(timing) == len(rows) and {x["effect_id"] for x in rows} == set(timing), "unknown/duplicate FX")
for row in rows:
    name = row["effect_id"]
    src, wind, travel, dur = timing[name]
    require((row["source_id"], *(int(row[k]) for k in ("windup_t", "travel_t", "duration_t"))) ==
            (src, wind, travel, dur) and int(row["contact_t"]) == wind + travel, f"{name} timing")
    line = (f'|{row["name"]} · {name} / {row["priority"]} · {row["light"]}|'
            f'{wind}+{travel}→{wind+travel} / {dur} / {row["tail_max_t"]}|'
            + "|".join(row[k] for k in ("preparation", "contact", "visual_and_sound", "exception")) + "|")
    require(document.splitlines().count(line) == 1, f"{name} markdown out of sync")
print("FX: 38 system + 2 shared, clocks & Markdown rows OK")
cue = {r["source_id"]: int(r["contact_t"]) for r in rows}
watch = {"E03":24, "E06":32, "E09":36, "E10":12, "E11":14, "E12":30, "E15":36,
         "E17":18, "E18":32, "ENEMY":6, "A03":6, "A04":8}
for src, ticks in watch.items():
    require(cue[src] == ticks, f"{src} revise cue test")
print("warning ms 1x/2x:", " ".join(f"{s}={t*50}/{t*25}" for s, t in watch.items() if not s.startswith("A")))
# t=0 为敌人起手；先结算主动，同刻 A04 无法预防，A03 可抢在锤击前修复。
pair = cue["E18"] + timing["FX_E18_ECHO"][-1]
checkpoints = [cue["E11"] - cue["A04"] + 1, cue["E09"] - cue["A03"],
               cue["E18"] - cue["A03"] + 1, pair - cue["A03"]]
require(checkpoints == [7, 30, 27, 62], "revisit timing examples")
print("confirmation ticks: E11/A04 first 7; E09/A03 last 30; E18/A03 27..62 (after hit: 33..62)")

# Independent paper fixture: positions along the actual L12 axis-aligned route,
# in thousandths of a grid. This is NOT an engine, status or audio test.
abbot = levels[11]
boss = abbot["waves"][-1]["groups"][0]
assert (abbot["id"], boss["enemy"], boss["start"]) == ("L12", "E12", 0)
speed = next(e["speed"] for e in enemies if e["id"] == boss["enemy"])
step = Fraction(speed) * 1000 / spec["tickHz"]
require(step == 21, "recalculate L12 seeded fixture movement")
path = [[x * 1000, y * 1000] for x, y in abbot["routes"][boss["route"]]["xy"]]
def abbot_at(travelled):
    for a, b in zip(path, path[1:]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        require((dx == 0) != (dy == 0), "fixture requires axis-aligned nonzero leg")
        span = abs(dx)+abs(dy)
        if travelled <= span:
            return tuple(v + travelled * (d//span) for v, d in zip(a, (dx, dy)))
        travelled -= span
    raise ValueError("L12 boundary fixture reached path end")

pad_ids = ("P06", "P08", "P11")
def abbot_mask(center):
    return tuple(k for k in pad_ids if sum((v*1000-c)**2 for v, c in
                 zip(abbot["pads"][k], center)) <= 4000**2)

for tick, old, new, pre, post in (
    (641, (8000, 9461), (8000, 9482), pad_ids, ("P06",)),
    (540, (8000, 7340), (8000, 7361), ("P08", "P11"), pad_ids),
):
    # Before step 2 at t=tick, exactly tick prior motions have taken place,
    # including the one at t=0.
    before, after = abbot_at(tick*step), abbot_at((tick+1)*step)
    require((before, after) == (old, new), f"L12 movement fixture changed t={tick}")
    require((abbot_mask(before), abbot_mask(after)) == (pre, post), f"L12 radius fixture t={tick}")
print("L12 E12: two exact pre/post movement boundary fixtures verified (geometry only)")

minimum = [math.inf]*3
air_risk, exact, near_count = [], [], 0
num_pads = num_placements = eligible_placements = 0
for i, lv in enumerate(levels, 1):
    key = lv["id"]
    require(key == f"L{i:02d}" and lighting.count(f"|{key} ") == 1, f"{key} lighting")
    pads = lv["pads"]
    routes = lv["routes"]
    require(all(r["xy"][-1] == lv["core"] for r in routes.values()), f"{key} core")
    require(all(min(p[0], p[1], 24-p[0], 20-p[1]) >= 1 for p in pads.values()), f"{key} clipped pad")
    core = [lv["core"]] + lv["fires"]
    pp = min(math.dist(a, b) for a, b in itertools.combinations(pads.values(), 2))
    pc = min(math.dist(a, b) for a, b in itertools.product(pads.values(), core))
    pd = min(guard_dist(p, routes, False) for p in pads.values())
    require(min(pp, pc, pd) >= 2-1e-9, f"{key} below art 4m envelope; inspect")
    require(all(max(abs(a[0]-b[0]), abs(a[1]-b[1])) >= 2 for a, b in itertools.combinations(pads.values(), 2)),
            f"{key} overlapping square pads")
    minimum = [min(old, val) for old, val in zip(minimum, (pp, pc, pd))]
    num_pads += len(pads)
    possible = [t for t in towers if t["unlock"] <= key]
    num_placements += len(possible)*len(pads)*4
    eligible_placements += sum(4 for t in possible for p in pads.values()
                               if t["id"] not in ("B02", "B08") or guard_dist(p, routes, False) <= 2.5)
    if "F" in routes:
        near = []
        for name, p in pads.items():
            meters = 2 * guard_dist(p, routes, True)
            if meters < (3.7+3.4)/2 + 1e-9:
                near.append(name)
            if meters < 1e-9:
                exact.append((key, name))
        air_risk.append(f"{key}:" + ",".join(near))
        near_count += len(near)
    if i % 3 == 0:
        terminal = lv["waves"][-1]["groups"]
        require(len(terminal) == 1 and terminal[0]["enemy"] == "E"+key[1:] and terminal[0]["count"] == 1,
                f"{key} no longer solo finale")
    if key in ("L06", "L18"):
        groups = lv["waves"][-2]["groups"]
        require(sum(g["count"] for g in groups) == {"L06":30, "L18":43}[key] and
                any(g["route"] == "F" for g in groups), f"{key} separate pressure sample changed")
require(exact == [("L15", "P06"), ("L17", "P18")], "revise exact overflights")
print(f"pads {num_pads}, min pad/pad, pad/core-or-fire, pad/road (m):", [2*x for x in minimum])
print(f"placement states gross {num_placements}; after road-anchor gate {eligible_placements}")
print(f"F lanes {len(air_risk)}, broad screen {near_count}, exact {exact}; not 3D intersections")
print("\n".join(air_risk))
print("PASS: static cues, fixture counts and 2D envelopes only. No UE or usability results.")
