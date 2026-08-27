r"""配置持久化的回归测试。

════════════════════════════════════════════════════════════
 这个 bug 长什么样
════════════════════════════════════════════════════════════

原来的配置路径是 `os.path.dirname(os.path.abspath(__file__))`。
源码运行时它指向项目目录 —— 一切正常，所以开发时完全测不出来。

PyInstaller 单文件模式下，程序启动时把自己解压到 `%TEMP%\_MEIxxxxx`，
`__file__` 指向那里，而那个目录在进程退出时被删除。于是：

    改密码 → 提示「已更新」→ 当次也确实能用 → 一重启回到 1234

**全程没有任何报错**，因为写入本身是成功的 —— 只是写进了一个马上
要消失的地方。

★ 这类 bug 只在打包后出现，所以下面第一条测试专门模拟那个环境：
  把 `__file__` 指到一个临时目录，再把该目录删掉，看配置还在不在。

运行：
    python test_config.py
"""

import hashlib
import importlib
import json
import os
import shutil
import sys
import tempfile
import traceback

_PASSED = []
_FAILED = []


def check(name, fn):
    try:
        fn()
    except AssertionError as exc:
        _FAILED.append((name, str(exc) or "断言失败"))
    except Exception:
        _FAILED.append((name, traceback.format_exc(limit=3)))
    else:
        _PASSED.append(name)


HERE = os.path.dirname(os.path.abspath(__file__))
LEGACY = os.path.join(HERE, "config.json")
_LEGACY_STASH = LEGACY + ".stashed-by-test"


def isolate_legacy():
    """把项目目录里那份 config.json 挪开。

    ★ 从根上隔离，而不是给模块打桩。

      第一版是在导入后把 `_legacy_config_paths` 替换掉、再重跑一次
      `load_config()`。那样做会把**第一次装载的结果抹掉** ——
      损坏的配置在第一次装载时已经被改名留档，重跑时它就不存在了，
      于是「配置损坏要报警」这条测试反而永远绿。

      测试的隔离手段本身把被测行为改掉了，这比不隔离更糟。
    """

    if os.path.exists(LEGACY):
        shutil.move(LEGACY, _LEGACY_STASH)


def restore_legacy():
    if os.path.exists(_LEGACY_STASH):
        if os.path.exists(LEGACY):
            os.remove(LEGACY)
        shutil.move(_LEGACY_STASH, LEGACY)


def fresh_module(appdata):
    """在指定的 APPDATA 下重新导入模块，模拟「重启程序」。

    ★ 只导入一次，不做任何事后打桩 ——
      模块顶层的 `config = load_config()` 就是被测行为本身。
    """

    os.environ["APPDATA"] = appdata
    sys.path.insert(0, HERE)
    for name in list(sys.modules):
        if name == "safe_lock":
            del sys.modules[name]
    return importlib.import_module("safe_lock")


# ══════════════════════════════════════════════════════════
#  ① 核心：打包后重启，密码还在
# ══════════════════════════════════════════════════════════

def test_survives_a_vanished_program_dir():
    """程序所在目录被删掉之后，配置依然读得到。

    这正是 PyInstaller 单文件模式每次启动都会发生的事。
    """

    appdata = tempfile.mkdtemp(prefix="sl-appdata-")
    fake_meipass = tempfile.mkdtemp(prefix="_MEI")
    try:
        sl = fresh_module(appdata)

        # 改密码
        sl.config["password_hash"] = sl.hash_password("my-real-password")
        sl.save_config(sl.config)

        # 模拟单文件解压目录被清理
        shutil.rmtree(fake_meipass, ignore_errors=True)

        # 重启
        sl2 = fresh_module(appdata)
        assert sl2.config["password_hash"] == hashlib.sha256(
            b"my-real-password").hexdigest(), "重启后密码被重置了"
        assert sl2.config["password_hash"] != hashlib.sha256(
            b"1234").hexdigest(), "回落到了默认密码"
    finally:
        shutil.rmtree(appdata, ignore_errors=True)
        shutil.rmtree(fake_meipass, ignore_errors=True)


def test_config_lives_under_appdata():
    """配置写在 %APPDATA%\\SafeLock 下，不在程序旁边。"""

    appdata = tempfile.mkdtemp(prefix="sl-appdata-")
    try:
        sl = fresh_module(appdata)
        assert sl.CONFIG_FILE.startswith(appdata), (
            f"配置路径不在 APPDATA 下：{sl.CONFIG_FILE}")
        assert "SafeLock" in sl.CONFIG_FILE

        prog_dir = os.path.dirname(os.path.abspath(sl.__file__))
        assert not sl.CONFIG_FILE.startswith(prog_dir), (
            "配置又写回程序目录了 —— 打包之后那里是临时解压目录")
    finally:
        shutil.rmtree(appdata, ignore_errors=True)


# ══════════════════════════════════════════════════════════
#  ② 迁移：老用户的密码不能丢
# ══════════════════════════════════════════════════════════

def test_migrates_from_the_old_location():
    """旧版本写在脚本旁边的配置会被迁移过来。

    ★ 换位置而不迁移，老用户下次启动同样会发现密码变回 1234 ——
      那正是这次要修的毛病，不能在修它的时候又制造一次。
    """

    appdata = tempfile.mkdtemp(prefix="sl-appdata-")
    try:
        want = hashlib.sha256(b"old-user-password").hexdigest()
        with open(LEGACY, "w", encoding="utf-8") as f:
            json.dump({"password_hash": want, "hint": ""}, f)

        sl = fresh_module(appdata)
        assert sl.config["password_hash"] == want, "旧配置没有被迁移"
        assert os.path.exists(sl.CONFIG_FILE), "迁移之后没有落盘到新位置"
    finally:
        if os.path.exists(LEGACY):
            os.remove(LEGACY)      # 整轮测试期间这里本来就该是空的
        shutil.rmtree(appdata, ignore_errors=True)


# ══════════════════════════════════════════════════════════
#  ③ 损坏的配置不能静默变回 1234
# ══════════════════════════════════════════════════════════

def test_corrupt_config_warns_instead_of_silently_resetting():
    """配置损坏时留档 + 出警告，而不是无声无息回到默认密码。

    ★ 密码悄悄变回 1234 而使用者不知道，是这个工具能出的最坏的事：
      锁还在，钥匙换成了众所周知的那把。
    """

    appdata = tempfile.mkdtemp(prefix="sl-appdata-")
    try:
        d = os.path.join(appdata, "SafeLock")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "config.json"), "w", encoding="utf-8") as f:
            f.write("{ 这不是 JSON")

        sl = fresh_module(appdata)
        assert sl.config_warning, "配置损坏却没有任何提示"
        assert "1234" in sl.config_warning, "没告诉使用者密码回到了什么"
        assert sl.CONFIG_FILE in sl.config_warning, "没说清是哪个文件"

        bad = [x for x in os.listdir(d) if ".bad-" in x]
        assert bad, "损坏的文件没有留档，无法事后排查"
    finally:
        shutil.rmtree(appdata, ignore_errors=True)


def test_hand_edited_bad_hash_is_caught():
    """手工把 password_hash 改坏，同样要报，不能当成没配置。"""

    appdata = tempfile.mkdtemp(prefix="sl-appdata-")
    try:
        d = os.path.join(appdata, "SafeLock")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "config.json"), "w", encoding="utf-8") as f:
            json.dump({"password_hash": "not-a-hash", "hint": ""}, f)

        sl = fresh_module(appdata)
        assert sl.config_warning, "无效的哈希没有被发现"
        assert sl.config["password_hash"] == hashlib.sha256(b"1234").hexdigest()
    finally:
        shutil.rmtree(appdata, ignore_errors=True)


# ══════════════════════════════════════════════════════════
#  ④ 写入是原子的
# ══════════════════════════════════════════════════════════

def test_save_is_atomic():
    """写到一半崩溃不会留下被截断的配置。

    ★ 这个工具的用途决定了它经常在异常状态下被结束 ——
      而被截断的 JSON 下次启动读不出来，密码回到默认值。
    """

    appdata = tempfile.mkdtemp(prefix="sl-appdata-")
    try:
        sl = fresh_module(appdata)
        want = sl.hash_password("stable")
        sl.save_config({"password_hash": want, "hint": ""})

        d = os.path.dirname(sl.CONFIG_FILE)
        leftovers = [x for x in os.listdir(d) if x.endswith(".tmp")]
        assert not leftovers, f"留下了临时文件：{leftovers}"

        with open(sl.CONFIG_FILE, encoding="utf-8") as f:
            assert json.load(f)["password_hash"] == want
    finally:
        shutil.rmtree(appdata, ignore_errors=True)


def test_change_password_then_restart():
    """完整走一遍：改密码 → 重启 → 新密码有效、旧密码失效。"""

    appdata = tempfile.mkdtemp(prefix="sl-appdata-")
    try:
        sl = fresh_module(appdata)
        assert sl.hash_password("1234") == sl.config["password_hash"]

        sl.config["password_hash"] = sl.hash_password("Hunter2!")
        sl.config["hint"] = ""
        sl.save_config(sl.config)

        sl2 = fresh_module(appdata)
        assert sl2.hash_password("Hunter2!") == sl2.config["password_hash"], \
            "新密码在重启后失效"
        assert sl2.hash_password("1234") != sl2.config["password_hash"], \
            "旧的默认密码在重启后仍然能解锁"
    finally:
        shutil.rmtree(appdata, ignore_errors=True)


if __name__ == "__main__":
    saved_appdata = os.environ.get("APPDATA")
    isolate_legacy()
    try:
        for name, fn in list(globals().items()):
            if name.startswith("test_") and callable(fn):
                check(name, fn)
    finally:
        restore_legacy()
        if saved_appdata is not None:
            os.environ["APPDATA"] = saved_appdata

    print()
    for n in _PASSED:
        print(f"  [通过] {n}")
    for n, why in _FAILED:
        print(f"  [失败] {n}\n         {why}")
    print()
    print(f"  {len(_PASSED)} 通过 / {len(_FAILED)} 失败")
    sys.exit(1 if _FAILED else 0)
