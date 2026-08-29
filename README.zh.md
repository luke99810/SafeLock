[中文](README.zh.md) | [English](README.md)

# SafeLock — 非破坏性 Windows 屏幕锁

> 隐藏屏幕内容并屏蔽所有输入，后台进程持续运行。密码解锁，无需注销或中断会话。

---

## 应用场景

SafeLock 针对一类具体的操作需求：在**短暂的非交互离席期间**保护工作站的屏幕与输入，同时不终止、不挂起当前会话。它以全屏遮罩遮蔽显示内容、抑制全部输入设备，而所有前台与后台进程不受干扰地继续执行。

**1 · 企业与科研计算。** 执行长时计算负载的组织——大语言模型推理与智能体（Agent）工作流、深度学习模型训练、科学仿真与渲染——要求运行过程连续、不可中断。操作人员常在用餐、换班或下班等时段短暂离席，此时工作站的显示与输入设备不应处于暴露状态；注销或关机将中断负载，而常规会话锁又可能挂起仍需用于可视化监控的显示输出。SafeLock 提供了一种轻量、非破坏的短时隐私保护机制：显示内容被遮罩覆盖，输入设备被全面抑制，前台负载继续运行。

**2 · 学术与自习环境。** 在图书馆、自习室、实验室与开放式办公区等共享空间中，学生与研究人员经常接触尚未公开或涉密的内容——研究数据、论文草稿、源代码与个人记录，这些内容不应被路过者看到。SafeLock 支持一键式隐私保护，无需关闭应用或注销即可安全地短暂离开。

**3 · 共享与公共工作站。** 一体机、实验仪器控制终端与常开的共享计算机可在操作人员离席期间被临时屏蔽，防止未经授权的查看与篡改。

**4 · 一般短时离席隐私。** 任何需要短暂离开已解锁机器的用户——开会、取件或休息——都可启用 SafeLock 来保护屏幕免受视觉暴露与物理输入，且不打断当前会话。

> **显示电源管理。** SafeLock 隐藏屏幕内容并抑制输入，但不修改系统电源策略。在需要显示持续常亮的场景（如可视化监控训练进度）中，请将 SafeLock 与防睡眠工具配合使用。

---

## 功能特性

| 功能 | 说明 |
|---------|-------------|
| 全屏遮罩 | 覆盖整个屏幕，不切换用户会话；后台任务正常运行 |
| 输入屏蔽 | 全局低级钩子拦截所有鼠标输入与系统快捷键 |
| 快捷键盾 | 拦截 Win 键、Alt+F4、Alt+Tab、Esc 等系统快捷键 |
| 密码解锁 | 仅正确密码可解除锁屏 |
| 系统托盘 | 驻留系统托盘，右键可锁屏、改密码或退出 |
| 密码持久化 | SHA-256 哈希存储于 `%APPDATA%\SafeLock\config.json`，重启**与重装**后仍保留 |

---

## 配置

密码哈希存储于：

```
%APPDATA%\SafeLock\config.json
```

**不在程序旁边。** 原因在于：PyInstaller 单文件模式运行时，程序会把自己解压到临时目录（`%TEMP%\_MEIxxxxx`），该目录在进程退出时被 Windows 删除。写在里面的配置看似已保存——当次会话内也确实有效——但下次启动即丢失，且全程无任何报错。由于配置位于程序目录之外：

- 重装或升级后密码仍保留。
- 卸载后密码也保留；如需彻底删除请手动删除该文件夹。
- 损坏的配置**不会**被静默重置——坏文件会保留为 `config.json.bad-<时间戳>`，并告警密码已回退到 `1234`，因为一把悄悄退回众所周知默认密码的锁，还不如没有锁。

---

## 安装

**推荐——单文件安装包：**

```
installer\output\SafeLock-Setup-1.1.0.exe
```

由 Inno Setup 构建。重新构建：

```
"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" installer\SafeLock.iss
```

静默安装：`SafeLock-Setup-1.1.0.exe /VERYSILENT /TASKS=desktopicon`

**备选——脚本安装器**（无需 Inno Setup）：

```
installer\安装SafeLock.cmd          双击运行
installer\安装SafeLock.cmd /S       静默安装，用于脚本化部署
```

安装到 `%LOCALAPPDATA%\Programs\SafeLock`，创建桌面与开始菜单快捷方式，并在「应用和功能」中注册条目。无需管理员权限，不触碰系统目录，不写入开机启动项。

从「应用和功能」卸载，或在安装目录运行 `卸载SafeLock.cmd`。

---

## 快速开始

### 方式一：作为 Python 脚本运行（开发者）

```bash
pip install pystray Pillow
python safe_lock.py
```

### 方式二：作为 EXE 运行（日常使用推荐）

1. 右键 `dist/SafeLock.exe` > **以管理员身份运行**
2. 程序在系统托盘（右下角）启动

### 方式三：自行打包 EXE

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name SafeLock safe_lock.py
```

> **注意：** 打包请使用 Python 3.11+。Python 3.10.0 存在已知的 `dis` 模块缺陷，会导致 PyInstaller 失败。

---

## 使用

1. 启动程序（以**管理员身份**运行）。
2. 系统托盘出现锁形图标。
3. **首次运行：** 默认密码为 `1234`，请立即修改。
4. 右键托盘图标 > **锁定屏幕**。
5. 锁屏激活：
   - 深蓝色全屏遮罩覆盖屏幕。
   - 键盘输入被捕获用于密码输入。
   - 鼠标点击被完全拦截。
   - 后台程序（训练、渲染等）**继续运行**。
6. 输入密码并按 **Enter** 解锁。

### 修改密码

右键托盘图标 > **修改密码**，依次输入当前密码、新密码（两次）。

### 手动重置密码

若忘记密码，删除 EXE/脚本旁的 `config.json`，下次启动即恢复默认密码 `1234`。

---

## 文件结构

```
SafeLock/
├── safe_lock.py            # 主程序
├── requirements.txt        # Python 依赖
├── run.bat                 # 一键启动脚本
├── build_exe.bat           # 打包为 EXE
├── SafeLock.spec           # PyInstaller 配置
├── logo.png                # 项目 Logo
├── assets/
│   ├── icon.ico            # 托盘 / EXE 图标
│   └── icon.png
├── installer/
│   ├── SafeLock.exe        # 便携版
│   ├── SafeLock.iss        # Inno Setup 脚本
│   ├── 安装SafeLock.cmd     # 脚本安装器
│   ├── 卸载SafeLock.cmd     # 脚本卸载器
│   └── output/
│       └── SafeLock-Setup-1.1.0.exe   # 单文件安装包
├── config.json             # 密码配置（运行时生成，不入库）
└── README.md
```

---

## 重要说明

- **需要管理员权限** —— 全局键盘钩子需要提权。
- **Ctrl+Alt+Del 无法被拦截**（Windows 内核级安全序列）。
- 紧急退出请用任务管理器结束 `SafeLock.exe`。
- 需要显示保持常亮的场景，请配合防睡眠工具（如 `caffeine`），因为 SafeLock 不修改电源策略。

---

## 技术栈

| 类别 | 技术 | 作用 |
|----------|-----------|------|
| 语言 | Python 3.11+ | 核心运行时 |
| GUI | tkinter | 全屏锁屏界面 |
| 系统钩子 | ctypes + Win32 API（`SetWindowsHookEx`） | 全局低级键盘与鼠标拦截 |
| 系统托盘 | pystray | 托盘图标与右键菜单 |
| 图像 | Pillow（PIL） | 程序化生成托盘图标 |
| 安全 | hashlib（SHA-256） | 密码哈希，永不存储明文 |
| 打包 | PyInstaller | 打包为独立 `.exe` |
| 平台 | Windows 10/11 | 依赖 Win32 API |

### 架构

```
主线程：pystray 图标事件循环
     |
     v  （用户点击「锁定屏幕」）
专用线程：创建 tkinter Tk() 根窗口
     |
     |-- Entry 控件（直接接收键盘事件）
     |-- SetWindowPos（HWND_TOPMOST）+ 周期性置顶
     |-- force_focus 定时器（保持 Entry 聚焦）
     |
     v
全局钩子（锁定时安装，解锁时移除）：
  - WH_KEYBOARD_LL（id=13）：拦截 Win / Alt+F4 / Alt+Tab / Esc，其余放行
  - WH_MOUSE_LL  （id=14）：拦截所有鼠标事件
```

---

## 许可证

基于 MIT License 分发。详见 [LICENSE](LICENSE)。

---

*Made by Lukeclaw*
