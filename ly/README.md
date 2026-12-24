# Ly login animations

Black-and-white `.dur` backgrounds for [Ly](https://codeberg.org/fairyglade/ly), sized 240×67
(1920×1080 with an 8×16 console font).

| File               | Scene                                                       |
| ------------------ | ----------------------------------------------------------- |
| `dur/arch.dur`     | Falling characters build the Arch logo, then it falls apart |
| `dur/xmas.dur`     | Snow, twinkling Christmas trees, snow drifts                |
| `dur/stars.dur`    | Stars flying out from the centre                            |
| `dur/city.dur`     | Night city, blinking windows, rain                          |
| `dur/aquarium.dur` | Fish, seaweed, bubbles                                      |

Ly reads `/etc`, so this folder is not stowed. Run from the repo root:

```bash
#chạy 1 lần
sudo install -Dm644 -t /etc/ly/dur ly/dur/*.dur
sudo cp /etc/ly/config.ini /etc/ly/config.ini.bak

sudo sed -i -e 's/^animation = .*/animation = dur_file/' \
  -e 's|^dur_file_path = .*|dur_file_path = /etc/ly/dur/arch.dur|' \
  -e 's/^full_color = .*/full_color = true/' /etc/ly/config.ini
```

Change `city.dur` to pick another scene; it applies at the next boot.

`python3 ly/gen_dur.py --play city` previews in a terminal of at least 240×67 (or pass
`--size COLS ROWS`). `python3 ly/gen_dur.py` regenerates the files.
