#!/bin/sh
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)/.local/bancada
mkdir -p "$base"
rev=90b75207bd9b55d8ac4af15f72b4e935462014d0
if [ ! -d "$base/gitgutter" ]; then
    git clone https://github.com/airblade/vim-gitgutter.git "$base/gitgutter"
    git -C "$base/gitgutter" checkout --detach "$rev"
fi
test "$(git -C "$base/gitgutter" rev-parse HEAD)" = "$rev" || {
    printf '%s\n' 'GitGutter local difere da revisão esperada.' >&2; exit 1;
}
npm install --prefix "$base" --no-save --package-lock=false --ignore-scripts --no-audit --no-fund @tokscale/cli@4.23.0
"$base/node_modules/.bin/tokscale" --version
