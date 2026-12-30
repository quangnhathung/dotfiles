# Arch Linux Dotfiles

> Personal Arch Linux dotfiles built on **bspwm**, a **Dynamic Island (GTK4/X11)** and **Catppuccin Mocha** -- lean, modern and fully keyboard-driven.

<p align="center">
  <img src="https://img.shields.io/badge/OS-Arch_Linux-1793D1?style=flat-square&logo=arch-linux&logoColor=white" alt="Arch Linux"/>
  <img src="https://img.shields.io/badge/WM-bspwm-89B4FA?style=flat-square&logoColor=white" alt="bspwm"/>
  <img src="https://img.shields.io/badge/Notch-Dynamic_Island_GTK4-0B0B10?style=flat-square" alt="Dynamic Island"/>
  <img src="https://img.shields.io/badge/Launcher-Rofi-A6E3A1?style=flat-square" alt="Rofi"/>
  <img src="https://img.shields.io/badge/Terminal-Alacritty-F9E2AF?style=flat-square" alt="Alacritty"/>
  <img src="https://img.shields.io/badge/Theme-Catppuccin_Mocha-89B4FA?style=flat-square" alt="Catppuccin Mocha"/>
  <img src="https://img.shields.io/github/license/quangnhathung/dotfiles?style=flat-square" alt="License"/>
</p>

---

## Quick Start

On a fresh Arch install with networking and a sudo user (`sudo pacman -S git` first):

```bash
git clone https://github.com/quangnhathung/dotfiles ~/dotfiles && ~/dotfiles/install.sh -y --backup --with-bash
```

Then reboot and pick the **bspwm** session. Add `--dry-run` to preview. Private aliases go in `~/.bashrc.local`.

---

## Overview

This is my personal **Arch Linux** setup, built around the **bspwm** window manager with a consistent **Catppuccin Mocha** look. The whole system is tuned to be fast, light and controlled entirely from the keyboard.

Main components:

| Component               | Description                                                                                                                                          |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| **bspwm**               | Light, fast tiling window manager                                                                                                                    |
| **sxhkd**               | Hotkey daemon                                                                                                                                        |
| **Dynamic Island**      | Black GTK4/X11 notch (`#0B0B10`) on the top edge: spring expand on hover, notification server, screen recording, webcam capture, `kew` music control |
| **Half-wheel Launcher** | GTK4 application launcher on the right edge (`Super + Space`)                                                                                        |
| **Radial Menu**         | GTK4/X11 circular window switcher (`Alt + Tab`)                                                                                                      |
| **Window Exposé**       | Fullscreen window previews, search and drag-and-drop between workspaces and Window Bubble (`Super + O`) |
| **Window Bubble**       | GTK4/X11 chat-head bubble that keeps running windows at hand on every workspace (`Super` + drag a window into it)                             |
| **Kew + kew-ui**        | Music player running in the background in `tmux`, with a floating track picker (`Super + M`)                                                         |
| **Rofi**                | Secondary app launcher, shortcut list, recording and timer menus, clipboard, power menu                                                              |
| **Alacritty**           | GPU-accelerated terminal emulator                                                                                                                    |
| **Picom**               | Compositor (`picom-ftlabs-git`, blur and zoom animations)                                                                                            |
| **i3lock + xss-lock**   | Screen lock, including before suspend                                                                                                                |
| **udiskie**             | USB auto-mounting                                                                                                                                    |
| **Dunst**               | Notification daemon, **currently disabled** (the Dynamic Island serves notifications)                                                                |
| **Fastfetch**           | System information                                                                                                                                   |
| **btop**                | Resource monitor                                                                                                                                     |
| **mpv**                 | Media player and webcam preview                                                                                                                      |
| **tmux**                | Terminal multiplexer                                                                                                                                 |
| **Polybar**             | The configuration is available but **disabled by default** in `bspwmrc`/`sxhkdrc`                                                                      |

---

## Screenshots

### Desktop

<img src="docs/images/desktop.jpg" width="100%" alt="Desktop with the Dynamic Island"/>

| Half-wheel Launcher (`Super + Space`)                                        | Radial Window Switcher (`Alt + Tab`)                                          |
| ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| <img src="docs/images/launcher.jpg" width="100%" alt="Half-wheel Launcher"/> | <img src="docs/images/radial.jpg" width="100%" alt="Radial Window Switcher"/> |

| Expanded Dynamic Island (music, file tray, Bubble switch)                                                                              | Terminal (Alacritty + Fastfetch)                                                 |
| ------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------- |
| <img src="docs/images/island-expanded.jpg" width="100%" alt="Expanded Dynamic Island with the music row and file tray"/> | <img src="docs/images/terminal.jpg" width="100%" alt="Alacritty and Fastfetch"/> |

### Window Exposé

[Watch the 19-second demo](docs/images/expose/demo.mp4) · [Controls and test notes](docs/window-expose.md)

<img src="docs/images/expose/overview.jpg" width="100%" alt="Exposé showing workspace previews and four test windows including two in Void"/>

### Window bubble

| Hover: scroll through the kept windows | Click: the window opens beside the bubble |
| --- | --- |
| <img src="docs/images/bubble-column.jpg" width="100%" alt="Window bubble opened into a column of app icons"/> | <img src="docs/images/bubble-open.jpg" width="100%" alt="A kept terminal opened beside the bubble"/> |

### Dynamic Island states

The island's rim glows and breathes while something is going on: green when recording, yellow while a notification is showing (3 s, urgent ones 8 s), blue while a timer runs, purple while music plays (one colour at a time, in that priority; the top edge stays uncoloured). Switching between the normal top row and a notification or volume popup cross-fades.

| Sound wave + held file count                                                                | Volume / brightness                                                   |
| ------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| <img src="docs/images/island-music.jpg" width="100%" alt="Sound wave and file tray count"/> | <img src="docs/images/island-osd.jpg" width="100%" alt="Volume OSD"/> |

| Timer                                                                        | Notification                                                                             |
| ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| <img src="docs/images/island-timer.jpg" width="100%" alt="Timer countdown"/> | <img src="docs/images/island-notify.jpg" width="100%" alt="Notification on the island"/> |

### The island cat

<img src="docs/images/cat.png" width="100%" alt="Poses of the pixel cat"/>

### Rofi menus

| Launcher (`Super + Shift + Space`)                             | Shortcut list (`Super + /`)                                             |
| -------------------------------------------------------------- | ----------------------------------------------------------------------- |
| <img src="docs/images/rofi.jpg" width="100%" alt="Rofi drun"/> | <img src="docs/images/keys-help.jpg" width="100%" alt="Shortcut list"/> |

| Screen recording                                                                  | Timer                                                                 |
| --------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| <img src="docs/images/menu-record.jpg" width="100%" alt="Screen recording menu"/> | <img src="docs/images/menu-timer.jpg" width="100%" alt="Timer menu"/> |

---

## Highlights

- **GTK4/X11 Dynamic Island (`Super + I`)** -- A pure black notch (`#0B0B10`) flush with the top edge (`y = 0`), `600×42` when collapsed, expanding on hover with a VSync-driven spring to `750×148` (`750×196` with `kew`, plus 48px while the file tray holds items). Shows the user, workspace context with the VS Code file or Chrome app (Zalo, YouTube...), Wi-Fi, volume (scroll to change), battery, RAM/swap, and badges that appear only when active (`Rec`, `Mic`, `Cam`, `Kew`).
- **OSD, alerts and timer** -- Volume and brightness keys show a level bar on the island for 1.5 seconds (`notify-send` is the fallback); the island pops up when the charger is plugged or unplugged and at 20% / 10% battery; notifications from all applications appear on the island (it replaces dunst as the notification server; click to open), with a do-not-disturb button; timer / Pomodoro (`dynamic-island-toggle --timer 25`, `--timer 0` to cancel).
- **Multi-mode screen recording (`Super + R`)** -- Rofi menus pick the area (full screen / drag a region / select a window) and the audio source (none / system / mic / both); output is H.264/AAC MP4 in `~/Videos/`.
- **Quick webcam capture** -- Toggle a low-latency `mpv` view of `/dev/video0` from the Dynamic Island (its PID is tracked separately; press `s` to save a snapshot to `~/Pictures/`).
- **Kew in the background via `tmux` (`Super + M`)** -- Starts paused at login; `Super + M` opens a floating track picker, and music keeps playing after you close it; playback is also controlled from the third row of the Dynamic Island.
- **Island cat** (`island_cat.py`) -- Sleeps when idle, runs when CPU load reaches 50%, sways while `kew` plays, holds a camera during screen recording, lies hungry at 20% battery or less and eats when you plug in, wears a nightcap after 23:00. Drop a file on the island and the cat carries it to the tray; drop it on the cat and it "eats" it (the file is not touched), with a treat by type: images are fish, PDFs/ebooks are books, archives are boxes. While you type it jumps with each key, sprints when you type fast, and yawns when you stop after a long stretch (typing is read from the X idle timer, no key logging). Left-click to pet, right-click to feed, scroll to scratch its belly, click too fast and it runs away; its eyes follow a nearby pointer. When idle it grooms, stretches, chases butterflies and strolls along the top edge. Care for it and it grows fonder, neglect it and it sulks. After 50 minutes of continuous work it reminds you to take a break; while a timer runs it sleeps, and it wakes you when time is up.
- **Sound wave and file tray** -- While `kew` is playing, the collapsed island shows a real sound wave of `kew`'s own audio (`parec`). Drag files, links, text or images onto the island to hold them temporarily (up to 5; only the path is kept for files and only the link for web content; cleared at logout). Expand the island to drag them elsewhere, or press `✕` to remove one.
- **Half-wheel Launcher (`Super + Space`)** -- A half wheel of applications on the right edge: type to search (accent-insensitive), scroll or use `↑/↓` to rotate, `Enter`/click to open, `Esc` to close. The classic Rofi launcher moved to `Super + Shift + Space`.
- **Radial Window Switcher (`Alt + Tab`)** -- Switch between windows on all workspaces with a circular GTK4/X11 menu.
- **Window bubble** (`window-bubble`) -- An Android-style chat head that keeps any number of running windows at hand on every workspace. `Super` + drag a window into the bubble to tuck it away, click the bubble to open it.
- **Catppuccin Mocha throughout** -- Matching colors across the terminal, bspwm, tmux, Rofi and dunst.
- **Keyboard-driven** -- Window management, volume/brightness, clipboard (`Super + V`) and power menu (`Super + P`) all have hotkeys.
- **Vietnamese input method** -- Fcitx5 + Unikey, toggled with Shift.

> Some on-screen text, such as the radial menu hints, is in Vietnamese.

---

## Directory Layout

```
.
+-- alacritty/          # Terminal emulator (GPU-accelerated)
+-- bash/               # Bash shell configuration (.bashrc)
+-- bspwm/              # Window manager (tiling, light, fast)
+-- btop/               # System monitor
+-- dunst/              # Notification daemon (currently disabled)
+-- fastfetch/          # System info tool
+-- fcitx5/             # Vietnamese input method
+-- kew/                # Terminal music player
+-- local/              # Desktop commands grouped by function, linked into ~/.local/bin
+-- mpv/                # Media player (video/audio/webcam)
+-- picom/              # Composite manager (animation, shadow, blur)
+-- polybar/            # Status bar (disabled by default)
+-- rofi/               # App launcher / record picker / window switcher / powermenu
+-- sxhkd/              # Hotkey daemon
+-- tmux/               # Terminal multiplexer
+-- tests/              # Python unit tests (dynamic-island, wheel-launcher, window-bubble, radial-menu, polybar)
+-- docs/               # Detailed deployment and recovery guide for a new Arch machine
+-- README.md
```

### Details

| Directory    | Contents                                                                                                                                                        |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `alacritty/` | Terminal config: 0.85 opacity, padding, Catppuccin Mocha palette                                                                                                |
| `bash/`      | `.bashrc` with aliases, NVM, PS1 colors                                                                                                                         |
| `bspwm/`     | `bspwmrc`: 9 workspaces, 3px gaps, 1px border, rules for `DynamicIsland`/`KewUI`, background service autostart                                                  |
| `btop/`      | btop config: truecolor, CPU/Mem/Net/Proc panels                                                                                                                 |
| `dunst/`     | Dunst (disabled): Mocha glass, top-right, 360px wide, 16px radius, Noto Sans 11                                                                                 |
| `fastfetch/` | System information display                                                                                                                                      |
| `fcitx5/`    | Unikey Vietnamese input, Shift/Ctrl+Shift triggers                                                                                                              |
| `kew/`       | Music player: `~/Musics` path, visualizer, notifications                                                                                                        |
| `local/`     | [Desktop tools, menus, controls, session scripts and shared Python modules](#local-commands) |
| `mpv/`       | mpv: vaapi hardware decoding, gpu-hq profile, Catppuccin OSD                                                                                                    |
| `picom/`     | Picom: glx backend, shadows, zoom animation, 13px corner radius, excludes `DynamicIsland`/`RadialMenu`/`WindowBubble`                                                          |
| `polybar/`   | Polybar: Mocha Glass island (config kept; autostart and hotkey disabled)                                                                                        |
| `rofi/`      | 4 configs: app launcher (`config.rasi`), powermenu, greenclip, chrome-menu                                                                                      |
| `sxhkd/`     | All hotkeys: `Super + I`, `Super + R`, `Super + M`, `Alt + Tab`, window movement, media keys                                                                    |
| `tmux/`      | tmux: `Ctrl + a` prefix, Catppuccin Mocha theme, resurrect, continuum                                                                                           |
| `tests/`     | Unit tests using Python's standard `unittest` (`/usr/bin/python -B -m unittest discover -s tests -v`)                                                           |

---

## Deployment Guide

See **[Deploying and restoring the dotfiles on Arch Linux](docs/ARCH_DOTFILES_SETUP.md)** to rebuild the setup after reinstalling. To automate it, run `./install.sh --dry-run`, then `./install.sh` (packages, directories, TPM and Stow; see [options](docs/ARCH_DOTFILES_SETUP.md#install-sh)).

The guide assumes a machine that already has Arch, networking, a sudo account and a working X11/bspwm session. The steps are:

1. Back up the repo, unpushed changes and data outside the repo.
2. Install the official and AUR dependencies required by the current configuration.
3. Prepare wallpapers, choose a Flameshot build and adjust home paths and hardware settings.
4. Do a GNU Stow dry run, back up conflicts, and create the links as a regular user.
5. Finish setting up Fcitx5, audio and TPM; log in again and check that everything works.

Use the [package list and filters](docs/ARCH_DOTFILES_SETUP.md#stow) when running Stow. A checkout may contain personal tools and caches. Git and Stow have separate ignore rules.

## Required Packages

The full list and commands are in the [dependency section](docs/ARCH_DOTFILES_SETUP.md#dependency). Points to remember:

| Component      | Package or requirement                                                                                     |
| -------------- | ---------------------------------------------------------------------------------------------------------- |
| Animation/blur | `picom-ftlabs-git` for the current config; install only one Picom variant                                  |
| Fonts          | `ttf-jetbrains-mono-nerd`, `ttf-nerd-fonts-symbols`, `noto-fonts`, `adwaita-fonts` from the official repos |
| Window Exposé  | Window Bubble, GTK4, X11, `libxcb` and Picom for previews across workspaces |
| Radial menu    | System Python, `python-gobject`, `python-cairo`, `gtk4`, X11 and window tools                              |
| Audio/Polybar  | PipeWire, `pipewire-pulse`, WirePlumber, `libpulse`                                                        |
| Input method   | `fcitx5-unikey`, GTK/Qt modules and login session environment variables                                    |
| Clipboard      | `rofi-greenclip` from the AUR                                                                              |
| Screen lock    | `i3lock`, `xss-lock` (locks before suspend)                                                                |
| USB            | `udiskie` (auto-mount, reported on the Dynamic Island)                                                     |
| Kew            | `kew` package from Extra                                                                                   |
| Screenshot     | `flameshot` package; `~/flameshot-13.3.AppImage` is used instead when present                              |
| Tmux           | Install TPM separately before installing plugins                                                           |

---

## Fonts

Main fonts used across the system:

- **JetBrainsMono Nerd Font** -- Main font for Rofi and the mpv OSD; icons for Polybar and Dunst (Alacritty sets no font and uses the system `monospace`)
  - Polybar: Noto Sans 10 (text), Nerd Font 12 (icons)
  - Rofi: size 12
  - Dunst: Noto Sans 11, Nerd Font fallback for icons
  - mpv OSD: size 30

Nerd Fonts patch standard fonts with icon glyphs (Material Design, FontAwesome, Devicons, Powerline...) so that icons render correctly in Polybar, Rofi and dunst.

> **Note:** Missing fonts show up as square boxes or missing characters. Install `ttf-jetbrains-mono-nerd` from the official repos along with the fonts in the [dependency guide](docs/ARCH_DOTFILES_SETUP.md#dependency).

---

## Color Palette

The system uses the **Catppuccin Mocha** palette; Dunst uses a frosted glass background with lavender accents.

### Catppuccin Mocha (Alacritty, Tmux, Rofi, Polybar, mpv)

| Color     | Hex                                                             | Description                          |
| --------- | --------------------------------------------------------------- | ------------------------------------ |
| `#1e1e2e` | ![#1e1e2e](https://via.placeholder.com/15/1e1e2e/000000?text=+) | Background (base)                    |
| `#cdd6f4` | ![#cdd6f4](https://via.placeholder.com/15/cdd6f4/000000?text=+) | Text                                 |
| `#89b4fa` | ![#89b4fa](https://via.placeholder.com/15/89b4fa/000000?text=+) | Main blue (accent)                   |
| `#f38ba8` | ![#f38ba8](https://via.placeholder.com/15/f38ba8/000000?text=+) | Red (urgent, power, error)           |
| `#a6e3a1` | ![#a6e3a1](https://via.placeholder.com/15/a6e3a1/000000?text=+) | Green (tmux active, success)         |
| `#f9e2af` | ![#f9e2af](https://via.placeholder.com/15/f9e2af/000000?text=+) | Yellow (tmux time)                   |
| `#f5c2e7` | ![#f5c2e7](https://via.placeholder.com/15/f5c2e7/000000?text=+) | Pink (magenta)                       |
| `#94e2d5` | ![#94e2d5](https://via.placeholder.com/15/94e2d5/000000?text=+) | Cyan                                 |
| `#bac2de` | ![#bac2de](https://via.placeholder.com/15/bac2de/000000?text=+) | Off-white                            |
| `#45475a` | ![#45475a](https://via.placeholder.com/15/45475a/000000?text=+) | Gray (black normal, border inactive) |
| `#585b70` | ![#585b70](https://via.placeholder.com/15/585b70/000000?text=+) | Light gray (bright black)            |
| `#6c7086` | ![#6c7086](https://via.placeholder.com/15/6c7086/000000?text=+) | Light gray (overlay, muted)          |
| `#11111b` | ![#11111b](https://via.placeholder.com/15/11111b/000000?text=+) | Darkest background (crust)           |
| `#121212` | ![#121212](https://via.placeholder.com/15/121212/000000?text=+) | Alacritty background                 |

### Bspwm Borders

| State   | Hex       | Description              |
| ------- | --------- | ------------------------ |
| Focused | `#89B4FA` | Selected window          |
| Normal  | `#45475A` | Unselected window        |
| Urgent  | `#F38BA8` | Window needing attention |

### Dunst (Mocha Glass)

Dunst is currently disabled; these settings apply only if you re-enable it (see `bspwmrc`).

| Urgency  | Background  | Text      | Frame     |
| -------- | ----------- | --------- | --------- |
| Low      | `#1E1E2ED9` | `#CDD6F4` | `#45475A` |
| Normal   | `#1E1E2ED9` | `#CDD6F4` | `#585B70` |
| Critical | `#1E1E2ED9` | `#CDD6F4` | `#F38BA8` |

Notifications sit 24px from the top and right edges, with a 1px border and 32–40px icons. The background is about 85% opaque; text and icons stay fully sharp. Volume and brightness use a 6px progress bar that closes after 2 seconds, is not kept in history and updates in place on repeated key presses.

Text font for Dunst/Polybar: `Noto Sans` (`noto-fonts` package); icons use Nerd Font.

### Picom

- Picom applies `dual_kawase` blur at strength 4 to Dunst, Polybar and Thunar. Dunst and Polybar draw their own rounded corners.
- Shadow opacity: 0.18
- Active window opacity: 1.0
- Inactive window opacity: 0.9
- Corner radius: 13px

### Memory use of the four GTK overlays

The four daemons still preload at login. They use Cairo by default and respect
an explicit `GSK_RENDERER`. The [local commands](#local-commands) share
`local/scripts/shared/gtk_render.py`. A running daemon picks up the new code
at its next start.

- **Window Bubble** drops a title when its window leaves and releases an icon when its last user leaves. Exposé loads on demand and keeps up to 32 MiB of scaled previews in the Bubble process.
- **Wheel Launcher** prepares up to 16 nearby icons while idle and keeps the 48 most recently used ones.
- **Dynamic Island** reuses one status worker and queues only the latest audio frame. Removing an unused image from the tray releases its temporary file. Images handed to another app stay available until session cleanup.
- **Radial Menu** keeps up to 64 icons and 128 text layouts. It draws the warmup offscreen without allocating a full-screen bitmap.

To monitor the running processes for five minutes, run this from the repo
as the desktop user. The command samples memory and CPU without opening any windows.

```bash
/usr/bin/python -B tests/benchmark_desktop.py --interval 5 --samples 61
```

Use the `pss_mib` column to compare totals across the same set of processes.
See the [measurement notes](docs/desktop-memory.md) for the test conditions and results.

---

## Keyboard Shortcuts

### Radial window switcher (GTK4 / X11)

Press **Alt + Tab** to toggle a list of windows from **all workspaces**, centered
on the focused monitor. Each window has its own slice with the application icon,
title and workspace; hover to see the lift effect and the full title below the ring.

The list is ordered by most recent use, with the current window last. The
previously used window is preselected. The menu stays open after you release the
keys; press **Alt + Tab** again to cancel and close without switching.
**Search:** just start typing. A search box above the ring filters windows by title, application and workspace (accent-insensitive, so `tep` finds `Tệp`; plain keys only, since the input method is not active while the menu holds the keyboard). **Backspace** deletes, **Escape** clears the text first and closes on the second press. With text in the box, digits are typed instead of selecting slices.
The pointer stays where it is and only overrides the selection once you move it.
Hover the center or outside the ring to deselect; **Escape** or right-click
cancels and restores focus.

The number of slices depends on the number of windows: at most **10 per page**.
**Scroll** or **PageUp/PageDown** changes page; **Tab / Shift+Tab / left / right**
cycles continuously across pages. Keys **1–9, 0** select items 1–10 on the current
page; **Enter** or left-click confirms.
The menu waits for Alt+Tab to be released before moving focus.

Choosing a window on another workspace switches to it; hidden windows are shown
again. The list is captured each time the menu opens and does not reorder while
you choose. If a window has since closed, the menu shows a short notice and
restores the original focus. With no windows the menu shows an empty state; with
one window it shows a single item.

[`radial-menu`](local/scripts/menus/radial-menu) uses `/usr/bin/python`, GTK4,
PyGObject, Cairo and the installed libX11. Stow exposes it as
`~/.local/bin/radial-menu`. Reload sxhkd after changing the bindings.

```bash
pkill -USR1 -x sxhkd
pkill -USR1 -x picom         # load the rules that keep the overlay from zooming/fading
radial-menu --check          # check libraries and window-switching tools
radial-menu --dry-run        # print window IDs and titles without switching
radial-menu                  # open from the command line, confirm with Enter/click
radial-menu-toggle --status   # check the background process
radial-menu-toggle --start    # preload GTK/fonts/icons without showing the menu
radial-menu-toggle --stop     # stop the background process
PYTHONDONTWRITEBYTECODE=1 /usr/bin/python -m unittest discover -s tests -v
```

The menu runs in the background and is preloaded by `bspwmrc`. GTK, the X11
window, icons and fonts are reused; the window list and titles are still read
fresh on every open. While hidden, the process waits on a Unix socket, holds no
input grab and runs no polling loop.
If the background process is not running or has exited, the client restarts it;
that invocation takes extra startup time. The icon cache refreshes itself when
the theme or applications change.

The `alt + ~Tab` binding calls the lightweight client
`radial-menu-toggle --sxhkd` synchronously (`;`) so focus moves to the overlay
before sxhkd gives up its keyboard grab.
Keep both symbols so that input is handed off safely and the key combination
does not reach the application underneath.

Only one overlay runs at a time. The menu releases its input grab when it closes
or hits an error; errors are written to stderr, sent as a notification and stored
in `$XDG_RUNTIME_DIR/radial-menu.log` (rotated at 64 KiB).
`radial-menu-toggle` toggles the menu; `radial-menu-toggle --stop` also stops the
background process. Background startup errors go to
`$XDG_RUNTIME_DIR/radial-menu-daemon.stderr.log`.

### Window Exposé (Super + O)

Press **Super + O** or run `window-expose` to see all windows. Scroll or use
**Left** and **Right** to bring a card to the center. Click a
workspace once to filter, then again to switch. Drag cards to any workspace
or to **Void**, which shows the windows kept in [Window Bubble](#window-bubble-mouse).
Click a Void card to open it beside the bubble. Drag it back to a workspace
to restore it there. Type to search, including Vietnamese without accents.

[Full controls, preview behavior and tests](docs/window-expose.md)

### Window bubble (mouse)

| Action | Result |
| --- | --- |
| `Super` + drag a window onto the bubble | The window leaves the workspace but keeps running (no limit; an empty bubble appears while you drag) |
| Click the bubble | Opens the window beside it; it follows you across workspaces |
| Click the bubble again, or outside the window | Tucks the window back |
| Hover (2 or more windows) | Opens a looping, 235px high column of app icons that fades towards both ends (Chrome web apps show their own icon): scroll to move one between the `> <` marks and see its title, click any icon to open it |
| Drag the bubble | Moves it; it snaps to the nearest side |
| Middle-click an icon, or drag an unselected one out of the column | Returns the window to the current workspace |

The **Bubble** switch on the third row of the Dynamic Island turns this on or off. While off, dragging shows no bubble; windows already kept stay reachable until you take them out, then the background process quits and frees its memory (about 50 MB). Switching it on starts it again.
Pull out the icon between the `> <` marks with a middle-click, since dragging it moves the bubble. The same goes when only one window is kept, as no column opens.

`window-bubble --release-all` returns every kept window; `--stop` does the same and quits. After a crash, `window-bubble --daemon &` picks the hidden windows up again. Browsers may slow down pages while tucked away.

### Windows (bspwm)

| Keys                                             | Action                                                                               |
| ------------------------------------------------ | ------------------------------------------------------------------------------------ |
| `Super + Enter`                                  | Open terminal (Alacritty)                                                            |
| `Super + Space`                                  | Toggle the half-wheel launcher                                                       |
| `Super + Left/Middle/Right drag`                 | Mouse: move or swap a window / resize by side (changes the split) / resize by corner |
| `Super + Shift + Space`                          | Toggle the Rofi app launcher                                                         |
| `Super + P`                                      | Power menu                                                                           |
| `Super + /`                                      | Shortcut list                                                                        |
| `Super + V`                                      | Clipboard history (Greenclip)                                                        |
| `Super + O`                                      | Toggle Window Exposé |
| `Super + I`                                      | Show/hide the Dynamic Island (hover to expand)                                       |
| `Super + R`                                      | Screen recording (Rofi menus for area and audio / stop)                              |
| `Super + M`                                      | Toggle the floating `kew` window (music keeps playing in tmux)                       |
| `Super + Shift + M`                              | Quit the background `kew`                                                            |
| `Alt + Tab`                                      | Radial window switcher                                                               |
| `Super + w`                                      | Close window                                                                         |
| `Super + Shift + w`                              | Kill window                                                                          |
| `Super + f`                                      | Fullscreen                                                                           |
| `Super + t`                                      | Tile                                                                                 |
| `Super + s`                                      | Float                                                                                |
| `Super + KP_Left/KP_Down/KP_Up/KP_Right`         | Focus in a direction (keypad)                                                        |
| `Super + Shift + KP_Left/KP_Down/KP_Up/KP_Right` | Swap windows in a direction (keypad)                                                 |
| `Super + Ctrl + l`                               | Lock node                                                                            |
| `Super + Ctrl + x`                               | Sticky node                                                                          |
| `Super + Ctrl + p`                               | Private node                                                                         |
| `Super + Grave`                                  | Focus the previous window                                                            |

### Workspaces

| Keys                  | Action                       |
| --------------------- | ---------------------------- |
| `Super + 1-9`         | Go to workspace 1-9          |
| `Super + Shift + 1-9` | Send window to workspace 1-9 |
| `Super + [/]`         | Previous/next workspace      |
| `Super + Tab`         | Last used workspace          |

### Resize & Preselect

| Keys                                 | Action                               |
| ------------------------------------ | ------------------------------------ |
| `Super + Alt + Left/Down/Up/Right`   | Grow the window                      |
| `Super + Ctrl + Left/Down/Up/Right`  | Shrink the window                    |
| `Super + Shift + Left/Down/Up/Right` | Preselect split direction            |
| `Super + Ctrl + 1-9`                 | Preselect ratio 0.1-0.9              |
| `Super + Ctrl + Space`               | Cancel preselection (current window) |
| `Super + Ctrl + Shift + Space`       | Cancel all preselections             |

### Media & Hardware

| Keys                    | Action                               |
| ----------------------- | ------------------------------------ |
| `Super + Prior`         | Previous wallpaper                   |
| `Super + Next`          | Next wallpaper                       |
| `Super + Shift + Next`  | Random wallpaper                     |
| `XF86MonBrightnessUp`   | Brightness up                        |
| `XF86MonBrightnessDown` | Brightness down                      |
| `XF86AudioRaiseVolume`  | Volume up                            |
| `XF86AudioLowerVolume`  | Volume down                          |
| `XF86AudioMute`         | Mute                                 |
| `XF86AudioMicMute`      | Mute microphone                      |
| `Super + Print`         | Flameshot GUI                        |
| `Print`                 | Select a region, save and copy       |
| `Shift + Print`         | Capture full screen, save and copy   |
| `Ctrl + Shift + Print`  | Capture full screen to the clipboard |

### Bspwm & Sxhkd

| Keys              | Action                                                             |
| ----------------- | ------------------------------------------------------------------ |
| `Super + Alt + q` | Quit bspwm                                                         |
| `Super + Alt + r` | Restart bspwm                                                      |
| `Super + Escape`  | Reload sxhkd config                                                |
| `Ctrl + b`        | _(Disabled)_ Toggle Polybar — uncomment in `sxhkdrc` to enable     |

### Tmux

| Keys                | Action                         |
| ------------------- | ------------------------------ |
| `Ctrl + a` (Prefix) | Prefix key (instead of Ctrl+b) |
| `Prefix + r`        | Reload tmux config             |

### mpv

| Keys         | Action            |
| ------------ | ----------------- |
| `WHEEL_UP`   | Volume +2         |
| `WHEEL_DOWN` | Volume -2         |
| `f`          | Fullscreen        |
| `q`          | Quit              |
| `Left/Right` | Rewind/Forward 5s |

### Undoing the deployment

Run `stow -D` with the same package list and filters, then restore each backed-up config. See the [rollback procedure](docs/ARCH_DOTFILES_SETUP.md#hoan-tac); keep the source checkout and application data while removing the links.

---

## Scripts

### Local commands

Edit the source under [`local/scripts/`](local/scripts/). The relative links in
[`local/.local/bin/`](local/.local/bin/) keep the same command names for bspwm,
sxhkd, Polybar and the shell. Only `~/.local/bin` needs to be on `PATH`.

| Source folder | Responsibility | Files |
| --- | --- | --- |
| [desktop](local/scripts/desktop/) | Desktop overlays and floating player | `dynamic-island`, `dynamic-island-toggle`, `island_cat.py`, `window-bubble`, `window-expose`, `window_expose.py`, `window_previews.py`, `kew-ui` |
| [menus](local/scripts/menus/) | Launchers, window switching and shortcut lookup | `wheel-launcher`, `radial-menu`, `radial-menu-toggle`, `chrome-picker.sh`, `keys-help` |
| [controls](local/scripts/controls/) | Brightness, sound, wallpaper and screenshots | `brightness.sh`, `volume.sh`, `wallpaper.sh`, `flameshot-run` |
| [session](local/scripts/session/) | Login, power menu and shutdown | `startup-cat`, `powermenu.sh`, `safe-shutdown`, `shutdown-countdown` |
| [shared](local/scripts/shared/) | Rendering and search helpers | `gtk_render.py`, `search_match.py` |

To add a command, make the source executable and create a relative link with
the same name in `local/.local/bin/`, pointing to `../../scripts/<group>/<name>`.
Commit both files. Python helpers stay in the source folders. Check the links
and the Stow deployment from the repo root with
`/usr/bin/python -B -m unittest discover -s tests -p test_local.py`.

### `~/.local/bin/wallpaper.sh`

Cycles wallpapers (next/prev/random) with `feh`.

- Image directory: `~/images/Wallpapers/`
- State: `~/.cache/wallpaper_index`

### `~/.local/bin/chrome-picker.sh`

Rofi menu that opens Chrome with one of 5 choices:

| Choice            | Profile     |
| ----------------- | ----------- |
| Main Account      | Default     |
| Work Account      | Profile 1   |
| Sub Account       | Profile 2   |
| Other account     | Profile 3   |
| Anonymous Account | --incognito |

### `~/.local/bin/volume.sh`

Controls volume through `wpctl` (WirePlumber).

- `volume.sh up` -- +5%
- `volume.sh down` -- -5%
- `volume.sh mute` -- Toggle mute
- Shows the level on the Dynamic Island; falls back to `notify-send`

### `~/.local/bin/brightness.sh`

Controls brightness through `brightnessctl`.

- `brightness.sh up` -- +5%
- `brightness.sh down` -- -5%
- Shows the level on the Dynamic Island; falls back to `notify-send`

### `~/.local/bin/safe-shutdown`

Closes every app so it can save its state, then powers off. The `󰐥` button on the expanded Dynamic Island runs it after a countdown in seconds (pick one or type 1-86400); press the button again to cancel.

- Asks Chrome, VS Code, Discord, Telegram and similar apps to quit, and closes every other window, including those in the window bubble
- Waits up to 20 seconds; if a window is still open (unsaved work) or `pacman` is running, it stops with a notification and the machine stays on
- `safe-shutdown --dry-run` lists what would be closed and changes nothing

### `~/.local/bin/powermenu.sh`

Rofi power menu (grid layout, 5 options).

| Option      | Action               |
| ----------- | -------------------- |
| Shut down   | `systemctl poweroff` |
| Reboot      | `systemctl reboot`   |
| Lock screen | `i3lock -c 11111b`   |
| Sleep       | `systemctl suspend`  |
| Log out     | `bspc quit`          |

### `~/.config/polybar/launch.sh`

Restarts the two bars `island` and `dot` that use this config, hides both by default, and limits each stop/IPC wait to 5 seconds. Bars using other configs are not stopped.

### `~/.config/polybar/peek.sh`

`Ctrl + b` (binding disabled by default) toggles the whole group. When shown, a dark orb appears at the middle of the top edge and stays. Left-clicking the orb calls `peek.sh expand`, which opens the bar for 120 seconds and then collapses it back to the orb. The `<` button at the right end of the bar calls `peek.sh collapse` to collapse immediately and cancels that opening's timer. Pressing Ctrl + B while the orb or bar is visible hides everything. If a bar has died, the next call restores it. Operations are serialized with `flock`; a double-click neither closes the bar nor restarts the timer, and an old timer does not affect a newer opening or a restarted bar.

The dot looks like a round lens about 25px wide with a 40 × 40px click area, a charcoal/dark gray rim, deep blue glass and small blue/rosewater reflections. The layers are vector glyphs from the installed Nerd Font. Colors can be changed in `format` of `[module/island-dot]` in `config.ini`; the order is rim, bevel, dark interior, glass, highlight, blue reflection, white reflection, blue glow below. Keep the font, offsets and bar size in sync when resizing the orb.

The bar reveals horizontally from the center in 1 second and collapses back in 1 second, with easing out. Text and icons keep their proportions and modules keep their positions. The 120-second timer starts once the bar is fully open. The `scripts/reveal.py` helper uses system Python, `libx11`, `libxext`, `xdotool` and X11 Shape; if they are unavailable, the script shows/hides instantly. Picom excludes Polybar from zoom/fade so effects do not stack. Durations are in `OPEN_SECONDS`/`CLOSE_SECONDS` in the helper. To turn the effect off, set `export POLYBAR_ANIMATION=0` in the session environment before running `peek.sh`; try it once with `POLYBAR_ANIMATION=0 ~/.config/polybar/peek.sh`.

State and logs live in `$XDG_RUNTIME_DIR/polybar-island/`; if the variable is unset, a private `/tmp/polybar-island-$UID/` with mode `0700` is used. `state` holds `hidden`, `dot` or `expanded`; `visible` only holds the timer token while expanded. `bar.pid` and `dot.pid` store the PID with the process start time to avoid reusing a stale PID. `polybar.log` rotates at about 64 KiB and keeps one `.1` copy. Runtime dependencies: Bash, `flock` (util-linux), `timeout` (coreutils), `polybar-msg`; `xdotool` helps raise the bar above other windows.

### `~/.config/polybar/scripts/gpu.sh`

Shows the Intel iGPU frequency and NVIDIA GPU usage; the NVIDIA query has a 1-second timeout. If a device is missing or fails, it shows the data still available instead of a fake percentage.

### `~/.config/polybar/scripts/mic.sh`

Appears while an application is recording. The module is hidden when there is no recording source or PulseAudio fails.

---

## Customization

### Changing colors

Edit each config file directly:

- **Alacritty:** `alacritty/.config/alacritty/alacritty.toml` -- palette colors
- **Polybar:** `polybar/.config/polybar/config.ini` -- foreground/background/primary colors
- **Rofi:** `rofi/.config/rofi/config.rasi` -- text/background/border colors
- **Dunst:** `dunst/.config/dunst/dunstrc` -- urgency colors
- **Tmux:** `tmux/.tmux.conf` -- status bar colors

### Changing fonts

- **Alacritty:** Add a `[font]` section to `alacritty.toml`
- **Polybar:** Change `font-N` in `config.ini`
- **Rofi:** Change `font` in `config.rasi`
- **Dunst:** Change `font` in `dunstrc`

### Changing wallpapers

Set `WALL_DIR` in [`wallpaper.sh`](local/scripts/controls/wallpaper.sh).

```bash
WALL_DIR="$HOME/images/Wallpapers"
```

The default wallpaper directory is `~/images/Wallpapers/`.

### Changing keybindings

Edit `sxhkd/.config/sxhkd/sxhkdrc`. Syntax:

```bash
# Key + modifiers
super + shift + space
    rofi -show drun -theme ~/.config/rofi/config.rasi
```

Reload with `Super + Escape` afterwards.

### Polybar theme

Edit `polybar/.config/polybar/modules/*.ini` to add or remove bar modules. Shared colors are in `[colors]` in `config.ini`. The Polybar background uses the `#AARRGGBB` format: `#D91E1E2E` (about 85% opaque), text `#CDD6F4`, lavender accent `#B4BEFE`.

The bar is 78% wide, 44px tall, 12px from the top edge, with 16px corners. The SSID is limited to 18 characters and the song title to 28 so they do not crowd the workspaces. Default devices match the current machine: Wi-Fi `wlan0`, battery `BAT1`, adapter `ACAD`.

Workspaces are shown as numbers 1–9; empty ones are hidden except the current one. The current workspace has a lavender background with a dark number; occupied workspaces use light text and urgent ones red-pink text. Numbers use a monospace font with 8px horizontal padding.

RAM and SWAP follow CPU, update every 2 seconds and show the amount used, switching between MiB and GiB. RAM is `MemTotal - MemAvailable` and swap is `SwapTotal - SwapFree` from `/proc/meminfo`; compare with `free -h`. RAM turns red-pink at 90% or more. Unused or unconfigured swap shows `0 MiB`. Both modules use [Polybar's internal/memory](https://github.com/polybar/polybar/wiki/Module:-memory), with no new script or dependency.

Test the lifecycle and module scripts without a real desktop:

```bash
python3 -B -m unittest discover -s tests -p test_polybar.py -v
```

Current layout:

```
[Left]  power | user | wifi | cpu | ram | swap | mic-status | kew
[Center] bspwm workspace numbers
[Right] gpu | pulseaudio | battery | date | collapse
```

### Rofi theme

Three Rofi files can be customized separately:

- `config.rasi` -- App launcher (drun mode)
- `powermenu.rasi` -- Power menu (grid)
- `chrome-menu.rasi` -- Chrome profile picker, shortcut list, and the Dynamic Island recording/timer menus

---

## Updating

Check and save your own changes before updating:

```bash
cd "$HOME/dotfiles"
git status --short
git diff
```

Once the working tree is handled, run `git pull --ff-only`, read the changes and restow following the [update guide](docs/ARCH_DOTFILES_SETUP.md#hoan-tac). Reload each component using the [reload table](docs/ARCH_DOTFILES_SETUP.md#hoan-tat). Reloading all of bspwm reruns autostart and may launch some daemons twice.

---

## Troubleshooting

See the [diagnostics table and log locations](docs/ARCH_DOTFILES_SETUP.md#su-co) for problems with Stow, Polybar, Picom, fonts/icons, the radial menu, Fcitx5, audio, brightness, screenshots and TPM.

First checks:

```bash
readlink -f "$HOME/.config/polybar/config.ini"
fc-match 'JetBrainsMono Nerd Font'
/usr/bin/python "$HOME/.local/bin/radial-menu" --check
pgrep -a -x polybar
pgrep -a -x picom
pgrep -a -x dunst           # no output is expected while dunst is disabled
```

Polybar is disabled by default. If you have re-enabled it, it is normal for it to run without showing: press **Ctrl + B** to bring up the dot, then click the dot to open the bar for 120 seconds before it collapses back. If wallpapers are missing, restore the images before calling the wallpaper script. If a Rofi image is missing, check the file and the absolute path in the theme.

---

## TODO

- [ ] Hyprland (Wayland) support
- [x] Automated installer (`install.sh`, see the [setup guide](docs/ARCH_DOTFILES_SETUP.md#install-sh))
- [ ] Nix / Home Manager package
- [ ] Theme switcher (Catppuccin flavors)
- [x] English documentation
- [ ] GIF demo
- [ ] GTK, icon and cursor config
- [ ] Zsh and oh-my-zsh config
- [ ] Neovim / IDE config
- [ ] Conky / Eww config
- [ ] Bundled wallpaper pack
- [ ] CI/CD config syntax checks

---

## Credits

Thanks to the Linux ricing community for the inspiration:

- **Catppuccin** -- A wonderful palette
- **bspwm Community** -- An efficient window manager
- **Polybar Community** -- A flexible status bar
- **Arch Linux Community** -- An operating system for enthusiasts

---

## License

Distributed under the MIT License.

```
MIT License

Copyright (c) 2026 Quang Nhat Hung

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
