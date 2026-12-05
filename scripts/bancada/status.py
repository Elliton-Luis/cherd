#!/usr/bin/env python3
"""Uso da conversa vinculada ao painel em foco, sem adivinhar pelo diretório."""

import argparse
import json
import math
import os
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path

TOKENS = ('input', 'output', 'reasoning', 'cache_read', 'cache_write')
TOKSCALE = Path(__file__).resolve().parents[2] / '.local/bancada/node_modules/.bin/tokscale'


def xdg(variable, default):
    return Path(os.environ.get(variable) or Path.home() / default)


def db_path():
    return xdg('XDG_DATA_HOME', '.local/share') / 'opencode/opencode.db'


def connect(path):
    return sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True, timeout=0.2)


def number(value):
    return value if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None


def exact(value):
    return f'{int(value):,}'.replace(',', '.') if value is not None else '—'


def compact(value):
    for size, suffix in ((1_000_000, 'M'), (1000, 'k')):
        if value >= size:
            return f'{value / size:.{2 if suffix == "M" else 1}f}'.rstrip('0').rstrip('.') + suffix
    return str(value)


def money(value):
    if value is None:
        return '—'
    if 0 < value < .000001:
        return '<$0.000001'
    return f'${value:.{6 if 0 < value < .01 else 2}f}'


def pane_reference():
    pane = os.environ.get('HERDR_ACTIVE_PANE_ID') or os.environ.get('HERDR_PANE_ID')
    if not pane:
        return None, None
    try:
        out = subprocess.check_output([os.environ.get('HERDR_BIN_PATH', 'herdr'), 'pane', 'get', pane],
                                      stderr=subprocess.DEVNULL, timeout=0.7)
        info = json.loads(out)['result']['pane']
        ref = info.get('agent_session')
        return (ref or {}).get('agent') or info.get('agent'), ref
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None, None


def catalog():
    try:
        path = xdg('XDG_CACHE_HOME', '.cache') / 'opencode/models.json'
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def api_estimate(model, tokens):
    rates = model.get('cost') or {}
    prompt = tokens['input'] + tokens['cache_read'] + tokens['cache_write']
    tiers = rates.get('tiers', [])
    if any(t.get('tier', {}).get('type') != 'context' for t in tiers):
        return None
    eligible = [t for t in tiers if prompt > t['tier']['size']]
    if eligible:
        rates = max(eligible, key=lambda t: t['tier']['size'])
    elif not tiers and prompt > 200_000 and rates.get('context_over_200k'):
        rates = rates['context_over_200k']
    amounts = {'input': tokens['input'], 'output': tokens['output'] + tokens['reasoning'],
               'cache_read': tokens['cache_read'], 'cache_write': tokens['cache_write']}
    if any(count and number(rates.get(key)) is None for key, count in amounts.items()):
        return None
    return sum(count * (rates.get(key) or 0) for key, count in amounts.items()) / 1_000_000


def read_opencode(session, path=None, models=None):
    # As mensagens pertencem à sessão nativa; o agregado por modelo inclui a árvore de subagentes.
    try:
        with closing(connect(path or db_path())) as conn:
            if conn.execute('SELECT 1 FROM session WHERE id = ?', (session,)).fetchone() is None:
                return None
            rows = conn.execute('''
                WITH RECURSIVE tree(id) AS (
                    SELECT ? UNION SELECT s.id FROM session s JOIN tree ON s.parent_id = tree.id
                ) SELECT m.session_id, json_extract(m.data, '$.providerID'),
                    json_extract(m.data, '$.modelID'), json_extract(m.data, '$.tokens'),
                    json_extract(m.data, '$.cost')
                FROM tree JOIN message m ON m.session_id = tree.id
                WHERE json_extract(m.data, '$.role') = 'assistant'
                ORDER BY m.time_created, m.id
            ''', (session,)).fetchall()
    except sqlite3.Error:
        return None

    models = catalog() if models is None else models
    groups = {}
    context = None
    for sid, provider, model, raw, cost in rows:
        if not raw:
            continue
        raw = json.loads(raw) or {}
        cache = raw.get('cache') or {}
        tokens = {key: int(number(raw.get(key)) or 0) for key in TOKENS[:3]}
        tokens.update(cache_read=int(number(cache.get('read')) or 0),
                      cache_write=int(number(cache.get('write')) or 0))
        if not any(tokens.values()):
            continue
        meta = (models.get(provider) or {}).get('models', {}).get(model) or {}
        key = f'{provider or "?"}/{model or "?"}'
        row = groups.setdefault(key, dict.fromkeys(TOKENS, 0) | {
            'model': key, 'recorded': 0, 'estimated': 0, 'unpriced': 0,
        })
        for field, value in tokens.items():
            row[field] += value
        row['recorded'] += number(cost) or 0
        estimate = api_estimate(meta, tokens)
        row['unpriced'] += estimate is None
        row['estimated'] += estimate or 0
        if sid == session:
            limit = meta.get('limit') or {}
            context = {
                'model': key, 'used': int(number(raw.get('total')) or sum(tokens.values())),
                'window': number(limit.get('context')) or None, 'input_limit': number(limit.get('input')),
                'output_limit': number(limit.get('output')),
            }
    return {'session': session, 'context': context, 'models': list(groups.values())}


def estimate_text(rows):
    if not rows:
        return '—'
    missing = sum(row['unpriced'] for row in rows)
    estimate = sum(row['estimated'] for row in rows)
    if missing and not estimate:
        return 'sem preço'
    return '~' + money(estimate) + (' parcial' if missing else '')


def line(agent, data):
    if not agent:
        return 'IA —'
    if not data:
        return f'{agent} · Ctrl+B u'
    context = data['context']
    if not context:
        return f'{agent} · aguardando tokens'
    ctx = f'ctx {compact(context["used"])}'
    if window := context['window']:
        ctx += f'/{compact(window)} {context["used"] / window:.0%}'
    custo = estimate_text(data['models'])
    registrado = sum(row['recorded'] for row in data['models'])
    return f'{context["model"]} · {ctx} · ' + (f'reg {money(registrado)}' if registrado else f'API {custo}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session', help='ID explícito de uma sessão OpenCode')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    agent, ref = ('opencode', {'kind': 'id', 'value': args.session}) if args.session else pane_reference()
    data = read_opencode(ref['value']) if agent == 'opencode' and ref and ref['kind'] == 'id' else None
    print(json.dumps(data or {}, ensure_ascii=False) if args.json else line(agent, data))


if __name__ == '__main__':
    main()
