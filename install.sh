#!/usr/bin/env bash
# Install these dotfiles on an Arch Linux machine (X11 / bspwm).
# Run as a regular user (not root). Usage: ./install.sh --help
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORE_PKGS=(alacritty bspwm dunst fcitx5 local picom rofi sxhkd)
APP_PKGS=(btop fastfetch kew mpv tmux)
DRY=0 YES=0 BACKUP=0 SKIP_PKGS=0 WITH_BASH=0 WITH_POLYBAR=0

usage() {
  cat <<'EOF'
Usage: ./install.sh [options]
  -n, --dry-run        Show what would happen; change nothing
  -y, --yes            Do not ask for confirmation (pacman --noconfirm)
      --backup         Move conflicting files to ~/.local/state/dotfiles-backups/<time>
      --skip-packages  Do not install pacman/AUR packages
      --with-bash      Also stow the bash package (~/.bashrc; review it first)
      --with-polybar   Also stow polybar and mac-dock (disabled by default in bspwmrc)
  -h, --help           Show this help
EOF
}

for a in "$@"; do
  case "$a" in
    -n|--dry-run) DRY=1 ;;
    -y|--yes) YES=1 ;;
    --backup) BACKUP=1 ;;
    --skip-packages) SKIP_PKGS=1 ;;
    --with-bash) WITH_BASH=1 ;;
    --with-polybar) WITH_POLYBAR=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $a" >&2; usage >&2; exit 2 ;;
  esac
done

log() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31mxx\033[0m %s\n' "$*" >&2; exit 1; }
run() { if ((DRY)); then printf '[dry-run] %s\n' "$*"; else "$@"; fi; }

((EUID != 0)) || die "Run as a regular user, not root (do not use sudo ./install.sh)."
command -v pacman >/dev/null || die "pacman not found: this installer supports Arch Linux only."
[[ -d "$REPO/bspwm" && -d "$REPO/local" ]] || die "Cannot find the dotfiles packages in $REPO."

PKG_OPTS=(--needed); ((YES)) && PKG_OPTS+=(--noconfirm)

# ---------------------------------------------------------------- packages
install_packages() {
  log "Installing official packages"
  if ! ((DRY)); then sudo -v; fi
  run sudo pacman -Syu "${PKG_OPTS[@]}" git stow base-devel ripgrep less
  run sudo pacman -S "${PKG_OPTS[@]}" \
    bspwm sxhkd rofi alacritty dunst feh \
    xorg-xinput xorg-xsetroot xorg-xprop xorg-xrandr xdotool \
    libnotify polkit-gnome brightnessctl util-linux coreutils psmisc \
    python python-gobject python-cairo gtk4 libx11 libxext \
    pipewire pipewire-audio pipewire-pulse pipewire-alsa wireplumber \
    libpulse pavucontrol playerctl ffmpeg \
    fontconfig noto-fonts adwaita-fonts ttf-jetbrains-mono-nerd \
    ttf-nerd-fonts-symbols papirus-icon-theme adwaita-icon-theme \
    fcitx5 fcitx5-unikey fcitx5-gtk fcitx5-qt fcitx5-configtool \
    btop fastfetch mpv kew tmux i3lock xss-lock udiskie

  local aur=(picom-ftlabs-git rofi-greenclip)
  if command -v yay >/dev/null; then
    log "Installing AUR packages with yay: ${aur[*]}"
    run yay -S "${PKG_OPTS[@]}" "${aur[@]}"
  elif command -v paru >/dev/null; then
    log "Installing AUR packages with paru: ${aur[*]}"
    run paru -S "${PKG_OPTS[@]}" "${aur[@]}"
  else
    warn "No AUR helper (yay/paru). Install manually: ${aur[*]} (see docs/ARCH_DOTFILES_SETUP.md, section 3.2)."
  fi
}

# ---------------------------------------------------------------- directories / assets
prepare_dirs() {
  log "Creating data directories"
  run mkdir -p "$HOME/images/Wallpapers" "$HOME/images/Theme" "$HOME/images/Screenshots" \
    "$HOME/Musics" "$HOME/Videos" "$HOME/Pictures"
  if [[ ! -x "$HOME/.tmux/plugins/tpm/tpm" ]]; then
    log "Installing tmux plugin manager (TPM)"
    run git clone https://github.com/tmux-plugins/tpm "$HOME/.tmux/plugins/tpm"
  fi
}

# ---------------------------------------------------------------- stow
STOW_OPTS=(
  --no-folding
  '--ignore=(^|/).*\.bak$'
  '--ignore=(^|/)(__pycache__|.*\.py[cod])$'
  '--ignore=(^|/)(library\.dat|cached_layouts)$'
  '--ignore=(^|/)(claude|codex|muse|muse-bin.*|agy)$'
)

stow_all() {
  command -v stow >/dev/null || { ((DRY)) && { warn "stow is not installed yet; skipping stow dry run."; return; }; die "stow not found."; }
  local pkgs=("${CORE_PKGS[@]}" "${APP_PKGS[@]}")
  ((WITH_POLYBAR)) && pkgs+=(polybar mac-dock)
  ((WITH_BASH)) && pkgs+=(bash)

  log "Stow dry run: ${pkgs[*]}"
  local out
  out="$(stow -n -v -d "$REPO" -t "$HOME" "${STOW_OPTS[@]}" "${pkgs[@]}" 2>&1)" && rc=0 || rc=$?
  if ((rc != 0)); then
    # Conflicting real files, reported by stow as relative paths under $HOME.
    mapfile -t conflicts < <(printf '%s\n' "$out" | sed -nE 's/^ *\* existing target (is neither a link nor a directory|is not owned by stow): //p')
    if ((${#conflicts[@]} == 0)); then
      printf '%s\n' "$out" >&2; die "Stow reported a problem that is not a simple file conflict."
    fi
    if ((BACKUP)); then
      local bdir="$HOME/.local/state/dotfiles-backups/$(date +%Y%m%d-%H%M%S)" c
      for c in "${conflicts[@]}"; do
        log "Backing up $HOME/$c -> $bdir/$c"
        run mkdir -p "$bdir/$(dirname "$c")"
        run mv -- "$HOME/$c" "$bdir/$c"
      done
    else
      warn "Existing files block stow:"; printf '  %s\n' "${conflicts[@]/#/$HOME/}" >&2
      die "Move them away yourself, or re-run with --backup."
    fi
  fi

  log "Stowing"
  run stow -v -d "$REPO" -t "$HOME" "${STOW_OPTS[@]}" "${pkgs[@]}"
}

# ---------------------------------------------------------------- hardware report
# Hard-coded values in the repo that depend on the machine. Reported, never edited.
report() {
  log "Machine-specific values to review (see docs/ARCH_DOTFILES_SETUP.md, section 5)"
  local bat wifi bl
  bat="$(ls /sys/class/power_supply 2>/dev/null | grep -E '^BAT' | tr '\n' ' ' || true)"
  wifi="$(ls /sys/class/net 2>/dev/null | grep -E '^wl' | tr '\n' ' ' || true)"
  bl="$(ls /sys/class/backlight 2>/dev/null | tr '\n' ' ' || true)"
  printf '  Battery   here: %-28s repo (polybar battery.ini): BAT1\n' "${bat:-none}"
  printf '  Wi-Fi     here: %-28s repo (polybar wifi.ini):    wlan0\n' "${wifi:-none}"
  printf '  Backlight here: %-28s repo (brightness.sh):       nvidia_wmi_ec_backlight\n' "${bl:-none}"
  printf '  Rofi backgrounds still point to /home/quangnhathung/images/Theme (rofi/.config/rofi/*.rasi)\n'
  [[ -x "$HOME/flameshot-13.3.AppImage" ]] || warn "Missing ~/flameshot-13.3.AppImage (screenshot keys need it)."
  [[ -n "$(find "$HOME/images/Wallpapers" -type f -print -quit 2>/dev/null)" ]] || warn "No wallpaper in ~/images/Wallpapers."
  printf '  Also set GTK_IM_MODULE/QT_IM_MODULE/XMODIFIERS for fcitx5 (docs section 7.2), then log in to bspwm.\n'
}

((SKIP_PKGS)) || install_packages
prepare_dirs
stow_all
report
log "Done."
