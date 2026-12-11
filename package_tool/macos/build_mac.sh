#!/usr/bin/env bash
# 元扫雷 macOS (Apple Silicon) 打包脚本
#
# 用法:  bash package_tool/macos/build_mac.sh
# 产物:  package_tool/macos/dist/Metasweeper.app
#
# 说明:
# - 需要本机 Python 3.11–3.12（推荐 3.12），首次运行自动创建 .venv 并安装依赖
# - pywin32 / debugpy 为 Windows 专用或可选依赖，macOS 构建不包含
# - 录像官方签名由私有仓库 Metasweeper-core 提供（只含 metasweeper_checksum.py）。
#   打包时克隆它、用 Cython 编译成 .so 放进 src/，并用它的指纹临时替换
#   game_engine.py 里写死的摘要；打包结束（成功/失败/中断）后一律复原，
#   源码树与构建前逐字节一致。需要该仓库的读权限（走 gh 凭据）。
# - 产物为 ad-hoc 签名，未公证：首次打开若被 Gatekeeper 拦截，
#   右键 App 选“打开”，或执行 xattr -cr dist/Metasweeper.app
set -euo pipefail

MACOS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$MACOS_DIR/../.." && pwd)"
SRC="$ROOT/src"
BUILD="$MACOS_DIR/build"
DIST="$MACOS_DIR/dist"
PY="$ROOT/.venv/bin/python"

# ── 签名模块相关 ────────────────────────────────────────
CORE_REPO="${METASWEEPER_CORE_REPO:-https://github.com/shenjia/Metasweeper-core.git}"
CORE_REF="${METASWEEPER_CORE_REF:-main}"
CORE_WORK="$BUILD/checksum_core"        # 克隆 + 编译的工作目录
ENGINE_PY="$SRC/app/game_engine.py"
# 上游 checksum_module_ok 里写死的摘要（Windows 官方模块的指纹）
UPSTREAM_DIGEST='590028493bb58a25ffc76e2e2ad490df839a1f449435c35789d3119ca69e5d4f'
ENGINE_PATCHED=0                        # game_engine.py 是否处于被临时修改状态
GUI_PATCHED=0                           # mineSweeperGUI.py 是否处于被临时修改状态
GUI_PY="$SRC/mineSweeperGUI.py"
CORE_SO=""                              # 已放进 src/ 的 .so

# ── 1. 虚拟环境 ─────────────────────────────────────────
if [ ! -x "$PY" ]; then
    echo "[mac] 未找到 .venv，正在创建（需要 Python 3.11–3.12）..."
    if command -v python3.12 >/dev/null 2>&1; then
        python3.12 -m venv "$ROOT/.venv"
    else
        python3 -m venv "$ROOT/.venv"
    fi
    "$PY" -m pip install --upgrade pip
    "$PY" -m pip install \
        "PySide6>=6.8.0" "ms-toollib>=1.5.17" "msgspec>=0.20.0" "pyzmq" \
        "loguru>=0.7.3" "requests>=2.33.1" \
        "cryptography>=50.0.2" "PyMCUlib>=1.0.3" \
        "setuptools" "pyinstaller>=6.10" \
        "pyobjc-core>=10.0" "pyobjc-framework-Cocoa>=10.0"
fi

"$PY" - <<'EOF'
import sys
if not (sys.version_info[:2] <= (3, 12) and sys.version_info >= (3, 11)):
    print(f"[mac] Python 版本不支持: {sys.version}（项目要求 >=3.11, <=3.12）")
    sys.exit(1)
EOF

# 编译主程序和内置插件翻译；插件目录随管理器一起打包。
for locale in en_US de_DE pl_PL ja_JP; do
    "$ROOT/.venv/bin/pyside6-lrelease" "$SRC/ui/$locale.ts" -qm "$SRC/$locale.qm"
done
"$PY" "$ROOT/develop_tools/compile_plugin_translations.py"

# ── 2. 图标资源（cat.svg → iconset / cat.ico） ──────────
QT_QPA_PLATFORM=offscreen "$PY" "$MACOS_DIR/make_assets.py"
if [ ! -f "$BUILD/Metasweeper.icns" ]; then
    iconutil -c icns "$BUILD/Metasweeper.iconset" -o "$BUILD/Metasweeper.icns"
fi
iconutil -c icns "$BUILD/PluginManager.iconset" -o "$BUILD/PluginManager.icns"

# 清理旧构建产物：移入废纸篓（可恢复）而非直接 rm -rf，
# 避免批量删除误伤 + 兼容 WorkBuddy 安全删除护栏
trash_dir() {
    [ -e "$1" ] || return 0
    local dest="$HOME/.Trash/$(basename "$1")_$(date +%Y%m%d_%H%M%S)"
    mv "$1" "$dest"
}

# ── 2.5 签名模块 ─────────────────────────────────────────
# 上游 src/metasweeper_checksum.py 只是调试桩（key 过不了门禁 → 录像不保存）。
# 这里从私有仓库取真模块，Cython 编译后构建期放进 src/（导入器优先加载 .so，
# 桩文件保持原样），并把 game_engine.checksum_module_ok 的摘要临时换成新模块的指纹。

checksum_restore() {
    # 无论因何退出（成功、失败、Ctrl-C），都把源码树恢复到构建前。
    # 先确认备份在，再覆盖——备份不在就绝不删改过的文件，避免把 game_engine.py 弄丢。
    if [ "$ENGINE_PATCHED" -eq 1 ]; then
        if [ -f "$ENGINE_PY.core-build.bak" ]; then
            mv -f "$ENGINE_PY.core-build.bak" "$ENGINE_PY"
            ENGINE_PATCHED=0
            echo "[mac] 已复原 game_engine.py"
        else
            echo "[mac] ⚠ 备份丢失，game_engine.py 仍是临时修改状态，请用 git checkout 还原" >&2
        fi
    fi
    if [ "$GUI_PATCHED" -eq 1 ]; then
        if [ -f "$GUI_PY.core-build.bak" ]; then
            mv -f "$GUI_PY.core-build.bak" "$GUI_PY"
            GUI_PATCHED=0
            echo "[mac] 已复原 mineSweeperGUI.py"
        else
            echo "[mac] ⚠ 备份丢失，mineSweeperGUI.py 仍是临时修改状态，请用 git checkout 还原" >&2
        fi
    fi
    if [ -n "$CORE_SO" ] && [ -f "$CORE_SO" ]; then
        rm -f "$CORE_SO"
    fi
    CORE_SO=""
}
trap 'checksum_restore' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "[mac] 准备签名模块 ..."
# 处理上次构建残留的现场。备份是还原源码的唯一依据，必须【先还原、再清场】——
# 顺序反了会在上次被 kill -9 打断后，把仍处于修改状态的 game_engine.py 永久留在源码树里。
if [ -f "$ENGINE_PY.core-build.bak" ]; then
    echo "[mac] 发现上次构建中断留下的备份，先还原 game_engine.py"
    mv -f "$ENGINE_PY.core-build.bak" "$ENGINE_PY"
fi
if [ -f "$GUI_PY.core-build.bak" ]; then
    echo "[mac] 发现上次构建中断留下的备份，先还原 mineSweeperGUI.py"
    mv -f "$GUI_PY.core-build.bak" "$GUI_PY"
fi
rm -f "$SRC"/metasweeper_checksum.*.so
trash_dir "$CORE_WORK"
mkdir -p "$CORE_WORK"

# 从私有仓库克隆（gh 自带凭据，不需要单独配置 credential helper）
gh repo clone "$CORE_REPO" "$CORE_WORK/src" -- --depth 1 --branch "$CORE_REF" --quiet
[ -f "$CORE_WORK/src/metasweeper_checksum.py" ] || {
    echo "[mac] 私有仓库里没有 metasweeper_checksum.py" >&2; exit 1; }
CORE_COMMIT="$(git -C "$CORE_WORK/src" rev-parse --short HEAD)"

# Cython 装在主项目 .venv 之外的独立环境，不污染项目依赖
CORE_PY="$BUILD/checksum_core_venv/bin/python"
if [ ! -x "$CORE_PY" ]; then
    uv venv -q --python 3.12 "$BUILD/checksum_core_venv"
    uv pip install -q --python "$CORE_PY" "cython>=3.0" setuptools
fi
# .so 的 ABI 必须与主项目解释器一致
[ "$("$CORE_PY" -c 'import sysconfig;print(sysconfig.get_config_var("EXT_SUFFIX"))')" = \
  "$("$PY" -c 'import sysconfig;print(sysconfig.get_config_var("EXT_SUFFIX"))')" ] || {
    echo "[mac] 签名模块构建环境与项目 Python 的 ABI 后缀不一致" >&2; exit 1; }

# 与上游 package_tool/setup.py 相同的编译方式：cythonize + build_ext --inplace
cat > "$CORE_WORK/setup.py" <<'EOF'
from distutils.core import setup
from Cython.Build import cythonize
setup(ext_modules=cythonize(r"src/metasweeper_checksum.py"))
EOF
( cd "$CORE_WORK" && "$CORE_PY" setup.py build_ext --inplace ) > "$CORE_WORK/build.log" 2>&1 || {
    echo "[mac] 签名模块编译失败，日志末尾：" >&2; tail -20 "$CORE_WORK/build.log" >&2; exit 1; }

# build_ext --inplace 把产物放在相对 setup.py 的位置。源码带 src/ 前缀时，
# 产物落在工作根目录而不是 src/ 下，所以从工作根目录找。
CORE_SO_BUILT="$(ls "$CORE_WORK"/metasweeper_checksum.*.so 2>/dev/null | head -1)"
[ -n "$CORE_SO_BUILT" ] || { echo "[mac] 未找到签名模块编译产物" >&2; exit 1; }

# 取指纹：与 game_engine.checksum_module_ok 的判定式完全一致，且用主项目解释器执行。
# 在 .so 所在目录导入，确保验证的是编译产物而不是 .py 源码。
CORE_DIGEST="$(cd "$CORE_WORK" && "$PY" -c "
import hashlib, importlib, importlib.util
m = importlib.import_module('metasweeper_checksum')
assert importlib.util.find_spec('metasweeper_checksum').origin.endswith('.so'), '导入到的不是编译产物'
k = m.get_self_key()
assert type(k) is list and len(k) == 32 and all(type(x) is int for x in k), 'get_self_key 契约不符'
c = m.ChecksumGuard().get_checksum(b'probe')
assert type(c) is list and len(c) == 32, 'get_checksum 契约不符'
assert m.ChecksumGuard().valid_checksum(b'probe', c) is True
assert m.ChecksumGuard().valid_checksum(b'probf', c) is False
print(hashlib.sha256(bytes(k)).hexdigest())
")" || { echo "[mac] 签名模块在项目解释器下未通过自检" >&2; exit 1; }
[ "${#CORE_DIGEST}" -eq 64 ] || { echo "[mac] 指纹格式异常: '$CORE_DIGEST'" >&2; exit 1; }
[ "$CORE_DIGEST" != "$UPSTREAM_DIGEST" ] || { echo "[mac] 新模块指纹与上游相同，不应该发生" >&2; exit 1; }
echo "[mac] 签名模块 ${CORE_COMMIT}，指纹 ${CORE_DIGEST}"

# 临时替换 game_engine.py 里的摘要。替换点必须恰好出现一次，否则中止——
# 宁可构建失败，也不在不确定的位置上乱改。
[ "$(grep -c "$UPSTREAM_DIGEST" "$ENGINE_PY")" -eq 1 ] || {
    echo "[mac] game_engine.py 里上游摘要的出现次数不是 1，中止" >&2; exit 1; }
cp -p "$ENGINE_PY" "$ENGINE_PY.core-build.bak"
ENGINE_PATCHED=1
"$PY" - "$ENGINE_PY" "$UPSTREAM_DIGEST" "$CORE_DIGEST" <<'EOF'
import sys
path, old, new = sys.argv[1:4]
data = open(path, "rb").read()
assert data.count(old.encode()) == 1
with open(path, "wb") as f:
    f.write(data.replace(old.encode(), new.encode()))
EOF
{ [ "$(grep -c "$CORE_DIGEST" "$ENGINE_PY")" -eq 1 ] && ! grep -q "$UPSTREAM_DIGEST" "$ENGINE_PY"; } || {
    echo "[mac] 摘要替换结果不符合预期，中止" >&2; exit 1; }

# mac 路径补丁：上游用 '\\'（Windows 分隔符）拼 replay 路径，macOS 上 '\'
# 不是分隔符，录像会存成设置目录下名字以 "replay\" 开头的散落文件，
# 进不了 replay/ 子目录（端到端验证实测发现的上游 mac bug）。
# 改用 '/'：Win32 文件 API 同样接受正斜杠，但为不影响 Windows 官方版行为，
# 此补丁只在 mac 打包时临时应用，结束后由 checksum_restore 复原。
[ "$(grep -cF "file_name = replay_path + '\\\\'" "$ENGINE_PY")" -eq 1 ] || {
    echo "[mac] game_engine.py 路径拼接点不是 1 处，中止" >&2; exit 1; }
[ "$(grep -cF "file_name = self.replay_path + '\\\\'" "$GUI_PY")" -eq 1 ] || {
    echo "[mac] mineSweeperGUI.py 路径拼接点不是 1 处，中止" >&2; exit 1; }
cp -p "$GUI_PY" "$GUI_PY.core-build.bak"
GUI_PATCHED=1
"$PY" - "$ENGINE_PY" "$GUI_PY" <<'EOF'
import sys
jobs = [
    (sys.argv[1], "file_name = replay_path + '\\\\'", "file_name = replay_path + '/'"),
    (sys.argv[2], "file_name = self.replay_path + '\\\\'", "file_name = self.replay_path + '/'"),
]
for path, old, new in jobs:
    data = open(path, "rb").read()
    assert data.count(old.encode()) == 1, f"{path}: 替换点出现 {data.count(old.encode())} 次"
for path, old, new in jobs:
    data = open(path, "rb").read()
    with open(path, "wb") as f:
        f.write(data.replace(old.encode(), new.encode()))
print("[mac] mac 路径补丁已应用（replay_path 的 '\\\\' → '/'，共 2 处）")
EOF
{ ! grep -qF "replay_path + '\\\\'" "$ENGINE_PY" "$GUI_PY"; } || {
    echo "[mac] 路径补丁替换结果不符合预期，中止" >&2; exit 1; }

# 软件标识补丁：录像里的 software 写成「元3.3.4(mac)」。
# 只改两处录像生成时的赋值（mineSweeperGUI.py），superGUI.version 本身不动，
# 界面显示的版本号不受影响。game_engine.cal_evf_filename 只看 software[0]
# 是否为「元」，带后缀不影响文件名判定。上游 ms_toollib 解析端兼容未知名
# （实测 parse 正常）；原作者官方校验工具的白名单需另行对齐。
[ "$(grep -cF "self.label.ms_board.software = superGUI.version" "$GUI_PY")" -eq 2 ] || {
    echo "[mac] mineSweeperGUI.py 软件标识赋值点不是 2 处，中止" >&2; exit 1; }
"$PY" - "$GUI_PY" <<'EOF'
import sys
path = sys.argv[1]
old = "self.label.ms_board.software = superGUI.version"
new = 'self.label.ms_board.software = superGUI.version + "(mac)"'
data = open(path, "rb").read()
assert data.count(old.encode()) == 2, f"赋值点出现 {data.count(old.encode())} 次"
with open(path, "wb") as f:
    f.write(data.replace(old.encode(), new.encode()))
print("[mac] 软件标识补丁已应用（software = superGUI.version + \"(mac)\"，共 2 处）")
EOF
[ "$(grep -cF 'superGUI.version + "(mac)"' "$GUI_PY")" -eq 2 ] || {
    echo "[mac] 软件标识补丁替换结果不符合预期，中止" >&2; exit 1; }

# 把编译产物放进 src/，并用项目解释器在真实 src/ 下验证整条门禁
cp "$CORE_SO_BUILT" "$SRC/"
CORE_SO="$SRC/$(basename "$CORE_SO_BUILT")"
rm -rf "$SRC/__pycache__/metasweeper_checksum."*.pyc 2>/dev/null || true
( cd "$SRC" && "$PY" - <<'EOF'
import importlib.util
import py_compile
spec = importlib.util.find_spec("metasweeper_checksum")
assert spec.origin.endswith(".so"), f"导入到的不是编译模块: {spec.origin}"
# 补丁后的两个源文件必须仍可编译（摘要替换 + 路径补丁都在这两个文件里）
py_compile.compile("app/game_engine.py", doraise=True)
py_compile.compile("mineSweeperGUI.py", doraise=True)
from app.game_engine import GameEngine
assert GameEngine.checksum_module_ok() is True, "checksum_module_ok 未通过"
print("[mac] 门禁自检通过: checksum_module_ok() is True")
EOF
) || { echo "[mac] 门禁自检失败" >&2; exit 1; }

# ── 3. PyInstaller 两段打包 ─────────────────────────────
trash_dir "$DIST"
trash_dir "$BUILD/work_main"
trash_dir "$BUILD/work_pm"

echo "[mac] 打包主程序 Metasweeper.app ..."
"$PY" -m PyInstaller --noconfirm \
    --distpath "$DIST" --workpath "$BUILD/work_main" \
    "$MACOS_DIR/metasweeper_mac.spec"

echo "[mac] 打包插件管理器 plugin_manager.app ..."
"$PY" -m PyInstaller --noconfirm \
    --distpath "$DIST" --workpath "$BUILD/work_pm" \
    "$MACOS_DIR/plugin_manager_mac.spec"

# ── 4. 组装最终 .app ────────────────────────────────────
APP="$DIST/Metasweeper.app"
echo "[mac] 内嵌插件管理器到 Resources ..."
trash_dir "$APP/Contents/Resources/plugin_manager.app"
# 用移动而非复制，保证 dist 下只剩一个 .app（运行时只使用内嵌这份）
mv "$DIST/plugin_manager.app" "$APP/Contents/Resources/plugin_manager.app"

# policy_guard 启动时校验可执行文件同级的 AI_AGENT_POLICY.md（MD5 必须与原文件一致）
cp "$ROOT/AI_AGENT_POLICY.md" "$APP/Contents/MacOS/"
cp "$ROOT/README.md" "$APP/Contents/MacOS/"
# 用户插件目录（与 Windows 版包结构一致）
mkdir -p "$APP/Contents/MacOS/plugins" "$APP/Contents/MacOS/user_plugins"

echo "[mac] ad-hoc 签名 ..."
codesign --force --deep --sign - "$APP"

# 清理 PyInstaller COLLECT 阶段的中间目录，dist 下只保留最终 .app
trash_dir "$DIST/Metasweeper"
trash_dir "$DIST/plugin_manager"

# ── 5. 打包 DMG（文件名带版本号） ───────────────────────
VERSION=$("$PY" - "$SRC/config/constants.py" <<'PYEOF'
import runpy
import sys

print(runpy.run_path(sys.argv[1]).get("APP_VERSION", ""))
PYEOF
)
if [ -z "$VERSION" ]; then
    echo "[mac] 未能从 config/constants.py 读取版本号"
    exit 1
fi

DMG="$DIST/Metasweeper-$VERSION-arm64.dmg"
DMG_STAGING="$BUILD/dmg_staging"
trash_dir "$DMG_STAGING"
[ -f "$DMG" ] && trash_dir "$DMG"
mkdir -p "$DMG_STAGING"
cp -R "$APP" "$DMG_STAGING/Metasweeper.app"
# 标准拖拽安装布局
ln -s /Applications "$DMG_STAGING/Applications"

echo "[mac] 生成 DMG: $(basename "$DMG") ..."
hdiutil create -volname "Metasweeper $VERSION" -srcfolder "$DMG_STAGING" \
    -ov -format UDZO -fs HFS+ "$DMG"
trash_dir "$DMG_STAGING"

echo
echo "[mac] 打包完成: $APP"
echo "[mac] DMG 安装包: $DMG"
echo "[mac] 启动: open \"$APP\""
