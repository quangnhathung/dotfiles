# Triển khai và khôi phục dotfiles trên Arch Linux

Hướng dẫn này dùng để đưa bộ dotfiles hiện tại vào một tài khoản Arch mới hoặc khôi phục lại desktop sau khi cài lại hệ thống. Kết quả là môi trường **bspwm/X11**, Rofi, Dunst và Polybar Mocha Glass, radial window switcher, âm thanh, bộ gõ tiếng Việt và các ứng dụng có cấu hình trong repo.

**Điểm bắt đầu:** Arch đã hoạt động, có mạng, tài khoản thường có `sudo`, driver đồ họa phù hợp và cách đăng nhập vào phiên X11/bspwm. Phần cài Arch, phân vùng, bootloader, login manager và môi trường lập trình nằm ngoài quy trình này.

Các đường dẫn mặc định trong hướng dẫn là `~/dotfiles` và `~/.config`. Chạy lệnh bằng **Bash của người dùng thường**; chỉ các lệnh ghi rõ `sudo` mới cần quyền quản trị. Nếu vừa mở terminal mới, khai báo lại biến/array của bước đang làm. Đọc hết một bước trước khi chạy lệnh.

Đối chiếu cấu hình ngày **2026-10-15**. Arch là rolling release: kiểm tra tên gói và hướng dẫn upstream khi triển khai ở thời điểm khác; danh sách phiên bản sao lưu dùng để tra cứu, không phải yêu cầu hạ phiên bản hàng loạt.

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

| Gói Stow            | Đích chính                              | Vai trò và điều kiện                                                     |
| ------------------- | --------------------------------------- | ------------------------------------------------------------------------ |
| `bspwm`             | `~/.config/bspwm`                       | Workspace, window rules và autostart desktop                             |
| `sxhkd`             | `~/.config/sxhkd`                       | Phím tắt; cần các script trong `local`                                   |
| `local`             | `~/.local/bin`                          | Radial menu, wallpaper, volume, brightness, power menu, Chrome picker    |
| `alacritty`         | `~/.config/alacritty`                   | Terminal mở bằng Super + Enter                                           |
| `rofi`              | `~/.config/rofi`                        | Launcher, window switcher, power menu, clipboard; cần ảnh nền ngoài repo |
| `picom`             | `~/.config/picom`                       | Blur, opacity, animation; cấu hình dùng fork `picom-ftlabs-git`          |
| `dunst`             | `~/.config/dunst`                       | Thông báo và OSD âm lượng/độ sáng                                        |
| `polybar`           | `~/.config/polybar`                     | Ctrl + B gọi chấm, click mở thanh; sau 120 giây thu về chấm              |
| `fcitx5`            | `~/.config/fcitx5`                      | Layout US và Unikey; cần thêm môi trường input method                    |
| `btop`, `fastfetch` | `~/.config/btop`, `~/.config/fastfetch` | Công cụ xem trạng thái hệ thống                                          |
| `kew`               | `~/.config/kew`                         | Player dùng `~/Musics`; cache thư viện không cần triển khai              |
| `mpv`               | `~/.config/mpv`                         | Cấu hình phát video có phần phụ thuộc GPU                                |
| `thunar`, `xfce4`   | `~/.config/Thunar`, `~/.config/xfce4`   | Thunar, custom action, thiết lập xfconf                                  |
| `gthumb`            | `~/.config/gthumb`                      | Bộ lọc ảnh; bỏ lịch sử file của máy cũ                                   |
| `tmux`              | `~/.tmux.conf`                          | Cấu hình tmux; TPM được cài riêng                                        |
| `bash`              | `~/.bashrc`                             | Tùy chọn; cần rà soát đường dẫn home và dòng khởi tạo pyenv              |

**Các mục loại khỏi triển khai mặc định:**

- `fcitx/`: chứa dữ liệu D-Bus của Fcitx cũ gắn với machine ID; bộ gõ đang dùng là `fcitx5/`.
- `gnupg/`, `vim/`: không có cấu hình được Git theo dõi để khôi phục.
- `local/.local/bin/codex`: symlink tới bộ cài ngoài repo; `blackbox` và `blackbox.mjs`: launcher/công cụ riêng; `agy`: file local bị Git ignore. Chúng không phải dependency desktop.
- `*.bak`, Kew `library.dat`, gThumb `history.xbel`, Fcitx5 `cached_layouts`: dữ liệu sao lưu/cache/lịch sử.

**`.gitignore` không phải danh sách ignore của Stow.** Các lệnh ở mục 6 dùng danh sách gói rõ ràng, `--no-folding` và bộ lọc riêng để những file trên thực sự không được liên kết vào home.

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
  bspwm sxhkd polybar rofi alacritty dunst feh \
  xorg-xinput xorg-xsetroot xorg-xprop xorg-xrandr xdotool \
  libnotify polkit-gnome brightnessctl util-linux coreutils

# Radial menu: dùng Python hệ thống cùng GTK4/Cairo
sudo pacman -S --needed python python-gobject python-cairo gtk4 libx11 libxext

# Audio: wpctl, pactl và giao diện tương thích PulseAudio cho Polybar
sudo pacman -S --needed pipewire pipewire-audio pipewire-pulse \
  pipewire-alsa wireplumber libpulse pavucontrol playerctl

# Font và icon
sudo pacman -S --needed fontconfig noto-fonts adwaita-fonts \
  ttf-jetbrains-mono-nerd ttf-nerd-fonts-symbols \
  papirus-icon-theme adwaita-icon-theme

# Bộ gõ tiếng Việt
sudo pacman -S --needed fcitx5 fcitx5-unikey fcitx5-gtk fcitx5-qt fcitx5-configtool

# Ứng dụng có cấu hình trong repo
sudo pacman -S --needed btop fastfetch mpv kew tmux thunar gthumb \
  exo xfconf xfce4-settings thunar-volman gvfs tumbler slock
```

`ttf-jetbrains-mono-nerd` là tên gói font official hiện tại; `kew` cũng nằm trong Extra, nên không cần cài qua AUR. Radial menu dùng thêm **Adwaita Sans** và **Symbols Nerd Font**. Tham khảo [gói JetBrains Nerd](https://archlinux.org/packages/extra/any/ttf-jetbrains-mono-nerd/), [Symbols Nerd Font](https://archlinux.org/packages/extra/any/ttf-nerd-fonts-symbols/), [Kew](https://archlinux.org/packages/extra/x86_64/kew/) và [Unikey](https://archlinux.org/packages/extra/x86_64/fcitx5-unikey/).

| Lệnh/thư viện       | Gói cung cấp                             | Dùng ở đâu                                  |
| ------------------- | ---------------------------------------- | ------------------------------------------- |
| `bspc`              | `bspwm`                                  | Window manager, radial menu                 |
| `xprop`, `xdotool`  | `xorg-xprop`, `xdotool`                  | Radial menu, nâng Polybar, clipboard        |
| `notify-send`       | `libnotify`                              | Thông báo script                            |
| `wpctl`             | `wireplumber`                            | Âm lượng/micro                              |
| `pactl`             | `libpulse`                               | Trạng thái ứng dụng thu âm                  |
| `flock`, `timeout`  | `util-linux`, `coreutils`                | Khóa peek và giới hạn thời gian query       |
| `gi`, `cairo`, GTK4 | `python-gobject`, `python-cairo`, `gtk4` | Renderer radial menu                        |
| `exo-open`          | `exo`                                    | Custom action Open Terminal Here của Thunar |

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
git clone https://github.com/quangnhathung/dotfiles.git "$HOME/dotfiles"
repo_root="$HOME/dotfiles"
git -C "$repo_root" status --short
```

Nếu khôi phục từ bản sao có thay đổi chưa push, chép `repository` đã sao lưu về `~/dotfiles` thay vì clone đè lên nó. Kiểm tra `git status`, `git log -1` và so với `git-commit.txt`. Repo này phải được giữ ở vị trí ổn định vì các cấu hình đang dùng sẽ liên kết về đây.

### 4.2 Ảnh và thư mục dữ liệu

```bash
mkdir -p "$HOME/images/Wallpapers" "$HOME/images/Theme" \
  "$HOME/images/Screenshots" "$HOME/Musics"
```

Khôi phục hoặc chuẩn bị các file sau:

| Tài nguyên                 | Yêu cầu                                          |
| -------------------------- | ------------------------------------------------ |
| `~/images/Wallpapers/`     | Có ít nhất một ảnh hợp lệ; chỉ nên chứa file ảnh |
| `~/images/Theme/rofi.jpeg` | Nền launcher Rofi                                |
| `~/images/Theme/menu.jpeg` | Nền power menu                                   |
| `~/images/Screenshots/`    | Có quyền ghi để lưu ảnh chụp                     |
| `~/Musics/`                | Có file nhạc nếu muốn sử dụng Kew                |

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
core_packages=(alacritty bspwm dunst fcitx5 local mac-dock picom polybar rofi sxhkd)
app_packages=(btop fastfetch gthumb kew mpv thunar tmux xfce4)
stow_options=(
  --no-folding
  '--ignore=(^|/).*\.bak$'
  '--ignore=(^|/)(library\.dat|history\.xbel|cached_layouts)$'
  '--ignore=(^|/)(codex|blackbox|blackbox\.mjs|agy)$'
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
chmod +x "$repo_root/polybar/.config/polybar/launch.sh" \
  "$repo_root/polybar/.config/polybar/peek.sh" \
  "$repo_root/polybar/.config/polybar/scripts/gpu.sh" \
  "$repo_root/polybar/.config/polybar/scripts/mic.sh"
chmod +x "$repo_root/local/.local/bin/radial-menu" \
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

### 7.1 Font, icon và radial menu

```bash
fc-cache -f
fc-match 'Noto Sans'
fc-match 'JetBrainsMono Nerd Font'
fc-match 'Adwaita Sans'
fc-match 'Symbols Nerd Font'
/usr/bin/python "$HOME/.local/bin/radial-menu" --check
```

`fc-match` cần trả đúng họ font thay vì font fallback khác. Radial check phải in `OK: GTK ... Cairo ... X11`; lệnh này kiểm tra dependency, không mở menu. Dùng `/usr/bin/python` vì launcher hiện dùng Python hệ thống, không phải interpreter từ pyenv/venv.

Icon ứng dụng dựa vào icon theme và file `.desktop`. Cài `papirus-icon-theme`/Adwaita; ứng dụng tự cài không có `.desktop` có thể xuất hiện bằng icon dự phòng.

Hiệu ứng Polybar mở từ tâm cần `/usr/bin/python`, `libx11`, `libxext`, `xdotool` và extension X11 Shape. Ctrl + B gọi chấm đứng yên ở giữa mép trên; click chấm mở thanh và bắt đầu timer 120 giây khi mở hoàn toàn, sau đó thu về chấm. Nút `<` cuối thanh bên phải thu về orb ngay và hủy timer cũ; Ctrl + B khi đang hiện sẽ ẩn cả cụm. `launch.sh`/đăng nhập mới luôn bắt đầu ẩn cả hai bar. Cấu hình Picom loại Polybar khỏi zoom/fade, đồng thời bỏ blur và shadow riêng cho cửa sổ dot. Thanh hé lộ trong 1 giây, thu lại trong 1 giây; chữ giữ nguyên tỷ lệ. Có thể thử tắt animation bằng `POLYBAR_ANIMATION=0 ~/.config/polybar/peek.sh`. Khi helper lỗi, script tự chuyển trạng thái tức thời và ghi lý do vào log Polybar. Thời lượng chỉnh tại `OPEN_SECONDS` và `CLOSE_SECONDS` trong `polybar/.config/polybar/scripts/reveal.py`.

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
- Kew dùng `~/Musics`; mở player rồi kiểm tra `playerctl -l`. Module nhạc trên Polybar được cấu hình cho player tên `kew`, tự ẩn khi player không chạy.
- Thunar có custom action qua `exo-open --launch TerminalEmulator`; nếu chưa chọn terminal mặc định, mở `xfce4-mime-settings` (gói `xfce4-settings`) và chọn Alacritty trong Preferred Applications. Phần chọn ứng dụng mặc định đã chuyển từ Exo sang xfce4-settings; xem [tài liệu Xfce](https://docs.xfce.org/xfce/exo/preferred-applications). Thoát Thunar/ứng dụng Xfce trước khi khôi phục các file xfconf để tránh bị tiến trình cũ ghi đè.
- Chrome picker dùng tên thư mục profile, không dùng tên hiển thị của tài khoản. Chỉ thử sau khi `google-chrome-stable` và các profile đã tồn tại.

```bash
read -r -p 'Đường dẫn đầy đủ tới ảnh khóa màn hình: ' lock_image
if test -f "$lock_image"; then
  betterlockscreen -u "$lock_image"
fi
```

### 7.6 Nạp cấu hình desktop

**Sau triển khai lần đầu, đăng xuất rồi đăng nhập lại vào phiên bspwm hiện có.** Cách này nạp đồng thời môi trường bộ gõ và các tiến trình autostart. `bspwmrc` sẽ gọi sxhkd, radial daemon, Picom, Polybar, Dunst, wallpaper, Flameshot, Greenclip, Fcitx5 và polkit agent.

Khi chỉ sửa một thành phần trong phiên đã hoạt động, dùng lệnh riêng:

| Thành phần  | Lệnh nạp lại                                  | Điều kiện                                                       |
| ----------- | --------------------------------------------- | --------------------------------------------------------------- |
| sxhkd       | `pkill -USR1 -u "$(id -u)" -x sxhkd`          | Daemon đang chạy                                                |
| Polybar     | `~/.config/polybar/launch.sh`                 | Khởi động lại island và để ẩn                                   |
| Mac Dock    | `~/.local/bin/mac-dock-toggle --status`       | Dock GTK hiển thị mặc định; chỉ scroll khi nội dung vượt 90%; `Super + D` để hiện/ẩn |
| Dunst       | `dunstctl reload ~/.config/dunst/dunstrc`     | Dunst đang sở hữu notification service                          |
| Picom fork  | `pkill -USR1 -u "$(id -u)" -x picom`          | Tiến trình đang chạy với config này; kiểm tra diagnostics trước |
| Radial menu | `radial-menu-toggle --stop`, sau đó `--start` | Dùng đường dẫn đầy đủ dưới `~/.local/bin` nếu chưa có PATH      |
| Tmux        | `tmux source-file ~/.tmux.conf`               | Có tmux server                                                  |

`bspc wm -r` chạy lại `bspwmrc`. Picom, polkit agent, Flameshot và Greenclip trong file này chưa có guard chống khởi động lặp, nên không dùng reload toàn bộ bspwm như cách reload mọi theme. Nếu cần sửa workspace/window rules, lưu công việc và dùng phiên đăng nhập mới.

<a id="nghiem-thu"></a>

## 8. Đăng nhập lại và kiểm tra nghiệm thu

### 8.1 Kiểm tra không làm thay đổi thiết bị

```bash
printf 'Session=%s Display=%s\n' "${XDG_SESSION_TYPE:-unknown}" "${DISPLAY:-unset}"
bspc query -D --names
pgrep -a -u "$(id -u)" -x sxhkd
pgrep -a -u "$(id -u)" -x picom
pgrep -a -u "$(id -u)" -x polybar
pgrep -a -u "$(id -u)" -x dunst
pgrep -a -u "$(id -u)" -x fcitx5
"$HOME/.local/bin/radial-menu-toggle" --status
picom --config "$HOME/.config/picom/picom.conf" --diagnostics
```

Kết quả mong đợi: X11 có `DISPLAY`, bspwm liệt kê **I đến IX**, các daemon chính có mặt, radial báo ready. Polybar chạy nhưng ẩn mặc định là trạng thái đúng.

### 8.2 Kiểm tra chức năng bằng tay

| Kiểm tra        | Thao tác                                                                                | Kết quả cần đạt                                                                      |
| --------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| Terminal        | Super + Enter                                                                           | Alacritty mở được                                                                    |
| Launcher        | Super + Space                                                                           | Rofi có theme và ảnh nền                                                             |
| Mac Dock        | Super + D                                                                               | Dock GTK trượt lên/xuống, icon ghim và ứng dụng đang chạy                             |
| Window switcher | Alt + Tab                                                                               | Radial hiện nhanh, chọn được cửa sổ, đóng xong trả input/focus                       |
| Workspace       | Super + 1…9                                                                             | Chuyển đúng workspace                                                                |
| Đóng cửa sổ     | Super + W                                                                               | Đóng cửa sổ thử; Super + Shift + W là kill                                           |
| Focus hướng     | Super + phím hướng **keypad**                                                           | Binding thực tế dùng `KP_Left/KP_Down/KP_Up/KP_Right`                                |
| Polybar         | Ctrl + B; click chấm; bấm nút `<` hoặc chờ 120 giây; Ctrl + B                   | Chấm đứng yên, mở thanh rồi thu về chấm; phím tắt ẩn hoàn toàn                       |
| Nội dung bar    | Quan sát user/Wi-Fi/CPU/RAM/SWAP/GPU/audio/pin/ngày giờ; đối chiếu `free -h` | RAM/SWAP là dung lượng đang dùng, cập nhật mỗi 2 giây; không lỗi icon/script, mic/nhạc chỉ hiện khi hoạt động |
| Dunst           | `notify-send -i dialog-information 'Kiểm tra tiếng Việt' 'Thông báo sau khi khôi phục'` | Thẻ kính mờ, chữ đủ dấu, icon hiển thị đúng                                          |
| Âm lượng        | Phím tăng/giảm/mute                                                                     | Thiết bị đổi thật; OSD cập nhật tại chỗ và đóng sau 2 giây                           |
| Độ sáng         | Phím brightness                                                                         | Màn hình thay đổi và OSD đúng phần trăm                                              |
| Bộ gõ           | Thử Shift trái rồi gõ tiếng Việt                                                        | Hoạt động trong ứng dụng cần dùng                                                    |
| Clipboard       | Copy đoạn văn rồi Super + V                                                             | Hiện lịch sử và dán lại được                                                         |
| Screenshot      | Print                                                                                   | Flameshot mở; lưu được vào `~/images/Screenshots`                                    |
| Nhạc            | Mở Kew và phát bài                                                                      | Polybar hiện tên bài; click/scroll hoạt động                                         |
| Khóa màn hình   | Super + P rồi chọn khóa                                                                 | Khóa được và mở lại bằng mật khẩu; lưu công việc trước khi thử                       |
| Thunar          | Open Terminal Here                                                                      | Mở terminal tại thư mục được chọn                                                    |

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
