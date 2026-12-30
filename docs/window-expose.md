# Window Exposé

Press **Super + O** or run `window-expose` to see the active workspace
on the focused monitor. Login starts the
existing Window Bubble service. After updating an older checkout, the
next login picks up the new action and hotkey.

[Watch the 17-second X11 demo](images/expose/demo.mp4)

![Five windows on workspace I](images/expose/overview.jpg)

## Move and select windows

The focused window opens in the center. Up to four previews fan out to
either side. Click or drag any visible card. With more than
five results, the bottom left shows the current position in the list.

| Control | Result |
| --- | --- |
| Hover over a workspace | Preview up to four of its windows below the workspace bar. |
| Click a workspace | Filter the carousel. The short line under a workspace marks the active desktop. |
| Click the same workspace again | Switch to it and close the overview, even when it is empty. |
| Click **Void** | Show windows held by Bubble, including the one open beside it. |
| Click a card | Focus it, switching workspaces if needed. A Void card opens beside Bubble and stays in Void. |
| Drag a card onto a workspace | Move it there and stay in the current view. A teal border marks the drop target. |
| Drag a card to **Void** | Keep it in Window Bubble, just like Super + drag on the desktop. |
| Drag from **Void** to a workspace | Return the window there with its stored geometry, layer and mode. |
| Type | Reveal the search field and filter by title, app, workspace name or number, or `void` / `bubble`. Try `ghi chu void` for a kept window named “Ghi chú”. |
| Wheel, horizontal scroll or Left / Right | Cycle in either direction. The last card wraps to the first. Enter opens the selected card. |
| Tab or Shift + Tab | Navigate the workspace bar. Enter selects a workspace. Down returns to the carousel. |
| Page Up / Page Down | Jump five windows when more than five match, otherwise move one window. |
| Esc | Cancel a drag, clear the search, then close, one step per press. |

| Filter a workspace | Drag to Void |
| --- | --- |
| ![Window on workspace III](images/expose/workspace.jpg) | ![The Void drop target lights up](images/expose/drop.jpg) |
| **View kept windows** | **Search by title and status** |
| ![Void view](images/expose/void.jpg) | ![Searching for ghi chu void](images/expose/search.jpg) |

![Opening a Void card beside Bubble](images/expose/open.jpg)

## What stays in memory

The `expose` action belongs to `io.dotfiles.WindowBubble`. It loads the
GTK4 view on demand. Bubble owns the slots, hidden flags, recovery file
and window operations. Even an open slot appears just once, in Void.
Turning Bubble off on Dynamic Island stops new drops into Void. Existing
slots remain accessible. The service exits when disabled, empty and idle.

Picom supplies XComposite backing pixmaps for visible windows. Exposé
captures a still image when opened. The service also captures the last
frame on unmap and releases its pixmap reference. It keeps up to 32 MiB
of scaled previews (at most 480 × 300 each) in memory. Closing a client
removes its image. After a restart, eviction or a missing compositor, a
card can show just its icon and title until the window becomes visible
again. While open, the overlay also caches tilted copies for the visible
side cards. Closing it releases those copies. The service writes no
preview files.

The background uses the root wallpaper with a soft blur and a gradient that dims the center by 45%.
To choose another image, export `WINDOW_EXPOSE_WALLPAPER` with its path
in the session environment before Bubble starts. An unreadable path falls
back to the root wallpaper, then to a solid dark background.

## Verification

The screenshots and video use sample GTK windows in an isolated bspwm
session. The test desktop used Xvfb and Picom with XRender. GLX could
not enable VSync on that virtual display. Physical GPU performance and
multiple physical monitors remain unmeasured.

Run the tests from the checkout with the system Python. The second command
requires `xorg-server-xvfb`, `xorg-xauth`, `dbus-run-session`, bspwm,
sxhkd and xdotool. It creates a temporary home, display and session bus.

```bash
/usr/bin/python -B -m unittest discover -s tests -v
/usr/bin/python -B tests/expose_x11.py
```

The X11 test drives the hotkey, scrolls between two windows, clicks and
drags the side card, checks the node in
bspwm and the slot reported by Bubble, kills the test daemon while a
client is hidden, and verifies recovery, search, open, release, the off
switch and client removal. Additional interactive checks covered 1, 5,
10, 30 and 50 windows, a client closing during a drag, title changes,
bspwm restart, Alt + Tab and Super + drag. The tested display sizes
ranged from 800 × 480 to 1920 × 1080.

## Review

### What this change does

Exposé adds a second view to Window Bubble. The service handles both
desktop drags and card drops, so one window has one owner. The review
covered a single user's desktop, including up to 50 windows.

Three issues found during testing were fixed and retested.

- GTK callbacks retained full-screen buffers after closing. The view now
  detaches its draw callback and releases the widgets and background.
- An external workspace switch could send typing to a window underneath
  the overview. The view now takes back focus after the bspwm event.
- An explicit node selector could return a window even on the wrong
  desktop. Transfers now check the desktop reported for the window
  before dropping the saved slot.

### Earlier grid measurements

These figures predate the carousel. A 100-cycle
run with six windows at 1600 × 900 measured 48 ms median from command to
a visible X window and 264.5 ms to close, including the exit animation.
Opening time excludes completion of the 300 ms transition. The process
kept 24 file descriptors. Proportional memory usage was 66.2 MiB after
cycle 1, 67.0 MiB after cycle 50 and 67.3 MiB after cycle 100. The
two-second idle sample recorded no CPU time.

For six windows on a virtual 60 Hz screen with XRender, the median
interval between draw callbacks in five trials corresponded to 56–60
frames per second at 1366 × 768 and 31–37 at 1920 × 1080. These measure
the application callbacks. They do not measure frames presented on a
physical display.
