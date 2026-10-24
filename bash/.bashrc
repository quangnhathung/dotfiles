#
# ~/.bashrc
#

# If not running interactively, don't do anything
[[ $- != *i* ]] && return

alias unimatrix='unimatrix -c white -s 85'
alias ls='ls --color=auto'
alias grep='grep --color=auto'
PS1='[\u@\h \W]\$ '

export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"  # This loads nvm
[ -s "$NVM_DIR/bash_completion" ] && \. "$NVM_DIR/bash_completion"  # This loads nvm bash_completion

# >>> Codex installer >>>
export PATH="/home/quangnhathung/.local/bin:$PATH"
# <<< Codex installer <<<
export PATH="$HOME/.dotnet/tools:$PATH"

alias gs='git status'
alias gl='git log'
alias ga='git add .'
alias gc='git commit -m'
alias gp='git push origin'
alias gpl='git pull origin'
alias gclone='git clone'
alias nrd='npm run dev'
alias cls='clear'
alias youtubemp3='yt-dlp --cookies-from-browser chrome -x --audio-format mp3 -P "$HOME/Musics"'

function yy() {
	local tmp="$(mktemp -t "yazi-cwd.XXXXXX")"
	yazi "$@" --cwd-file="$tmp"
	if cwd="$(cat -- "$tmp")" && [ -n "$cwd" ] && [ "$cwd" != "$PWD" ]; then
		cd -- "$cwd"
	fi
	rm -f -- "$tmp"
}
alias vpn='sudo openvpn --config ~/Downloads/client11-hung.ovpn'
alias youtubemp4='yt-dlp -f "bv*+ba/b" --merge-output-format mp4 -P ~/Videos '
alias dockerStart='sudo systemctl start docker'
alias dockerStop='sudo systemctl stop docker.service docker.socket'
alias dockerStop='sudo systemctl stop docker.socket docker.service'
alias clock='tty-clock -c -s -C 6'
alias pixel7='prime-run $HOME/.local/share/android-sdk/emulator/emulator @Pixel_7 -gpu host -no-boot-anim > /dev/null 2>&1 &'
alias calendar='calcurse'

# Export
# Ép fzf dùng fd thay cho find, tự động bỏ qua các file ẩn không cần thiết
export FZF_DEFAULT_COMMAND='fd --type f --hidden --exclude .git'
export FZF_CTRL_T_COMMAND="$FZF_DEFAULT_COMMAND"
export FZF_ALT_C_COMMAND='fd --type d --hidden --exclude .git'

# Hiển thị cửa sổ preview có màu (dùng bat) ở bên phải khi nhấn Ctrl+T
export FZF_CTRL_T_OPTS="--preview 'bat --color=always --style=numbers --line-range=:500 {}'"

export FZF_DEFAULT_OPTS=" \
--color=bg+:#313244,bg:#1e1e2e,spinner:#f5e0dc,hl:#f38ba8 \
--color=fg:#cdd6f4,header:#f38ba8,info:#cba6f7,pointer:#f5e0dc \
--color=marker:#b4befe,fg+:#cdd6f4,prompt:#cba6f7,hl+:#f38ba8 \
--border rounded --margin 1 --padding 1"
export PYENV_ROOT="$HOME/.pyenv"
[[ -d $PYENV_ROOT/bin ]] && export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"
PS1='\w ─> '

