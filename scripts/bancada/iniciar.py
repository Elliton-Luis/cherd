#!/usr/bin/env python3
"""Inicia uma sessão Herdr com o perfil local da bancada."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import sys
import tempfile
import tomllib

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[1] / '.local' / 'bancada'
THEMES = tomllib.loads((HERE / 'temas.toml').read_text())
ULTIMA = LOCAL / 'ultima_bancada.json'


def ultima_bancada():
    try:
        ultima = json.loads(ULTIMA.read_text())
        diretorio, tema = Path(ultima['diretorio']), ultima['tema']
        local = ultima.get('local', True)
        if diretorio.is_absolute() and diretorio.is_dir() and tema in THEMES and isinstance(local, bool):
            return diretorio, tema, local
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return HERE.parents[1], 'ametista', True


def lembrar_bancada(diretorio, tema, local):
    with tempfile.NamedTemporaryFile(mode='w', prefix='ultima_bancada_', dir=LOCAL,
                                     delete=False) as arquivo:
        json.dump({'diretorio': str(diretorio), 'tema': tema, 'local': local}, arquivo)
    try:
        os.replace(arquivo.name, ULTIMA)
    finally:
        Path(arquivo.name).unlink(missing_ok=True)


def vim_palette(theme):
    palette = THEMES[theme]
    c = {key: value for key, value in palette.items() if key != 'sintaxe'}
    s = palette['sintaxe']
    # Separar os papéis por matiz, mantendo os fundos de cada tema.
    s = {**s, 'comentario': '#a0aab8', 'string': '#ffd166', 'numero': '#ffa374',
         'palavra_chave': '#ce9dff', 'funcao': '#73c7ff', 'tipo': '#55e3da',
         'identificador': '#f5eef9', 'especial': '#ff9be1', 'diretorio': '#7da7ff',
         'adicionado': '#6bea85', 'erro': '#ff686d', 'aviso': '#ffc04d'}
    lines = ['set background=dark']

    def hl(group, fg=None, bg=None, gui=None):
        attrs = []
        if fg:
            attrs.append(f'guifg={fg}')
        if bg:
            attrs.append(f'guibg={bg}')
        if gui:
            attrs.append(f'gui={gui}')
        lines.append(f'highlight {group} ' + ' '.join(attrs))

    hl('Normal', c['text'], c['panel_bg'])
    hl('NormalFloat', c['text'], c['surface_dim'])
    hl('FloatBorder', c['accent'], c['surface_dim'])
    hl('Cursor', c['panel_bg'], c['accent'])
    hl('CursorLine', None, c['surface_dim'])
    hl('CursorColumn', None, c['surface_dim'])
    hl('ColorColumn', None, c['surface_dim'])
    hl('LineNr', s['linha'])
    hl('CursorLineNr', c['accent'], None, 'bold')
    hl('SignColumn', None, 'NONE')
    hl('FoldColumn', c['overlay0'])
    hl('Folded', c['overlay0'], c['surface_dim'])
    hl('VertSplit', c['surface1'])
    hl('WinSeparator', c['surface1'])
    hl('StatusLine', c['text'], s['status_fundo'], 'bold')
    hl('StatusLineNC', c['overlay0'], c['surface_dim'])
    hl('TabLine', c['overlay0'], c['surface_dim'])
    hl('TabLineSel', c['text'], c['active_row_bg'], 'bold')
    hl('TabLineFill', None, c['surface_dim'])
    hl('Visual', None, s['visual'])
    hl('VisualNOS', None, s['visual'])
    hl('Search', '#171009', '#e5af40')
    hl('IncSearch', '#171009', '#ffe68a', 'bold')
    hl('CurSearch', '#171009', '#ffe68a', 'bold')
    hl('MatchParen', '#c1fff9', '#235352', 'bold')
    hl('Pmenu', c['text'], c['surface0'])
    hl('PmenuSel', c['panel_bg'], c['accent'], 'bold')
    hl('PmenuSbar', None, c['surface1'])
    hl('PmenuThumb', None, c['overlay0'])
    hl('NonText', c['surface1'])
    hl('SpecialKey', c['surface1'])
    hl('EndOfBuffer', c['surface1'])
    hl('Comment', s['comentario'], None, 'italic')
    hl('Constant', s['numero'])
    hl('String', s['string'])
    hl('Number', s['numero'])
    hl('Boolean', '#ff81a8', None, 'bold')
    hl('Float', s['numero'])
    hl('Identifier', s['identificador'])
    hl('Function', s['funcao'], None, 'bold')
    hl('Statement', s['palavra_chave'], None, 'bold')
    hl('Keyword', s['palavra_chave'], None, 'bold')
    hl('Conditional', s['palavra_chave'], None, 'bold')
    hl('Repeat', s['palavra_chave'], None, 'bold')
    hl('Label', s['palavra_chave'], None, 'NONE')
    hl('Operator', '#ffb6d2', None, 'NONE')
    hl('Type', s['tipo'], None, 'NONE')
    hl('StorageClass', s['tipo'], None, 'NONE')
    hl('Structure', s['tipo'], None, 'NONE')
    hl('Typedef', s['tipo'], None, 'NONE')
    for group in ('PreProc', 'Include', 'Define', 'Macro'):
        hl(group, '#f58bc7', None, 'italic')
    hl('Special', s['especial'])
    hl('SpecialChar', s['especial'])
    hl('Delimiter', '#c9b9a7')
    hl('Directory', s['diretorio'], None, 'NONE')
    hl('Title', c['accent'], None, 'bold')
    hl('Error', s['erro'])
    hl('ErrorMsg', s['erro'])
    hl('WarningMsg', s['aviso'])
    hl('Todo', s['aviso'], None, 'bold')
    hl('GitGutterAdd', s['adicionado'])
    hl('GitGutterChange', s['adicionado'])
    hl('BancadaGitAlterado', s['adicionado'])
    hl('GitGutterDelete', s['erro'])
    hl('GitGutterAddLine', None, s['fundo_adicionado'])
    hl('GitGutterChangeLine', None, s['fundo_adicionado'])
    hl('GitGutterDeleteLine', None, s['fundo_removido'])
    hl('GitGutterAddLineNr', s['adicionado'])
    hl('GitGutterChangeLineNr', s['adicionado'])
    hl('GitGutterDeleteLineNr', s['erro'])
    hl('DiffAdd', None, s['fundo_adicionado'])
    hl('DiffChange', None, s['fundo_adicionado'])
    hl('DiffDelete', None, s['fundo_removido'])
    hl('DiffText', None, s['busca'])
    hl('QuickFixLine', None, s['visual'])
    return '\n'.join(lines) + '\n'


def palette_file(theme):
    path = LOCAL / f'paleta_{theme}.vim'
    path.write_text(vim_palette(theme))
    return path


def profile(theme, palette_path):
    palette = THEMES[theme]
    colors = {key: value for key, value in palette.items() if key != 'sintaxe'}
    status = shlex.join([sys.executable, str(HERE / 'status.py')])
    tab_bar = (
        'tab_bar_right = [\n'
        f'  {{ type = "command", command = {json.dumps(status)}, '
        'interval_seconds = 10, timeout_seconds = 2 },\n'
        '  { type = "zoom" },\n'
        ']\n'
        'tab_bar_right_separator = " · "\n'
    )
    text = (HERE / 'layout.toml').read_text().replace('{{TAB_BAR}}', tab_bar)
    text += '\n[theme.custom]\n'
    for key, color in colors.items():
        text += f'{key} = "{color}"\n'
    editor = shlex.join([
        sys.executable, str(HERE / 'paineis.py'), 'codigo',
        'env', f'BANCADA_BG={palette["panel_bg"]}', f'BANCADA_FG={palette["text"]}',
        f'BANCADA_ACCENT={palette["accent"]}', f'BANCADA_PALETA={palette_path}',
        'vim', '-u', str(HERE / 'editor.vim'), '--', '.',
    ])
    paineis = shlex.join([sys.executable, str(HERE / 'paineis.py')])
    commands = [
        {'key': 'f', 'type': 'pane', 'label': 'Código: explorar arquivos', 'command': editor},
        {'key': 'a', 'type': 'popup', 'label': 'Abrir agente de IA', 'width': '80%', 'height': '45%',
         'command': shlex.join([sys.executable, str(HERE / 'agentes.py')])},
        {'key': 'i', 'type': 'shell', 'label': 'Grade 2×2 no painel',
         'command': paineis + ' grade'},
        {'key': 'v', 'type': 'shell', 'label': 'Dividir painel conforme o espaço',
         'command': paineis + ' dividir'},
        {'key': 'u', 'type': 'popup', 'label': 'Custo e consumo por IA', 'width': '90%', 'height': '75%',
         'command': shlex.join([sys.executable, str(HERE / 'consumo.py')])},
        {'key': 'shift+u', 'type': 'popup', 'label': 'Consultar cota da assinatura', 'width': '90%', 'height': '75%',
         'command': shlex.join([sys.executable, str(HERE / 'consumo.py'), '--cota'])},
        {'key': 'm', 'type': 'shell', 'label': 'Recolher painel para mover', 'command': paineis + ' guardar'},
        {'key': 'y', 'type': 'shell', 'label': 'Encaixar painel conforme o espaço', 'command': paineis + ' trazer'},
        {'key': 'shift+y', 'type': 'shell', 'label': 'Encaixar painel embaixo', 'command': paineis + ' trazer_abaixo'},
        {'key': 'alt+y', 'type': 'shell', 'label': 'Encaixar painel à direita', 'command': paineis + ' trazer_direita'},
    ]
    for command in commands:
        text += (f'\n[[keys.command]]\nkey = "prefix+{command["key"]}"\ntype = "{command["type"]}"\n'
                 f'description = {json.dumps(command["label"], ensure_ascii=False)}\n'
                 f'command = {json.dumps(command["command"], ensure_ascii=False)}\n')
        if 'width' in command:
            text += f'width = "{command["width"]}"\nheight = "{command["height"]}"\n'
    text += '\n[keys]\ndetach = ["prefix+q", "ctrl+esc"]\nsplit_vertical = ["prefix+shift+v", "ctrl+quote"]\n'
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tema', choices=THEMES)
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument('--local', dest='local', action='store_true', default=None,
                      help='usar o binário compilado do fork')
    modo.add_argument('--instalado', dest='local', action='store_false',
                      help='usar o Herdr instalado no PATH')
    parser.add_argument('--retomar', action='store_true', help='usar a última bancada como padrão')
    parser.add_argument('--verificar', action='store_true', help='validar sem abrir a interface')
    parser.add_argument('diretorio', nargs='?', help='diretório do projeto')
    args = parser.parse_args()
    if args.retomar or (args.local and args.diretorio is None):
        pasta_padrao, tema_padrao, local_padrao = ultima_bancada()
    else:
        pasta_padrao, tema_padrao, local_padrao = Path.cwd(), 'ametista', False
    local = local_padrao if args.local is None else args.local
    herdr = str(HERE.parents[1] / 'target' / 'debug' / 'herdr') if local else 'herdr'
    for name in [herdr, 'vim', 'git', 'less']:
        if not shutil.which(name):
            parser.exit(1, f'Executável necessário: {name}\n')
    if not ((LOCAL / 'gitgutter/plugin/gitgutter.vim').is_file() and
            (LOCAL / 'node_modules/.bin/tokscale').is_file()):
        parser.exit(1, f'Execute primeiro: sh "{HERE / "instalar.sh"}"\n')
    diretorio = Path(args.diretorio).expanduser() if args.diretorio is not None else pasta_padrao
    tema = args.tema or tema_padrao
    if not diretorio.is_dir():
        parser.error('informe um diretório existente')
    path = LOCAL / f'perfil_{tema}.toml'
    path.write_text(profile(tema, palette_file(tema)))
    os.environ['HERDR_CONFIG_PATH'] = str(path)
    os.chdir(diretorio)
    os.environ['BANCADA_PROJETO'] = str(Path.cwd())
    project = hashlib.sha256(os.fsencode(Path.cwd())).hexdigest()[:10]
    prefix = 'bancada-local' if local else 'bancada'
    argv = ['config', 'check'] if args.verificar else ['--session', f'{prefix}-{tema}-{project}']
    for key in ('HERDR_SOCKET_PATH', 'HERDR_CLIENT_SOCKET_PATH', 'HERDR_SESSION'):
        os.environ.pop(key, None)
    if not args.verificar and sys.stdin.isatty() and os.environ.get('HERDR_ENV') != '1':
        lembrar_bancada(Path.cwd(), tema, local)
    os.execvp(herdr, [herdr, *argv])


if __name__ == '__main__':
    main()
