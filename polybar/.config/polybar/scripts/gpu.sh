#!/usr/bin/env bash
# Output contains data only; colors and icons belong to the module theme.
output=""
for dir in /sys/class/drm/card*; do
    [[ -r "$dir/device/vendor" ]] || continue
    read -r vendor < "$dir/device/vendor"
    [[ "$vendor" == 0x8086 ]] || continue
    freq=""
    if [[ -r "$dir/gt_cur_freq_mhz" ]]; then
        read -r freq < "$dir/gt_cur_freq_mhz"
    fi
    if [[ "$freq" =~ ^[0-9]+$ ]]; then
        output="Intel ${freq}MHz"
    else
        output="Intel On"
    fi
    break
done
if command -v nvidia-smi >/dev/null 2>&1; then
    if loads=$(timeout 1s nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits 2>/dev/null); then
        while IFS= read -r load; do
            load=${load//[[:space:]]/}
            [[ "$load" =~ ^[0-9]+$ ]] || continue
            [[ -z "$output" ]] || output+="  |  "
            output+="NVIDIA ${load}%"
        done <<< "$loads"
    fi
fi
printf '%s\n' "${output:-GPU N/A}"
