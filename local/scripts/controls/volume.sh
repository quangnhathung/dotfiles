#!/bin/bash

# 1. Nhận hành động
ACTION=$1
case $ACTION in
    up) wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%+ ;;
    down) wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%- ;;
    mute) wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle ;;
esac

# 2. Lấy trạng thái
MUTED=$(wpctl get-volume @DEFAULT_AUDIO_SINK@ | grep -c MUTED)
VOL=$(wpctl get-volume @DEFAULT_AUDIO_SINK@ | awk '{print int($2 * 100 + 0.5)}')

# 3. Hiển thị OSD trên Dynamic Island; dunst chỉ là dự phòng khi island lỗi
ISLAND="$(dirname "$(readlink -f "$0")")/../desktop/dynamic-island-toggle"
[ "$MUTED" -eq 1 ] && FLAG=muted || FLAG=
"$ISLAND" --osd volume "$VOL" $FLAG ||
    notify-send -a "Volume" -u low -h string:x-dunst-stack-tag:volume_notif -h int:value:"$VOL" "Âm lượng: ${VOL}% $FLAG"
