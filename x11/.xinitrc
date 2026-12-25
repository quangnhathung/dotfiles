# Fallback for `startx` (ly uses the bspwm session file instead)
[ -f ~/.xprofile ] && . ~/.xprofile
exec bspwm
