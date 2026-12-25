# Deploying and restoring the dotfiles on Arch Linux

A detailed, step-by-step guide to installing the current dotfiles on a new **Arch Linux** machine (or restoring them after a reinstall). The result is a **bspwm/X11** desktop with **Dynamic Island (GTK4/X11, also the notification server)**, a **half-wheel launcher**, a **radial window switcher**, **Rofi**, **kew running in the background through tmux**, PipeWire audio, the Fcitx5 Vietnamese input method and the applications in the repo.

**Prerequisites (OS, technologies, system configuration):**
- **Operating system:** Arch Linux (x86_64) with a basic installation, a network connection and a regular user account with `sudo`.
- **Display and graphics:** a working **X11 / Xorg** session with a suitable graphics driver (Intel/AMD/NVIDIA) and a way to log in to `bspwm` (through a display manager such as `ly`/`lightdm`/`sddm`, or `startx`). *Wayland is not supported.*
- **Core technologies used by the repo:** `bspwm` + `sxhkd`, `picom-ftlabs-git` (GLX + animations), **system Python 3 (`/usr/bin/python`) + GTK4 + PyGObject + Cairo + X11**, **PipeWire + WirePlumber**, **FFmpeg** (`x11grab` + `pulse`), **GNU Stow**, **tmux**, **Fcitx5**.
- Partitioning, the bootloader, the login manager and personal development environments are outside the scope of this guide.

The default paths in this guide are `~/dotfiles` and `~/.config`. Run commands in **Bash as your regular user**; only commands that explicitly say `sudo` need administrator privileges.

Configuration checked on **2026-12-23**. Arch is a rolling release: check package names and upstream instructions if you deploy at a different time.

## Table of contents

1. [Back up before reinstalling](#sao-luu)
2. [Inventory of what gets deployed](#kiem-ke)
3. [Install dependencies](#dependency)
4. [Get the repo and prepare external assets](#tai-nguyen)
5. [Adjust for your account and hardware](#tuy-chinh) (and the [automated `install.sh`](#install-sh))
6. [Deploy with GNU Stow](#stow)
7. [Finish configuring each component](#hoan-tat)
8. [Log in again and run acceptance checks](#nghiem-thu)
9. [Troubleshooting](#su-co)
10. [Updating and rolling back](#hoan-tac)
11. [Short checklist](#checklist)

<a id="sao-luu"></a>

## 1. Back up before reinstalling

### 1.1 Save the whole repo and the package state

On the old machine, before wiping data or reinstalling:

```bash
repo_root="$HOME/dotfiles"
backup_root="$HOME/dotfiles-backup-$(date +%Y%m%d-%H%M%S)"
umask 077
mkdir -p "$backup_root"
cp -a -- "$repo_root" "$backup_root/repository"
git -C "$repo_root" status --short > "$backup_root/git-status.txt"
git -C "$repo_root" rev-parse HEAD > "$backup_root/git-commit.txt"
pacman -Qqen > "$backup_root/packages-official-explicit.txt"
pacman -Qqem > "$backup_root/packages-foreign-explicit.txt"
pacman -Q > "$backup_root/package-versions.txt"
printf '%s\n' "$backup_root"
```

The `repository` copy keeps `.git`, uncommitted changes and files Git does not track. Cloning from GitHub only gets what has been pushed. The `foreign` list can contain both AUR packages and locally built ones, so not all of them are necessarily still on the AUR.

**Copy this backup directory to another drive or independent storage before reinstalling.** Check that you can read `repository/README.md`, the `.git` directory and the package lists from the external copy. A backup that only lives on the partition you are about to format will still be lost.

### 1.2 What Git will not restore for you

| Data | Usual location | How to handle it |
| --- | --- | --- |
| Wallpapers and Rofi backgrounds | `~/images/Wallpapers`, `~/images/Theme` | Back up the actual images; scripts and themes read them |
| Screenshots, music | `~/images/Screenshots`, `~/Musics` | Back up if you want to keep them |
| Flameshot AppImage | `~/flameshot-13.3.AppImage` | Back up the working binary and its checksum |
| Input method environment variables | `/etc/environment`, `~/.xprofile` if present | Keep for reference; restore the relevant lines in section 7 |
| SSH/GPG keys | `~/.ssh`, `~/.gnupg` | Back up separately and securely; keep ownership and permissions, never put private keys in the repo |
| Browser | Browser sync or `~/.config/google-chrome` | Close the browser before backing up; check logins and profiles after restoring |
| Keyring | For example `~/.local/share/keyrings` | Keep it if you want to reuse saved credentials; a copy of the Chrome directory alone may not be enough |
| Tmux | `~/.tmux/resurrect` and any private configuration | Keep snapshots if you want to restore sessions; TPM and plugins can be downloaded again |
| Greenclip, Flameshot | `~/.config/greenclip.toml`, `~/.config/flameshot` if present | Settings outside the repo; clipboard history is personal data, back it up only if needed |
| Related system configuration | The machine's X11 setup, drivers, services, backlight permissions | Keep a separate reference copy; do not copy all of `/etc` over the new machine |

If a source is a symlink, check its target with `readlink -f`: you also need to save the real content outside the repo. `cp -a` preserves symlinks and does not pack up external targets.

Do not restore sockets/PIDs/logs in `/run/user/...` or `/tmp`, old Fcitx D-Bus data, font caches or device state from the old machine. The components recreate their runtime data in the new session.

<a id="kiem-ke"></a>

## 2. Inventory of what gets deployed

| Stow package | Main target | Role and status |
| --- | --- | --- |
| `bspwm` | `~/.config/bspwm` | Workspaces (I–IX), window rules (`DynamicIsland`, `WheelLauncher`, `KewUI`, `mpv`...) and desktop autostart |
| `sxhkd` | `~/.config/sxhkd` | Hotkeys (`Super + Space`, `Super + I`, `Super + R`, `Super + M`, `Alt + Tab`, `Super + /`...); needs the scripts in `local` |
| `local` | `~/.local/bin` | **Dynamic Island** (with its cat, `island_cat.py`), **wheel-launcher**, **window-bubble**, **kew-ui**, **radial menu**, shortcut list (`keys-help`), wallpaper, volume, brightness, powermenu, `safe-shutdown`, Chrome picker |
| `alacritty` | `~/.config/alacritty` | Terminal opened with `Super + Enter` |
| `rofi` | `~/.config/rofi` | Launcher (`Super + Shift + Space`), shortcut list, recording and timer menus, power menu, clipboard |
| `picom` | `~/.config/picom` | Blur, opacity, animation (`picom-ftlabs-git`) + exclusion rules for `DynamicIsland`/`WheelLauncher`/`RadialMenu` |
| `dunst` | `~/.config/dunst` | **Disabled**: Dynamic Island is the notification server. The configuration is kept in case you want to switch back |
| `fcitx5` | `~/.config/fcitx5` | US and Unikey layouts; needs the input method environment variables |
| `btop`, `fastfetch` | `~/.config/btop`, `~/.config/fastfetch` | System status tools |
| `kew` | `~/.config/kew` | Terminal music player using `~/Musics` (runs in the background through `tmux` + `kew-ui`) |
| `mpv` | `~/.config/mpv` | Video playback and `/dev/video0` webcam capture from Dynamic Island |
| `tmux` | `~/.tmux.conf` | Terminal multiplexer (needed to run `kew-ui` in the background); TPM is installed separately |
| `polybar`, `mac-dock` | `~/.config/polybar`, `~/.config/mac-dock` | **Optional (disabled by default in `bspwmrc`/`sxhkdrc`)**; the configuration is kept in case you want to enable them |
| `bash` | `~/.bashrc` | Optional; review home paths and the `pyenv` initialisation line |

**Items that are not deployed or have been removed from the repo:**

- `thunar/`, `xfce4/`, `gthumb/`, `fcitx/`, `gnupg/`, `vim/`: removed from the repo because they held local caches, history or machine IDs. Configure them on the machine itself if needed.
- `local/.local/bin/{agy,muse,claude,codex}`, `*.bak`, `kew/.config/kew/library.dat`, `fcitx5/.config/fcitx5/conf/cached_layouts`, `__pycache__/`: listed in `.gitignore` and excluded by the Stow filters.

**`.gitignore` is not Stow's ignore list.** The commands in section 6 use an explicit package list, `--no-folding` and separate filters so that the files above are never linked into your home directory.

<a id="dependency"></a>

## 3. Install dependencies

### 3.1 Official packages for the desktop

On the new machine, check the account and update the system first:

```bash
id -un
printf 'Home: %s\n' "$HOME"
sudo -v
sudo pacman -Syu --needed git stow base-devel ripgrep less
```

Expected result: you are on a regular account and the update completes. `base-devel` is for building AUR packages. Do not use `sudo stow` or `sudo makepkg`.

Install the groups below in the same deployment session. If the system has gone through another round of updates since, run `sudo pacman -Syu` again before installing more; avoid syncing only the database with `pacman -Sy` and then installing individual packages on an old system.

```bash
# Desktop and the commands bspwmrc/sxhkd/the scripts call directly
sudo pacman -S --needed \
  bspwm sxhkd rofi alacritty dunst feh \
  xorg-xinput xorg-xsetroot xorg-xprop xorg-xrandr xdotool \
  libnotify polkit-gnome brightnessctl util-linux coreutils psmisc

# Dynamic Island, half-wheel launcher, radial menu (and optional Mac Dock): system Python + GTK4/Cairo
sudo pacman -S --needed python python-gobject python-cairo gtk4 libx11 libxext

# Audio, media and screen recording (wpctl, pactl, parec, playerctl, ffmpeg x11grab/pulse)
sudo pacman -S --needed pipewire pipewire-audio pipewire-pulse \
  pipewire-alsa wireplumber libpulse pavucontrol playerctl ffmpeg

# Fonts and icons
sudo pacman -S --needed fontconfig noto-fonts adwaita-fonts \
  ttf-jetbrains-mono-nerd ttf-nerd-fonts-symbols \
  papirus-icon-theme adwaita-icon-theme

# Vietnamese input method
sudo pacman -S --needed fcitx5 fcitx5-unikey fcitx5-gtk fcitx5-qt fcitx5-configtool

# Applications configured in the repo, screen lock and USB mounting
sudo pacman -S --needed btop fastfetch mpv kew tmux i3lock xss-lock udiskie

# Optional: only if you want to re-enable Polybar or use the Thunar file manager
# sudo pacman -S --needed polybar thunar gvfs tumbler
```

`ttf-jetbrains-mono-nerd` and `kew` are both in the official Extra repository. Dynamic Island and the radial menu use `/usr/bin/python` (system Python), **Noto Sans**, **JetBrainsMono Nerd Font**, **Adwaita Sans** and **Symbols Nerd Font**.

| Command/library | Provided by | Used by |
| --- | --- | --- |
| `bspc` | `bspwm` | Window manager, Dynamic Island (workspaces), radial menu |
| `xprop`, `xdotool` | `xorg-xprop`, `xdotool` | Dynamic Island (window title/picker), radial menu, clipboard |
| `notify-send` | `libnotify` | Test notifications; fallback for the volume/brightness OSD |
| `wpctl` | `wireplumber` | Volume and microphone mute on Dynamic Island |
| `pactl`, `parec` | `libpulse` | Detecting an active microphone, choosing the recording audio source, the kew sound wave on the island |
| `fuser` | `psmisc` | Detecting whether the `/dev/video0` webcam is in use |
| `ffmpeg` | `ffmpeg` | Screen recording (full screen / region / window + audio) |
| `mpv` | `mpv` | Video playback and the webcam `Capture` button on Dynamic Island |
| `playerctl`, `tmux` | `playerctl`, `tmux` | Controlling the background `kew` (`kew-ui`) and the island's third row |
| `gi`, `cairo`, GTK4 | `python-gobject`, `python-cairo`, `gtk4` | Dynamic Island, half-wheel launcher, radial menu, Mac Dock |

`nvidia-smi` belongs to the NVIDIA driver stack, usually provided by `nvidia-utils`. Use it only if the machine already has a suitable NVIDIA driver; do not install the NVIDIA driver just to make the GPU module show text. The GPU script detects Intel by itself and drops the NVIDIA part when it cannot read any data.

### 3.2 Picom and the AUR packages

| Package | How necessary | Notes |
| --- | --- | --- |
| `picom-ftlabs-git` | Needed to keep the current effects | The `animation-*` keys in the repo are written for this fork |
| `rofi-greenclip` | Needed for the Super + V clipboard | Provides the `greenclip` command |
| `google-chrome` | Optional | Needed if you use the Chrome profile picker |

The AUR names come from the upstream instructions of the [Picom fork](https://github.com/r0-zero/picom) and [Greenclip](https://github.com/erebe/greenclip). If a package is renamed or no longer builds, check upstream and the PKGBUILD before continuing.

If the machine already has `yay`:

```bash
yay -S --needed picom-ftlabs-git rofi-greenclip
# Only if you use the corresponding features
yay -S --needed google-chrome
```

Without an AUR helper, you can build each package with the standard Arch tools. For example, for Picom:

```bash
aur_package=picom-ftlabs-git
aur_build_root="$HOME/.cache/aur-build"
mkdir -p "$aur_build_root"
git clone "https://aur.archlinux.org/${aur_package}.git" "$aur_build_root/$aur_package"
cd "$aur_build_root/$aur_package"
less PKGBUILD
makepkg -si
```

Read the PKGBUILD and the accompanying files before `makepkg -si`; do the same for `rofi-greenclip`. If the build directory already exists, inspect it instead of cloning over it. AUR dependencies that are not in the official repositories have to be built first, as `makepkg` reports. See the [AUR procedure](https://wiki.archlinux.org/title/Arch_User_Repository#Installing_and_upgrading_packages).

Choose **one** Picom build for this configuration. If the official `picom` package is already installed, read the replace/conflict prompt when installing the fork; do not install both as two separate compositors. Do not assume the fork's animation settings work unchanged with the official Picom.

```bash
pacman -Q picom-ftlabs-git
picom --version
command -v greenclip
```

### 3.3 Tools you do not need for a working desktop

The aliases in `.bashrc` mention NVM, pyenv, .NET, Docker, the Android SDK, `yazi`, `fzf`, `fd`, `bat`, `yt-dlp`, `openvpn`, `calcurse`, `tty-clock` and `unimatrix`. Install them only if you need them. The Bash deployment notes in section 5 handle the pyenv line so the shell does not report errors on a desktop-only machine.

<a id="tai-nguyen"></a>

## 4. Get the repo and prepare external assets

### 4.1 Get the right version of the configuration

If there is no checkout at `~/dotfiles` yet:

```bash
# Clone the dev branch (latest, with Dynamic Island and kew-ui), or drop "-b dev" to get main
git clone -b dev https://github.com/quangnhathung/dotfiles.git "$HOME/dotfiles"
repo_root="$HOME/dotfiles"
git -C "$repo_root" status --short
```

If you are restoring from a copy with unpushed changes, copy the backed-up `repository` to `~/dotfiles` instead of cloning over it. Check `git status` and `git log -1`, and compare with `git-commit.txt`. Keep this repo in a stable location, because the live configuration links back to it.

### 4.2 Images and data directories

```bash
mkdir -p "$HOME/images/Wallpapers" "$HOME/images/Theme" \
  "$HOME/images/Screenshots" "$HOME/Musics" "$HOME/Videos" "$HOME/Pictures"
```

Restore or prepare the following:

| Asset | Requirement |
| --- | --- |
| `~/images/Wallpapers/` | At least one valid image; should contain image files only |
| `~/images/Theme/rofi.jpeg` | Rofi launcher background |
| `~/images/Theme/menu.jpeg` | Power menu background |
| `~/images/Screenshots/` | Writable, for saving Flameshot screenshots |
| `~/Musics/` | Music files for `kew` / `kew-ui` |
| `~/Videos/` | Where screen recordings are saved (`rec_YYYYMMDD_HHMMSS.mp4`) |
| `~/Pictures/` | Where webcam Capture photos are saved (`cam_YYYYMMDD_HHMMSS.jpg`) |

The wallpaper script currently scans every file in the directory and does not handle an empty library. Until you have a wallpaper, **do not call** the next/prev/random actions; an empty directory can cause a division by zero. The Rofi image paths also contain a hard-coded username, which you fix in section 5.

```bash
find "$HOME/images/Wallpapers" -type f -print -quit
test -r "$HOME/images/Theme/rofi.jpeg" && printf 'Rofi image OK\n'
test -r "$HOME/images/Theme/menu.jpeg" && printf 'Power menu image OK\n'
test -w "$HOME/images/Screenshots" && printf 'Screenshot directory OK\n'
```

### 4.3 Flameshot AppImage

`bspwmrc` and all screenshot keys currently call **`~/flameshot-13.3.AppImage`**. Installing the `flameshot` package with pacman does not satisfy this path.

To keep the current configuration as is, restore the AppImage you were using from the backup. If you do not have it, download the matching Linux build from [Flameshot v13.3.0](https://github.com/flameshot-org/flameshot/releases/tag/v13.3.0) and save it under the name the configuration expects. You can use this snippet to enter the path of the downloaded file:

```bash
read -r -p 'Full path to the downloaded AppImage: ' flameshot_download
if test -f "$flameshot_download"; then
  install -m 755 -- "$flameshot_download" "$HOME/flameshot-13.3.AppImage"
else
  printf 'File not found; check the path.\n' >&2
fi
"$HOME/flameshot-13.3.AppImage" --version
```

If the binary reports a missing `libfuse.so.2`, install `fuse2` and try again. To switch to the pacman build instead, install `flameshot` and replace every AppImage call in **both** `bspwm/.config/bspwm/bspwmrc` and `sxhkd/.config/sxhkd/sxhkdrc` with `flameshot`; check the CLI again with `flameshot --help`. This changes which binary you use, so save it with your dotfiles afterwards.

<a id="tuy-chinh"></a>

## 5. Adjust for your account and hardware

Do this in the checkout before running Stow. Even if the home directory or hardware matches the old machine, check the values instead of guessing.

```bash
repo_root="$HOME/dotfiles"
rg -n '/home/quangnhathung|wlan0|BAT1|ACAD|nvidia_wmi_ec_backlight|flameshot-' \
  "$repo_root/bash" "$repo_root/rofi" "$repo_root/polybar" \
  "$repo_root/local" "$repo_root/bspwm" "$repo_root/sxhkd" --hidden
```

| Setting | File to edit in the repo | How to find the new value |
| --- | --- | --- |
| Rofi images | `rofi/.config/rofi/config.rasi`, `powermenu.rasi` | Replace `/home/quangnhathung` with your real home path, keeping the image names |
| Bash PATH | `bash/.bashrc` | Change the hard-coded line to `export PATH="$HOME/.local/bin:$PATH"` |
| Wi-Fi | `polybar/.config/polybar/modules/wifi.ini` | `ip -br link`, match the wireless interface name; currently `wlan0` |
| Battery and power supply | `polybar/.config/polybar/modules/battery.ini` | `ls /sys/class/power_supply`; currently `BAT1`, `ACAD` |
| Brightness | `local/.local/bin/brightness.sh` | `brightnessctl --list`; edit `DEVICE`, currently `nvidia_wmi_ec_backlight` |
| GPU | `polybar/.config/polybar/scripts/gpu.sh` | Intel is detected automatically; check `nvidia-smi` if you use NVIDIA |
| Video decoding | `mpv/.config/mpv/mpv.conf` | Has `hwdec=vaapi`, and the high-speed profile uses `nvdec-copy`; match your GPU/driver |
| Chrome profile | `local/.local/bin/chrome-picker.sh` | Check the actual profile directories in `~/.config/google-chrome`; currently `Default`, `Profile 1`, `Profile 2`, `Profile 3` |

If the machine has no Wi-Fi or battery, remove the corresponding module from `modules-left`/`modules-right` in Polybar. Do not make up device names to silence errors. The brightness script currently targets a laptop backlight; external monitors usually need a different control mechanism.

If only the GPU differs from the old machine, try mpv with `--hwdec=no` to pin down decoding problems; change the acceleration options only after confirming the new machine's driver. Do not take the old VAAPI comment as a guarantee that every NVIDIA GPU will work.

### Optional Bash deployment

Read `bash/.bashrc` first. The NVM part already checks that its files exist, but the `eval "$(pyenv init -)"` line currently has no guard. If pyenv is not installed, change the initialisation in the file to:

```bash
if command -v pyenv >/dev/null 2>&1; then
    eval "$(pyenv init -)"
fi
```

Keep the aliases for tools you want to use, and remove or adjust personal ones such as VPN, the Android emulator and download paths as needed. You do not need a development environment to deploy the desktop. Keep a diff of machine-specific changes before updating the repo later.

<a id="install-sh"></a>

## 5.5 Automated install with `install.sh`

The repo root has `install.sh`, which installs the pacman and AUR packages (building `yay` if needed), creates the data directories, clones TPM, deploys with Stow, adds default wallpaper and Greenclip config where missing, sets up touchpad and `ly` under `/etc`, and enables `ly`, NetworkManager and Bluetooth. It does not edit files in the repo. Run it as a regular user, never with `sudo`.

```bash
cd "$HOME/dotfiles"
./install.sh --dry-run      # preview; changes nothing
./install.sh                # full install
```

| Option | Effect |
| --- | --- |
| `-n`, `--dry-run` | Print every command instead of running it |
| `-y`, `--yes` | Pass `--noconfirm` to pacman/AUR helper |
| `--backup` | Move files that block Stow to `~/.local/state/dotfiles-backups/<time>` (without it the script stops and lists them) |
| `--no-system` | Do not touch `/etc` or enable services |
| `--skip-packages` | Only create directories and deploy with Stow |
| `--with-bash` | Also stow `bash` (review section 5 first) |
| `--with-polybar` | Also stow `polybar` and `mac-dock` |

Screenshot keys use `~/.local/bin/flameshot-run`, which prefers `~/flameshot-13.3.AppImage` and falls back to the `flameshot` package. Hardware values in section 5 (battery, Wi-Fi) still need a manual check. Sections 4.3 and 7.2 are only needed for manual installs.

<a id="stow"></a>

## 6. Deploy with GNU Stow

### 6.1 Declare the package list and filters

Run as your regular user. The same filters are used for the dry run, deployment, restow and unstow:

```bash
repo_root="$HOME/dotfiles"
core_packages=(alacritty bspwm dunst fcitx5 gtk local picom rofi sxhkd x11)
app_packages=(btop fastfetch kew mpv tmux)
# Optional, to also deploy Polybar / Mac Dock (disabled by default in bspwmrc/sxhkdrc):
# optional_packages=(polybar mac-dock)
stow_options=(
  --no-folding
  '--ignore=(^|/).*\.bak$'
  '--ignore=(^|/)(__pycache__|.*\.py[cod])$'
  '--ignore=(^|/)(library\.dat|cached_layouts)$'
  '--ignore=(^|/)(claude|codex|muse|muse-bin.*|agy)$'
)
```

Remove entries from `app_packages` for applications you do not use. `bash` is deployed separately once you have gone through section 5. Do not use `stow */`, because not every directory in the repo is a package to install.

`--no-folding` creates the target directories and links files one by one, so the filters can also exclude data deeper in the tree. The rules for dry runs, conflict handling and `--adopt` are described in the [GNU Stow manual](https://www.gnu.org/software/stow/manual/).

### 6.2 Dry run first

```bash
stow -n -v -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"
```

Read the `LINK`, `MKDIR` and conflict warning lines. A dry run creates no links. Continue only when the targets are correct and there are no conflicts left.

### 6.3 Handle existing configuration

If Stow reports that a real file is in the way, keep it in a backup before linking. For example, **only if** the conflict is `~/.config/dunst/dunstrc`:

```bash
config_backup="$HOME/.local/state/dotfiles-backups/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$config_backup/.config/dunst"
mv -i -- "$HOME/.config/dunst/dunstrc" "$config_backup/.config/dunst/dunstrc"
printf 'Old configuration saved to: %s\n' "$config_backup"
```

Do the same for each path Stow reports, then run the dry run again. Use the same `config_backup` for the whole deployment. Check with `ls -ld` and `readlink -f` before moving a symlink or a whole directory.

If the conflict is a **parent directory symlink**, such as `~/.config/polybar` pointing to another checkout, back up the link itself and leave the content of its old target alone. If the symlinks belong to an earlier Stow deployment, run `stow -D` from the old repo first and then deploy the new one. Do not move all of `~/.config` or `~/.local/bin` because of a single conflicting file.

Do not use `--adopt` to resolve conflicts automatically: it can move the existing configuration into the repo and change the very source you are trying to restore.

### 6.4 Apply and verify

```bash
stow -v -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"

# Optional: only after reviewing .bashrc and resolving its conflict
stow -n -v -d "$repo_root" -t "$HOME" "${stow_options[@]}" bash
stow -v -d "$repo_root" -t "$HOME" "${stow_options[@]}" bash
```

The command blocks above can be run again; Stow keeps correct links and reports new conflicts instead of overwriting real files.

```bash
readlink -f "$HOME/.config/dunst/dunstrc"
readlink -f "$HOME/.config/polybar/config.ini"
readlink -f "$HOME/.local/bin/radial-menu"
readlink -f "$HOME/.tmux.conf"
```

The results must point to the corresponding files under `~/dotfiles` (the Polybar path only if you deployed that optional package). Do not delete or move the checkout afterwards without recreating the links.

Git already stores the executable bit for the scripts. If you moved the repo through an archive that lost permissions, restore them only on the files that need to run:

```bash
chmod +x "$repo_root/bspwm/.config/bspwm/bspwmrc"
chmod +x "$repo_root/local/.local/bin/dynamic-island" \
  "$repo_root/local/.local/bin/dynamic-island-toggle" \
  "$repo_root/local/.local/bin/wheel-launcher" \
  "$repo_root/local/.local/bin/window-bubble" \
  "$repo_root/local/.local/bin/keys-help" \
  "$repo_root/local/.local/bin/kew-ui" \
  "$repo_root/local/.local/bin/radial-menu" \
  "$repo_root/local/.local/bin/radial-menu-toggle" \
  "$repo_root/local/.local/bin/wallpaper.sh" \
  "$repo_root/local/.local/bin/volume.sh" \
  "$repo_root/local/.local/bin/brightness.sh" \
  "$repo_root/local/.local/bin/powermenu.sh" \
  "$repo_root/local/.local/bin/safe-shutdown" \
  "$repo_root/local/.local/bin/chrome-picker.sh"
```

Editing a file through its symlink also edits the source in the repo. Some applications save their configuration by replacing the file, turning the symlink into a real file; in that case check the diff and do a dry run before restowing.

<a id="hoan-tat"></a>

## 7. Finish configuring each component

### 7.1 Fonts, icons, Dynamic Island and the launchers

```bash
fc-cache -f
fc-match 'Noto Sans'
fc-match 'JetBrainsMono Nerd Font'
fc-match 'Adwaita Sans'
fc-match 'Symbols Nerd Font'
/usr/bin/python "$HOME/.local/bin/dynamic-island" --check
/usr/bin/python "$HOME/.local/bin/radial-menu" --check
```

`fc-match` should return the requested family, not a fallback font. Both `--check` commands must report `OK` for GTK4/Cairo/X11; use `/usr/bin/python` (system Python, not pyenv or a venv).

- **Dynamic Island:** the daemon starts in the background with `bspwmrc` (hidden by default; change `--start` to `--show` in `bspwmrc` to show it right at login). Press **`Super + I`** to hide or show it (`600×42` flush with the top edge at `y = 0`); **hover** over it to expand smoothly to `750×148` (or `750×196` while `kew` is running). Its interface is in English.
- **Notifications:** Dynamic Island owns `org.freedesktop.Notifications`, so Dunst is commented out in `bspwmrc`. If the `dunst` package is installed, D-Bus can still start it on demand; prevent that with `systemctl --user mask dunst.service`.
- **Island cat and sound wave:** the cat (`island_cat.py`) needs no extra setup. While `kew` is playing, the collapsed island shows a wave of its actual sound, which needs `parec` and `pactl`.
- **File tray:** drag files, links, text or images onto the island to hold them temporarily (up to 5, lost on logout); expand the island to drag them out again.
- **Screen recording:** press **`Super + R`** or the `Record` button on Dynamic Island to choose the area (full screen / dragged region / window) and the audio (none / system / mic / both); press `Super + R` again to stop and save to `~/Videos/`.
- **Half-wheel launcher:** `bspwmrc` starts `wheel-launcher --daemon`. Press **`Super + Space`** to open it; **`Super + Shift + Space`** opens Rofi.
- **Shortcut list:** **`Super + /`** shows the hotkeys, read directly from `sxhkdrc`.
- **Background kew:** `bspwmrc` runs `kew-ui --start-paused` to preload the shuffled `~/Musics` library, `Paused`, in the `tmux` session `kew`. Press **`Super + M`** (or click the track name on Dynamic Island) to open a floating window for picking tracks; closing the window (`Super + W`) keeps the music playing; **`Super + Shift + M`** stops `kew` completely.
- **Polybar and Mac Dock:** their configuration is kept in the repo but they are **disabled by default** (commented out in `bspwmrc` and `sxhkdrc`). To enable them, uncomment the corresponding lines and also install `polybar`.

### 7.2 Fcitx5 input method

The repo has the Unikey configuration but no login session environment file. For the current X11 desktop, check these three variables:

```bash
printenv GTK_IM_MODULE QT_IM_MODULE XMODIFIERS
```

The expected values are `fcitx`, `fcitx` and `@im=fcitx` respectively. If they are not set, use `sudoedit /etc/environment` and add or change the following keys, leaving other variables alone:

```ini
GTK_IM_MODULE=fcitx
QT_IM_MODULE=fcitx
XMODIFIERS=@im=fcitx
```

`/etc/environment` does not use the `export` keyword. If the environment is already managed in an X11 session startup file, stick to one source of configuration instead of adding conflicting values. Log out and back in so applications pick up the new environment; see [Fcitx5 on the ArchWiki](https://wiki.archlinux.org/title/Fcitx5#Integration) if your login session loads the environment differently.

`bspwmrc` already starts `fcitx5 -d`. Open `fcitx5-configtool` and confirm that the default group contains **Keyboard - English (US)** and **Unikey**. The repo configuration uses `Shift_L` as the alternative key and `Control+Shift+Control_L` as the trigger; the input method is off by default. Test it in both GTK and Qt applications. If you need non-default Unikey settings, change them in the configtool and then check what changed in the repo.

### 7.3 Audio and brightness

In the user session you are using:

```bash
systemctl --user status pipewire.socket pipewire-pulse.socket wireplumber.service
wpctl status
pactl info
brightnessctl --list
```

`wpctl` must list the audio devices and `pactl info` must connect to the server. If the units are not active after installing the packages, enable them as your regular user:

```bash
systemctl --user enable --now pipewire.socket pipewire-pulse.socket wireplumber.service
```

`systemctl --user` needs a user session with a valid D-Bus/runtime; do not run it with `sudo`. If the machine uses a different audio stack, read the [PipeWire guide](https://wiki.archlinux.org/title/PipeWire#Installation) before replacing it.

The brightness script needs the right `DEVICE` and write access provided by the package or device rules. On permission errors, look at udev/logind and log in again after changing groups or rules; do not put `sudo` into a hotkey or open up permissions on all of `/sys`.

### 7.4 Tmux and TPM

`.tmux.conf` calls `~/.tmux/plugins/tpm/tpm`, but TPM is not in the repo. If the TPM directory does not exist yet:

```bash
git clone https://github.com/tmux-plugins/tpm "$HOME/.tmux/plugins/tpm"
test -x "$HOME/.tmux/plugins/tpm/tpm" && printf 'TPM OK\n'
```

Open tmux, press **Ctrl + A**, release, then **Shift + I** to install the plugins. A running tmux can be reloaded with `tmux source-file ~/.tmux.conf`. Install the plugins following the [TPM instructions](https://github.com/tmux-plugins/tpm#installation), then confirm that the theme and the resurrect/continuum plugins are loaded. Session snapshots have to be restored separately if you backed them up; the plugins cannot recover lost project data.

### 7.5 Screen lock, USB, clipboard and applications

- The screen is locked with `i3lock`; `xss-lock` (started from `bspwmrc`) locks the machine before it sleeps and on `loginctl lock-session`.
- `udiskie` (started from `bspwmrc`) mounts USB drives automatically; its notifications appear on Dynamic Island.
- `bspwmrc` runs `greenclip daemon`; check for the process before starting another daemon. Super + V works without restoring the clipboard history.
- Kew uses `~/Musics` and starts in the background, paused, through `kew-ui --start-paused` (tmux session `kew`). Check with `playerctl -p kew status`; the third row of Dynamic Island appears while `kew` is running (`Playing`/`Paused`).
- The Chrome picker uses profile directory names, not the account's display name. Try it only once `google-chrome-stable` and the profiles exist.

### 7.6 Loading the desktop configuration

**After the first deployment, log out and log back in to the existing bspwm session.** This loads both the input method environment and the autostart processes. `bspwmrc` starts `sxhkd`, `dynamic-island`, `wheel-launcher`, `kew-ui --start-paused`, `radial-menu`, the polkit agent, `wallpaper.sh`, `picom`, Flameshot, Greenclip, Fcitx5, `xss-lock` and `udiskie`.

When you change only one component in a running session, use its own command:

| Component | Reload command | Condition |
| --- | --- | --- |
| Dynamic Island | `dynamic-island-toggle --stop && dynamic-island-toggle --start` | Use the `~/.local/bin/...` path if it is not in `PATH` |
| Half-wheel launcher | `pkill -u "$(id -u)" -f 'wheel-launcher --daemon'`, then `~/.local/bin/wheel-launcher --daemon &` | X11 session |
| Window bubble | `window-bubble --stop`, then `~/.local/bin/window-bubble --daemon &` | X11 session; kept windows return to the current workspace |
| Background kew | `kew-ui --stop && kew-ui --start-paused` | Restarts the `kew` tmux session, paused |
| sxhkd | `pkill -USR1 -u "$(id -u)" -x sxhkd` | Daemon running |
| Picom fork | `pkill -USR1 -u "$(id -u)" -x picom` | The process is running with this config; check the diagnostics first |
| Radial menu | `radial-menu-toggle --stop && radial-menu-toggle --start` | Use the `~/.local/bin/...` path if it is not in `PATH` |
| Tmux | `tmux source-file ~/.tmux.conf` | A tmux server exists |

`bspc wm -r` runs `bspwmrc` again. Picom, the polkit agent, Flameshot and Greenclip have no guard against being started twice in that file, so do not use a full bspwm reload as a way to reload every theme. If you need to change workspaces or window rules, save your work and use a new login session.

<a id="nghiem-thu"></a>

## 8. Log in again and run acceptance checks

### 8.1 Checks that do not change any device

```bash
printf 'Session=%s Display=%s\n' "${XDG_SESSION_TYPE:-unknown}" "${DISPLAY:-unset}"
bspc query -D --names
pgrep -a -u "$(id -u)" -x sxhkd
pgrep -a -u "$(id -u)" -x picom
pgrep -a -u "$(id -u)" -x fcitx5
pgrep -a -u "$(id -u)" -x xss-lock
pgrep -a -u "$(id -u)" -x udiskie
busctl --user status org.freedesktop.Notifications
"$HOME/.local/bin/dynamic-island-toggle" --status
"$HOME/.local/bin/radial-menu-toggle" --status
tmux has-session -t kew && playerctl -p kew status
picom --config "$HOME/.config/picom/picom.conf" --diagnostics
```

Expected results: X11 has `DISPLAY`, `bspwm` lists **I to IX**, the notification service belongs to the `dynamic-island` process, `dynamic-island-toggle --status` returns `READY hidden` (or `READY collapsed`), `radial-menu-toggle --status` reports ready, and `kew` is `Paused`.

### 8.2 Manual feature checks

| Check | Action | Expected result |
| --- | --- | --- |
| Dynamic Island | `Super + I`, then move the pointer in and out | A black `600×42` notch appears at the top edge `y=0` and expands smoothly on hover to `750×148` (or `750×196` with `kew`) |
| Island content | Look at the user, workspace + app/file, Wi-Fi, volume (scroll), battery, RAM/swap | VS Code shows the file name, Chrome web apps show their own names (Zalo/YouTube...), scrolling changes the volume |
| Screen recording | `Super + R` → choose area and audio → record a few seconds → `Super + R` | A red `󰑋 MM:SS` badge appears, a valid `.mp4` is saved in `~/Videos/` and the island shows a notification |
| Webcam capture | Click the `` or `Capture` button on Dynamic Island | `mpv` opens `/dev/video0` with low latency, `s` saves a photo to `~/Pictures/`; click again to turn it off |
| Background kew | `Super + M`, pick a track → `Super + W` to close → press `󰒮/󰏤/󰒭` on the island | Music keeps playing after the window closes; `Super + Shift + M` ends the `kew` session |
| File tray | Drag a file onto the island, expand it, drag the file elsewhere | The island holds the file and it can be dragged out |
| Terminal | `Super + Enter` | Alacritty opens |
| Launcher | `Super + Space` | The half wheel opens; typing filters, `Enter` launches, `Esc` closes |
| Rofi | `Super + Shift + Space` | Rofi appears with its theme and background image |
| Shortcut list | `Super + /` | A searchable list of hotkeys appears |
| Window switcher | `Alt + Tab` | The radial menu appears quickly, a window can be selected, input and focus return afterwards |
| Window bubble | `Super` + drag a window onto the bubble, click it, then click outside | The window is tucked away, opens beside the bubble, and is tucked away again |
| Workspace | `Super + 1…9` | Switches to the right workspace |
| Close window | `Super + W` (`Super + Shift + W` to kill) | Closes a test window |
| Notifications | `notify-send -i dialog-information 'Vietnamese test: tiếng Việt' 'Notification after restore'` | Appears on Dynamic Island with all diacritics |
| Volume/brightness | Volume up/down/mute keys, brightness keys | The device really changes; the island OSD updates |
| Input method | Press left Shift, then type Vietnamese | Works in GTK and Qt applications |
| Clipboard | Copy some text, then `Super + V` | The history appears and can be pasted back |
| Screenshot | `Print` / `Super + Print` | Flameshot opens; images are saved to `~/images/Screenshots` |
| Screen lock | `Super + P`, then choose lock | The screen locks and unlocks with your password |

The bspwm configuration creates 9 workspaces and sxhkd only binds Super + 1-9. To use a tenth workspace you have to change the workspace configuration, sxhkd and the documentation.

### 8.3 Run the tests in the repo

Run them with system Python; no extra test framework is needed:

```bash
cd "$HOME/dotfiles"
/usr/bin/python -B -m unittest discover -s tests -p 'test_*.py' -v
```

The test suite uses fake data and processes for lifecycle and logic. It needs to create Unix sockets in a temporary directory, so a sandboxed environment may block it. It complements the desktop checks; it does not replace testing fonts, drivers, devices and hotkeys on the real machine.

<a id="su-co"></a>

## 9. Troubleshooting

### 9.1 Find the right log

The Polybar log exists only if you have enabled Polybar.

```bash
polybar_runtime="${XDG_RUNTIME_DIR:-/tmp}/polybar-island"
if test -z "${XDG_RUNTIME_DIR:-}"; then
  polybar_runtime="/tmp/polybar-island-$(id -u)"
fi
radial_runtime="${XDG_RUNTIME_DIR:-/tmp/radial-menu-$(id -u)}"
tail -n 80 "$polybar_runtime/polybar.log"
tail -n 80 "$radial_runtime/radial-menu.log"
tail -n 80 "$radial_runtime/radial-menu-daemon.stderr.log"
```

A missing log usually means the component has not run yet or is using a different runtime directory. Do not copy PIDs or sockets from an old session. Polybar stores the PID together with the process start time; editing the PID file by hand does not fix a daemon.

### 9.2 Quick reference

| Symptom | Check | Fix |
| --- | --- | --- |
| Stow reports a conflict | The path in the `stow -n -v` output, `ls -ld`, `readlink -f` | Back up exactly the conflicting file or parent symlink, then dry-run again; do not use `--adopt` |
| A hotkey does nothing | `pgrep -a -x sxhkd`; the command path in sxhkdrc | Start sxhkd if it is not running, check the script permissions and reload sxhkd |
| Polybar is not visible | `pgrep -a -x polybar`; `bspwmrc` | Disabled by default, including the Ctrl + B binding; uncomment both, or run `launch.sh` and check the log |
| Polybar module errors | The log in `polybar-island/polybar.log` | Check the interface, battery, dependencies and script paths; use `launch.sh` after fixing |
| Icons show as boxes or in another font | `fc-match` for the fonts in section 7 | Install the right Nerd Fonts, run `fc-cache -f`, reload the component |
| No blur or animation | `pacman -Q picom-ftlabs-git`; diagnostics; the compositor process | Use the right fork, the right config path and a single compositor; do not mix fork and official syntax |
| Rofi is missing its image | `test -r` on both `.jpeg` files; search for `/home/quangnhathung` in the themes | Restore the images and fix the absolute paths for the new home directory |
| Radial menu does not open | `radial-menu --check`, the two radial logs | Add GTK4/Cairo/GObject; use `/usr/bin/python`, X11 and the Picom rules from the repo |
| Alt + Tab leaks into the application underneath | The `alt + ~Tab` binding and the `;` before the command | Keep both characters so sxhkd can hand over the keyboard grab |
| Cannot type Vietnamese | `fcitx5-diagnose`, `printenv`, configtool | Confirm the GTK/Qt modules, session environment and Unikey; log in again |
| No sound or microphone state | `wpctl status`, `pactl info`, user units | Check PipeWire/WirePlumber and the default sink/source; do not run audio daemons as root |
| No sound wave on the island | `command -v parec pactl`; `playerctl -p kew status` | Install `libpulse` and make sure `kew` is playing |
| Brightness fails | `brightnessctl --list`; `DEVICE` in the script | Set the correct backlight and device permissions; do not apply the old laptop's device to another machine |
| Wallpaper fails with division by zero | Number of files in `~/images/Wallpapers` | Add images before calling next/prev/random |
| Screenshot tool does not open | The AppImage file and its executable bit; `--version` | Restore the right file, check FUSE if there is an error, or update every call to the pacman binary |
| Clipboard does not appear | `pgrep -af greenclip`; `command -v greenclip` | Install `rofi-greenclip`, run one daemon, check the theme and binding |
| Tmux reports missing TPM | `test -x ~/.tmux/plugins/tpm/tpm` | Clone TPM first, then install the plugins with Ctrl + A, Shift + I |
| Bash reports `pyenv: command not found` | The init line in `.bashrc` | Add the guard from section 5 or remove the init line for now |
| mpv shows a black screen or decode errors | Try the file with `mpv --hwdec=no` | Adjust VAAPI/NVDEC/X11 EGL for the new machine's driver |

### 9.3 Check notifications

```bash
busctl --user status org.freedesktop.Notifications
pgrep -a -u "$(id -u)" -x dunst
notify-send -u normal 'Notification test' 'Vietnamese text: tiếng Việt'
```

The service should belong to Dynamic Island and `pgrep` should find no `dunst`. If another server owns `org.freedesktop.Notifications`, resolve that first: stop it and, for Dunst, run `systemctl --user mask dunst.service`. The island queues behind the other server and takes over when it exits.

### 9.4 Losing control of the desktop

If the desktop stops accepting input, switch to a TTY with Ctrl + Alt + F3, log in as the same user and check the configuration files and logs. You can remove the symlinks of the component you just changed and restore the backup as in section 10. Then switch back, or start a new X11 session the way the machine normally logs in. Do not use `pkill bspwm` as an ordinary reload command, because it terminates the current window manager.

<a id="hoan-tac"></a>

## 10. Updating and rolling back

### 10.1 Updating the configuration later

```bash
repo_root="$HOME/dotfiles"
git -C "$repo_root" status --short
git -C "$repo_root" diff
```

Save your own changes before pulling: commit the selected configuration files or back up the checkout as in section 1. If you use stash, consider untracked files too; a stash that only lives on a drive about to be wiped is not an independent backup. Once the working tree has been dealt with:

```bash
git -C "$repo_root" pull --ff-only
```

Read the diff and check for new dependencies and paths. Declare the package list and filters from section 6 again, then restow:

```bash
stow -n -v -R -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"
stow -v -R -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"
```

Add `bash` only if you actually deployed that package. Reload the affected components using the table in section 7; you do not need to restart all of bspwm for every theme change.

### 10.2 Remove the links and restore the old configuration

First save your current changes in the repo and close the related applications. Declare the same `repo_root`, package list and `stow_options` as during deployment. Preview the unlinking:

```bash
stow -n -v -D -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"
```

If these are the targets you want removed, run it again without `-n`:

```bash
stow -v -D -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"
# Only if you stowed Bash earlier
stow -v -D -d "$repo_root" -t "$HOME" "${stow_options[@]}" bash
```

Stow removes the links belonging to the packages and may clean up empty directories it created; the configuration sources stay in the repo. Real files newly created by applications need to be reviewed separately; do not delete whole configuration directories.

Restore from the `config_backup` path noted in section 6. For example, for Dunst, copy back only if the target no longer exists:

```bash
read -r -p 'Path to the configuration backup directory of this deployment: ' config_backup
restore_target="$HOME/.config/dunst/dunstrc"
if [[ ! -e "$restore_target" && ! -L "$restore_target" ]]; then
  mkdir -p "$(dirname -- "$restore_target")"
  cp -a -- "$config_backup/.config/dunst/dunstrc" "$restore_target"
else
  printf 'Target still exists; check it before restoring: %s\n' "$restore_target" >&2
fi
```

Repeat for each file you backed up. If the backup copy is a symlink to an old checkout, make sure that checkout still exists. Log in again after restoring desktop components. Packages installed with pacman or from the AUR are not removed by unstowing.

<a id="checklist"></a>

## 11. Short checklist

**Before reinstalling**

- [ ] A repo backup including unpushed changes exists outside the drive/partition to be wiped.
- [ ] Package lists and versions are saved for reference.
- [ ] You have the wallpaper/Rofi images, the AppImage, personal data and the keys you need to keep.
- [ ] You have tried reading the backup from the independent storage.

**Deployment**

- [ ] The machine has a working X11/bspwm session, a user account with sudo and network access.
- [ ] The official packages, Picom fork, Greenclip, fonts and GTK4/Cairo are installed.
- [ ] The repo is in a stable location at `~/dotfiles`; the Git status has been checked.
- [ ] Background images exist; home, Wi-Fi, battery, backlight and profiles match the new machine.
- [ ] Conflicts are backed up, the Stow dry run is clean and the right filters are used.
- [ ] Links and executable bits are correct; Bash is deployed only after review.
- [ ] The Fcitx5 environment, audio user services and TPM are set up.
- [ ] You have logged in again and run the feature checks in section 8.
- [ ] Machine-specific changes are saved and the backup is updated.

After a successful deployment, note the deployment date, repo commit, kernel/driver and the hardware values you changed in your personal notes. This is the information you will most need so that the next restore starts from a configuration that is known to work.
