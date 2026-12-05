set nocompatible
set number hidden autoread signcolumn=yes updatetime=200 laststatus=2 mouse=a
set splitright splitbelow scrolloff=4 cursorline incsearch hlsearch ignorecase smartcase
set wrap linebreak breakindent
if exists('+smoothscroll') | set smoothscroll | endif
set showcmd wildmenu wildmode=longest:list,full completeopt=menuone,noinsert,noselect
set backspace=indent,eol,start path+=** history=200
set background=dark
if has('termguicolors') | set termguicolors | endif
filetype plugin indent on
syntax enable
let s:plugin = expand('<sfile>:p:h:h:h') . '/.local/bancada/gitgutter'
execute 'set runtimepath^=' . escape(s:plugin, ' ,\')
let s:palette = empty($BANCADA_PALETA) ? expand('<sfile>:p:h') . '/../../.local/bancada/paleta_ametista.vim' : $BANCADA_PALETA
if filereadable(s:palette) | execute 'source ' . fnameescape(s:palette) | endif
let g:gitgutter_highlight_lines = 1
let g:gitgutter_highlight_linenrs = 1
let g:gitgutter_diff_base = 'HEAD'
let g:gitgutter_sign_added = '+'
let g:gitgutter_sign_modified = '+'
let g:gitgutter_sign_removed = '_'
let g:gitgutter_sign_modified_removed = '~'
let g:gitgutter_max_signs = 5000
let g:netrw_banner = 0
let g:netrw_liststyle = 0
let g:netrw_list_hide = ''
let g:netrw_mousemaps = 0
let g:netrw_keepdir = 0
execute 'source ' . fnameescape(expand('<sfile>:p:h') . '/explorador.vim')
set statusline=\ CÓDIGO\ \ %f\ %m%r%=%l:%c\ \ F2\ arquivos\ \ F3/F4\ marcas
function! s:Arquivos() abort
  if &filetype ==# 'netrw'
    if bufexists(get(w:, 'arquivo_anterior', -1))
      execute 'buffer' w:arquivo_anterior
      call winrestview(w:vista_anterior)
    else
      echo 'Escolha um arquivo com Enter ou duplo clique.'
    endif
  else
    let w:arquivo_anterior = bufnr('%')
    let w:vista_anterior = winsaveview()
    let dir = expand('%:p:h')
    if !empty(dir) | execute 'lcd ' . fnameescape(dir) | endif
    Explore
  endif
endfunction
nnoremap <silent> <F2> :call <SID>Arquivos()<CR>
nnoremap <silent> <F3> :GitGutterNextHunk<CR>
nnoremap <silent> <S-F3> :GitGutterPrevHunk<CR>
nnoremap <silent> <F4> :GitGutterToggle<CR>
augroup bancada_reload
  autocmd!
  autocmd FileType netrw setlocal nonumber signcolumn=no
  autocmd FileType netrw nmap <silent><buffer> <2-LeftMouse> <LeftMouse><CR>
  autocmd FileType netrw nmap <silent><buffer> <BS> -
  autocmd BufEnter * if &filetype !=# 'netrw' | setlocal number signcolumn=yes wrap linebreak breakindent | endif
  autocmd FocusGained,BufEnter,CursorHold * if &buftype ==# '' | checktime | endif
augroup END
