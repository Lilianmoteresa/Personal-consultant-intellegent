"""Compile annotated decisions from a local field graph. No network or raw transcript export."""
import json
from pathlib import Path


def check(value, message):
    if not value:
        raise ValueError(message)


def dialogue_act(speaker, purpose, form='未判定'):
    """Classify by conversational intent, never by a question mark alone."""
    check(speaker in ('博主', '咨询者'), 'unknown speaker')
    check(form in ('直接问', '反问', '陈述', '未判定'), 'unknown form')
    check(purpose in ('补充事实', '核对理解', '探索取舍', '挑战假设', '请求解释',
                      '表达观点', '提供选择', '未判定'), 'unknown purpose')
    followup = purpose in ('补充事实', '核对理解', '探索取舍', '挑战假设', '请求解释')
    return dict(speaker=speaker, recipient='咨询者' if speaker == '博主' else '博主',
                form=form, purpose=purpose, followup=followup if purpose != '未判定' else None,
                evaluate_next_question=speaker == '博主' and followup)


def compile_turns(graph, notes, creator):
    cases = {}
    for case in graph:
        if case['creator'] == creator:
            check(case['code'] not in cases, 'duplicate case')
            cases[case['code']] = case
    seen = set()
    for line in notes:
        if not line.strip() or line.startswith('#'):
            continue
        code, before, action, reply, outcome, note = line.strip().split(' ', 5)
        kind, gap, hypothesis, purpose, shift, reason, *labels = note.split('|')
        check(len(labels) in (0,2), 'supply both purpose and form')
        act = dialogue_act('博主', *(labels or ['未判定','未判定']))
        check(all(v.strip() for v in (kind, gap, hypothesis, purpose, shift, reason)), 'empty annotation')
        case = cases[code]

        def node(number):
            check(number.isdigit() and 0 < int(number) <= len(case['fields']), 'field index')
            f = case['fields'][int(number)-1]
            check(f.get('status') not in ('已否定', '需重看'), 'invalidated field')
            ev = []
            for key in f['evidence_ids']:
                e = case['evidence'][key]
                check(e['text'].strip() and 0 <= e['start_ms'] < e['end_ms'], 'bad evidence')
                ev.append(dict(id=key, **{k: e[k] for k in ('version_id','start_ms','end_ms')}))
            check(ev, 'missing evidence')
            return dict(ref=code+'.'+number, evidence=ev,
                        start=min(e['start_ms'] for e in ev), end=max(e['end_ms'] for e in ev),
                        **{k: f[k] for k in ('speaker','subject','field','kind','meaning')})

        def group(part):
            return [] if part == '-' else sorted(map(node, part.split(',')), key=lambda n:n['start'])

        move = node(action)
        check(move['speaker'] == '博主' and move['ref'] not in seen, 'invalid or duplicate action')
        seen.add(move['ref'])
        known, feedback, results = map(group, (before, reply, outcome))
        all_nodes = known + [move] + feedback + results
        check(len({n['ref'] for n in all_nodes}) == len(all_nodes), 'repeated field')
        check(all(n['start'] < move['start'] for n in known), 'future premise')
        check(all(n['speaker']=='咨询者' and n['start'] >= move['start'] for n in feedback), 'reply role/time')
        prior, during, after = [], [], []
        for n in results:
            if n['start'] < move['start']:
                prior.append(n)
            elif not feedback or n['start'] < feedback[-1]['end']:
                during.append(n)
            else:
                after.append(n)
        # Only non-overlapping evidence can be used in a prefix replay.
        safe = [n['ref'] for n in known+prior if n['end'] <= move['start']]
        yield dict(schema='decision-turn/v1', creator=creator, video=case['native_id'],
                   id=move['ref'], known=known, prior=prior, replay_refs=safe,
                   action=move, dialogue_act=act, feedback=feedback, unordered_or_interim=during, later=after,
                   overlap=any(x['end'] > y['start'] for x,y in
                               [(x,move) for x in known+prior]+[(move,x) for x in feedback]),
                   interpretation=dict(action_type=kind, gap=gap, hypothesis=hypothesis,
                                       purpose=purpose, shift=shift, reason=reason))


def choose_probe(probes, state):
    signals = state.get('signals', [])
    values = state.get('clarified', {})
    lookup = {p['key']: p for p in probes}
    check(isinstance(signals, list) and isinstance(values, dict), 'invalid signals or clarified')
    check(set(signals) | set(values) <= set(lookup), 'unknown signal')
    # Only apply the opening when explicitly classified by the host.
    if state.get('intake') == 'profile_only' and 'preference' in lookup:
        signals = ['preference'] + signals
    active, pending = {}, []
    for key in dict.fromkeys(signals):
        p = lookup[key]
        if key not in values:
            pending.append(p)
        else:
            v = values[key]
            check(v in list(p['branches'])+['未知','跳过'], 'unknown clarification')
            active[key] = p['branches'].get(v, '不作推断，保留条件选项')
    remaining = state.get('limit', 3) - len(active)
    ask = pending[0] if pending and remaining > 0 else None
    return dict(probe=ask, effects=active, remaining=max(0,remaining),
                withdrawn=sorted(set(values)-set(signals)), reported_clarifications=values)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('graph', type=Path)
    parser.add_argument('notes', type=Path)
    parser.add_argument('creator')
    parser.add_argument('output', type=Path)
    a = parser.parse_args()
    cases = [json.loads(line) for line in a.graph.read_text(encoding='utf8').splitlines()]
    rows = list(compile_turns(cases, a.notes.read_text(encoding='utf8').splitlines(), a.creator))
    check(rows, 'no decisions')
    with a.output.open('x', encoding='utf8') as f:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False), file=f)
