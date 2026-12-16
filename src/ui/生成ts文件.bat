@REM 翻译源文件维护脚本：pyside6-lupdate 扫描以下全部源文件，更新四个 .ts
@REM 注意：扫描清单必须覆盖所有含 _translate()/self.tr() 的源文件，
@REM 否则 -noobsolete 会把清单外文件对应的翻译词条误删！
@REM 新增含翻译字符串的源文件时，请同步加入下方清单。
@REM 清单与 git grep -l -E "_translate\(|self\.tr\(|QCoreApplication\.translate" -- "src/*.py" 保持一致。
@REM
@REM 用法：生成ts文件.bat        更新本体 src/ui/*.ts 与内置插件 src/plugins/*/translations/*.ts
@REM      生成ts文件.bat host    只更新本体，跳过 src/plugins（插件模块不在本次扫描范围内时用这个）
@REM 本体扫描清单固定排除 src/plugins；插件由 develop_tools/update_plugin_translations.py 单独扫描。
set HOST_ONLY=0
if /I "%~1"=="host" set HOST_ONLY=1

@REM ---------- 界面文件（.ui，生成 src/ui/ui_*.py 的源头） ----------
set UI_FILES=../../uiFiles/ui_gs.ui ../../uiFiles/main_board.ui ../../uiFiles/ui_about.ui ../../uiFiles/ui_defined_parameter.ui ../../uiFiles/ui_gs_shortcuts.ui ../../uiFiles/ui_score_board.ui ../../uiFiles/ui_record_pop.ui ../../uiFiles/ui_advanced.ui ../../uiFiles/ui_video_control.ui ../../uiFiles/ui_mine_num_bar.ui

@REM ---------- 主程序 ----------
set MAIN=../main.py ../mainWindowGUIImportExport.py ../mine_num_bar.py ../mineSweeperGUI.py ../mineSweeperGUIEvent.py ../mineSweeperVideoPlayer.py ../app/plugin_process.py

@REM ---------- 对话框 ----------
set DIALOGS=../dialogs/CheckUpdateGui.py ../dialogs/gameAdvancedSettings.py ../dialogs/videoControl.py ../dialogs/keyBindingsEditor.py ../dialogs/gameSettingShortcuts.py ../dialogs/gameSettings.py
set CONFIG=../config/key_bindings.py

@REM ---------- 复盘分析 ----------
set REPLAY_ANALYSIS=../replay_analysis/combo_click.py ../replay_analysis/flag.py ../replay_analysis/guess.py ../replay_analysis/one_point_five_click.py

@REM ---------- 公共类型与工具 ----------
set SHARED=../shared_types/enums.py ../shared_types/commands.py ../shared_types/sounds.py ../shared_types/widgets/confirm_dialog.py ../shared_types/widgets/task_progress_dialog.py ../utils/csv_export.py ../utils/helpers.py

@REM ---------- 插件 SDK 与插件管理器 ----------
set PLUGIN_SDK=../plugin_sdk/plugin_base.py ../plugin_sdk/config_types/base_config.py ../plugin_sdk/config_types/file_config.py ../plugin_sdk/config_types/path_config.py ../plugin_sdk/config_types/text_config.py
set PLUGIN_MANAGER=../plugin_manager/config_widget.py ../plugin_manager/dependency_scan.py ../plugin_manager/icons.py ../plugin_manager/main_window.py ../plugin_manager/plugin_catalog.py ../plugin_manager/plugin_download.py ../plugin_manager/plugin_download_dialog.py ../plugin_manager/plugin_info_dialog.py ../plugin_manager/plugin_lib_env.py ../plugin_manager/plugin_list_delegate.py ../plugin_manager/plugin_market_dialog.py ../plugin_manager/plugin_manager.py ../plugin_manager/plugin_readme_dialog.py ../plugin_manager/plugin_repositories.py ../plugin_manager/plugin_uninstall.py ../plugin_manager/restart.py ../plugin_manager/plugin_updates.py ../plugin_manager/settings_manager.py

@REM ---------- 插件全部独立提取（递归扫描包内源码，绑定唯一上下文） ----------
@REM 插件源码及其翻译由下方脚本单独处理，不再并入主清单；
@REM 主清单只负责主程序、对话框、SDK 与插件管理器。
set ALL_SOURCES=%UI_FILES% %MAIN% %DIALOGS% %CONFIG% %REPLAY_ANALYSIS% %SHARED% %PLUGIN_SDK% %PLUGIN_MANAGER%

@REM 插件目录 src/plugins 只在默认模式下扫描；host 模式只维护本体四个 .ts。
if "%HOST_ONLY%"=="0" (
    python ../../develop_tools/update_plugin_translations.py
    if errorlevel 1 exit /b 1
)

python ../../develop_tools/update_plugin_translations.py --host
if errorlevel 1 exit /b 1

@REM 编译 .qm（与 build.bat 保持一致）：
@REM pyside6-lrelease en_US.ts -qm ../en_US.qm
@REM pyside6-lrelease de_DE.ts -qm ../de_DE.qm
@REM pyside6-lrelease pl_PL.ts -qm ../pl_PL.qm
@REM pyside6-lrelease ja_JP.ts -qm ../ja_JP.qm
