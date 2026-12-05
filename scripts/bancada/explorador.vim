scriptencoding utf-8

if !has('textprop') || !has('patch-9.0.0184') || !has('job') || !has('timers')
  finish
endif

let s:git = expand('<sfile>:p:h') . '/git_explorador.py'
let s:icones = {
      \ 'src': '💻', 'app': '💻', 'components': '🧩', 'lib': '📦',
      \ 'tests': '🧪', 'test': '🧪', 'spec': '🧪', '__tests__': '🧪',
      \ 'docs': '📚', 'doc': '📚', 'documents': '📚', 'documentos': '📚',
      \ 'assets': '🎨', 'public': '🌐', 'static': '🌐',
      \ 'images': '🖼️', 'imagens': '🖼️', 'icons': '🎨', 'fonts': '🔤',
      \ 'styles': '🎨', 'css': '🎨', 'scripts': '⚙️', 'bin': '⚙️',
      \ 'config': '⚙️', '.config': '⚙️', '.vscode': '⚙️',
      \ '.git': '🔀', '.github': '🔧', '.gitlab': '🔧',
      \ 'node_modules': '📦', 'vendor': '📦', 'packages': '📦',
      \ 'build': '🏗️', 'dist': '🏗️', 'target': '🏗️',
      \ 'data': '🗃️', 'db': '🗃️', 'migrations': '🗃️',
      \ 'downloads': '📥', 'vídeos': '🎬', 'músicas': '🎵',
      \ '.': '📂', '..': '↩️',
      \ }

highlight default BancadaGitAlterado guifg=#9fc3a7 ctermfg=Green
call prop_type_add('bancada_git', {'highlight': 'BancadaGitAlterado', 'priority': 20})
call prop_type_add('bancada_icone', {})

function! s:MostrarGit(buf, tick, linhas, canal, mensagem) abort
  " O netrw pode reutilizar o buffer para outra pasta enquanto o Git roda.
  if !bufloaded(a:buf) || getbufvar(a:buf, 'changedtick') != a:tick
    return
  endif
  let alterados = {}
  for nome in json_decode(a:mensagem)
    let alterados[nome] = 1
  endfor
  call prop_remove({'type': 'bancada_git', 'all': 1, 'bufnr': a:buf})
  for [lnum, nome, largura] in a:linhas
    if has_key(alterados, nome)
      call prop_add(lnum, 1, {'type': 'bancada_git', 'length': largura, 'bufnr': a:buf})
    endif
  endfor
endfunction

function! s:Decorar(buf, timer) abort
  if bufnr('%') != a:buf || &filetype !=# 'netrw'
    return
  endif
  let pasta = get(b:, 'netrw_curdir', '')
  if get(w:, 'netrw_liststyle', g:netrw_liststyle) != 0 || !isdirectory(pasta)
    return
  endif
  let tick = b:changedtick
  if get(b:, 'bancada_tick', -1) != tick
    call prop_remove({'types': ['bancada_git', 'bancada_icone'], 'all': 1})
    let b:bancada_linhas = []
    for lnum in range(get(w:, 'netrw_bannercnt', 1), line('$'))
      let texto = getline(lnum)
      if empty(texto) | continue | endif
      let nome = texto
      if texto[-1:] ==# '/'
        let nome = texto[:-2]
        let icone = get(s:icones, tolower(nome), '📁')
        call prop_add(lnum, 1, {'type': 'bancada_icone', 'text': icone . ' '})
      elseif texto =~# '[@*=|]$' && empty(getftype(pasta . '/' . texto))
        let nome = texto[:-2]
      endif
      call add(b:bancada_linhas, [lnum, nome, strlen(texto)])
    endfor
    let b:bancada_tick = tick
  endif
  if exists('b:bancada_git_job') && job_status(b:bancada_git_job) ==# 'run'
    call job_stop(b:bancada_git_job)
  endif
  let b:bancada_git_job = job_start(['python3', s:git, pasta], {
        \ 'out_cb': function('s:MostrarGit', [a:buf, tick, b:bancada_linhas]),
        \ 'err_io': 'null',
        \ })
endfunction

function! s:Agendar() abort
  if &filetype ==# 'netrw'
    call timer_stop(get(b:, 'bancada_timer', -1))
    let b:bancada_timer = timer_start(0, function('s:Decorar', [bufnr('%')]))
  endif
endfunction

augroup bancada_explorador
  autocmd!
  autocmd FileType netrw call s:Agendar()
  autocmd BufEnter,TextChanged,FocusGained * call s:Agendar()
augroup END
