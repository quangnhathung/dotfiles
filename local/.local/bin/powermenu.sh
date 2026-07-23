#!/usr/bin/env bash

# --- 1. CẤU HÌNH GIAO DIỆN ---
power="<span font='JetBrainsMono Nerd Font 18'></span>"
reboot="<span font='JetBrainsMono Nerd Font 18'></span>"
lock="<span font='JetBrainsMono Nerd Font 18'></span>"
sleep_btn="<span font='JetBrainsMono Nerd Font 18'></span>"
logout="<span font='JetBrainsMono Nerd Font 18'></span>"

options="$power\n$reboot\n$lock\n$sleep_btn\n$logout"

# --- 2. HIỂN THỊ ROFI (TIMEOUT & TOGGLE) ---
# Tự tắt sau 5s bằng 'timeout 5'
# Gán phím Super+p thành lệnh Cancel (Thoát) trực tiếp vào trong Rofi
chosen=$(echo -e "$options" | timeout 8 rofi -dmenu -markup-rows -format 'i' -kb-cancel "Escape,Super+p" -theme ~/.config/rofi/powermenu.rasi)

# --- 3. THỰC THI LỆNH ---
case $chosen in
    0) systemctl poweroff ;;
    1) systemctl reboot ;;
    2) betterlockscreen -l dim || slock ;;
    3) systemctl suspend ;;
    4) bspc quit ;;
esac