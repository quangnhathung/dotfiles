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
alias vpn='sudo openvpn --config ~/Downloads/client04-khoinguyen.ovpn'
alias youtubemp4='yt-dlp -f "bv*+ba/b" --merge-output-format mp4 -P ~/Videos '
alias dockerStart='sudo systemctl start docker'
alias dockerStop='sudo systemctl stop docker.service docker.socket'
alias dockerStop='sudo systemctl stop docker.socket docker.service'
alias clock='tty-clock -c -s -C 6'
alias calendar='calcurse'
alias cvpn-connect='warp-cli connect'
alias cvpn-disconnect='warp-cli disconnect'
alias process='top -o %MEM'
alias storage='ncdu /'
alias codex-work='CODEX_HOME="$HOME/.codex-account2" \
codex --no-daemon -c 'cli_auth_credentials_store="file"''
alias claude1='CLAUDE_CONFIG_DIR="$HOME/.claude1" claude'
alias ssh123='ssh -i ~/.ssh/id_ed25519_edumy quanghung@34.74.249.123'
#--------nhóm lệnh thao tác với HDMI------
# xem porrt
alias hdmi-status='watch -n 1 "xrandr --query | grep HDM\I"'
# chieeus 60hz, giống màn hình laptop
alias hdmi-share60='xrandr --output eDP-1 --primary --mode 1920x1080 --rate 60 --output HDMI-1-0 --mode 1920x1080 --rate 60 --same-as eDP-1'
# mở rông trái
alias dhmi-shareright='xrandr --output eDP-1 --auto --primary --output HDMI-1-0 --auto --right-of eDP-1'
#mở rộng phải
alias hdmi-shareleft='xrandr --output eDP-1 --auto --primary --output HDMI-1-0 --auto --left-of eDP-1
'
# chiếu lên máy, tắt màn hình laptop
alias hdmi-share='xrandr --output HDMI-1-0 --mode 1920x1080 --rate 60 --primary --output eDP-1 --off'
# ngawts chieeus 
alias hdmi-off='xrandr --output eDP-1 --auto --primary --output HDMI-1-0 --off'
# nếu lap đang sáng, tắt hdmi
alias hdmi-turnoff='xrandr --output HDMI-1-0 --off'
# khôi phục màn laptop full hd 144hz
alias hdmi-off-144='xrandr --output eDP-1 --primary --mode 1920x1080 --rate 144 --output HDMI-1-0 --off'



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

export PATH="/home/quangnhathung/bin:$PATH"
export WOKWI_CLI_TOKEN="YOUR_WOKWI_TOKEN"
export UseSharedCompilation=false
export UseSharedCompilation=false

# ==============================================================================
# FFMPEG SCREEN RECORDING (40FPS - NVENC RTX 4050 - Output: ~/Videos/ScreenRecord)
# Nhấn 'q' trong terminal đang chạy để dừng và lưu file MP4 an toàn.
# ==============================================================================

# Biến dùng chung cho thư mục lưu trữ và thiết bị âm thanh
_REC_DIR="$HOME/Videos/ScreenRecord"
_SYS_AUDIO="alsa_output.pci-0000_00_1f.3.analog-stereo.monitor"
_MIC_AUDIO="alsa_input.pci-0000_00_1f.3.analog-stereo"

# 1. Quay màn hình thông thường (Không âm thanh)
rec() {
    mkdir -p "$_REC_DIR"
    ffmpeg -f x11grab -framerate 40 -video_size 1920x1080 -i :0.0 \
    -c:v h264_nvenc -preset p4 -cq 23 -pix_fmt yuv420p \
    "$_REC_DIR/rec_no_audio_$(date +%Y%m%d_%H%M%S).mp4"
}

# 2. Quay màn hình kèm âm thanh hệ thống (Không thu Mic)
rec-sys() {
    mkdir -p "$_REC_DIR"
    ffmpeg -f x11grab -framerate 40 -video_size 1920x1080 -i :0.0 \
    -f pulse -i "$_SYS_AUDIO" \
    -c:v h264_nvenc -preset p4 -cq 23 -pix_fmt yuv420p \
    -c:a aac -b:a 192k \
    "$_REC_DIR/rec_sys_audio_$(date +%Y%m%d_%H%M%S).mp4"
}

# 3. Quay màn hình chỉ thu Mic (Không thu âm thanh hệ thống)
rec-mic() {
    mkdir -p "$_REC_DIR"
    ffmpeg -f x11grab -framerate 40 -video_size 1920x1080 -i :0.0 \
    -f pulse -i "$_MIC_AUDIO" \
    -c:v h264_nvenc -preset p4 -cq 23 -pix_fmt yuv420p \
    -c:a aac -b:a 192k \
    "$_REC_DIR/rec_mic_only_$(date +%Y%m%d_%H%M%S).mp4"
}

# 4. Quay màn hình thu cả Mic và âm thanh hệ thống (Gộp chung 1 track)
rec-all() {
    mkdir -p "$_REC_DIR"
    ffmpeg -f x11grab -framerate 40 -video_size 1920x1080 -i :0.0 \
    -f pulse -i "$_SYS_AUDIO" \
    -f pulse -i "$_MIC_AUDIO" \
    -filter_complex "[1:a][2:a]amix=inputs=2:duration=longest:normalize=0[aout]" \
    -map 0:v -map "[aout]" \
    -c:v h264_nvenc -preset p4 -cq 23 -pix_fmt yuv420p \
    -c:a aac -b:a 192k \
    "$_REC_DIR/rec_both_audio_$(date +%Y%m%d_%H%M%S).mp4"
}
