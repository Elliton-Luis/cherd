"""Retorna as entradas com alterações Git na pasta aberta pelo Vim."""

import json
import os
import subprocess
import sys


def entradas_alteradas(pasta):
    opcoes = dict(cwd=pasta, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                  check=True, timeout=3)
    try:
        prefixo = subprocess.run(['git', 'rev-parse', '--show-prefix'], **opcoes).stdout.removesuffix(b'\n')
        status = subprocess.run(
            ['git', '--no-optional-locks', 'status', '--porcelain=v1', '-z',
             '--no-renames', '--untracked-files=normal', '--', '.'], **opcoes,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    # Com -z, espaços, aspas e caracteres especiais chegam sem escapes do Git.
    caminhos = (item[3:] for item in status.split(b'\0') if len(item) > 3)
    return sorted({os.fsdecode(caminho[len(prefixo):].split(b'/', 1)[0])
                   for caminho in caminhos if caminho.startswith(prefixo) and caminho != prefixo})


if __name__ == '__main__':
    print(json.dumps(entradas_alteradas(sys.argv[1])))
