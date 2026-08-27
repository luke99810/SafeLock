"""
SafeLock - 安全锁屏工具
作者: Lukeclaw
方案: 全屏tkinter窗口 + 全局钩子(仅拦截系统快捷键) + Entry密码输入
"""

import ctypes
import ctypes.wintypes
import threading
import sys
import os
import hashlib
import json

import pystray
from PIL import Image, ImageDraw

# ─── 配置 ─────────────────────────────────────────────────────
#
# ★ 配置**不能**放在程序旁边。
#
#   PyInstaller 单文件模式下，程序启动时把自己解压到临时目录
#   （%TEMP%\_MEIxxxxx），`__file__` 指向的是那里；而那个目录在进程
#   退出时被删掉。
#
#   于是症状是：改密码时提示「已更新」、当次也确实能用，一重启就变回
#   默认密码 —— 而且全程没有任何报错。写入是成功的，只是写进了一个
#   马上要消失的地方。
#
#   放到 %APPDATA%\SafeLock\ 下：这是每个用户可写、且不会被清理的位置。
#   即便以管理员身份运行（本程序要求如此），写的也仍是当前用户的目录。

APP_NAME = "SafeLock"
DEFAULT_CONFIG = {
    "password_hash": hashlib.sha256("1234".encode()).hexdigest(),
    "hint": "default password: 1234",
}


def _config_dir():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, APP_NAME)


CONFIG_FILE = os.path.join(_config_dir(), "config.json")


def _legacy_config_paths():
    """旧版本把配置写在哪些地方。

    ★ 迁移一次，不是丢掉重来。

      老用户可能已经改过密码。直接换位置会让他们下次启动发现密码
      变回了 1234 —— 那正是这次要修的毛病，不能在修它的时候又制造一次。
    """

    paths = []
    # 源码运行时：脚本旁边
    paths.append(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "config.json"))
    # 打包运行时：exe 旁边（有些用户手工放过一份）
    if getattr(sys, "frozen", False):
        paths.append(os.path.join(
            os.path.dirname(os.path.abspath(sys.executable)), "config.json"))
    return paths


def _looks_usable(cfg):
    """配置里的密码哈希是不是一个能用的 SHA-256。

    ★ 手工编辑坏了的配置，与「没有配置」必须区分。

      两者都回落到默认密码的话，一次手滑就把锁屏密码悄悄变回 1234，
      而界面上一切正常 —— 使用者不会知道自己的锁已经形同虚设。
    """

    if not isinstance(cfg, dict):
        return False
    h = cfg.get("password_hash")
    return (isinstance(h, str) and len(h) == 64
            and all(c in "0123456789abcdef" for c in h.lower()))


#: 启动时若配置损坏，记下原因；托盘就绪后提示使用者。
config_warning = ""


def load_config():
    global config_warning

    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if _looks_usable(cfg):
                return cfg
            reason = "文件内容不是有效的配置（password_hash 缺失或格式不对）"
        except Exception as exc:
            reason = f"文件无法解析（{type(exc).__name__}: {exc}）"

        # ★ 不静默重置。把坏文件留档、告诉使用者，再回到默认密码。
        #   静默回落等于把锁悄悄换成了众所周知的那把钥匙。
        backup = ""
        try:
            from datetime import datetime
            backup = CONFIG_FILE + ".bad-" + datetime.now().strftime("%Y%m%d-%H%M%S")
            os.replace(CONFIG_FILE, backup)
        except Exception:
            backup = ""
        config_warning = (
            f"配置文件读不出来，密码已回到默认值 1234。\n\n"
            f"原因：{reason}\n"
            f"位置：{CONFIG_FILE}\n"
            + (f"损坏的文件已留档为：\n{backup}\n\n" if backup else "\n")
            + "请立即通过托盘菜单重新设置密码。"
        )
        return DEFAULT_CONFIG.copy()

    # 没有配置 —— 可能是首次运行，也可能是旧版本留在别处
    for old in _legacy_config_paths():
        if not os.path.exists(old):
            continue
        try:
            with open(old, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if _looks_usable(cfg):
                save_config(cfg)
                return cfg
        except Exception:
            continue

    return DEFAULT_CONFIG.copy()


def save_config(cfg):
    """写配置。

    ★ 先写临时文件再替换。

      直接覆写时，如果在写到一半崩溃/断电，留下的是一个被截断的
      JSON —— 下次启动读不出来，密码回到默认值。
      而这个工具的用途决定了它经常在异常状态下被结束。
    """

    d = _config_dir()
    os.makedirs(d, exist_ok=True)
    tmp = CONFIG_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, CONFIG_FILE)


def hash_password(pwd):
    return hashlib.sha256(pwd.encode()).hexdigest()


# ─── 全局状态 ─────────────────────────────────────────────────
config = load_config()
is_locked = False
tray_icon = None
lock_hwnd = None


# ─── Win32 常量 ───────────────────────────────────────────────
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
LLKHF_ALTDOWN = 0x20
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
WM_MOUSEMOVE = 0x0200

VK_LWIN = 0x5B
VK_RWIN = 0x5C
VK_TAB = 0x09
VK_F4 = 0x73
VK_ESCAPE = 0x1B

HOOKPROC = ctypes.WINFUNCTYPE(
    ctypes.c_long, ctypes.c_int, ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM
)


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", ctypes.wintypes.DWORD),
        ("scanCode", ctypes.wintypes.DWORD),
        ("flags", ctypes.wintypes.DWORD),
        ("time", ctypes.wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


kb_hook = None
mouse_hook = None


# ─── 键盘钩子：只拦截系统快捷键，其他按键全部放行 ─────────────
def kb_hook_proc(nCode, wParam, lParam):
    if nCode >= 0 and is_locked:
        kb = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
        vk = kb.vkCode
        flags = kb.flags

        # 只拦截系统快捷键
        if vk in {VK_LWIN, VK_RWIN}:
            return 1  # 拦截 Win 键
        if vk == VK_ESCAPE:
            return 1  # 拦截 Esc（防关闭）
        if vk == VK_F4 and (flags & LLKHF_ALTDOWN):
            return 1  # 拦截 Alt+F4
        if vk == VK_TAB and (flags & LLKHF_ALTDOWN):
            return 1  # 拦截 Alt+Tab

        # 其他所有按键（包括字母数字、Backspace、Enter等）全部放行！
        # 让 tkinter 自己处理键盘事件

    return user32.CallNextHookEx(kb_hook, nCode, wParam, lParam)


# ─── 鼠标钩子：锁屏时拦截所有鼠标事件 ────────────────────────
def mouse_hook_proc(nCode, wParam, lParam):
    if nCode >= 0 and is_locked:
        return 1  # 拦截所有鼠标
    return user32.CallNextHookEx(mouse_hook, nCode, wParam, lParam)


_kb_proc = HOOKPROC(kb_hook_proc)
_mouse_proc = HOOKPROC(mouse_hook_proc)


def install_hooks():
    global kb_hook, mouse_hook
    kb_hook = user32.SetWindowsHookExW(
        WH_KEYBOARD_LL, _kb_proc, kernel32.GetModuleHandleW(None), 0
    )
    mouse_hook = user32.SetWindowsHookExW(
        WH_MOUSE_LL, _mouse_proc, kernel32.GetModuleHandleW(None), 0
    )


def uninstall_hooks():
    global kb_hook, mouse_hook
    if kb_hook:
        user32.UnhookWindowsHookEx(kb_hook)
        kb_hook = None
    if mouse_hook:
        user32.UnhookWindowsHookEx(mouse_hook)
        mouse_hook = None


# ─── 锁屏窗口 ─────────────────────────────────────────────────
def create_lock_window():
    global is_locked, lock_hwnd

    is_locked = True

    import tkinter as tk

    root = tk.Tk()
    root.title("SafeLock")
    # ★ 窗口图标失败不影响锁屏 —— 外观问题不该阻断功能。
    try:
        if os.path.exists(ICON_ICO):
            root.iconbitmap(ICON_ICO)
    except Exception:
        pass
    root.attributes("-fullscreen", True)
    root.attributes("-topmost", True)
    root.configure(bg="#1A1A2E")

    # 阻止窗口被关闭
    root.protocol("WM_DELETE_WINDOW", lambda: None)

    # ── 界面布局 ──
    container = tk.Frame(root, bg="#1A1A2E")
    container.place(relx=0.5, rely=0.5, anchor="center")

    card = tk.Frame(
        container, bg="#16213E", padx=40, pady=30,
        highlightbackground="#E94560", highlightthickness=2,
    )
    card.pack()

    tk.Label(card, text="SafeLock", font=("Arial", 32, "bold"),
             fg="#E94560", bg="#16213E").pack(pady=(0, 5))
    tk.Label(card, text="Screen Locked", font=("Arial", 13),
             fg="#8888AA", bg="#16213E").pack(pady=(0, 20))
    tk.Label(card, text="Enter Password:", font=("Arial", 12),
             fg="#8888AA", bg="#16213E").pack(anchor="w", pady=(0, 5))

    # 密码输入框 - 用真正的 Entry 组件
    pwd_entry = tk.Entry(
        card, font=("Consolas", 18), fg="#FFFFFF", bg="#1A1A3E",
        insertbackground="#FFFFFF", show="\u2022",  # 圆点显示密码
        relief="solid", bd=1, highlightthickness=0,
    )
    pwd_entry.pack(fill="x", ipady=8, pady=(0, 10))
    pwd_entry.focus_set()

    # 错误提示
    err_label = tk.Label(card, text="", font=("Arial", 11),
                         fg="#E94560", bg="#16213E")
    err_label.pack(pady=(0, 5))

    tk.Label(card, text="Press Enter to unlock", font=("Arial", 11),
             fg="#8888AA", bg="#16213E").pack(pady=(10, 0))

    # ── 密码验证逻辑 ──
    def on_enter(event):
        global is_locked
        pwd = pwd_entry.get()
        if hash_password(pwd) == config.get("password_hash"):
            # 解锁
            is_locked = False
            uninstall_hooks()
            try:
                root.destroy()
            except Exception:
                pass
        else:
            err_label.config(text="Password incorrect!")
            pwd_entry.delete(0, "end")
            pwd_entry.focus_set()

    def on_key(event):
        # 清除错误提示
        if err_label.cget("text"):
            err_label.config(text="")

    pwd_entry.bind("<Return>", on_enter)
    pwd_entry.bind("<Key>", on_key)

    # ── 窗口置顶 ──
    def force_top():
        if not is_locked:
            return
        try:
            hwnd = root.winfo_id()
            if hwnd:
                # SWP_NOMOVE=0x0002 | SWP_NOSIZE=0x0001 | SWP_NOACTIVATE=0x0010
                user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0003 | 0x0010)
        except Exception:
            pass
        try:
            root.after(500, force_top)
        except Exception:
            pass

    # 安装全局钩子
    install_hooks()

    # 延迟一帧确保窗口已创建再获取HWND
    root.update_idletasks()
    root.focus_force()
    pwd_entry.focus_set()
    root.after(100, force_top)

    # 持续确保 Entry 有焦点（因为鼠标被拦截了无法点击聚焦）
    def keep_focus():
        if not is_locked:
            return
        try:
            pwd_entry.focus_set()
        except Exception:
            pass
        try:
            root.after(200, keep_focus)
        except Exception:
            pass

    root.after(300, keep_focus)

    # 运行主循环
    try:
        root.mainloop()
    except Exception:
        pass
    finally:
        # 确保 is_locked 一定会被重置，防止卡死
        is_locked = False
        uninstall_hooks()


# ─── 托盘图标 ─────────────────────────────────────────────────
def resource_path(rel):
    """取打包内资源的真实路径。

    ★ 这里与配置正好相反：资源**要**在 `_MEIPASS` 里找。

      配置是要留下来的，所以放 %APPDATA%；图标是随程序走的只读资源，
      它就在解压目录里。两者用同一个路径算法的话，必然有一个是错的 ——
      而原来的代码两件事都指向 `__file__`。
    """

    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(
        os.path.abspath(__file__))
    return os.path.join(base, rel)


ICON_PNG = resource_path(os.path.join("assets", "icon.png"))
ICON_ICO = resource_path(os.path.join("assets", "icon.ico"))


def _fallback_icon_image():
    """图标文件缺失时现画一个。

    ★ 图标读不出来不该让程序起不来。

      托盘图标是外观，密码锁才是功能。为了一个 PNG 让整个工具
      打不开，代价与收益完全不成比例。
    """

    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([10, 28, 54, 56], radius=6, fill=(30, 58, 95, 255))
    draw.arc([16, 8, 48, 36], start=0, end=180, fill=(200, 210, 225, 255), width=8)
    draw.ellipse([27, 36, 37, 46], fill=(64, 224, 208, 255))
    return img


def create_tray_icon_image():
    try:
        return Image.open(ICON_PNG).convert("RGBA")
    except Exception:
        return _fallback_icon_image()


def change_password():
    import tkinter as tk
    from tkinter import simpledialog, messagebox

    root = tk.Tk()
    root.withdraw()
    try:
        if os.path.exists(ICON_ICO):
            root.iconbitmap(ICON_ICO)
    except Exception:
        pass

    old = simpledialog.askstring("SafeLock", "Enter current password:", show="*", parent=root)
    if not old or hash_password(old) != config.get("password_hash"):
        if old:
            messagebox.showerror("Error", "Wrong password!", parent=root)
        root.destroy()
        return

    new = simpledialog.askstring("SafeLock", "Enter new password:", show="*", parent=root)
    if not new:
        root.destroy()
        return

    confirm = simpledialog.askstring("SafeLock", "Confirm new password:", show="*", parent=root)
    if new != confirm:
        messagebox.showerror("Error", "Passwords do not match!", parent=root)
        root.destroy()
        return

    config["password_hash"] = hash_password(new)
    config["hint"] = ""
    save_config(config)
    messagebox.showinfo("SafeLock", "Password updated!", parent=root)
    root.destroy()


def first_run_dialog():
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo(
        "SafeLock",
        "Welcome to SafeLock!\n\n"
        "Default password: 1234\n\n"
        "Right-click tray icon to lock screen.\n"
        "Please change your password ASAP!\n\n"
        f"Config file:\n{CONFIG_FILE}",
        parent=root,
    )
    root.destroy()


def config_warning_dialog(text):
    """配置损坏时的提示。

    ★ 用警告框，不是信息框，也不写进日志了事。

      密码悄悄回到 1234 而使用者不知道，是这个工具能出的最坏的事 ——
      锁还在，钥匙换成了众所周知的那把。
    """

    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    messagebox.showwarning("SafeLock - 密码已重置", text, parent=root)
    root.destroy()


def on_lock(icon, item):
    global is_locked
    if not is_locked:
        t = threading.Thread(target=create_lock_window, daemon=True)
        t.start()


def on_change_pwd(icon, item):
    t = threading.Thread(target=change_password, daemon=True)
    t.start()


def on_quit(icon, item):
    global is_locked
    if is_locked:
        return  # 锁屏中不允许退出
    icon.stop()
    sys.exit(0)


# ─── 入口 ─────────────────────────────────────────────────────
if __name__ == "__main__":
    # ★ 顺序要紧：先把配置落到盘上，再决定弹哪个框。
    #
    #   load_config() 在模块加载时已经跑过：它可能已经从旧位置迁移过来
    #   （那种情况下文件已存在，不该再当成首次运行去弹欢迎框）。
    if not os.path.exists(CONFIG_FILE):
        save_config(config)
        threading.Timer(0.5, first_run_dialog).start()

    if config_warning:
        threading.Timer(0.5, config_warning_dialog, args=(config_warning,)).start()

    icon_image = create_tray_icon_image()
    menu = pystray.Menu(
        pystray.MenuItem("Lock Screen", on_lock, default=True),
        pystray.MenuItem("Change Password", on_change_pwd),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Exit", on_quit),
    )
    tray_icon = pystray.Icon("SafeLock", icon_image, "SafeLock", menu)
    tray_icon.run()
