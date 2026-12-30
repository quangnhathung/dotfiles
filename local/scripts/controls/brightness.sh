#!/bin/bash

# Thiết bị điều khiển độ sáng đặc thù trên máy của bạn
DEVICE="nvidia_wmi_ec_backlight"
# Máy khác: lấy backlight đầu tiên tìm được
[ -e "/sys/class/backlight/$DEVICE" ] || DEVICE=$(ls /sys/class/backlight | head -n 1)

# Nhận hành động từ sxhkd
ACTION=$1

# 1. Thay đổi độ sáng (tăng/giảm 5%)
case $ACTION in
    up)
        brightnessctl --device="$DEVICE" set +5%
        ;;
    down)
        brightnessctl --device="$DEVICE" set 5%-
        ;;
esac

# 2. Tính toán chính xác phần trăm độ sáng
VAL=$(brightnessctl --device="$DEVICE" get)
MAX=$(brightnessctl --device="$DEVICE" max)
PERC=$(( VAL * 100 / MAX ))

# 3. Hiển thị OSD trên Dynamic Island; dunst chỉ là dự phòng khi island lỗi
"$(dirname "$(readlink -f "$0")")/../desktop/dynamic-island-toggle" --osd brightness "$PERC" ||
    notify-send -a "Brightness" -u low -h string:x-dunst-stack-tag:brightness_notif -h int:value:"$PERC" "Độ sáng: ${PERC}%"
