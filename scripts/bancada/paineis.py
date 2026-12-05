"""Divide e reorganiza painéis vivos na bancada."""

import json
import math
import os
import subprocess
import sys


def api(*args):
    raw = subprocess.check_output([os.environ['HERDR_BIN_PATH'], *args])
    return json.loads(raw)['result']


def direcao_divisao(largura, altura):
    if altura < 2:
        return 'right'
    if largura < 2:
        return 'down'
    # A célula típica de terminal tem cerca do dobro da altura da largura.
    proporcao = largura / (2 * altura)
    alvo = math.log(16 / 9)

    def pontuar(proporcao, colunas, linhas):
        return (colunas < 32 or linhas < 8, abs(abs(math.log(proporcao)) - alvo))

    ao_lado = pontuar(proporcao / 2, largura // 2, altura)
    embaixo = pontuar(proporcao * 2, largura, altura // 2)
    return 'right' if ao_lado <= embaixo else 'down'


def direcao_painel(pane):
    layout = api('pane', 'layout', '--pane', pane)['layout']
    rect = next(p['rect'] for p in layout['panes'] if p['pane_id'] == pane)
    return direcao_divisao(rect['width'], rect['height'])


def diretorio_workspace(workspace):
    cwd = os.getcwd()
    try:
        info = api('workspace', 'get', workspace)['workspace']
        worktree = (info.get('worktree') or {}).get('checkout_path')
        if worktree and os.path.isdir(worktree):
            return worktree
    except subprocess.CalledProcessError:
        pass
    projeto = os.environ.get('BANCADA_PROJETO')
    git = subprocess.run(['git', 'rev-parse', '--show-toplevel'], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True)
    raiz_git = git.stdout.removesuffix('\n') if git.returncode == 0 else None
    if projeto and os.path.isdir(projeto) and os.path.commonpath((projeto, cwd)) == projeto:
        # Se o painel entrou em outro repositório dentro do projeto, use esse repositório.
        if not raiz_git or os.path.commonpath((projeto, raiz_git)) != projeto:
            return projeto
    return raiz_git or cwd


def abrir_codigo(argv):
    pasta = diretorio_workspace(os.environ['HERDR_ACTIVE_WORKSPACE_ID'])
    os.chdir(pasta)
    api('pane', 'zoom', os.environ['HERDR_PANE_ID'], '--off')
    os.execvp(argv[0], argv)


def main(action):
    workspace, tab, pane = (os.environ['HERDR_ACTIVE_' + key + '_ID']
                            for key in ('WORKSPACE', 'TAB', 'PANE'))
    if action == 'grade':
        api('pane', 'zoom', pane, '--off')
        right = api('pane', 'split', pane, '--direction', 'right', '--no-focus')['pane']
        for column in (pane, right['pane_id']):
            api('pane', 'split', column, '--direction', 'down', '--no-focus')
        return
    if action == 'dividir':
        api('pane', 'zoom', pane, '--off')
        api('pane', 'split', pane, '--direction', direcao_painel(pane), '--focus')
        return
    parked = 'guardado-' + tab
    panes = api('pane', 'list', '--workspace', workspace)['panes']
    if action == 'guardar':
        # Deixe um painel visível para receber o retorno.
        if sum(p['tab_id'] == tab for p in panes) > 1:
            api('pane', 'move', pane, '--new-tab', '--label', parked, '--no-focus')
    elif action in ('trazer', 'trazer_abaixo', 'trazer_direita'):
        tabs = api('tab', 'list', '--workspace', workspace)['tabs']
        for t in reversed(tabs):
            if t['label'] == parked and t['pane_count'] == 1:
                source = next((p for p in panes if p['tab_id'] == t['tab_id']), None)
                if source:
                    api('pane', 'zoom', pane, '--off')
                    direcao = {'trazer_abaixo': 'down', 'trazer_direita': 'right'}.get(action)
                    api('pane', 'move', source['pane_id'], '--tab', tab, '--target-pane', pane,
                        '--split', direcao or direcao_painel(pane), '--focus')
                    break


if __name__ == '__main__':
    if sys.argv[1] == 'codigo':
        abrir_codigo(sys.argv[2:])
    else:
        main(sys.argv[1])
