#!/usr/bin/env bash
# A failed PulseAudio request must not look like an active microphone.
sources=$(timeout 1s pactl list short source-outputs 2>/dev/null) || exit 0
[[ -z "$sources" ]] || printf '󰍬%%{O8}On\n'
