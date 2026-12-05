#!/usr/bin/env python3
"""Relatório de tokens e custos por conversa e por modelo."""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from status import (TOKENS, TOKSCALE, estimate_text, exact, money, number, pane_reference,
                    read_opencode)


def session_report(agent, ref):
    if not ref:
        return [f'PAINEL ATUAL: {agent or "sem agente"}', 'Sem ID de conversa informado ao Herdr.']
    value = ref['value']
    if agent != 'opencode' or ref['kind'] != 'id':
        session = Path(value).stem if ref['kind'] == 'path' else value
        # O Tokscale pode usar o nome do arquivo (Claude), ou o UUID interno (Codex).
        return [f'CONVERSA NO PAINEL: {agent}', f'Referência: {session}', 'Veja os registros locais abaixo.']
    data = read_opencode(value)
    lines = ['CONVERSA NO PAINEL: OpenCode', f'ID: {value}']
    if not data:
        return lines + ['Conversa indisponível no banco local.']
    if context := data['context']:
        used, limit = context['used'], context['window']
        detail = f'{exact(used)} / {exact(limit)} tokens'
        if limit:
            detail += f' ({used / limit:.1%}; {exact(max(0, limit - used))} de espaço nominal)'
        ledger = f'Entrada máx.: {exact(context["input_limit"])} · Saída máx.: {exact(context["output_limit"])}'
        lines += [f'Modelo da última resposta: {context["model"]}', f'Contexto da última resposta: {detail}', ledger]
    else:
        lines.append('Aguardando uma resposta com contagem de tokens.')
    lines += ['', 'ACUMULADO DA CONVERSA E SUBAGENTES, POR MODELO']
    total = sum(row[k] for row in data['models'] for k in TOKENS)
    lines.append(f'Total processado: {exact(total)} tokens, incluindo cache.')
    for row in data['models']:
        lines += [f'  {row["model"]}', '    ' + tokens_text(row),
                  f'    USD registrado: {money(row["recorded"]) if row["recorded"] else "sem cobrança registrada"}'
                  f' · Equivalente API: {estimate_text([row])}']
    lines += [f'Total equivalente API: {estimate_text(data["models"])}',
              'Estimativa pelo catálogo local do OpenCode; não é valor de fatura.']
    return lines


def tokens_text(row):
    labels = ('entrada', 'saída', 'raciocínio', 'cache lido', 'cache gravado')
    return ' · '.join(f'{label}: {exact(row.get(key))}' for key, label in zip(TOKENS, labels))


def tokscale_rows(*flags, group='client,provider,model'):
    try:
        raw = subprocess.run([TOKSCALE, 'models', '--offline', '--json', '--no-spinner',
                              '--group-by', group, *flags], capture_output=True, check=True, timeout=20)
        return json.loads(raw.stdout).get('entries', [])
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def tokscale_lines(entries):
    if entries is None:
        return ['Histórico local indisponível.']
    lines = []
    for row in sorted(entries, key=lambda r: (r.get('client') or '', r.get('provider') or '', r.get('model') or '')):
        tokens = row | {'cache_read': row.get('cacheRead'), 'cache_write': row.get('cacheWrite')}
        if not any(tokens.get(k) for k in TOKENS):
            continue
        cost = '~' + money(row['cost']) if row.get('cost') else 'sem valor confirmado'
        lines += [f'  {row.get("client")} · {row.get("provider") or "?"}/{row.get("model") or "?"}',
                  f'    {tokens_text(tokens)} · USD estimado: {cost}']
    return lines or ['Sem uso registrado neste recorte.']


def report(agent, ref):
    lines = session_report(agent, ref)
    if agent and agent != 'opencode' and ref:
        value = ref['value']
        stem = Path(value).stem
        entries = tokscale_rows('--client', agent, group='client,session,model')
        matches = [r for r in entries or [] if r.get('sessionId') in {value, stem}
                   or (agent == 'codex' and r.get('sessionId') and stem.endswith('-' + r['sessionId']))]
        lines += ['', 'TOKSCALE — CONVERSA VINCULADA']
        lines += tokscale_lines(matches) if matches else ['Sem correspondência exata nos registros locais.']
    lines += ['', 'HISTÓRICO — ÚLTIMOS 7 DIAS, TODOS OS PROJETOS (TOKSCALE OFFLINE)']
    lines += tokscale_lines(tokscale_rows('--week'))
    return '\n'.join(lines) + '\n'


def quota_report():
    heading = 'COTA DA ASSINATURA — consultada no provedor\n'
    try:
        result = subprocess.run([TOKSCALE, 'usage', '--json'], capture_output=True,
                                check=True, timeout=15)
        accounts = json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        accounts = []
    lines = [heading]
    for account in accounts:
        lines.append(f'{account["provider"]} · {account.get("plan") or "plano não informado"}')
        for metric in account.get('metrics', []):
            label = {'Weekly': 'Semanal', 'Daily': 'Diária'}.get(metric['label'], metric['label'])
            remaining = number(metric.get('remaining_percent'))
            balance = f'{remaining:g}% restante' if remaining is not None else 'saldo não informado'
            reset = metric.get('resets_at')
            if reset:
                try:
                    reset = datetime.fromisoformat(reset).astimezone().strftime('%d/%m %H:%M')
                    balance += f' · renova em {reset}'
                except ValueError:
                    pass
            lines.append(f'  {label}: {balance}')
        lines.append('')
    if not accounts:
        lines.append('Cota indisponível para as contas detectadas.')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cota', action='store_true', help='consultar a cota de assinatura pela rede')
    parser.add_argument('--session', help='selecionar uma conversa OpenCode pelo ID')
    args = parser.parse_args()
    agent, ref = ('opencode', {'kind': 'id', 'value': args.session}) if args.session else pane_reference()
    text = quota_report() if args.cota else report(agent or (ref or {}).get('agent'), ref)
    if sys.stdout.isatty():
        subprocess.run(['less', '-+F', '-S', '-Pq fechar | & filtrar | setas navegar'],
                       input=text, text=True)
    else:
        sys.stdout.write(text)


if __name__ == '__main__':
    main()
