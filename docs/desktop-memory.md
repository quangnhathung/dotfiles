# Desktop overlay memory check

The four GTK daemons still start at login. Their shortcuts and IPC commands are unchanged.
The results below compare `1f2062e` with the memory changes on the same Arch Linux machine.
PSS (proportional set size) divides the cost of shared pages among the processes using them.
All totals cover the four daemon processes. They exclude X11, the compositor, helper
commands and GPU memory outside the processes.

## Native X11, hidden at startup

Both sets ran together with separate session buses, cache and state directories.
A stub for `bspc` returned no windows, so the test could not move or hide any
work windows. These are single snapshots about ten seconds after launch.

| Daemon | Before, MiB PSS | After, MiB PSS | Change, MiB |
| --- | ---: | ---: | ---: |
| Window Bubble | 38.73 | 38.80 | +0.07 |
| Wheel Launcher | 39.91 | 38.98 | −0.93 |
| Dynamic Island | 52.20 | 31.25 | −20.95 |
| Radial Menu | 55.46 | 33.35 | −22.11 |
| **Total** | **186.30** | **142.38** | **−43.92** |

The measured reduction was **23.6%**. Dynamic Island and Radial Menu account
for most of it. Both now default to Cairo. Larger displays and other graphics
drivers can change CPU costs. Set `GSK_RENDERER` explicitly to override the default.

Window Bubble showed no meaningful idle improvement. It now drops titles and
icons after their last use. Reopening a released app may require another icon lookup.
Wheel Launcher decodes nearby icons first. Scrolling past the 48 cached icons can
require decoding them again.

## Paired 15-minute session

The two versions ran concurrently on separate Xvfb displays with bspwm,
sxhkd, picom (XRender), GTK 4.24 and four test windows during interaction.
Xvfb had no hardware acceleration. The baseline renderer used much more
memory here than on the native display. Compare rows within each environment.

Linux process memory was sampled every half second after the initial state files
and sockets appeared, then every five seconds after the first ten seconds.
Each row reports the median of the summed PSS samples. CPU is the average
percentage of one logical core over the samples in that row.

| Time since launch | Before, MiB | After, MiB | Before CPU | After CPU |
| --- | ---: | ---: | ---: | ---: |
| Hidden, 30–300 s | 284.14 | 146.22 | 0.15% | 0.14% |
| Preview and repeated use, 300–600 s | 494.84 | 183.50 | 31.43% | 13.99% |
| Hidden after use, 610–670 s | 505.54 | 183.17 | 0.13% | 0.13% |
| Final minute, 840–900 s | 511.74 | 186.38 | 0.16% | 0.16% |

Private memory (USS) for the optimized daemons stayed between 172.58 and
172.59 MiB from second 610 through the end. PSS also reflects changes in
the number of other processes sharing the same pages.

The after-use footprint includes warmed GTK resources. Peak **sampled** PSS
during interaction was 508.54 MiB before and 185.87 MiB after. Window Bubble
used slightly more CPU during this window (2.16% to 2.45% of one core).
A short run cannot rule out slow memory leaks.

### First visible change

After the shortcut preview, each version completed 100 cycles per daemon.
These timings include the command or input event and the first detected change
in a sampled screen region. The 95th percentile is the 95th fastest of 100
measurements. This measures visible response, not animation completion or FPS.
Window motion itself can affect the bubble measurement.

| Interaction | Median before → after, ms | 95th percentile before → after, ms |
| --- | ---: | ---: |
| Window Bubble, start Super-drag | 22.38 → 21.90 | 24.41 → 24.02 |
| Wheel Launcher, toggle via GApplication | 56.57 → 55.45 | 72.45 → 71.05 |
| Dynamic Island, show via socket | 17.81 → 16.37 | 23.69 → 22.59 |
| Radial Menu, show via socket | 40.85 → 39.20 | 50.80 → 47.19 |

All four 95th percentiles stayed within the baseline tolerance of 5 ms or
10%, whichever was larger. Small differences can reflect scheduling noise.

## Functional checks

- Used Super+i, Super+Space and Alt+Tab through sxhkd. Dragged windows into
  the bubble and released them with the middle button. Sent a desktop notification.
- Tested external window closure, saved bubble recovery, keyboard focus after
  cancellation, page changes and selecting a window on another desktop.
- Checked Wheel Launcher search without Vietnamese accents, an empty result,
  rapid scrolling, desktop entry changes, and launching a harmless test command.
  Checked both icon caches just below, at and above their limits and filled the
  Radial Menu text cache with 220 window entries.
- Checked Dynamic Island notifications, Do Not Disturb, timers, tray capacity,
  temporary image cleanup and a silent 320×180 recording on the test display.
  A separate test found that the unmanaged region picker could miss Escape.
  After giving it focus, both Escape and right-click cancelled selection and
  keyboard focus returned. This picker-only fix was tested separately from the
  timed run. No live camera or microphone capture was used.

## Repeat the checks

Run the suite with the system Python and access to local Unix sockets.

```sh
/usr/bin/python -B -m unittest discover -s tests
./install.sh --dry-run --skip-packages --no-system
```

For a local comparison, take a fresh login for each revision with the same
monitor, renderer settings and applications. Start the following command
once all four daemons are running. Leave them hidden for five minutes, use the
same shortcuts for five minutes and leave them hidden for another five.

```sh
/usr/bin/python -B tests/benchmark_desktop.py --samples 181 --interval 5 > desktop.csv
```

Check for one PID per daemon. The sampler follows the initial processes and
stops if one disappears. Use the sum of `pss_mib` at each timestamp. The first
CPU field for each process is empty until a second reading is available.
The sampler only reads process data. The automated UI timing above used a
separate, disposable X11 session.
