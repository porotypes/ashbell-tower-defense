#!/usr/bin/env python3
"""Run Python 3 stdlib cross-checks; verifies design records, not engine behavior."""
import collections
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors = []
def check(test, msg):
    if not test:
        errors.append(msg)

def rows(rel):
    with (ROOT / rel).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

campaign = json.loads((ROOT / 'levels/Campaign.json').read_text(encoding='utf-8'))
levels = campaign['levels']
expected_ids = [f'L{i:02d}' for i in range(1, 19)]
check([x['id'] for x in levels] == expected_ids, 'campaign order/cardinality')
check(campaign['tickHz'] == 20 and campaign['gridMeters'] == 2, 'simulation scale')
tables = {}
for group, prefix, count in [('buildings','B',18),('enemies','E',18),('actives','A',6)]:
    records = rows(f'systems/{group}.csv')
    expected = [f'{prefix}{i:02d}' for i in range(1,count+1)]
    check([x['id'] for x in records] == expected, f'{group} registry IDs')
    for i, rec in enumerate(records, start=1):
        check(rec['unlock'] == (f'L{(i-1)*3+1:02d}' if prefix == 'A' else f'L{i:02d}'), f'unlock {rec["id"]}')
    tables[group] = {x['id']: x for x in records}
fx_by_source = {}
for group, table in tables.items():
    for source, r in table.items():
        fx = r.get('effect_id') or r.get('skill_id')
        if fx:
            check(fx not in fx_by_source, f'duplicate registered effect {fx}')
            fx_by_source[fx] = (source, int(r['windup_t']), int(r.get('travel_t', 0)), int(r['duration_t']))
known_fx = set(fx_by_source)
if (ROOT / 'art/effects.csv').exists():
    art_rows = rows('art/effects.csv')
    documented_fx = {x['effect_id']: x for x in art_rows}
    check(len(art_rows) == len(documented_fx) == 40, 'art effect IDs duplicate/count')
    check(set(documented_fx) == known_fx | {'FX_ENEMY_MELEE','FX_SYS_LEAD'}, 'art IDs mismatch')
    audio_file = ROOT / 'audio/cues.md'
    if audio_file.is_file():
        audio_fx = collections.Counter(re.findall(
            r'^\|[ \t]*(FX_[A-Z0-9_]+)[ \t]*\|', audio_file.read_text(encoding='utf-8'), re.MULTILINE
        ))
        art_fx = set(documented_fx)
        missing = sorted(art_fx - audio_fx.keys())
        extra = sorted(audio_fx.keys() - art_fx)
        duplicates = sorted(f'{fx} ({count})' for fx, count in audio_fx.items() if count > 1)
        check(not missing, f'audio FX IDs missing: {", ".join(missing)}')
        check(not extra, f'audio FX IDs unknown: {", ".join(extra)}')
        check(not duplicates, f'audio FX IDs duplicated: {", ".join(duplicates)}')
    else:
        errors.append('missing audio/cues.md')
    for fx, (source, w, t, d) in fx_by_source.items():
        r = documented_fx.get(fx)
        if r:
            check((r['source_id'],int(r['windup_t']),int(r['travel_t']),int(r['contact_t']),int(r['duration_t'])) == (source,w,t,w+t,d), f'{fx} source/timing mismatch')
else:
    errors.append('missing art/effects.csv')
waves = groups = units = 0
spawned = collections.Counter()
for n, lv in enumerate(levels, start=1):
    k = lv['id']
    check(lv['supplies'] == 180+20*(n-1) and lv['income'] == 45+3*(n-1), f'{k} economy')
    check(len({tuple(p) for p in lv['pads'].values()}) == len(lv['pads']), f'{k} duplicate pad centers')
    for rid, r in lv['routes'].items():
        check(r['xy'][-1] == lv['core'], f'{k} route {rid} misses core')
        check(not any(a == b for a,b in zip(r['xy'],r['xy'][1:])), f'{k} route {rid} zero-length edge')
    check([w['wave'] for w in lv['waves']] == list(range(1,len(lv['waves'])+1)), f'{k} wave order')
    for w in lv['waves']:
        waves += 1
        for g in w['groups']:
            groups += 1
            e = tables['enemies'].get(g['enemy'])
            check(e is not None and e['unlock'] <= k, f'{k} unknown/early enemy {g["enemy"]}')
            check(g['route'] in lv['routes'] and g['start'] >= 0 and g['interval'] >= 0 and g['count'] > 0, f'{k}/W{w["wave"]} invalid spawn')
            units += g['count']
            spawned[g['enemy']] += g['count']
    if n%3 == 0:
        last = lv['waves'][-1]['groups']
        check(len(last) == 1 and last[0]['enemy'] == f'E{n:02d}' and last[0]['count'] == 1, f'{k} single-boss final wave')
check(waves == 111, f'wave count {waves}')
check(set(tables['enemies']) <= set(spawned), 'enemy registry has unspawned IDs')
print(f'{len(levels)} levels, {waves} waves, {groups} cohorts, {units} base spawns, {len(known_fx)} canonical FX keys')
for err in errors:
    print('FAIL', err)
raise SystemExit(1 if errors else 0)
