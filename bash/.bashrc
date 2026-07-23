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
alias youtubemp3='yt-dlp -x --audio-format mp3 -P "~/Musics" '

function yy() {
	local tmp="$(mktemp -t "yazi-cwd.XXXXXX")"
	yazi "$@" --cwd-file="$tmp"
	if cwd="$(cat -- "$tmp")" && [ -n "$cwd" ] && [ "$cwd" != "$PWD" ]; then
		cd -- "$cwd"
	fi
	rm -f -- "$tmp"
}
alias vpn='sudo openvpn --config ~/Downloads/client11-hung.ovpn'

