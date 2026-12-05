#!/usr/bin/env python3
"""Abre um agente de IA em um painel à direita do painel ativo do Herdr."""

import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import termios
import time
import tty

HERE = Path(__file__).resolve().parent
ORQUESTRADOR = HERE / 'orquestrador' / 'opencode.json'
OPCOES = [
    ('o', 'opencode', 'opencode'),
    ('O', 'opencode — retomar última conversa', 'opencode-continuar'),
    ('b', 'opencode + bancada', 'opencode-bancada'),
    ('g', 'Antigravity CLI (agy)', 'agy'),
    ('G', 'agy — retomar última conversa', 'agy-continuar'),
    ('c', 'claude', 'claude'),
    ('x', 'codex', 'codex'),
    ('t', 'terminal', 'terminal'),
]
ROTULOS = {key: (label, kind) for key, label, kind in OPCOES}
BY_KIND = {kind: key for key, _, kind in OPCOES}


def herdr():
    return os.environ.get('HERDR_BIN_PATH', 'herdr')


def api(*args):
    raw = subprocess.check_output([herdr(), *args])
    return json.loads(raw)['result']


def command(kind):
    if kind in ('opencode', 'agy', 'opencode-continuar', 'agy-continuar'):
        return binary(kind) + (' --continue' if kind.endswith('-continuar') else '')
    if kind == 'opencode-bancada':
        return f'env OPENCODE_CONFIG={shlex.quote(str(ORQUESTRADOR))} opencode'
    if kind == 'claude':
        return 'claude'
    if kind == 'codex':
        return 'codex'
    return None


def binary(kind):
    if kind in ('opencode', 'opencode-bancada', 'opencode-continuar'):
        return 'opencode'
    if kind in ('agy', 'agy-continuar'):
        return 'agy'
    if kind in ('claude', 'codex'):
        return kind
    return None


def choose():
    print('Abrir agente no painel direito\n')
    for key, label, _ in OPCOES:
        print(f'  {key}  {label}')
    print('\nEscolha uma tecla; Esc cancela.')
    sys.stdout.flush()
    if not sys.stdin.isatty():
        return None
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        key = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return key if key in ROTULOS else None


def launch(kind):
    pane = os.environ.get('HERDR_ACTIVE_PANE_ID')
    if not pane:
        print('Abra este comando de dentro de uma sessão do Herdr.')
        return 1
    name = binary(kind)
    if name and not shutil.which(name):
        print(f'Executável não encontrado: {name}')
        if sys.stdin.isatty():
            time.sleep(1.5)
        return 1
    try:
        api('pane', 'zoom', pane, '--off')
        new = api('pane', 'split', pane, '--direction', 'right', '--focus')['pane']['pane_id']
        cmd = command(kind)
        if cmd:
            subprocess.run([herdr(), 'pane', 'run', new, cmd], check=True,
                           stdout=subprocess.DEVNULL)
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'Falha ao abrir o painel: {exc}')
        if sys.stdin.isatty():
            time.sleep(1.5)
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agente', choices=BY_KIND, help='abrir sem menu')
    parser.add_argument('--list', action='store_true', help='listar opções')
    args = parser.parse_args()
    if args.list:
        for key, label, kind in OPCOES:
            print(f'{key} {kind} {label}')
        return
    if args.agente:
        raise SystemExit(launch(args.agente))
    key = choose()
    if key:
        raise SystemExit(launch(ROTULOS[key][1]))


if __name__ == '__main__':
    main()
