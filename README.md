# Dotfiles Arch Linux - Quang Nhật Hưng

> Personal Arch Linux dotfiles được xây dựng trên **bspwm**, **Dynamic Island (GTK4/X11)**, **Catppuccin Mocha** -- tinh gọn, hiện đại, điều khiển hoàn toàn bằng bàn phím.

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

## Tổng Quan

Đây là bộ cấu hình cá nhân của tôi trên **Arch Linux**, được xây dựng xoay quanh trình quản lý cửa sổ **bspwm** với phong cách **Catppuccin Mocha** nhất quán. Toàn bộ hệ thống được tối ưu để vận hành nhanh, nhẹ, và điều khiển hoàn toàn bằng bàn phím.

Các thành phần chính:

| Thành phần         | Mô tả                                                                            |
| ------------------ | -------------------------------------------------------------------------------- |
| **bspwm**          | Window manager dạng tiling, nhẹ, nhanh                                           |
| **sxhkd**          | Trình lắng nghe phím tắt                                                         |
| **Dynamic Island** | Notch đen GTK4/X11 (`#0B0B10`) sát mép trên, hover mở rộng lò xo mượt, quay màn hình, Capture webcam, điều khiển nhạc `kew` |
| **Radial Menu**    | Trình chuyển cửa sổ vòng tròn GTK4/X11 (`Alt + Tab`)                             |
| **Kew + kew-ui**   | Phát nhạc chạy ngầm qua `tmux`, mở cửa sổ nổi chọn bài (`Super + M`)             |
| **Rofi**           | Trình khởi động ứng dụng, menu chọn chế độ quay màn hình, clipboard, powermenu   |
| **Alacritty**      | Trình giả lập terminal (GPU-accelerated)                                         |
| **Picom**          | Compositor (`picom-ftlabs-git`, blur & zoom animation)                           |
| **Dunst**          | Hệ thống thông báo & OSD                                                         |
| **Fastfetch**      | Hiển thị thông tin hệ thống                                                      |
| **btop**           | Trình giám sát tài nguyên                                                        |
| **mpv**            | Trình phát đa phương tiện & Capture webcam                                       |
| **tmux**           | Terminal multiplexer                                                             |
| **Polybar / Mac Dock** | Giữ nguyên cấu hình gốc nhưng **đang tạm tắt mặc định** trong `bspwmrc`/`sxhkdrc` |

---

## Ảnh Chụp

### Desktop

<img src="docs/images/desktop.jpg" width="100%" alt="Desktop với Dynamic Island"/>

| Half-wheel Launcher (`Super + Space`) | Radial Window Switcher (`Alt + Tab`) |
| --- | --- |
| <img src="docs/images/launcher.jpg" width="100%" alt="Half-wheel Launcher"/> | <img src="docs/images/radial.jpg" width="100%" alt="Radial Window Switcher"/> |

| Dynamic Island mở rộng (nhạc + khay file) | Terminal (Alacritty + Fastfetch) |
| --- | --- |
| <img src="docs/images/island-expanded.jpg" width="100%" alt="Dynamic Island mở rộng với hàng nhạc và khay file"/> | <img src="docs/images/terminal.jpg" width="100%" alt="Alacritty và Fastfetch"/> |

### Trạng thái trên Dynamic Island

| Sóng nhạc + số file đang giữ | Âm lượng / độ sáng |
| --- | --- |
| <img src="docs/images/island-music.jpg" width="100%" alt="Sóng nhạc và khay file"/> | <img src="docs/images/island-osd.jpg" width="100%" alt="OSD âm lượng"/> |

| Hẹn giờ | Thông báo |
| --- | --- |
| <img src="docs/images/island-timer.jpg" width="100%" alt="Đếm ngược hẹn giờ"/> | <img src="docs/images/island-notify.jpg" width="100%" alt="Thông báo trên island"/> |

### Mèo trên island

<img src="docs/images/cat.png" width="100%" alt="Các dáng của mèo pixel"/>

### Menu Rofi

| Launcher (`Super + Shift + Space`) | Bảng tra phím tắt (`Super + /`) |
| --- | --- |
| <img src="docs/images/rofi.jpg" width="100%" alt="Rofi drun"/> | <img src="docs/images/keys-help.jpg" width="100%" alt="Bảng tra phím tắt"/> |

| Quay màn hình | Hẹn giờ |
| --- | --- |
| <img src="docs/images/menu-record.jpg" width="100%" alt="Menu quay màn hình"/> | <img src="docs/images/menu-timer.jpg" width="100%" alt="Menu hẹn giờ"/> |

---

## Tính Năng Nổi Bật

- **Dynamic Island GTK4/X11 (`Super + I`)** -- Notch đen tuyền (`#0B0B10`) ép sát mép trên (`y = 0`), thu gọn `600×42`, hover nở mượt bằng lò xo VSync lên `750×148` (hoặc `750×196` khi có `kew`). Hiển thị user, ngữ cảnh workspace + file VS Code / Chrome clones (Zalo, YouTube...), Wi-Fi, âm lượng (lăn chuột), pin, RAM/Swap, và badge chỉ hiện khi hoạt động (`Rec`, `Mic`, `Cam`, `Kew`).
- **OSD, cảnh báo & hẹn giờ** -- Phím âm lượng/độ sáng hiện thanh mức trên island 1,5 giây (dunst chỉ là dự phòng); tự bung khi cắm/rút sạc và pin còn 20% / 10%; thông báo của mọi ứng dụng hiện ngay trên island (island thay dunst làm notification server, bấm để mở), kèm nút không làm phiền; hẹn giờ / Pomodoro (`dynamic-island-toggle --timer 25`, `--timer 0` để huỷ).
- **Quay màn hình đa chế độ (`Super + R`)** -- Menu Rofi chọn vùng (toàn màn hình / kéo chuột khoanh vùng tự do / chọn cửa sổ) + chọn âm thanh (không tiếng / hệ thống / mic / cả hai), xuất MP4 H.264/AAC vào `~/Videos/`.
- **Capture webcam nhanh** -- Bật/tắt `mpv` low-latency `/dev/video0` ngay trên Dynamic Island (theo dõi riêng PID, chụp ảnh phím `s` vào `~/Pictures/`).
- **Kew chạy ngầm qua `tmux` (`Super + M`)** -- Tự khởi động ngầm ở trạng thái tạm dừng khi vào máy; bấm `Super + M` mở cửa sổ nổi chọn bài, đóng cửa sổ nhạc vẫn chạy ngầm; điều khiển trực tiếp từ hàng 3 Dynamic Island.
- **Mèo trên island** (`island_cat.py`) -- Ngủ khi rảnh, chạy khi CPU từ 50%, lắc lư khi `kew` phát nhạc, giơ máy ảnh khi quay màn hình, nằm đói khi pin từ 20% trở xuống và ăn khi cắm sạc, đội mũ ngủ sau 23 giờ. Thả file lên island thì mèo tha vào khay; thả lên mèo thì nó "ăn" (file không bị đụng tới). Chuột trái vuốt ve, phải cho ăn, lăn để gãi bụng, bấm dồn thì chạy trốn; mắt nhìn theo con trỏ ở gần. Lúc rảnh tự liếm lông, vươn vai, đuổi bướm, đi dạo dọc mép trên. Được chăm thì thân hơn, bỏ lâu thì dỗi. Làm liền 50 phút mèo ra nhắc nghỉ; đang hẹn giờ thì ngủ, hết giờ thì dậy đánh thức.
- **Sóng nhạc & khay file trên island** -- Khi `kew` đang phát, island thu gọn hiện sóng nhạc thật của riêng `kew` (`parec`). Kéo file, link, đoạn chữ hoặc ảnh thả lên island để giữ tạm (tối đa 5, file chỉ giữ đường dẫn, web chỉ giữ link, mất khi đăng xuất); mở rộng island rồi kéo ra nơi khác, `✕` để bỏ.
- **Half-wheel Launcher (`Super + Space`)** -- Nửa bánh xe ứng dụng ở cạnh phải: gõ để tìm (không cần dấu), cuộn hoặc `↑/↓` để xoay, `Enter`/click để mở, `Esc` để đóng. Rofi cũ chuyển sang `Super + Shift + Space`.
- **Radial Window Switcher (`Alt + Tab`)** -- Chuyển nhanh cửa sổ mọi workspace bằng menu vòng tròn GTK4/X11.
- **Catppuccin Mocha xuyên suốt** -- Đồng bộ từ terminal, bspwm, tmux, rofi đến dunst.
- **Keyboard-driven** -- Toàn bộ thao tác cửa sổ, âm lượng/độ sáng, clipboard (`Super + V`), powermenu (`Super + P`) đều bằng phím tắt.
- **Vietnamese input method** -- Fcitx5 + Unikey, chuyển đổi bằng Shift.

---

## Cấu Trúc Thư Mục

```
.
+-- alacritty/          # Terminal emulator (GPU-accelerated)
+-- bash/               # Bash shell cấu hình (.bashrc)
+-- bspwm/              # Window manager (tiling, nhẹ, nhanh)
+-- btop/               # System monitor
+-- dunst/              # Notification daemon
+-- fastfetch/          # System info tool
+-- fcitx5/             # Vietnamese input method
+-- kew/                # Terminal music player
+-- local/              # Custom scripts (~/.local/bin): dynamic-island, kew-ui, radial-menu...
+-- mac-dock/           # GTK4 Dock kiểu macOS (đang tạm tắt mặc định)
+-- mpv/                # Media player (video/audio/webcam)
+-- picom/              # Composite manager (animation, shadow, blur)
+-- polybar/            # Status bar (đang tạm tắt mặc định)
+-- rofi/               # App launcher / record picker / window switcher / powermenu
+-- sxhkd/              # Hotkey daemon (phím tắt)
+-- tmux/               # Terminal multiplexer
+-- tests/              # Bộ unit tests Python (dynamic-island, radial-menu, mac-dock, polybar)
+-- docs/               # Hướng dẫn triển khai và khôi phục chi tiết cho máy Arch mới
+-- README.md
```

### Giải Thích Chi Tiết

| Thư mục      | Nội dung                                                                                                        |
| ------------ | --------------------------------------------------------------------------------------------------------------- |
| `alacritty/` | Cấu hình terminal: opacity 0.85, padding, bảng màu Catppuccin Mocha                                             |
| `bash/`      | `.bashrc` có alias, NVM, màu PS1                                                                                |
| `bspwm/`     | `bspwmrc`: 9 workspace, gaps 3px, border 1px, rule cho `DynamicIsland`/`KewUI`, autostart dịch vụ nền          |
| `btop/`      | Cấu hình btop: màu truecolor, hiển thị CPU/Mem/Net/Proc                                                         |
| `dunst/`     | Dunst: glass Mocha, top-right, rộng 360px, radius 16px, Noto Sans 11                                            |
| `fastfetch/` | Hiển thị thông tin hệ thống                                                                                     |
| `fcitx5/`    | Bộ gõ tiếng Việt Unikey, trigger Shift/Ctrl+Shift                                                               |
| `kew/`       | Music player: đường dẫn `~/Musics`, visualizer, notifications                                                   |
| `local/`     | `dynamic-island`, `dynamic-island-toggle`, `kew-ui`, `radial-menu`, `mac-dock`, `volume.sh`, `brightness.sh`... |
| `mac-dock/`  | GTK4/X11 Dock kiểu macOS (giữ nguyên cấu hình, đang tắt autostart/phím tắt)                                     |
| `mpv/`       | mpv: HW decode vaapi, profile gpu-hq, OSD Catppuccin                                                            |
| `picom/`     | Picom: backend glx, shadow, animation zoom, corner radius 13px, loại trừ `DynamicIsland`/`RadialMenu`           |
| `polybar/`   | Polybar: Mocha Glass island (giữ nguyên cấu hình, đang tắt autostart/phím tắt)                                  |
| `rofi/`      | 4 cấu hình: app launcher (`config.rasi`), powermenu, greenclip, chrome-menu                                     |
| `sxhkd/`     | Toàn bộ phím tắt: `Super + I`, `Super + R`, `Super + M`, `Alt + Tab`, di chuyển cửa sổ, media keys              |
| `tmux/`      | Tmux: prefix `Ctrl + a`, Catppuccin Mocha theme, resurrect, continuum                                           |
| `tests/`     | Unit tests bằng `unittest` chuẩn Python (`/usr/bin/python -B -m unittest discover -s tests -v`)                 |

---

## Hướng Dẫn Triển Khai

Xem **[Triển khai và khôi phục dotfiles trên Arch Linux](docs/ARCH_DOTFILES_SETUP.md)** để dựng lại cấu hình sau khi cài lại máy.

Hướng dẫn bắt đầu khi máy đã có Arch, mạng, tài khoản sudo và phiên X11/bspwm dùng được. Quy trình gồm:

1. Sao lưu repo, thay đổi chưa push và dữ liệu ngoài repo.
2. Cài dependency official/AUR đúng với cấu hình hiện tại.
3. Chuẩn bị ảnh nền, Flameshot AppImage và điều chỉnh home/phần cứng.
4. Dry-run GNU Stow, sao lưu conflict, tạo liên kết bằng tài khoản thường.
5. Hoàn tất Fcitx5, audio, TPM; đăng nhập lại và kiểm tra chức năng.

**Trước khi chạy Stow:** dùng [danh sách gói và bộ lọc](docs/ARCH_DOTFILES_SETUP.md#stow). Repo có launcher cá nhân trỏ ra ngoài checkout và dữ liệu cache/runtime không cần đưa vào máy mới. `.gitignore` không thay thế bộ lọc Stow.

## Danh Sách Gói Cần Thiết

Danh sách đầy đủ và câu lệnh nằm trong [phần dependency](docs/ARCH_DOTFILES_SETUP.md#dependency). Những điểm cần nhớ:

| Thành phần     | Gói hoặc yêu cầu                                                                                    |
| -------------- | --------------------------------------------------------------------------------------------------- |
| Animation/blur | `picom-ftlabs-git` cho cấu hình hiện tại; chọn một bản Picom                                        |
| Font           | `ttf-jetbrains-mono-nerd`, `ttf-nerd-fonts-symbols`, `noto-fonts`, `adwaita-fonts` từ repo official |
| Radial menu    | Python hệ thống, `python-gobject`, `python-cairo`, `gtk4`, X11 và các công cụ cửa sổ                |
| Audio/Polybar  | PipeWire, `pipewire-pulse`, WirePlumber, `libpulse`                                                 |
| Bộ gõ          | `fcitx5-unikey`, module GTK/Qt và biến môi trường phiên đăng nhập                                   |
| Clipboard      | `rofi-greenclip` từ AUR                                                                             |
| Khóa màn hình  | `i3lock`, `xss-lock` (khóa trước khi máy ngủ)                                                      |
| USB            | `udiskie` (tự mount, báo trên Dynamic Island)                                                       |
| Kew            | Gói `kew` từ Extra                                                                                  |
| Screenshot     | Các binding hiện gọi `~/flameshot-13.3.AppImage`; chỉ cài gói `flameshot` chưa đủ                   |
| Tmux           | Cài TPM riêng trước khi cài plugin                                                                  |

---

## Font Chữ

Font chữ chính được sử dụng xuyên suốt hệ thống:

- **JetBrainsMono Nerd Font** -- Font chính cho terminal, rofi, tmux, mpv OSD; icon cho Polybar và Dunst
  - Polybar: Noto Sans 10 (text), Nerd Font 12 (icons)
  - Rofi: size 12
  - Dunst: Noto Sans 11, Nerd Font dự phòng cho icon
  - mpv OSD: size 30

Nerd Fonts mở rộng các font chuẩn với icon glyphs (Material Design, FontAwesome, Devicons, Powerline...), đảm bảo hiển thị tốt các icon trên Polybar, Rofi, dunst.

> **Lưu ý:** Thiếu font sẽ gây ra lỗi icon dạng ô vuông / missing char. Cài `ttf-jetbrains-mono-nerd` từ repo official cùng các font trong [hướng dẫn dependency](docs/ARCH_DOTFILES_SETUP.md#dependency).

---

## Bảng Màu

Hệ thống sử dụng bảng màu **Catppuccin Mocha**; Dunst dùng nền kính mờ với điểm nhấn lavender.

### Catppuccin Mocha (Alacritty, Tmux, Rofi, Polybar, mpv)

| Màu       | Hex                                                             | Mô tả                               |
| --------- | --------------------------------------------------------------- | ----------------------------------- |
| `#1e1e2e` | ![#1e1e2e](https://via.placeholder.com/15/1e1e2e/000000?text=+) | Nền (base)                          |
| `#cdd6f4` | ![#cdd6f4](https://via.placeholder.com/15/cdd6f4/000000?text=+) | Chữ (text)                          |
| `#89b4fa` | ![#89b4fa](https://via.placeholder.com/15/89b4fa/000000?text=+) | Xanh lam chính (accent)             |
| `#f38ba8` | ![#f38ba8](https://via.placeholder.com/15/f38ba8/000000?text=+) | Hồng đỏ (urgent, power, error)      |
| `#a6e3a1` | ![#a6e3a1](https://via.placeholder.com/15/a6e3a1/000000?text=+) | Xanh lá (tmux active, success)      |
| `#f9e2af` | ![#f9e2af](https://via.placeholder.com/15/f9e2af/000000?text=+) | Vàng (tmux time)                    |
| `#f5c2e7` | ![#f5c2e7](https://via.placeholder.com/15/f5c2e7/000000?text=+) | Hồng (magenta)                      |
| `#94e2d5` | ![#94e2d5](https://via.placeholder.com/15/94e2d5/000000?text=+) | Xanh dương (cyan)                   |
| `#bac2de` | ![#bac2de](https://via.placeholder.com/15/bac2de/000000?text=+) | Trắng nhạt                          |
| `#45475a` | ![#45475a](https://via.placeholder.com/15/45475a/000000?text=+) | Xám (black normal, border inactive) |
| `#585b70` | ![#585b70](https://via.placeholder.com/15/585b70/000000?text=+) | Xám nhạt (bright black)             |
| `#6c7086` | ![#6c7086](https://via.placeholder.com/15/6c7086/000000?text=+) | Xám nhạt (overlay, muted)           |
| `#11111b` | ![#11111b](https://via.placeholder.com/15/11111b/000000?text=+) | Nền đậm nhất (crust)                |
| `#121212` | ![#121212](https://via.placeholder.com/15/121212/000000?text=+) | Nền Alacritty                       |

### Bspwm Borders

| Trạng thái | Hex       | Mô tả                  |
| ---------- | --------- | ---------------------- |
| Focused    | `#89B4FA` | Cửa sổ đang được chọn  |
| Normal     | `#45475A` | Cửa sổ không được chọn |
| Urgent     | `#F38BA8` | Cửa sổ cần chú ý       |

### Dunst (Mocha Glass)

| Mức độ   | Nền         | Chữ       | Khung     |
| -------- | ----------- | --------- | --------- |
| Low      | `#1E1E2ED9` | `#CDD6F4` | `#45475A` |
| Normal   | `#1E1E2ED9` | `#CDD6F4` | `#585B70` |
| Critical | `#1E1E2ED9` | `#CDD6F4` | `#F38BA8` |

Thông báo cách mép trên/phải 24px, viền 1px, icon 32–40px. Nền đục khoảng 85%; chữ và icon giữ nguyên độ rõ. Âm lượng/độ sáng dùng thanh tiến trình 6px, tự đóng sau 2 giây, không lưu lịch sử và cập nhật tại chỗ khi nhấn phím liên tục.

Font nội dung cho Dunst/Polybar: `Noto Sans` (gói `noto-fonts`); icon dùng Nerd Font.

### Picom

- Dunst và Polybar: blur `dual_kawase`, strength 5; tự vẽ góc bo, không áp dụng blur cho cửa sổ khác
- Shadow opacity: 0.18
- Active window opacity: 1.0
- Inactive window opacity: 0.9
- Corner radius: 13px

---

## Phím Tắt

### Radial window switcher (GTK4 / X11)

Nhấn **Alt + Tab** để bật/tắt danh sách cửa sổ trên **mọi workspace**, giữa màn
hình đang focus. Mỗi cửa sổ có một mục riêng với icon ứng dụng, tiêu đề và
workspace; rê chuột để xem hiệu ứng nâng nổi và tiêu đề đầy đủ bên dưới vòng.

Danh sách xếp theo lần dùng gần nhất, cửa sổ hiện tại ở cuối. Menu chọn sẵn
cửa sổ dùng trước đó. Menu vẫn mở sau khi nhả phím; nhấn **Alt + Tab** lần nữa
để hủy và đóng, không chuyển cửa sổ.
Con trỏ giữ nguyên vị trí và chỉ ghi đè lựa chọn sau khi bạn rê chuột. Rê vào
tâm/vùng ngoài vòng để bỏ chọn; **Escape** hoặc chuột phải hủy và trả focus.

Số cung phụ thuộc số cửa sổ: tối đa **10 mục/trang**. **Cuộn chuột** hoặc
**PageUp/PageDown** đổi trang; **Tab / Shift+Tab / trái / phải** duyệt liên tục
qua các trang. Phím **1–9, 0**
chọn mục 1–10 trên trang hiện tại; **Enter** hoặc nhấp trái xác nhận.
Menu đợi nhả tổ hợp Alt+Tab trước khi chuyển focus.

Chọn cửa sổ trên workspace khác sẽ tự chuyển tới đó; cửa sổ ẩn được hiện lại.
Danh sách chụp lại mỗi lần mở và không đổi vị trí trong lúc chọn. Nếu cửa sổ
đã đóng, menu báo nhẹ và trả focus ban đầu. Không có cửa sổ thì menu hiện
trạng thái trống; một cửa sổ thì chỉ hiện một mục.

Chương trình: `local/.local/bin/radial-menu`, dùng `/usr/bin/python`, GTK4,
PyGObject, Cairo và libX11 có sẵn; không dùng Python từ pyenv. Cấu hình trong
repo được liên kết bằng Stow như các script khác. Reload sxhkd sau khi cập nhật:

```bash
pkill -USR1 -x sxhkd
pkill -USR1 -x picom         # nạp quy tắc riêng để overlay không zoom/fade
radial-menu --check          # kiểm tra thư viện và công cụ chuyển cửa sổ
radial-menu --dry-run        # in window ID + tiêu đề, không chuyển cửa sổ
radial-menu                  # mở bằng lệnh, Enter/click xác nhận
radial-menu-toggle --status   # kiểm tra tiến trình nền
radial-menu-toggle --start    # nạp trước GTK/font/icon, không hiện menu
radial-menu-toggle --stop     # dừng tiến trình nền
PYTHONDONTWRITEBYTECODE=1 /usr/bin/python -m unittest discover -s tests -v
```

Menu chạy nền và được nạp sẵn từ `bspwmrc`. GTK, cửa sổ X11, icon và font được
tái sử dụng; danh sách/tiêu đề cửa sổ vẫn đọc mới mỗi lần mở. Khi ẩn, tiến trình
chờ trên Unix socket, không giữ input grab và không chạy vòng lặp polling.
Nếu tiến trình nền chưa chạy hoặc đã thoát, client tự khởi động lại; lần đó
cần thêm thời gian khởi tạo. Cache icon tự làm mới khi theme/ứng dụng thay đổi.

Binding `alt + ~Tab` gọi client nhẹ `radial-menu-toggle --sxhkd` bằng lệnh
đồng bộ (`;`) để chuyển focus sang overlay trước khi sxhkd nhường keyboard grab.
Giữ nguyên hai ký hiệu
này để chuyển giao input an toàn và tránh truyền tổ hợp vào ứng dụng phía dưới.

Chỉ một overlay chạy cùng lúc. Menu tự trả input grab khi đóng hoặc gặp lỗi;
lỗi được ghi ra stderr, thông báo qua Dunst và lưu trong
`$XDG_RUNTIME_DIR/radial-menu.log` (xoay vòng 64 KiB).
`radial-menu-toggle` bật/tắt menu; `radial-menu-toggle --stop` dừng cả tiến trình
nền. Lỗi khởi động nền nằm trong `$XDG_RUNTIME_DIR/radial-menu-daemon.stderr.log`.

### Di chuyển cửa sổ (bspwm)

| Phím                                             | Chức năng                           |
| ------------------------------------------------ | ----------------------------------- |
| `Super + Enter`                                  | Mở terminal (Alacritty)                                 |
| `Super + Space`                                  | Mở/đóng half-wheel launcher                             |
| `Super + Shift + Space`                          | Mở/đóng Rofi app launcher                               |
| `Super + P`                                      | Power menu                                              |
| `Super + /`                                      | Bảng tra phím tắt                                       |
| `Super + V`                                      | Lịch sử clipboard (Greenclip)                           |
| `Super + I`                                      | Ẩn/hiện Dynamic Island (hover để mở rộng)               |
| `Super + R`                                      | Quay màn hình (menu Rofi chọn vùng & âm thanh / dừng)   |
| `Super + M`                                      | Mở/đóng cửa sổ nổi `kew` (nhạc vẫn chạy ngầm trong tmux)|
| `Super + Shift + M`                              | Tắt hẳn `kew` chạy ngầm                                 |
| `Alt + Tab`                                      | Radial window switcher                                  |
| `Super + w`                                      | Đóng cửa sổ                         |
| `Super + Shift + w`                              | Kill cửa sổ                         |
| `Super + f`                                      | Fullscreen                          |
| `Super + t`                                      | Tile                                |
| `Super + s`                                      | Float                               |
| `Super + KP_Left/KP_Down/KP_Up/KP_Right`         | Focus hướng (keypad)                |
| `Super + Shift + KP_Left/KP_Down/KP_Up/KP_Right` | Hoán đổi cửa sổ theo hướng (keypad) |
| `Super + Ctrl + l`                               | Lock node                           |
| `Super + Ctrl + x`                               | Sticky node                         |
| `Super + Ctrl + p`                               | Private node                        |
| `Super + Grave`                                  | Focus cửa sổ trước đó               |

### Workspace

| Phím                  | Chức năng                                                |
| --------------------- | -------------------------------------------------------- |
| `Super + 1-9`         | Chuyển đến workspace 1-9                                 |
| `Super + Shift + 1-9` | Gửi cửa sổ đến workspace 1-9                             |
| `Super + [/]`         | Workspace trước/sau                                      |
| `Super + Tab`         | Workspace gần nhất                                       |

### Resize & Preselect

| Phím                                 | Chức năng                       |
| ------------------------------------ | ------------------------------- |
| `Super + Alt + Left/Down/Up/Right`   | Mở rộng khung cửa sổ            |
| `Super + Ctrl + Left/Down/Up/Right`  | Thu hẹp khung cửa sổ            |
| `Super + Shift + Left/Down/Up/Right` | Preselect hướng chia            |
| `Super + Ctrl + 1-9`                 | Preselect tỉ lệ 0.1-0.9         |
| `Super + Ctrl + Space`               | Hủy preselect (cửa sổ hiện tại) |
| `Super + Ctrl + Shift + Space`       | Hủy tất cả preselect            |

### Media & Hardware

| Phím                    | Chức năng                 |
| ----------------------- | ------------------------- |
| `Super + Prior`         | Wallpaper trước           |
| `Super + Next`          | Wallpaper sau             |
| `Super + Shift + Next`  | Wallpaper random          |
| `XF86MonBrightnessUp`   | Tăng độ sáng              |
| `XF86MonBrightnessDown` | Giảm độ sáng              |
| `XF86AudioRaiseVolume`  | Tăng âm lượng             |
| `XF86AudioLowerVolume`  | Giảm âm lượng             |
| `XF86AudioMute`         | Tắt âm                    |
| `XF86AudioMicMute`      | Tắt mic                   |
| `Super + Print`         | Flameshot GUI             |
| `Print`                 | Chụp màn hình (auto-save) |
| `Shift + Print`         | Chụp toàn màn hình, lưu và copy |
| `Ctrl + Shift + Print`  | Chụp toàn màn hình vào clipboard |

### Bspwm & Sxhkd

| Phím              | Chức năng             |
| ----------------- | --------------------- |
| `Super + Alt + q` | Thoát bspwm           |
| `Super + Alt + r` | Restart bspwm         |
| `Super + Escape`  | Reload sxhkd config                                          |
| `Super + D`       | *(Đang tắt)* Hiện/ẩn Mac Dock — bỏ comment trong `sxhkdrc` để bật |
| `Ctrl + b`        | *(Đang tắt)* Bật/tắt Polybar — bỏ comment trong `sxhkdrc` để bật  |

### Tmux

| Phím                | Chức năng                        |
| ------------------- | -------------------------------- |
| `Ctrl + a` (Prefix) | Mặc định Prefix (thay vì Ctrl+b) |
| `Prefix + r`        | Reload tmux config               |

### mpv

| Phím         | Chức năng         |
| ------------ | ----------------- |
| `WHEEL_UP`   | Volume +2         |
| `WHEEL_DOWN` | Volume -2         |
| `f`          | Fullscreen        |
| `q`          | Thoát             |
| `Left/Right` | Rewind/Forward 5s |

### Hoàn tác triển khai

Dùng `stow -D` với đúng danh sách gói và bộ lọc, rồi khôi phục từng cấu hình đã sao lưu. Xem [quy trình hoàn tác](docs/ARCH_DOTFILES_SETUP.md#hoan-tac); giữ lại checkout nguồn và dữ liệu ứng dụng trong quá trình tháo liên kết.

---

## Scripts Tự Động

### `~/.local/bin/wallpaper.sh`

Chức năng: Chuyển wallpaper theo thứ tự (next/prev/random) dùng `feh`.

- Thư mục ảnh: `~/images/Wallpapers/`
- Trạng thái: `~/.cache/wallpaper_index`

### `~/.local/bin/chrome-picker.sh`

Chức năng: Menu Rofi để mở Chrome với 4 profile:

| Lựa chọn          | Profile     |
| ----------------- | ----------- |
| Main Account      | Default     |
| Work Account      | Profile 1   |
| Sub Account       | Profile 2   |
| Anonymous Account | --incognito |

### `~/.local/bin/volume.sh`

Chức năng: Điều khiển âm lượng qua `wpctl` (WirePlumber).

- `volume.sh up` -- Tăng 5%
- `volume.sh down` -- Giảm 5%
- `volume.sh mute` -- Tắt mở âm
- Hiển thị thông báo Dunst với icon tương ứng

### `~/.local/bin/brightness.sh`

Chức năng: Điều khiển độ sáng qua `brightnessctl`.

- `brightness.sh up` -- Tăng 5%
- `brightness.sh down` -- Giảm 5%
- Hiển thị thông báo Dunst

### `~/.local/bin/powermenu.sh`

Chức năng: Menu nguồn Rofi (grid layout, 5 tùy chọn).

| Tùy chọn      | Hành động                            |
| ------------- | ------------------------------------ |
| Tắt máy       | `systemctl poweroff`                 |
| Khởi động lại | `systemctl reboot`                   |
| Khóa màn hình | `i3lock -c 11111b` |
| Ngủ           | `systemctl suspend`                  |
| Đăng xuất     | `bspc quit`                          |

### `~/.config/polybar/launch.sh`

Chức năng: Khởi động lại hai bar `island` và `dot` dùng cấu hình này, ẩn cả hai mặc định và giới hạn chờ dừng/IPC tối đa 5 giây mỗi bước. Không dừng bar dùng cấu hình khác.

### `~/.config/polybar/peek.sh`

Chức năng: `Ctrl + b` bật/tắt cả cụm. Khi bật, orb tối hiện ở giữa mép trên và không tự tắt. Click trái vào orb gọi `peek.sh expand`, mở thanh trong 120 giây rồi thu lại thành orb. Nút `<` ở cuối thanh bên phải gọi `peek.sh collapse` để thu về orb ngay, hủy timer của lần mở đó. Nhấn Ctrl + B khi orb hoặc thanh đang hiện sẽ ẩn hoàn toàn. Nếu một bar chết, lần gọi tiếp theo khôi phục nó. Các thao tác được tuần tự hóa bằng `flock`; double-click không đóng thanh hoặc khởi động lại timer, timer cũ không tác động tới lần mở mới hay bar vừa restart.

Dot có dạng ống kính tròn khoảng 25px với vùng bấm 40 × 40px, viền than/xám tối, kính xanh đậm và phản sáng nhỏ xanh/rosewater. Các lớp là glyph vector của font Nerd hiện có. Có thể đổi mã màu trong `format` của `[module/island-dot]` tại `config.ini`; thứ tự là viền, gờ, lòng tối, kính, vùng sáng, phản sáng xanh, phản sáng trắng, ánh xanh phía dưới. Giữ đồng bộ font, offset và kích thước bar khi đổi kích thước orb.

Thanh hé lộ ngang từ tâm trong 1 giây và thu về tâm trong 1 giây, với chuyển động chậm dần. Chữ/icon giữ nguyên tỷ lệ, các module giữ nguyên vị trí. Timer 120 giây bắt đầu khi mở hoàn toàn. Helper `scripts/reveal.py` dùng Python hệ thống, `libx11`, `libxext`, `xdotool` và X11 Shape; nếu không dùng được, script hiện/ẩn tức thời. Picom loại Polybar khỏi zoom/fade để hiệu ứng không chồng nhau. Thời lượng nằm ở `OPEN_SECONDS`/`CLOSE_SECONDS` trong helper. Để tắt hiệu ứng, đặt `export POLYBAR_ANIMATION=0` trong môi trường phiên trước khi chạy `peek.sh`; thử một lần bằng `POLYBAR_ANIMATION=0 ~/.config/polybar/peek.sh`.

Trạng thái và log nằm trong `$XDG_RUNTIME_DIR/polybar-island/`; nếu thiếu biến này, dùng `/tmp/polybar-island-$UID/` riêng với quyền `0700`. `state` lưu `hidden`, `dot` hoặc `expanded`; `visible` chỉ chứa token timer lúc mở rộng. `bar.pid` và `dot.pid` lưu PID cùng thời điểm khởi tạo tiến trình để tránh dùng nhầm PID cũ. Log `polybar.log` xoay vòng khoảng 64 KiB và giữ một bản `.1`. Phụ thuộc runtime: Bash, `flock` (util-linux), `timeout` (coreutils), `polybar-msg`; `xdotool` giúp nâng bar lên trên cửa sổ khác.

### `~/.config/polybar/scripts/gpu.sh`

Chức năng: Hiển thị tần số Intel iGPU và mức sử dụng NVIDIA GPU; query NVIDIA có timeout 1 giây. Nếu thiếu hoặc lỗi thiết bị, hiển thị dữ liệu còn dùng được thay vì phần trăm giả.

### `~/.config/polybar/scripts/mic.sh`

Chức năng: Hiển thị khi ứng dụng đang thu âm. Không có nguồn thu hoặc PulseAudio lỗi thì ẩn module.

---

## Tùy Chỉnh

### Đổi Bảng Màu

Sửa trực tiếp trong từng file cấu hình:

- **Alacritty:** `alacritty/.config/alacritty/alacritty.toml` -- palette colors
- **Polybar:** `polybar/.config/polybar/config.ini` -- màu foreground/background/primary
- **Rofi:** `rofi/.config/rofi/config.rasi` -- màu chữ/nền/viền
- **Dunst:** `dunst/.config/dunst/dunstrc` -- urgency colors
- **Tmux:** `tmux/.tmux.conf` -- status bar colors

### Đổi Font

- **Alacritty:** Thêm dòng `font:` trong `alacritty.toml`
- **Polybar:** Đổi `font-N` trong `config.ini`
- **Rofi:** Đổi `font` trong `config.rasi`
- **Dunst:** Đổi `font` trong `dunstrc`

### Đổi Wallpaper

Sửa `~/.local/bin/wallpaper.sh` -> thay đổi biến `WALLPAPER_DIR`:

```bash
WALLPAPER_DIR="$HOME/images/Wallpapers"
```

Mặc định thư mục wallpaper là `~/images/Wallpapers/`.

### Đổi Keybindings

Sửa file `sxhkd/.config/sxhkd/sxhkdrc`. Cú pháp:

```bash
# Phím + Phối hợp
super + @space
    rofi -show drun -config ~/.config/rofi/config.rasi
```

Sau khi sửa, reload bằng `Super + Escape`.

### Theme Polybar

Sửa `polybar/.config/polybar/modules/*.ini` để thêm/xóa module trên thanh trạng thái. Màu dùng chung nằm trong `[colors]` của `config.ini`. Nền Polybar dùng dạng `#AARRGGBB`: `#D91E1E2E` (đục khoảng 85%), chữ `#CDD6F4`, điểm nhấn lavender `#B4BEFE`.

Thanh rộng 78%, cao 44px, cách mép trên 12px, bo góc 16px. SSID giới hạn 18 ký tự; tên bài hát 28 ký tự để tránh lấn workspace. Thiết bị mặc định giữ theo máy hiện tại: Wi-Fi `wlan0`, pin `BAT1`, adapter `ACAD`.

Workspace hiển thị bằng số 1–9; workspace trống được ẩn, trừ workspace đang chọn. Workspace đang chọn có nền lavender và số tối; workspace có cửa sổ dùng chữ sáng, trạng thái urgent dùng chữ hồng đỏ. Các số dùng font monospace và padding ngang 8px.

RAM và SWAP nằm sau CPU, cập nhật mỗi 2 giây và hiển thị dung lượng đang dùng, tự chuyển MiB/GiB. RAM tính `MemTotal - MemAvailable`, swap tính `SwapTotal - SwapFree` từ `/proc/meminfo`; có thể đối chiếu với `free -h`. RAM chuyển hồng đỏ khi dùng từ 90%. Swap chưa dùng hoặc chưa cấu hình hiển thị `0 MiB`. Hai module dùng [internal/memory của Polybar](https://github.com/polybar/polybar/wiki/Module:-memory), không cần script hay dependency mới.

Kiểm thử lifecycle và module script không cần desktop thật:

```bash
python3 -B -m unittest discover -s tests -p test_polybar.py -v
```

Layout hiện tại:

```
[Left]  power | user | wifi | cpu | ram | swap | mic-status | kew
[Center] bspwm workspace numbers
[Right] gpu | pulseaudio | battery | date | collapse
```

### Theme Rofi

3 file rofi có thể tùy chỉnh riêng:

- `config.rasi` -- App launcher (drun mode)
- `powermenu.rasi` -- Power menu (grid)
- `chrome-menu.rasi` -- Chrome profile picker, menu quay màn hình / hẹn giờ của Dynamic Island

---

## Cập Nhật

Kiểm tra và lưu thay đổi riêng trước khi cập nhật:

```bash
cd "$HOME/dotfiles"
git status --short
git diff
```

Sau khi đã xử lý working tree, dùng `git pull --ff-only`, đọc thay đổi và restow theo [hướng dẫn cập nhật](docs/ARCH_DOTFILES_SETUP.md#hoan-tac). Nạp lại từng thành phần theo [bảng reload](docs/ARCH_DOTFILES_SETUP.md#hoan-tat). Reload toàn bộ bspwm sẽ chạy lại autostart và có thể gọi trùng một số daemon.

---

## Khắc Phục Sự Cố

Xem [bảng chẩn đoán và vị trí log](docs/ARCH_DOTFILES_SETUP.md#su-co) cho các lỗi Stow, Polybar, Picom, font/icon, radial menu, Fcitx5, âm thanh, độ sáng, screenshot và TPM.

Các kiểm tra ban đầu:

```bash
readlink -f "$HOME/.config/polybar/config.ini"
fc-match 'JetBrainsMono Nerd Font'
/usr/bin/python "$HOME/.local/bin/radial-menu" --check
pgrep -a -x polybar
pgrep -a -x picom
pgrep -a -x dunst
```

Polybar chạy nhưng chưa hiện là bình thường: nhấn **Ctrl + B** để gọi chấm, click chấm để mở thanh trong 120 giây rồi thu về chấm. Nếu thiếu wallpaper, khôi phục ảnh trước khi gọi script chuyển nền. Nếu thiếu ảnh Rofi, kiểm tra file và đường dẫn tuyệt đối trong theme.

---

## TODO

- [ ] Hỗ trợ Hyprland (Wayland)
- [ ] Trình cài đặt tự động (install.sh)
- [ ] Package Nix / Home Manager
- [ ] Theme switcher (Catppuccin flavors)
- [ ] Tài liệu bằng tiếng Anh
- [ ] GIF demo
- [ ] Cấu hình GTK, Icon, Cursor
- [ ] Cấu hình Zsh và oh-my-zsh
- [ ] Cấu hình Neovim / IDE
- [ ] Cấu hình Conky / Eww
- [ ] Wallpaper pack đi kèm
- [ ] CI/CD kiểm tra config syntax

---

## Ghi Công

Cảm ơn sự truyền cảm từ cộng đồng Linux ricing:

- **Catppuccin** -- Bảng màu tuyệt vời
- **bspwm Community** -- Window manager hiệu quả
- **Polybar Community** -- Thanh trạng thái linh hoạt
- **Arch Linux Community** -- Hệ điều hành cho người đam mê

---

## Giấy Phép

Được phân phối dưới giấy phép MIT.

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
