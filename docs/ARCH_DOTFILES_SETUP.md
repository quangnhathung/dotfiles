# Triển khai và khôi phục dotfiles trên Arch Linux

Hướng dẫn chi tiết từng bước để cài đặt bộ dotfiles hiện tại lên một máy **Arch Linux** mới (hoặc khôi phục sau khi cài lại hệ thống). Kết quả là môi trường **bspwm/X11**, **Dynamic Island (GTK4/X11)**, **Radial window switcher**, **Rofi**, **Dunst**, **kew chạy ngầm qua tmux**, âm thanh PipeWire, bộ gõ tiếng Việt Fcitx5 và các ứng dụng trong repo.

**Yêu cầu tiên quyết (OS, công nghệ, cấu hình hệ thống):**
- **Hệ điều hành:** Arch Linux (x86_64) đã cài đặt cơ bản, có kết nối mạng, tài khoản người dùng thường có `sudo`.
- **Hiển thị & đồ họa:** Phiên **X11 / Xorg** hoạt động ổn định với driver đồ họa phù hợp (Intel/AMD/NVIDIA) và cách đăng nhập vào `bspwm` (qua Display Manager như `ly`/`lightdm`/`sddm` hoặc `startx`). *Không hỗ trợ Wayland.*
- **Công nghệ cốt lõi sử dụng trong repo:** `bspwm` + `sxhkd`, `picom-ftlabs-git` (GLX + animations), **Python 3 hệ thống (`/usr/bin/python`) + GTK4 + PyGObject + Cairo + X11**, **PipeWire + WirePlumber**, **FFmpeg** (`x11grab` + `pulse`), **GNU Stow**, **tmux**, **Fcitx5**.
- Phần phân vùng, bootloader, login manager và môi trường lập trình riêng nằm ngoài quy trình này.

Các đường dẫn mặc định trong hướng dẫn là `~/dotfiles` và `~/.config`. Chạy lệnh bằng **Bash của người dùng thường**; chỉ các lệnh ghi rõ `sudo` mới cần quyền quản trị.

Đối chiếu cấu hình ngày **2026-12-22**. Arch là rolling release: kiểm tra tên gói và hướng dẫn upstream khi triển khai ở thời điểm khác.

## Mục lục

1. [Sao lưu trước khi cài lại](#sao-luu)
2. [Kiểm kê các phần sẽ triển khai](#kiem-ke)
3. [Cài dependency](#dependency)
4. [Lấy repo và chuẩn bị tài nguyên ngoài repo](#tai-nguyen)
5. [Điều chỉnh theo tài khoản và phần cứng](#tuy-chinh)
6. [Triển khai bằng GNU Stow](#stow)
7. [Hoàn tất cấu hình từng thành phần](#hoan-tat)
8. [Đăng nhập lại và kiểm tra nghiệm thu](#nghiem-thu)
9. [Chẩn đoán sự cố](#su-co)
10. [Cập nhật và hoàn tác](#hoan-tac)
11. [Checklist rút gọn](#checklist)

<a id="sao-luu"></a>

## 1. Sao lưu trước khi cài lại

### 1.1 Lưu toàn bộ repo và trạng thái gói

Trên máy cũ, trước khi xóa dữ liệu hoặc cài lại:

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

Bản `repository` giữ cả `.git`, thay đổi chưa commit và file chưa được Git theo dõi. Clone từ GitHub chỉ lấy phần đã push. Danh sách `foreign` có thể chứa cả gói AUR lẫn gói tự build, không đồng nghĩa tất cả đều còn trên AUR.

**Chép thư mục backup này sang ổ khác hoặc nơi lưu trữ độc lập trước khi cài lại.** Kiểm tra có thể đọc lại `repository/README.md`, thư mục `.git` và danh sách gói ở bản sao bên ngoài. Nếu chỉ để backup trong phân vùng sắp format, dữ liệu vẫn sẽ mất.

### 1.2 Những gì Git không khôi phục thay bạn

| Dữ liệu                     | Vị trí thường dùng                                       | Cách xử lý                                                                              |
| --------------------------- | -------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Wallpaper và nền Rofi       | `~/images/Wallpapers`, `~/images/Theme`                  | Sao lưu ảnh thật; đây là đầu vào của script/theme                                       |
| Ảnh chụp màn hình, nhạc     | `~/images/Screenshots`, `~/Musics`                       | Sao lưu nếu cần giữ dữ liệu                                                             |
| Flameshot AppImage          | `~/flameshot-13.3.AppImage`                              | Sao lưu binary đang chạy được và checksum                                               |
| Biến môi trường bộ gõ       | `/etc/environment`, `~/.xprofile` nếu có                 | Lưu để đối chiếu; khôi phục các dòng liên quan ở mục 7                                  |
| Khóa SSH/GPG                | `~/.ssh`, `~/.gnupg`                                     | Sao lưu riêng có bảo vệ; giữ quyền sở hữu/quyền truy cập, không đưa khóa riêng vào repo |
| Trình duyệt                 | Đồng bộ trình duyệt hoặc `~/.config/google-chrome`       | Đóng trình duyệt trước khi sao lưu; kiểm tra lại đăng nhập/profile sau khôi phục        |
| Keyring                     | Ví dụ `~/.local/share/keyrings`                          | Lưu nếu cần dùng lại thông tin đăng nhập; bản sao thư mục Chrome riêng có thể chưa đủ   |
| Tmux                        | `~/.tmux/resurrect` và cấu hình riêng nếu có             | Lưu snapshot nếu muốn khôi phục session; TPM/plugin có thể tải lại                      |
| Greenclip, Flameshot        | `~/.config/greenclip.toml`, `~/.config/flameshot` nếu có | Đây là thiết lập ngoài repo; lịch sử clipboard là dữ liệu cá nhân, chỉ sao lưu nếu cần  |
| Cấu hình hệ thống liên quan | Thiết lập X11, driver, dịch vụ, quyền backlight của máy  | Lưu bản tham chiếu riêng; không chép toàn bộ `/etc` đè lên máy mới                      |

Nếu nguồn là symlink, kiểm tra đích bằng `readlink -f`: cần lưu cả nội dung thật ở ngoài repo. `cp -a` giữ symlink, không tự đóng gói mọi đích bên ngoài.

Không khôi phục socket/PID/log trong `/run/user/...` hoặc `/tmp`, dữ liệu D-Bus Fcitx cũ, cache font hay trạng thái thiết bị từ máy cũ. Các thành phần sẽ tạo lại dữ liệu runtime trong phiên mới.

<a id="kiem-ke"></a>

## 2. Kiểm kê các phần sẽ triển khai

| Gói Stow                 | Đích chính                              | Vai trò và trạng thái                                                                             |
| ------------------------ | --------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `bspwm`                  | `~/.config/bspwm`                       | Workspace (I–IX), window rules (`DynamicIsland`, `KewUI`, `mpv`...) và autostart desktop          |
| `sxhkd`                  | `~/.config/sxhkd`                       | Phím tắt (`Super + I`, `Super + R`, `Super + M`, `Alt + Tab`...); cần các script trong `local`    |
| `local`                  | `~/.local/bin`                          | **Dynamic Island**, **kew-ui**, **Radial menu**, wallpaper, volume, brightness, powermenu, chrome |
| `alacritty`              | `~/.config/alacritty`                   | Terminal mở bằng `Super + Enter`                                                                  |
| `rofi`                   | `~/.config/rofi`                        | Launcher, chọn chế độ quay màn hình, window switcher, power menu, clipboard                       |
| `picom`                  | `~/.config/picom`                       | Blur, opacity, animation (`picom-ftlabs-git`) + rule loại trừ cho `DynamicIsland`/`RadialMenu`    |
| `dunst`                  | `~/.config/dunst`                       | Thông báo và OSD âm lượng/độ sáng/quay màn hình                                                   |
| `fcitx5`                 | `~/.config/fcitx5`                      | Layout US và Unikey; cần thêm biến môi trường input method                                        |
| `btop`, `fastfetch`      | `~/.config/btop`, `~/.config/fastfetch` | Công cụ xem trạng thái hệ thống                                                                   |
| `kew`                    | `~/.config/kew`                         | Player nhạc terminal dùng `~/Musics` (chạy ngầm qua `tmux` + `kew-ui`)                            |
| `mpv`                    | `~/.config/mpv`                         | Phát video & Capture webcam `/dev/video0` từ Dynamic Island                                       |
| `tmux`                   | `~/.tmux.conf`                          | Terminal multiplexer (cần cho `kew-ui` chạy ngầm); TPM được cài riêng                             |
| `polybar`, `mac-dock`    | `~/.config/polybar`, `~/.config/mac-dock` | **Tùy chọn (mặc định đang tắt trong `bspwmrc`/`sxhkdrc`)** — giữ sẵn cấu hình nếu muốn bật lại  |
| `bash`                   | `~/.bashrc`                             | Tùy chọn; cần rà soát đường dẫn home và dòng khởi tạo `pyenv`                                     |

**Các mục không triển khai / đã loại khỏi repo:**

- `thunar/`, `xfce4/`, `gthumb/`, `fcitx/`, `gnupg/`, `vim/`: đã gỡ khỏi repo vì chứa cache/lịch sử/machine-id cục bộ. Cài đặt riêng trên máy nếu cần.
- `local/.local/bin/{agy,muse,claude,codex}`, `*.bak`, `kew/.config/kew/library.dat`, `fcitx5/.config/fcitx5/conf/cached_layouts`, `__pycache__/`: đã đưa vào `.gitignore` và loại trừ bằng bộ lọc Stow.

**`.gitignore` không phải danh sách ignore của Stow.** Các lệnh ở mục 6 dùng danh sách gói rõ ràng, `--no-folding` và bộ lọc riêng để những file trên không được liên kết vào home.

<a id="dependency"></a>

## 3. Cài dependency

### 3.1 Gói official cho desktop

Trên máy mới, kiểm tra tài khoản và cập nhật hệ thống trước:

```bash
id -un
printf 'Home: %s\n' "$HOME"
sudo -v
sudo pacman -Syu --needed git stow base-devel ripgrep less
```

Kết quả mong đợi: đang dùng tài khoản thường và quá trình cập nhật hoàn tất. `base-devel` phục vụ build gói AUR. Không dùng `sudo stow` hoặc `sudo makepkg`.

Cài các nhóm dưới trong cùng đợt triển khai. Nếu đã qua một đợt cập nhật khác, chạy lại `sudo pacman -Syu` trước khi cài thêm; tránh chỉ đồng bộ database bằng `pacman -Sy` rồi cài từng gói trên hệ thống cũ.

```bash
# Desktop và các lệnh mà bspwmrc/sxhkd/script trực tiếp gọi
sudo pacman -S --needed \
  bspwm sxhkd rofi alacritty dunst feh \
  xorg-xinput xorg-xsetroot xorg-xprop xorg-xrandr xdotool \
  libnotify polkit-gnome brightnessctl util-linux coreutils psmisc

# Dynamic Island, Radial menu (và Mac Dock tùy chọn): Python hệ thống + GTK4/Cairo
sudo pacman -S --needed python python-gobject python-cairo gtk4 libx11 libxext

# Audio, media & quay màn hình (wpctl, pactl, playerctl, ffmpeg x11grab/pulse)
sudo pacman -S --needed pipewire pipewire-audio pipewire-pulse \
  pipewire-alsa wireplumber libpulse pavucontrol playerctl ffmpeg

# Font và icon
sudo pacman -S --needed fontconfig noto-fonts adwaita-fonts \
  ttf-jetbrains-mono-nerd ttf-nerd-fonts-symbols \
  papirus-icon-theme adwaita-icon-theme

# Bộ gõ tiếng Việt
sudo pacman -S --needed fcitx5 fcitx5-unikey fcitx5-gtk fcitx5-qt fcitx5-configtool

# Ứng dụng có cấu hình trong repo
sudo pacman -S --needed btop fastfetch mpv kew tmux slock

# Tùy chọn: chỉ cài nếu muốn bật lại Polybar hoặc dùng trình quản lý file Thunar
# sudo pacman -S --needed polybar thunar gvfs tumbler
```

`ttf-jetbrains-mono-nerd` và `kew` đều nằm trong repo Extra official. Dynamic Island và Radial menu dùng `/usr/bin/python` (Python hệ thống), **Noto Sans**, **JetBrainsMono Nerd Font**, **Adwaita Sans** và **Symbols Nerd Font**.

| Lệnh/thư viện       | Gói cung cấp                             | Dùng ở đâu                                             |
| ------------------- | ---------------------------------------- | ------------------------------------------------------ |
| `bspc`              | `bspwm`                                  | Window manager, Dynamic Island (workspace), Radial menu |
| `xprop`, `xdotool`  | `xorg-xprop`, `xdotool`                  | Dynamic Island (window title/picker), Radial menu, clipboard |
| `notify-send`       | `libnotify`                              | Thông báo quay màn hình, âm lượng, độ sáng             |
| `wpctl`             | `wireplumber`                            | Âm lượng, tắt/bật micro trên Dynamic Island            |
| `pactl`             | `libpulse`                               | Phát hiện micro đang thu & chọn nguồn audio quay màn hình |
| `fuser`             | `psmisc`                                 | Phát hiện webcam `/dev/video0` đang được sử dụng       |
| `ffmpeg`            | `ffmpeg`                                 | Quay màn hình (toàn màn hình / vùng / cửa sổ + audio)  |
| `mpv`               | `mpv`                                    | Phát video & nút `Capture` webcam trên Dynamic Island  |
| `playerctl`, `tmux` | `playerctl`, `tmux`                      | Điều khiển `kew` chạy ngầm (`kew-ui`) và hàng 3 Island |
| `gi`, `cairo`, GTK4 | `python-gobject`, `python-cairo`, `gtk4` | Dynamic Island, Radial menu, Mac Dock                  |

`nvidia-smi` thuộc hệ driver NVIDIA, thường do `nvidia-utils` cung cấp. Chỉ dùng khi máy đã có driver NVIDIA phù hợp; không cài driver NVIDIA chỉ để làm module GPU hiện chữ. Script GPU tự dò Intel và bỏ phần NVIDIA khi không lấy được dữ liệu.

### 3.2 Picom và các gói AUR

| Gói                | Mức cần thiết                | Ghi chú                                                  |
| ------------------ | ---------------------------- | -------------------------------------------------------- |
| `picom-ftlabs-git` | Cần để giữ hiệu ứng hiện tại | Các khóa `animation-*` trong repo được viết cho fork này |
| `rofi-greenclip`   | Cần cho clipboard Super + V  | Cung cấp lệnh `greenclip`                                |
| `betterlockscreen` | Tùy chọn                     | Power menu thử lệnh này, rồi dùng `slock` nếu thất bại   |
| `google-chrome`    | Tùy chọn                     | Cần nếu sử dụng Chrome profile picker                    |

Các tên AUR được upstream hướng dẫn tại [Picom fork](https://github.com/r0-zero/picom), [Greenclip](https://github.com/erebe/greenclip) và [Betterlockscreen](https://github.com/betterlockscreen/betterlockscreen). Khi gói đổi tên hoặc không còn build được, kiểm tra upstream/PKGBUILD trước khi tiếp tục.

Nếu máy đã có `yay`:

```bash
yay -S --needed picom-ftlabs-git rofi-greenclip
# Chỉ khi dùng các tính năng tương ứng
yay -S --needed betterlockscreen google-chrome
```

Nếu chưa có AUR helper, có thể build từng gói bằng công cụ Arch hiện có. Ví dụ với Picom:

```bash
aur_package=picom-ftlabs-git
aur_build_root="$HOME/.cache/aur-build"
mkdir -p "$aur_build_root"
git clone "https://aur.archlinux.org/${aur_package}.git" "$aur_build_root/$aur_package"
cd "$aur_build_root/$aur_package"
less PKGBUILD
makepkg -si
```

Đọc PKGBUILD và file đi kèm trước `makepkg -si`; thực hiện tương tự với `rofi-greenclip`. Nếu thư mục build đã tồn tại, kiểm tra nó thay vì clone đè. Dependency AUR chưa có trong repo official cần được build trước, theo thông báo của `makepkg`. Xem [quy trình AUR](https://wiki.archlinux.org/title/Arch_User_Repository#Installing_and_upgrading_packages).

Chọn **một** bản Picom cho cấu hình này. Nếu đã cài gói official `picom`, đọc prompt thay thế/xung đột khi cài fork; không cài cả hai như hai compositor riêng. Không giả định cấu hình animation của fork dùng nguyên được với Picom official.

```bash
pacman -Q picom-ftlabs-git
picom --version
command -v greenclip
```

### 3.3 Những công cụ không cần cài để desktop hoạt động

Các alias trong `.bashrc` có nhắc NVM, pyenv, .NET, Docker, Android SDK, `yazi`, `fzf`, `fd`, `bat`, `yt-dlp`, `openvpn`, `calcurse`, `tty-clock`, `unimatrix`. Chỉ cài khi cần dùng chúng. Phần triển khai Bash ở mục 5 xử lý dòng pyenv để shell không báo lỗi trên máy chỉ dùng desktop.

<a id="tai-nguyen"></a>

## 4. Lấy repo và chuẩn bị tài nguyên ngoài repo

### 4.1 Lấy đúng bản cấu hình

Nếu chưa có bản checkout ở `~/dotfiles`:

```bash
# Clone nhánh dev (bản mới nhất có Dynamic Island & kew-ui) hoặc bỏ "-b dev" để lấy main
git clone -b dev https://github.com/quangnhathung/dotfiles.git "$HOME/dotfiles"
repo_root="$HOME/dotfiles"
git -C "$repo_root" status --short
```

Nếu khôi phục từ bản sao có thay đổi chưa push, chép `repository` đã sao lưu về `~/dotfiles` thay vì clone đè lên nó. Kiểm tra `git status`, `git log -1` và so với `git-commit.txt`. Repo này phải được giữ ở vị trí ổn định vì các cấu hình đang dùng sẽ liên kết về đây.

### 4.2 Ảnh và thư mục dữ liệu

```bash
mkdir -p "$HOME/images/Wallpapers" "$HOME/images/Theme" \
  "$HOME/images/Screenshots" "$HOME/Musics" "$HOME/Videos" "$HOME/Pictures"
```

Khôi phục hoặc chuẩn bị các file sau:

| Tài nguyên                 | Yêu cầu                                                       |
| -------------------------- | ------------------------------------------------------------- |
| `~/images/Wallpapers/`     | Có ít nhất một ảnh hợp lệ; chỉ nên chứa file ảnh              |
| `~/images/Theme/rofi.jpeg` | Nền launcher Rofi                                             |
| `~/images/Theme/menu.jpeg` | Nền power menu                                                |
| `~/images/Screenshots/`    | Có quyền ghi để lưu ảnh chụp Flameshot                        |
| `~/Musics/`                | Thư mục chứa file nhạc cho `kew` / `kew-ui`                   |
| `~/Videos/`                | Nơi lưu video quay màn hình (`rec_YYYYMMDD_HHMMSS.mp4`)       |
| `~/Pictures/`              | Nơi lưu ảnh chụp từ Capture webcam (`cam_YYYYMMDD_HHMMSS.jpg`)|

Script wallpaper hiện quét mọi file trong thư mục và chưa xử lý thư viện rỗng. Chưa có wallpaper thì **chưa gọi** script next/prev/random; thư mục rỗng có thể gây phép chia cho 0. Đường dẫn ảnh Rofi còn chứa username cố định, cần sửa ở mục 5.

```bash
find "$HOME/images/Wallpapers" -type f -print -quit
test -r "$HOME/images/Theme/rofi.jpeg" && printf 'Rofi image OK\n'
test -r "$HOME/images/Theme/menu.jpeg" && printf 'Power menu image OK\n'
test -w "$HOME/images/Screenshots" && printf 'Screenshot directory OK\n'
```

### 4.3 Flameshot AppImage

`bspwmrc` và tất cả phím screenshot hiện gọi **`~/flameshot-13.3.AppImage`**. Cài gói `flameshot` bằng pacman riêng chưa đáp ứng đường dẫn này.

Cách giữ đúng cấu hình hiện tại: khôi phục AppImage đang dùng từ backup. Nếu không có, lấy bản Linux phù hợp từ [Flameshot v13.3.0](https://github.com/flameshot-org/flameshot/releases/tag/v13.3.0), đặt file ở tên mà cấu hình yêu cầu. Có thể dùng đoạn sau để nhập đường dẫn file vừa tải:

```bash
read -r -p 'Đường dẫn đầy đủ tới AppImage vừa tải: ' flameshot_download
if test -f "$flameshot_download"; then
  install -m 755 -- "$flameshot_download" "$HOME/flameshot-13.3.AppImage"
else
  printf 'Không tìm thấy file; kiểm tra lại đường dẫn.\n' >&2
fi
"$HOME/flameshot-13.3.AppImage" --version
```

Nếu binary báo thiếu `libfuse.so.2`, cài `fuse2` rồi thử lại. Nếu muốn chuyển sang bản pacman, cài `flameshot` và thay toàn bộ lời gọi AppImage trong **cả** `bspwm/.config/bspwm/bspwmrc` và `sxhkd/.config/sxhkd/sxhkdrc` bằng `flameshot`; kiểm tra lại CLI bằng `flameshot --help`. Đây là thay đổi lựa chọn binary, cần được lưu cùng dotfiles sau đó.

<a id="tuy-chinh"></a>

## 5. Điều chỉnh theo tài khoản và phần cứng

Thực hiện trong checkout trước khi Stow. Nếu home hoặc phần cứng giống máy cũ thì vẫn kiểm tra giá trị thay vì suy đoán.

```bash
repo_root="$HOME/dotfiles"
rg -n '/home/quangnhathung|wlan0|BAT1|ACAD|nvidia_wmi_ec_backlight|flameshot-' \
  "$repo_root/bash" "$repo_root/rofi" "$repo_root/polybar" \
  "$repo_root/local" "$repo_root/bspwm" "$repo_root/sxhkd" --hidden
```

| Thiết lập      | Nơi cần sửa trong repo                            | Cách xác định giá trị mới                                                                                  |
| -------------- | ------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| Ảnh Rofi       | `rofi/.config/rofi/config.rasi`, `powermenu.rasi` | Thay `/home/quangnhathung` bằng đường dẫn home thật, giữ ảnh đúng tên                                      |
| PATH của Bash  | `bash/.bashrc`                                    | Đổi dòng hardcode thành `export PATH="$HOME/.local/bin:$PATH"`                                             |
| Wi-Fi          | `polybar/.config/polybar/modules/wifi.ini`        | `ip -br link`, đối chiếu tên interface wireless; đang là `wlan0`                                           |
| Pin và nguồn   | `polybar/.config/polybar/modules/battery.ini`     | `ls /sys/class/power_supply`; đang là `BAT1`, `ACAD`                                                       |
| Độ sáng        | `local/.local/bin/brightness.sh`                  | `brightnessctl --list`; sửa `DEVICE`, đang là `nvidia_wmi_ec_backlight`                                    |
| GPU            | `polybar/.config/polybar/scripts/gpu.sh`          | Intel được dò tự động; kiểm tra `nvidia-smi` nếu dùng NVIDIA                                               |
| Giải mã video  | `mpv/.config/mpv/mpv.conf`                        | Có `hwdec=vaapi`, profile tốc độ cao dùng `nvdec-copy`; đối chiếu GPU/driver                               |
| Chrome profile | `local/.local/bin/chrome-picker.sh`               | Kiểm tra thư mục profile thực trong `~/.config/google-chrome`; hiện là `Default`, `Profile 1`, `Profile 2` |

Máy không có Wi-Fi hoặc pin: bỏ module tương ứng khỏi `modules-left`/`modules-right` trong Polybar. Không đặt tên thiết bị giả để làm hết lỗi. Brightness script hiện phục vụ backlight laptop; màn hình ngoài thường cần cơ chế điều khiển khác.

Nếu chỉ có GPU khác với máy cũ, thử mpv bằng `--hwdec=no` để xác định lỗi giải mã; chỉ sửa các tùy chọn tăng tốc sau khi xác nhận driver của máy mới. Không xem chú thích cũ về VAAPI là bảo đảm mọi GPU NVIDIA sẽ dùng được.

### Triển khai Bash tùy chọn

Đọc `bash/.bashrc` trước. Phần NVM đã kiểm tra file tồn tại, nhưng dòng `eval "$(pyenv init -)"` hiện không có guard. Nếu chưa cài pyenv, đổi đoạn khởi tạo trong file thành:

```bash
if command -v pyenv >/dev/null 2>&1; then
    eval "$(pyenv init -)"
fi
```

Giữ alias của công cụ muốn dùng, bỏ/điều chỉnh các alias cá nhân như VPN, Android emulator và đường dẫn tải file theo nhu cầu. Không cần dựng môi trường lập trình để triển khai phần desktop. Lưu diff của các thay đổi riêng trên máy mới trước khi cập nhật repo sau này.

<a id="stow"></a>

## 6. Triển khai bằng GNU Stow

### 6.1 Khai báo danh sách gói và bộ lọc

Chạy bằng tài khoản thường. Bộ lọc dùng thống nhất cho dry-run, triển khai, restow và unstow:

```bash
repo_root="$HOME/dotfiles"
core_packages=(alacritty bspwm dunst fcitx5 local picom rofi sxhkd)
app_packages=(btop fastfetch kew mpv tmux)
# Tùy chọn nếu muốn triển khai thêm Polybar / Mac Dock (đang mặc định tắt trong bspwmrc/sxhkdrc):
# optional_packages=(polybar mac-dock)
stow_options=(
  --no-folding
  '--ignore=(^|/).*\.bak$'
  '--ignore=(^|/)(__pycache__|.*\.py[cod])$'
  '--ignore=(^|/)(library\.dat|cached_layouts)$'
  '--ignore=(^|/)(claude|codex|muse|muse-bin.*|agy)$'
)
```

Chọn bỏ phần tử trong `app_packages` nếu không dùng ứng dụng đó. `bash` được triển khai riêng sau khi đã rà soát mục 5. Không dùng `stow */` vì tên thư mục trong repo không phải tất cả đều là gói cần cài.

`--no-folding` tạo thư mục đích và liên kết từng file, giúp bộ lọc tránh được cả dữ liệu nằm dưới cây thư mục. Các nguyên tắc dry-run, xử lý xung đột và `--adopt` được mô tả trong [GNU Stow manual](https://www.gnu.org/software/stow/manual/).

### 6.2 Dry-run trước

```bash
stow -n -v -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"
```

Đọc các dòng `LINK`, `MKDIR` và cảnh báo xung đột. Dry-run không tạo liên kết. Chỉ tiếp tục khi các đích đúng và không còn conflict.

### 6.3 Xử lý cấu hình đã tồn tại

Nếu Stow báo file thật đang chiếm chỗ, giữ lại nó trong backup trước khi liên kết. Ví dụ **chỉ khi** conflict là `~/.config/dunst/dunstrc`:

```bash
config_backup="$HOME/.local/state/dotfiles-backups/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$config_backup/.config/dunst"
mv -i -- "$HOME/.config/dunst/dunstrc" "$config_backup/.config/dunst/dunstrc"
printf 'Đã lưu cấu hình cũ ở: %s\n' "$config_backup"
```

Thực hiện tương tự cho từng đường dẫn Stow báo, rồi chạy lại dry-run. Giữ lại cùng `config_backup` cho đợt triển khai này. Dùng `ls -ld` và `readlink -f` để kiểm tra trước khi di chuyển một symlink hoặc cả thư mục.

Nếu conflict là **symlink thư mục cha** như `~/.config/polybar` trỏ tới checkout khác, sao lưu chính liên kết đó và giữ nguyên nội dung đích cũ. Nếu các symlink đang thuộc một triển khai Stow cũ, dùng repo cũ để `stow -D` trước rồi mới triển khai repo mới. Không di chuyển toàn bộ `~/.config` hoặc `~/.local/bin` chỉ vì một file xung đột.

Không dùng `--adopt` để tự chữa conflict: tùy chọn đó có thể chuyển cấu hình đang có vào repo và làm thay đổi bản nguồn bạn đang muốn khôi phục.

### 6.4 Áp dụng và kiểm tra

```bash
stow -v -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"

# Tùy chọn: chỉ sau khi rà soát .bashrc và xử lý conflict của nó
stow -n -v -d "$repo_root" -t "$HOME" "${stow_options[@]}" bash
stow -v -d "$repo_root" -t "$HOME" "${stow_options[@]}" bash
```

Các khối lệnh phía trên có thể chạy lại; Stow giữ các liên kết đúng và báo conflict mới thay vì ghi đè file thật.

```bash
readlink -f "$HOME/.config/dunst/dunstrc"
readlink -f "$HOME/.config/polybar/config.ini"
readlink -f "$HOME/.local/bin/radial-menu"
readlink -f "$HOME/.tmux.conf"
```

Kết quả phải trỏ vào các file tương ứng dưới `~/dotfiles`. Không xóa/di chuyển checkout sau đó nếu chưa lập lại liên kết.

Git đã lưu quyền thực thi cho script. Nếu chuyển repo qua dạng lưu trữ làm mất quyền, chỉ cấp lại cho các file cần chạy:

```bash
chmod +x "$repo_root/bspwm/.config/bspwm/bspwmrc"
chmod +x "$repo_root/local/.local/bin/dynamic-island" \
  "$repo_root/local/.local/bin/dynamic-island-toggle" \
  "$repo_root/local/.local/bin/kew-ui" \
  "$repo_root/local/.local/bin/radial-menu" \
  "$repo_root/local/.local/bin/radial-menu-toggle" \
  "$repo_root/local/.local/bin/wallpaper.sh" \
  "$repo_root/local/.local/bin/volume.sh" \
  "$repo_root/local/.local/bin/brightness.sh" \
  "$repo_root/local/.local/bin/powermenu.sh" \
  "$repo_root/local/.local/bin/chrome-picker.sh"
```

Sửa một file qua symlink cũng có thể sửa nguồn trong repo. Một số ứng dụng ghi lại cấu hình bằng cách thay file, làm symlink trở thành file thật; khi đó kiểm tra diff và dry-run trước khi restow.

<a id="hoan-tat"></a>

## 7. Hoàn tất cấu hình từng thành phần

### 7.1 Font, icon, Dynamic Island và radial menu

```bash
fc-cache -f
fc-match 'Noto Sans'
fc-match 'JetBrainsMono Nerd Font'
fc-match 'Adwaita Sans'
fc-match 'Symbols Nerd Font'
/usr/bin/python "$HOME/.local/bin/dynamic-island" --check
/usr/bin/python "$HOME/.local/bin/radial-menu" --check
```

`fc-match` cần trả đúng họ font thay vì font fallback khác. Hai lệnh `--check` phải báo `OK` cho GTK4/Cairo/X11; dùng `/usr/bin/python` (Python hệ thống, không phải pyenv/venv).

- **Dynamic Island:** daemon tự khởi động nền cùng `bspwmrc` (mặc định ẩn; đổi `--start` thành `--show` trong `bspwmrc` nếu muốn hiện ngay khi đăng nhập). Bấm **`Super + I`** để ẩn/hiện (`600×42` ép sát mép trên `y = 0`), **rê chuột** vào để mở rộng mượt `750×148` (hoặc `750×196` khi có `kew` đang chạy).
- **Quay màn hình:** bấm **`Super + R`** hoặc nút `Record` trên Dynamic Island để chọn vùng (toàn màn hình / kéo vùng tự do / chọn cửa sổ) và âm thanh (không tiếng / hệ thống / mic / cả hai); bấm lại `Super + R` để dừng và lưu vào `~/Videos/`.
- **Kew chạy ngầm:** `bspwmrc` tự gọi `kew-ui --start-paused` để nạp sẵn thư viện `~/Musics` đã trộn ngẫu nhiên ở trạng thái `Paused` trong `tmux` session `kew`. Bấm **`Super + M`** (hoặc click tên bài trên Dynamic Island) để mở cửa sổ nổi chọn bài; đóng cửa sổ (`Super + W`) nhạc vẫn chạy ngầm; **`Super + Shift + M`** tắt hẳn `kew`.
- **Polybar & Mac Dock:** hiện được giữ nguyên code cấu hình nhưng **đã tắt mặc định** (comment trong `bspwmrc` và `sxhkdrc`). Nếu muốn bật lại, bỏ comment các dòng tương ứng và cài thêm `polybar`.

### 7.2 Bộ gõ Fcitx5

Repo có cấu hình Unikey nhưng không chứa file môi trường phiên đăng nhập. Với desktop X11 hiện tại, kiểm tra ba biến:

```bash
printenv GTK_IM_MODULE QT_IM_MODULE XMODIFIERS
```

Giá trị mong đợi lần lượt là `fcitx`, `fcitx`, `@im=fcitx`. Nếu chưa được thiết lập, dùng `sudoedit /etc/environment` và thêm hoặc sửa các khóa sau, giữ nguyên các biến khác:

```ini
GTK_IM_MODULE=fcitx
QT_IM_MODULE=fcitx
XMODIFIERS=@im=fcitx
```

File `/etc/environment` không dùng từ khóa `export`. Nếu môi trường đã được quản lý trong file startup của phiên X11, dùng một nguồn cấu hình nhất quán thay vì thêm các giá trị trái nhau. Đăng xuất/đăng nhập lại để ứng dụng nhận môi trường mới; xem [Fcitx5 trên ArchWiki](https://wiki.archlinux.org/title/Fcitx5#Integration) khi phiên đăng nhập của bạn có cách nạp môi trường khác.

`bspwmrc` đã khởi động `fcitx5 -d`. Mở `fcitx5-configtool`, xác nhận nhóm mặc định có **Keyboard - English (US)** và **Unikey**. Cấu hình repo dùng `Shift_L` làm phím thay thế và `Control+Shift+Control_L` làm trigger; bộ gõ không bật mặc định. Thử trong cả ứng dụng GTK và Qt. Nếu cấu hình Unikey cần khác mặc định, chỉnh bằng configtool rồi kiểm tra thay đổi trong repo.

### 7.3 Âm thanh và độ sáng

Trong phiên user đang dùng:

```bash
systemctl --user status pipewire.socket pipewire-pulse.socket wireplumber.service
wpctl status
pactl info
brightnessctl --list
```

`wpctl` phải thấy thiết bị âm thanh; `pactl info` phải kết nối được server. Nếu các unit chưa hoạt động sau khi cài gói, kích hoạt chúng bằng tài khoản thường:

```bash
systemctl --user enable --now pipewire.socket pipewire-pulse.socket wireplumber.service
```

`systemctl --user` cần phiên user có D-Bus/runtime hợp lệ; không chạy bằng `sudo`. Nếu máy dùng audio stack khác, xem [hướng dẫn PipeWire](https://wiki.archlinux.org/title/PipeWire#Installation) trước khi thay thế.

Brightness script cần đúng `DEVICE` và quyền ghi do gói/quy tắc thiết bị cung cấp. Khi gặp lỗi quyền, xem udev/logind và đăng nhập lại sau thay đổi nhóm/quy tắc; không đưa `sudo` vào phím tắt hoặc mở quyền toàn bộ `/sys`.

### 7.4 Tmux và TPM

`.tmux.conf` gọi `~/.tmux/plugins/tpm/tpm`, nhưng TPM không nằm trong repo. Nếu chưa có thư mục TPM:

```bash
git clone https://github.com/tmux-plugins/tpm "$HOME/.tmux/plugins/tpm"
test -x "$HOME/.tmux/plugins/tpm/tpm" && printf 'TPM OK\n'
```

Mở tmux, nhấn **Ctrl + A**, nhả tay rồi **Shift + I** để cài plugin. Trong tmux đang chạy có thể reload bằng `tmux source-file ~/.tmux.conf`. Cài plugin theo [hướng dẫn TPM](https://github.com/tmux-plugins/tpm#installation), rồi xác nhận theme và các plugin resurrect/continuum được nạp. Snapshot session cần khôi phục riêng nếu đã sao lưu; plugin không khôi phục dữ liệu dự án bị mất.

### 7.5 Khóa màn hình, clipboard và ứng dụng

- Nếu cài Betterlockscreen, tạo cache ảnh trước bằng `betterlockscreen -u` với một ảnh có thật. Ví dụ nhập `lock_image` bên dưới. Power menu gọi `betterlockscreen -l dim`, rồi dùng `slock` nếu lệnh đầu thất bại. Xem [Betterlockscreen](https://github.com/betterlockscreen/betterlockscreen#usage).
- `bspwmrc` gọi `greenclip daemon`; kiểm tra tiến trình trước khi chạy thêm một daemon. Không cần khôi phục lịch sử clipboard để Super + V hoạt động.
- Kew dùng `~/Musics` và tự khởi chạy ngầm ở trạng thái tạm dừng qua `kew-ui --start-paused` (tmux session `kew`). Kiểm tra bằng `playerctl -p kew status`; hàng 3 trên Dynamic Island tự hiện khi `kew` đang chạy (`Playing`/`Paused`).
- Chrome picker dùng tên thư mục profile, không dùng tên hiển thị của tài khoản. Chỉ thử sau khi `google-chrome-stable` và các profile đã tồn tại.

```bash
read -r -p 'Đường dẫn đầy đủ tới ảnh khóa màn hình: ' lock_image
if test -f "$lock_image"; then
  betterlockscreen -u "$lock_image"
fi
```

### 7.6 Nạp cấu hình desktop

**Sau triển khai lần đầu, đăng xuất rồi đăng nhập lại vào phiên bspwm hiện có.** Cách này nạp đồng thời môi trường bộ gõ và các tiến trình autostart. `bspwmrc` sẽ gọi `sxhkd`, `dynamic-island`, `kew-ui --start-paused`, `radial-menu`, `picom`, `dunst`, `wallpaper.sh`, Flameshot, Greenclip, Fcitx5 và polkit agent.

Khi chỉ sửa một thành phần trong phiên đã hoạt động, dùng lệnh riêng:

| Thành phần     | Lệnh nạp lại                                            | Điều kiện                                                        |
| -------------- | ------------------------------------------------------- | ---------------------------------------------------------------- |
| Dynamic Island | `dynamic-island-toggle --stop && dynamic-island-toggle --start` | Dùng đường dẫn `~/.local/bin/...` nếu chưa có trong `PATH` |
| Kew chạy ngầm  | `kew-ui --stop && kew-ui --start-paused`                | Khởi động lại session tmux `kew` ở trạng thái tạm dừng           |
| sxhkd          | `pkill -USR1 -u "$(id -u)" -x sxhkd`                    | Daemon đang chạy                                                 |
| Dunst          | `dunstctl reload ~/.config/dunst/dunstrc`               | Dunst đang sở hữu notification service                           |
| Picom fork     | `pkill -USR1 -u "$(id -u)" -x picom`                    | Tiến trình đang chạy với config này; kiểm tra diagnostics trước  |
| Radial menu    | `radial-menu-toggle --stop && radial-menu-toggle --start` | Dùng đường dẫn `~/.local/bin/...` nếu chưa có trong `PATH`     |
| Tmux           | `tmux source-file ~/.tmux.conf`                         | Có tmux server                                                   |

`bspc wm -r` chạy lại `bspwmrc`. Picom, polkit agent, Flameshot và Greenclip trong file này chưa có guard chống khởi động lặp, nên không dùng reload toàn bộ bspwm như cách reload mọi theme. Nếu cần sửa workspace/window rules, lưu công việc và dùng phiên đăng nhập mới.

<a id="nghiem-thu"></a>

## 8. Đăng nhập lại và kiểm tra nghiệm thu

### 8.1 Kiểm tra không làm thay đổi thiết bị

```bash
printf 'Session=%s Display=%s\n' "${XDG_SESSION_TYPE:-unknown}" "${DISPLAY:-unset}"
bspc query -D --names
pgrep -a -u "$(id -u)" -x sxhkd
pgrep -a -u "$(id -u)" -x picom
pgrep -a -u "$(id -u)" -x dunst
pgrep -a -u "$(id -u)" -x fcitx5
"$HOME/.local/bin/dynamic-island-toggle" --status
"$HOME/.local/bin/radial-menu-toggle" --status
tmux has-session -t kew && playerctl -p kew status
picom --config "$HOME/.config/picom/picom.conf" --diagnostics
```

Kết quả mong đợi: X11 có `DISPLAY`, `bspwm` liệt kê **I đến IX**, `dynamic-island-toggle --status` trả `READY hidden` (hoặc `READY collapsed`), `radial-menu-toggle --status` báo ready, `kew` ở trạng thái `Paused`.

### 8.2 Kiểm tra chức năng bằng tay

| Kiểm tra        | Thao tác                                                                                | Kết quả cần đạt                                                                              |
| --------------- | --------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Dynamic Island  | `Super + I`, sau đó rê chuột vào / rút chuột ra                                         | Hiện notch đen `600×42` sát mép trên `y=0`, hover nở mượt `750×148` (hoặc `750×196` khi có `kew`) |
| Nội dung Island | Quan sát user, workspace + app/file, Wi-Fi, âm lượng (lăn chuột), pin, RAM/Swap         | VS Code hiện tên file, Chrome clones hiện đúng tên (Zalo/YouTube...), lăn chuột đổi âm lượng |
| Quay màn hình   | `Super + R` → chọn vùng & âm thanh → quay vài giây → `Super + R`                        | Hiện badge đỏ `󰑋 MM:SS`, lưu file `.mp4` hợp lệ trong `~/Videos/` và thông báo Dunst        |
| Capture webcam  | Click nút `` hoặc `Capture` trên Dynamic Island                                       | Mở `mpv` low-latency `/dev/video0`, bấm `s` chụp ảnh vào `~/Pictures/`; click lại để tắt     |
| Kew chạy ngầm   | `Super + M` chọn bài → `Super + W` đóng cửa sổ → bấm `󰒮/󰏤/󰒭` trên Island              | Nhạc vẫn phát ngầm khi đóng cửa sổ; `Super + Shift + M` tắt hẳn session `kew`                |
| Terminal        | `Super + Enter`                                                                         | Alacritty mở được                                                                            |
| Launcher        | `Super + Space`                                                                         | Rofi có theme và ảnh nền                                                                     |
| Window switcher | `Alt + Tab`                                                                             | Radial hiện nhanh, chọn được cửa sổ, đóng xong trả input/focus                               |
| Workspace       | `Super + 1…9`                                                                           | Chuyển đúng workspace                                                                        |
| Đóng cửa sổ     | `Super + W` (`Super + Shift + W` để kill)                                               | Đóng cửa sổ thử                                                                              |
| Dunst           | `notify-send -i dialog-information 'Kiểm tra tiếng Việt' 'Thông báo sau khi khôi phục'` | Thẻ kính mờ, chữ đủ dấu, icon hiển thị đúng                                                  |
| Âm lượng/Độ sáng | Phím tăng/giảm/mute, phím brightness                                                    | Thiết bị đổi thật; OSD cập nhật tại chỗ                                                      |
| Bộ gõ           | Nhấn Shift trái rồi gõ tiếng Việt                                                       | Hoạt động trong ứng dụng GTK/Qt                                                              |
| Clipboard       | Copy đoạn văn rồi `Super + V`                                                           | Hiện lịch sử và dán lại được                                                                 |
| Screenshot      | `Print` / `Super + Print`                                                               | Flameshot mở; lưu được vào `~/images/Screenshots`                                            |
| Khóa màn hình   | `Super + P` rồi chọn khóa                                                               | Khóa được và mở lại bằng mật khẩu                                                            |

Cấu hình bspwm hiện tạo 9 workspace nhưng sxhkd còn binding Super + 0 cho workspace thứ 10. Không coi Super + 0 là phép kiểm tra thành công bắt buộc; muốn dùng workspace thứ 10 cần chỉnh riêng cả cấu hình workspace và tài liệu.

### 8.3 Kiểm thử script có sẵn trong repo

Chạy bằng Python hệ thống, không cần cài thêm test framework:

```bash
cd "$HOME/dotfiles"
/usr/bin/python -B -m unittest discover -s tests -p 'test_*.py' -v
```

Bộ kiểm thử dùng dữ liệu/tiến trình giả lập cho lifecycle và logic. Nó cần tạo Unix socket trong thư mục tạm, nên có thể bị môi trường sandbox chặn. Kết quả này bổ sung cho kiểm tra desktop; không thay thế việc thử font, driver, thiết bị và phím tắt trên máy thật.

<a id="su-co"></a>

## 9. Chẩn đoán sự cố

### 9.1 Tìm đúng log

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

Log chưa tồn tại thường có nghĩa thành phần chưa được chạy hoặc đang dùng runtime khác. Không sao chép PID/socket từ phiên cũ. Polybar lưu PID kèm thời điểm sinh tiến trình; sửa tay PID file không phải cách sửa lỗi daemon.

### 9.2 Bảng xử lý nhanh

| Triệu chứng                              | Kiểm tra                                                          | Cách xử lý                                                                                     |
| ---------------------------------------- | ----------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Stow báo conflict                        | Đường dẫn trong output `stow -n -v`, `ls -ld`, `readlink -f`      | Sao lưu đúng file/parent symlink xung đột rồi dry-run lại; không dùng `--adopt`                |
| Bấm phím không có tác dụng               | `pgrep -a -x sxhkd`; đường dẫn lệnh trong sxhkdrc                 | Khởi động sxhkd nếu chưa có, kiểm tra quyền script và reload sxhkd                             |
| Polybar không thấy                       | `pgrep -a -x polybar`; Ctrl + B                                   | Hai bar ẩn mặc định; gọi chấm rồi click mở thanh, kiểm tra log nếu không hiện                  |
| Polybar lỗi module                       | Log trong `polybar-island/polybar.log`                            | Kiểm tra interface, pin, dependency và đường dẫn script; dùng `launch.sh` sau sửa              |
| Icon ô vuông hoặc bị thay bằng font khác | `fc-match` các font ở mục 7                                       | Cài đúng Nerd Fonts, chạy `fc-cache -f`, nạp lại thành phần                                    |
| Không có blur/animation                  | `pacman -Q picom-ftlabs-git`; diagnostics; tiến trình compositor  | Dùng đúng fork, config đúng đường dẫn và một compositor; không trộn cú pháp fork với official  |
| Rofi thiếu ảnh                           | `test -r` hai file `.jpeg`; tìm `/home/quangnhathung` trong theme | Khôi phục ảnh và sửa đường dẫn tuyệt đối theo home mới                                         |
| Radial không mở                          | `radial-menu --check`, hai log radial                             | Bổ sung GTK4/Cairo/GObject; dùng `/usr/bin/python`, X11 và Picom rules trong repo              |
| Alt + Tab lọt vào ứng dụng dưới          | Binding `alt + ~Tab` và dấu `;` đầu lệnh                          | Giữ nguyên cả hai ký hiệu để sxhkd bàn giao keyboard grab                                      |
| Không gõ được tiếng Việt                 | `fcitx5-diagnose`, `printenv`, configtool                         | Xác nhận module GTK/Qt, môi trường phiên, Unikey; đăng nhập lại                                |
| Không có âm thanh hoặc mic state         | `wpctl status`, `pactl info`, user units                          | Kiểm tra PipeWire/WirePlumber và default sink/source; không chạy audio daemon bằng root        |
| Brightness lỗi                           | `brightnessctl --list`; `DEVICE` trong script                     | Sửa đúng backlight và quyền thiết bị; không áp dụng thiết bị laptop cũ cho máy khác            |
| Wallpaper lỗi phép chia cho 0            | Số file trong `~/images/Wallpapers`                               | Thêm ảnh trước khi gọi next/prev/random                                                        |
| Screenshot không mở                      | File AppImage và quyền thực thi; `--version`                      | Khôi phục đúng file, kiểm tra FUSE nếu có lỗi, hoặc cập nhật tất cả lời gọi sang binary pacman |
| Clipboard không hiện                     | `pgrep -af greenclip`; `command -v greenclip`                     | Cài `rofi-greenclip`, chạy một daemon, kiểm tra theme/binding                                  |
| Tmux báo thiếu TPM                       | `test -x ~/.tmux/plugins/tpm/tpm`                                 | Clone TPM trước, cài plugin bằng Ctrl + A rồi Shift + I                                        |
| Bash báo `pyenv: command not found`      | Dòng init trong `.bashrc`                                         | Thêm guard như mục 5 hoặc tạm bỏ dòng init                                                     |
| mpv đen hình/lỗi decode                  | Thử file với `mpv --hwdec=no`                                     | Điều chỉnh VAAPI/NVDEC/X11 EGL theo driver máy mới                                             |

### 9.3 Kiểm tra Dunst mà không chạy trùng daemon

```bash
pgrep -a -u "$(id -u)" -x dunst
dunstctl reload "$HOME/.config/dunst/dunstrc"
notify-send -u normal 'Kiểm tra Dunst' 'Thông báo tiếng Việt'
```

Nếu chưa có notification daemon, khởi động `dunst -conf ~/.config/dunst/dunstrc` trong terminal để xem lỗi. Nếu có daemon khác sở hữu `org.freedesktop.Notifications`, giải quyết xung đột autostart trước; mở thêm nhiều bản Dunst không giải quyết được.

### 9.4 Mất khả năng thao tác trong desktop

Chuyển sang TTY bằng Ctrl + Alt + F3 nếu desktop không nhận phím, đăng nhập cùng user rồi kiểm tra file cấu hình/log. Có thể tháo symlink của thành phần vừa đổi và phục hồi bản sao lưu theo mục 10. Sau đó quay lại hoặc tạo phiên X11 mới theo cách đăng nhập sẵn có của máy. Không dùng `pkill bspwm` như một lệnh reload thông thường vì nó kết thúc window manager hiện tại.

<a id="hoan-tac"></a>

## 10. Cập nhật và hoàn tác

### 10.1 Cập nhật cấu hình sau này

```bash
repo_root="$HOME/dotfiles"
git -C "$repo_root" status --short
git -C "$repo_root" diff
```

Lưu thay đổi riêng trước khi pull: commit các file cấu hình đã chọn hoặc sao lưu checkout như mục 1. Nếu dùng stash, cân nhắc cả file chưa được theo dõi; không coi stash chỉ nằm trên ổ sắp xóa là bản backup độc lập. Khi working tree đã được xử lý:

```bash
git -C "$repo_root" pull --ff-only
```

Đọc diff, kiểm tra dependency và đường dẫn mới. Khai báo lại danh sách gói/bộ lọc ở mục 6 rồi restow:

```bash
stow -n -v -R -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"
stow -v -R -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"
```

Chỉ thêm `bash` nếu bạn thực sự đã triển khai gói đó. Nạp lại các thành phần liên quan theo bảng ở mục 7, không cần restart toàn bộ bspwm cho mọi thay đổi theme.

### 10.2 Tháo liên kết và phục hồi cấu hình cũ

Trước tiên lưu thay đổi hiện tại trong repo và đóng ứng dụng liên quan. Khai báo cùng `repo_root`, danh sách gói và `stow_options` như khi triển khai. Xem trước thao tác tháo liên kết:

```bash
stow -n -v -D -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"
```

Nếu đúng các đích cần bỏ, chạy lại không có `-n`:

```bash
stow -v -D -d "$repo_root" -t "$HOME" "${stow_options[@]}" \
  "${core_packages[@]}" "${app_packages[@]}"
# Chỉ khi trước đó đã stow Bash
stow -v -D -d "$repo_root" -t "$HOME" "${stow_options[@]}" bash
```

Stow tháo liên kết thuộc các gói và có thể dọn thư mục trống do nó tạo; nguồn cấu hình vẫn nằm trong repo. File thật do ứng dụng tạo mới cần được xem xét riêng, không xóa cả thư mục cấu hình.

Phục hồi từ đường dẫn `config_backup` đã ghi ở mục 6. Ví dụ với Dunst, chỉ chép lại khi đích không còn tồn tại:

```bash
read -r -p 'Đường dẫn thư mục backup cấu hình của đợt triển khai: ' config_backup
restore_target="$HOME/.config/dunst/dunstrc"
if [[ ! -e "$restore_target" && ! -L "$restore_target" ]]; then
  mkdir -p "$(dirname -- "$restore_target")"
  cp -a -- "$config_backup/.config/dunst/dunstrc" "$restore_target"
else
  printf 'Đích còn tồn tại; kiểm tra trước khi khôi phục: %s\n' "$restore_target" >&2
fi
```

Lặp lại với từng file đã sao lưu. Nếu bản sao là symlink tới checkout cũ, bảo đảm checkout đó vẫn tồn tại. Đăng nhập lại sau khi phục hồi các thành phần desktop. Các gói đã cài bằng pacman/AUR không tự bị gỡ khi unstow.

<a id="checklist"></a>

## 11. Checklist rút gọn

**Trước khi cài lại**

- [ ] Có backup repo gồm thay đổi chưa push, lưu ngoài ổ/phân vùng sắp xóa.
- [ ] Đã lưu danh sách gói và phiên bản để đối chiếu.
- [ ] Có ảnh nền/Rofi, AppImage, dữ liệu cá nhân và khóa cần giữ.
- [ ] Đã thử đọc bản backup từ nơi lưu độc lập.

**Triển khai**

- [ ] Máy có phiên X11/bspwm dùng được, tài khoản user/sudo và mạng.
- [ ] Gói official, Picom fork, Greenclip, font và GTK4/Cairo đã có.
- [ ] Repo nằm ổn định tại `~/dotfiles`; đã kiểm tra trạng thái Git.
- [ ] Ảnh nền tồn tại; home, Wi-Fi, pin, backlight và profile phù hợp máy mới.
- [ ] Đã sao lưu conflict, dry-run Stow sạch, dùng đúng bộ lọc.
- [ ] Liên kết và quyền thực thi đúng; Bash chỉ triển khai sau khi rà soát.
- [ ] Môi trường Fcitx5, audio user services và TPM đã hoàn tất.
- [ ] Đã đăng nhập lại và chạy checklist chức năng ở mục 8.
- [ ] Đã lưu các chỉnh sửa riêng của máy mới và cập nhật bản backup.

Sau lần triển khai thành công, ghi thêm ngày triển khai, commit repo, kernel/driver và những giá trị phần cứng đã đổi vào ghi chú cá nhân. Đây là thông tin cần nhất để lần khôi phục tiếp theo đi đúng cấu hình đã dùng được.
