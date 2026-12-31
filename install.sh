#!/usr/bin/env bash
# Install these dotfiles on an Arch Linux machine (X11 / bspwm).
# Run as a regular user (not root). Usage: ./install.sh --help
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORE_PKGS=(alacritty bspwm dunst fcitx5 gtk local picom rofi sxhkd x11)
APP_PKGS=(btop fastfetch kew mpv tmux)
DRY=0 YES=0 BACKUP=0 SKIP_PKGS=0 WITH_BASH=0 WITH_POLYBAR=0 SYSTEM=1

usage() {
  cat <<'EOF'
Usage: ./install.sh [options]
  -n, --dry-run        Show what would happen; change nothing
  -y, --yes            Do not ask for confirmation (pacman --noconfirm)
      --backup         Move conflicting files to ~/.local/state/dotfiles-backups/<time>
      --skip-packages  Do not install pacman/AUR packages
      --no-system      Do not touch /etc or enable services
      --with-bash      Also stow the bash package (~/.bashrc; review it first)
      --with-polybar   Also stow polybar (disabled by default in bspwmrc)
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
    --no-system) SYSTEM=0 ;;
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
    python python-gobject python-cairo gtk4 libx11 libxext libxcb \
    pipewire pipewire-audio pipewire-pulse pipewire-alsa wireplumber \
    libpulse pavucontrol playerctl ffmpeg \
    fontconfig noto-fonts adwaita-fonts ttf-jetbrains-mono-nerd \
    ttf-nerd-fonts-symbols papirus-icon-theme adwaita-icon-theme breeze-icons \
    fcitx5 fcitx5-unikey fcitx5-gtk fcitx5-qt fcitx5-configtool \
    btop fastfetch mpv kew tmux i3lock xss-lock udiskie \
    xorg-server xorg-xinit xorg-xset ly flameshot \
    networkmanager bluez bluez-utils
  if ((WITH_BASH)); then
    run sudo pacman -S "${PKG_OPTS[@]}" fzf fd bat yazi pyenv yt-dlp calcurse ncdu
  fi

  local aur=(picom-ftlabs-git rofi-greenclip google-chrome xwinwrap-git libinput-gestures) helper p
  ((WITH_BASH)) && aur+=(tty-clock)
  if ! command -v yay >/dev/null && ! command -v paru >/dev/null; then
    bootstrap_yay || warn "Could not build yay."
  fi
  helper="$(command -v paru || true)"
  command -v yay >/dev/null && helper=yay
  ((DRY)) && helper="${helper:-yay}"
  if [[ -z "$helper" ]]; then
    warn "No AUR helper. Install manually: ${aur[*]}"
    return
  fi
  log "Installing AUR packages: ${aur[*]}"
  # One at a time so a single failed build does not stop the rest.
  for p in "${aur[@]}"; do
    run "$helper" -S "${PKG_OPTS[@]}" "$p" || warn "AUR package failed: $p"
  done
}

bootstrap_yay() {
  log "Building yay from the AUR"
  local tmp
  tmp="$(mktemp -d)"
  run git clone https://aur.archlinux.org/yay-bin.git "$tmp/yay-bin" &&
    (run cd "$tmp/yay-bin" && run makepkg -si "${PKG_OPTS[@]}") && rc=0 || rc=$?
  rm -rf "$tmp"
  return "$rc"
}

# The AUR arc-gtk-theme fails to build (GNOME Shell part), so build only GTK 3/4.
install_arc_theme() {
  [[ -d /usr/share/themes/Arc-Dark || -d "$HOME/.local/share/themes/Arc-Dark" ]] && return 0
  log "Building the Arc-Dark GTK theme"
  run sudo pacman -S "${PKG_OPTS[@]}" meson sassc glib2-devel inkscape
  local tmp rc
  tmp="$(mktemp -d)"
  run git clone --depth 1 --branch 20221218 https://github.com/jnsh/arc-theme "$tmp/arc" &&
    run meson setup "$tmp/build" "$tmp/arc" --prefix="$HOME/.local" -Dthemes=gtk3,gtk4 -Dvariants=dark &&
    run meson install -C "$tmp/build" && rc=0 || rc=$?
  rm -rf "$tmp"
  return "$rc"
}

# ---------------------------------------------------------------- directories / assets
prepare_dirs() {
  log "Creating data directories"
  run mkdir -p "$REPO/wallpapers" "$HOME/images/Theme" "$HOME/images/Screenshots" \
    "$HOME/Musics" "$HOME/Videos" "$HOME/Pictures"
  if [[ ! -e "$HOME/Wallpapers" && ! -L "$HOME/Wallpapers" ]]; then
    run ln -s "$REPO/wallpapers" "$HOME/Wallpapers"
  fi
  if [[ ! -x "$HOME/.tmux/plugins/tpm/tpm" ]]; then
    log "Installing tmux plugin manager (TPM)"
    run git clone https://github.com/tmux-plugins/tpm "$HOME/.tmux/plugins/tpm"
  fi
}

# Default images and configs, only where nothing exists yet.
seed_files() {
  local img="$REPO/assets/wallpaper.jpg" f
  if [[ -z "$(find -L "$HOME/Wallpapers" -maxdepth 1 -type f -print -quit 2>/dev/null)" ]]; then
    run cp "$img" "$REPO/wallpapers/default.jpg"
  fi
  for f in rofi.jpeg menu.jpeg; do
    [[ -e "$HOME/images/Theme/$f" ]] || run cp "$img" "$HOME/images/Theme/$f"
  done
  # greenclip needs absolute paths, so it is generated instead of stowed.
  f="$HOME/.config/greenclip.toml"
  if [[ ! -e "$f" ]]; then
    log "Writing $f"
    ((DRY)) || { mkdir -p "$HOME/.config"; cat >"$f" <<EOF
[greenclip]
  blacklisted_applications = []
  enable_image_support = true
  history_file = "$HOME/.cache/greenclip.history"
  image_cache_directory = "/tmp/greenclip"
  max_history_length = 50
  max_selection_size_bytes = 0
  static_history = []
  trim_space_from_selection = true
  use_primary_selection_as_input = false
EOF
    }
  fi
}

# ---------------------------------------------------------------- system (/etc, services)
enabled() { systemctl is-enabled --quiet "$1" 2>/dev/null; }

setup_system() {
  log "Configuring system files and services"
  local touchpad=/etc/X11/xorg.conf.d/30-touchpad.conf ini=/etc/ly/config.ini
  [[ -e $touchpad ]] || run sudo install -Dm644 "$REPO/system/30-touchpad.conf" "$touchpad"
  id -nG "$USER" | grep -qw input || run sudo gpasswd -a "$USER" input

  if [[ -f $ini ]]; then
    run sudo install -Dm644 -t /etc/ly/dur "$REPO"/ly/dur/*.dur
    # Keep an animation you already chose.
    if ! grep -q '^animation = dur_file' "$ini"; then
      run sudo cp -n "$ini" "$ini.bak"
      run sudo sed -i -e 's/^animation = .*/animation = dur_file/' \
        -e 's|^dur_file_path = .*|dur_file_path = /etc/ly/dur/arch.dur|' \
        -e 's/^full_color = .*/full_color = true/' "$ini"
    fi
  fi

  # Enable ly only when no display manager is set up.
  if [[ ! -e /etc/systemd/system/display-manager.service ]] &&
     ! compgen -G '/etc/systemd/system/*.wants/ly*' >/dev/null; then
    run sudo systemctl enable ly@tty2.service || warn "Could not enable ly."
    run sudo systemctl disable getty@tty2.service || true
  fi

  enabled systemd-networkd || enabled NetworkManager || run sudo systemctl enable NetworkManager || warn "Could not enable NetworkManager."
  enabled bluetooth || run sudo systemctl enable bluetooth || warn "Could not enable bluetooth."
}

# ---------------------------------------------------------------- stow
STOW_OPTS=(
  --no-folding
  '--ignore=(^|/).*\.(bak|old)$'
  '--ignore=(^|/)(__pycache__|.*\.py[cod])$'
  '--ignore=(^|/)(library\.dat|cached_layouts)$'
)

stow_all() {
  command -v stow >/dev/null || { ((DRY)) && { warn "stow is not installed yet; skipping stow dry run."; return; }; die "stow not found."; }
  local pkgs=("${CORE_PKGS[@]}" "${APP_PKGS[@]}")
  ((WITH_POLYBAR)) && pkgs+=(polybar)
  ((WITH_BASH)) && pkgs+=(bash)

  log "Stow dry run: ${pkgs[*]}"
  local out
  out="$(stow -n -v -d "$REPO" -t "$HOME" "${STOW_OPTS[@]}" "${pkgs[@]}" 2>&1)" && rc=0 || rc=$?
  if ((rc != 0)); then
    # Conflicting real files, reported by stow as relative paths under $HOME.
    mapfile -t conflicts < <(printf '%s\n' "$out" | sed -nE \
      -e 's/^ *\* existing target (is neither a link nor a directory|is not owned by stow): //p' \
      -e 's/^ *\* cannot stow .* over existing target (.*) since .*/\1/p')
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
  printf '  Backlight here: %-28s repo (brightness.sh):       auto-detected\n' "${bl:-none}"
  printf '  Reboot (or log out), then choose the bspwm session.\n'
}

((SKIP_PKGS)) || install_packages
((SKIP_PKGS)) || install_arc_theme || warn "Arc-Dark theme not installed."
prepare_dirs
stow_all
seed_files
((SYSTEM)) && setup_system
report
log "Done."
