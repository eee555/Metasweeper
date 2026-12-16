<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="ja_JP" sourcelanguage="zh_CN">
<context>
    <name>CheckUpdateGui</name>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="243"/>
        <location filename="../dialogs/CheckUpdateGui.py" line="250"/>
        <source>检查更新</source>
        <translation>更新を確認</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="354"/>
        <source>错误</source>
        <translation>エラー</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="365"/>
        <source>{name} 下载中…</source>
        <translation>{name} をダウンロード中…</translation>
    </message>
</context>
<context>
    <name>Commands</name>
    <message>
        <location filename="../shared_types/commands.py" line="240"/>
        <source>重开新局</source>
        <translation>新規ゲーム</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="241"/>
        <source>预设局面</source>
        <translation>プリセット盤面</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="242"/>
        <source>鼠标点击</source>
        <translation>マウスクリック</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="243"/>
        <source>初始化翻开</source>
        <translation>初期開示</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="244"/>
        <source>更换皮肤</source>
        <translation>スキン変更</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="245"/>
        <source>旧版音效命令</source>
        <translation>旧バージョンの効果音コマンド</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="246"/>
        <source>设置比赛标识</source>
        <translation>大会識別子を設定</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="259"/>
        <source>待开局时设置并保存比赛标识（空字符串清除，独立授权）</source>
        <translation>開始待機中に大会識別子を設定して保存（空文字列でクリア、独立した権限）</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="247"/>
        <source>插件重开新局（等价于按 F2，不影响成绩）</source>
        <translation>プラグインが新局を開始します（F2 キーと同等、成績に影響しません）</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="249"/>
        <source>按指定棋盘开局（模式为 UPK，可含官方记录）</source>
        <translation>指定した盤面で開始します（UPK モード、公式記録になる場合があります）</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="251"/>
        <source>对指定格子或坐标列表模拟左 / 中 / 右键点击</source>
        <translation>指定したマスまたは座標一覧に左／中／右クリックをシミュレートします</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="253"/>
        <source>预设局面初始化时翻开指定格子</source>
        <translation>プリセット盤面の初期化時に指定したマスを開示します</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="255"/>
        <source>热替换主窗口图片皮肤（纯内存、不重启、独立授权）</source>
        <translation>メインウィンドウの画像スキンをランタイムで差し替えます（メモリのみ、再起動なし、独立した権限）</translation>
    </message>
    <message>
        <location filename="../shared_types/commands.py" line="257"/>
        <source>兼容旧版插件，主程序会忽略此命令</source>
        <translation>旧バージョンのプラグインとの互換性用です。このコマンドは無視されます。</translation>
    </message>
</context>
<context>
    <name>ControlAuthorizationDialog</name>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1758"/>
        <source>控制授权配置</source>
        <translation>制御認可設定</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1775"/>
        <source>每个控制命令只能授权给一个插件。
未授权的控制命令，所有插件都不能使用。
下拉列表仅显示声明了该权限的插件。</source>
        <translation>各コマンドは1つのプラグインにのみ認可できます。
未認可のコマンドは使用できません。
ドロップダウンは権限を宣言したプラグインのみ表示します。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1786"/>
        <location filename="../plugin_manager/main_window.py" line="1821"/>
        <source>控制命令</source>
        <translation>コマンド</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1787"/>
        <location filename="../plugin_manager/main_window.py" line="1821"/>
        <source>授权插件</source>
        <translation>認可プラグイン</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1788"/>
        <location filename="../plugin_manager/main_window.py" line="1821"/>
        <source>状态</source>
        <translation>状態</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1824"/>
        <location filename="../plugin_manager/main_window.py" line="1866"/>
        <source>未授权</source>
        <translation>未認可</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1913"/>
        <source>无申请</source>
        <translation>申请なし</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1916"/>
        <source>● 已授权</source>
        <translation>● 認可済</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1919"/>
        <source>○ 未授权</source>
        <translation>○ 未認可</translation>
    </message>
    <message>
        <source>类名:</source>
        <translation>クラス名:</translation>
    </message>
</context>
<context>
    <name>CsvExportProgressDialog</name>
    <message>
        <location filename="../utils/csv_export.py" line="380"/>
        <source>导出 CSV</source>
        <translation>CSVをエクスポート</translation>
    </message>
    <message>
        <location filename="../utils/csv_export.py" line="381"/>
        <source>正在读取 stats.dat...</source>
        <translation>stats.dat を読み込み中...</translation>
    </message>
    <message>
        <location filename="../utils/csv_export.py" line="399"/>
        <source>正在读取并解密记录... {n}%</source>
        <translation>記録を読み込み・復号中... {n}%</translation>
    </message>
    <message>
        <location filename="../utils/csv_export.py" line="403"/>
        <source>正在计算并导出记录... {cur}/{total}</source>
        <translation>記録を計算・エクスポート中... {cur}/{total}</translation>
    </message>
    <message>
        <location filename="../utils/csv_export.py" line="416"/>
        <source>正在导出 {name}（{stage}/2）... {percent}%</source>
        <translation>{name} をエクスポート中（{stage}/2）... {percent}%</translation>
    </message>
</context>
<context>
    <name>DetachableTabWidget</name>
    <message>
        <location filename="../plugin_manager/main_window.py" line="368"/>
        <source>关闭当前标签页</source>
        <translation>このタブを閉じる</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="369"/>
        <source>关闭左侧标签页</source>
        <translation>左側のタブを閉じる</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="370"/>
        <source>关闭右侧标签页</source>
        <translation>右側のタブを閉じる</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="371"/>
        <source>关闭其他标签页</source>
        <translation>他のタブを閉じる</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="372"/>
        <source>关闭所有标签页</source>
        <translation>すべてのタブを閉じる</translation>
    </message>
</context>
<context>
    <name>DetachedPluginWindow</name>
    <message>
        <location filename="../plugin_manager/main_window.py" line="176"/>
        <source>{name} - 插件</source>
        <translation>{name} - プラグイン</translation>
    </message>
</context>
<context>
    <name>Dialog</name>
    <message>
        <location filename="../shared_types/widgets/confirm_dialog.py" line="56"/>
        <source>对话框</source>
        <translation>ダイアログ</translation>
    </message>
</context>
<context>
    <name>Form</name>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="789"/>
        <source>左键双击重开（游戏结束后）</source>
        <translation>左ダブルクリックで新規ゲーム（終了後）</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="786"/>
        <source>胜利或失败后，在棋盘上双击鼠标左键重开新局</source>
        <translation>勝利または敗北後、盤面をマウスの左ボタンでダブルクリックすると、新しいゲームを開始します。</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="83"/>
        <source>游戏模式：</source>
        <translation>ゲームモード：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="124"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="148"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="573"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1047"/>
        <location filename="../mineSweeperGUI.py" line="936"/>
        <location filename="../mineSweeperGUI.py" line="940"/>
        <location filename="../shared_types/enums.py" line="170"/>
        <location filename="../utils/helpers.py" line="67"/>
        <source>标准</source>
        <translation>標準</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="129"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="153"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="578"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1052"/>
        <location filename="../mineSweeperGUI.py" line="943"/>
        <source>Win7</source>
        <translation>Win7</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="134"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="158"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="583"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1057"/>
        <location filename="../mineSweeperGUI.py" line="949"/>
        <location filename="../shared_types/enums.py" line="178"/>
        <location filename="../utils/helpers.py" line="79"/>
        <source>强无猜</source>
        <translation>強ノー推測</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="139"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="163"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="588"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1062"/>
        <location filename="../mineSweeperGUI.py" line="952"/>
        <location filename="../shared_types/enums.py" line="180"/>
        <location filename="../utils/helpers.py" line="81"/>
        <source>弱无猜</source>
        <translation>弱ノー推測</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="144"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="168"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="593"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1067"/>
        <location filename="../mineSweeperGUI.py" line="946"/>
        <location filename="../shared_types/enums.py" line="176"/>
        <location filename="../utils/helpers.py" line="77"/>
        <source>经典无猜</source>
        <translation>クラシックノー推測</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="149"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="173"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="598"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1072"/>
        <location filename="../mineSweeperGUI.py" line="955"/>
        <location filename="../shared_types/enums.py" line="182"/>
        <location filename="../utils/helpers.py" line="83"/>
        <source>准无猜</source>
        <translation>準ノー推測</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="154"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="178"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="603"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1077"/>
        <location filename="../mineSweeperGUI.py" line="958"/>
        <location filename="../shared_types/enums.py" line="184"/>
        <location filename="../utils/helpers.py" line="85"/>
        <source>强可猜</source>
        <translation>強推測可</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="159"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="183"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="608"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1082"/>
        <location filename="../mineSweeperGUI.py" line="961"/>
        <location filename="../shared_types/enums.py" line="186"/>
        <location filename="../utils/helpers.py" line="87"/>
        <source>弱可猜</source>
        <translation>弱推測可</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="164"/>
        <location filename="../mineSweeperGUI.py" line="964"/>
        <location filename="../shared_types/enums.py" line="188"/>
        <location filename="../utils/helpers.py" line="89"/>
        <source>双击递归</source>
        <translation>ダブルクリック再帰</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="169"/>
        <location filename="../mineSweeperGUI.py" line="967"/>
        <location filename="../shared_types/enums.py" line="190"/>
        <location filename="../utils/helpers.py" line="91"/>
        <source>标雷递归</source>
        <translation>旗立て再帰</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="174"/>
        <location filename="../mineSweeperGUI.py" line="970"/>
        <location filename="../shared_types/enums.py" line="192"/>
        <location filename="../utils/helpers.py" line="93"/>
        <source>双击标雷递归</source>
        <translation>ダブルクリック旗立て再帰</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="179"/>
        <location filename="../mineSweeperGUI.py" line="973"/>
        <location filename="../shared_types/enums.py" line="194"/>
        <location filename="../utils/helpers.py" line="95"/>
        <source>无猜双击递归</source>
        <translation>ノーゲス・ダブルクリック再帰</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="184"/>
        <location filename="../mineSweeperGUI.py" line="976"/>
        <location filename="../shared_types/enums.py" line="196"/>
        <location filename="../utils/helpers.py" line="97"/>
        <source>无猜标雷递归</source>
        <translation>ノーゲス旗立て再帰</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="189"/>
        <location filename="../mineSweeperGUI.py" line="979"/>
        <location filename="../shared_types/enums.py" line="198"/>
        <location filename="../utils/helpers.py" line="99"/>
        <source>无猜双击标雷递归</source>
        <translation>ノーゲス・ダブルクリック旗立て再帰</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="222"/>
        <source>方格边长：</source>
        <translation>セルサイズ：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="360"/>
        <source>标识：</source>
        <translation>ID：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="385"/>
        <source>用于与其他人相区分，但不希望排名网站和软件展示出来</source>
        <translation>他者と区別するID（ランキング非表示）</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="388"/>
        <source>个性标识：</source>
        <translation>個人ID：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="413"/>
        <source>用于参加比赛</source>
        <translation>大会参加用</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="416"/>
        <source>比赛标识：</source>
        <translation>大会ID：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="441"/>
        <source>国家或地区：</source>
        <translation>国／地域：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="729"/>
        <source>完成后自动将录像保存到replay文件夹下</source>
        <translation>終了後リプレイを自動保存</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="735"/>
        <source>自动保存录像（推荐）</source>
        <translation>リプレイ自動保存（推奨）</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="754"/>
        <source>自动保存录像集</source>
        <translation>リプレイ集自動保存</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="773"/>
        <source>结束后标雷</source>
        <translation>終了後に地雷表示</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="808"/>
        <source>光标不能超出边框</source>
        <translation>カーソル枠外禁止</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="821"/>
        <source>开出格子与踩雷时，棋盘短促震动</source>
        <translation>マスを開ける／地雷を踏むときに盤面を短く揺らす&gt;</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="827"/>
        <source>开格震动特效</source>
        <translation>開格シェイク演出&gt;</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="864"/>
        <source>自动重开：</source>
        <translation>自動再開：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="976"/>
        <source>允许纪录弹窗（推荐）</source>
        <translation>記録ポップアップ許可（推奨）</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="989"/>
        <source>关闭后不启动插件管理器与通信服务，插件事件将不再发送</source>
        <translation>オフにするとプラグインマネージャーと通信サービスを起動せず、プラグインイベントも送信されません</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="995"/>
        <source>启用插件系统（推荐）</source>
        <translation>プラグインシステムを有効にする（推奨）</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="1035"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="453"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="878"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1386"/>
        <source>局面约束：</source>
        <translation>盤面制約：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="1106"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="504"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="929"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1165"/>
        <source>尝试次数：</source>
        <translation>試行回数：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="1233"/>
        <location filename="../../uiFiles/ui_about.ui" line="584"/>
        <location filename="../../uiFiles/ui_defined_parameter.ui" line="70"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="73"/>
        <location filename="../../uiFiles/ui_record_pop.ui" line="1077"/>
        <location filename="../../uiFiles/ui_advanced.ui" line="221"/>
        <source>确定</source>
        <translation>確定</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="1236"/>
        <location filename="../../uiFiles/ui_about.ui" line="587"/>
        <location filename="../../uiFiles/ui_defined_parameter.ui" line="73"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="76"/>
        <location filename="../../uiFiles/ui_record_pop.ui" line="1080"/>
        <location filename="../../uiFiles/ui_advanced.ui" line="224"/>
        <source>Return</source>
        <translation>Return</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs.ui" line="1270"/>
        <location filename="../../uiFiles/ui_defined_parameter.ui" line="54"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="54"/>
        <location filename="../../uiFiles/ui_advanced.ui" line="252"/>
        <source>取消</source>
        <translation>キャンセル</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="76"/>
        <source>元扫雷是由资深扫雷玩家与软件工程师共同打造的一款现代化复刻。</source>
        <translation>Metasweeperは経験豊富なプレイヤーとエンジニアが開発した現代的リメイクです。</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="86"/>
        <source>Copyright © 2020-2025 元扫雷开发团队, 版权所有</source>
        <translation>Copyright © 2020-2025 Metasweeper Dev Team</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="70"/>
        <location filename="../../uiFiles/ui_record_pop.ui" line="32"/>
        <source>关于</source>
        <translation>バージョン情報</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="147"/>
        <source>教程</source>
        <translation>チュートリアル</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="177"/>
        <source>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;&lt;a href=&quot;https://openms.top/docs/guide/minesweeper/metasweeper&quot;&gt;&lt;span style=&quot; text-decoration: underline; color:#0000ff;&quot;&gt;https://openms.top/docs/guide/minesweeper/metasweeper&lt;/span&gt;&lt;/a&gt;&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</source>
        <translation>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;&lt;a href=&quot;https://openms.top/docs/guide/minesweeper/metasweeper&quot;&gt;&lt;span style=&quot; text-decoration: underline; color:#0000ff;&quot;&gt;https://openms.top/docs/guide/minesweeper/metasweeper&lt;/span&gt;&lt;/a&gt;&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="217"/>
        <source>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;&lt;a href=&quot;https://openms.top/docs/guide/minesweeper/terminology&quot;&gt;&lt;span style=&quot; text-decoration: underline; color:#0000ff;&quot;&gt;https://openms.top/docs/guide/minesweeper/terminology&lt;/span&gt;&lt;/a&gt;&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</source>
        <translation>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;&lt;a href=&quot;https://openms.top/docs/guide/minesweeper/terminology&quot;&gt;&lt;span style=&quot; text-decoration: underline; color:#0000ff;&quot;&gt;https://openms.top/docs/guide/minesweeper/terminology&lt;/span&gt;&lt;/a&gt;&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="253"/>
        <source>开发：王嘉宁、李京志</source>
        <translation>開発：王嘉寧、李京志</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="263"/>
        <source>致谢：濮天羿、向飞宇、钟言、翁逸杰、张砷镓、Thomas Kolar</source>
        <translation>謝辞：濮天羿、向飛宇、鐘言、翁逸杰、張砷鎵、Thomas Kolar</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="273"/>
        <source>元扫雷接受有益的贡献，包括新的玩法、规则、插件等。</source>
        <translation>新たな遊び方やルール、プラグインの貢献を歓迎します。</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="247"/>
        <source>作者</source>
        <translation>作者</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="297"/>
        <source>反馈</source>
        <translation>フィードバック</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="363"/>
        <source>感谢您考虑支持我们的开源项目，赞助时请备注项目名称+您的称呼+其他要求，例如元扫雷+张先生+建议添加**功能。您的赞助将有助于项目的持续发展和改进，使我们能够继续提高软件的质量。</source>
        <translation>スポンサーにはプロジェクト名＋お名前＋要望をご記入ください（例：Metasweeper＋鈴木＋XX機能追加希望）。ご支援がプロジェクトの発展に役立ちます。</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="357"/>
        <source>赞助</source>
        <translation>スポンサー</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="502"/>
        <source>1. 在非商业用途前提下，用户有权不受任何限制地对“元扫雷”软件进行复制、存储及传播。</source>
        <translation>1. 非営利目的の場合、ユーザーはMetasweeperを無制限に複製、保存、配布できます。</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="512"/>
        <source>2. 由“元扫雷”软件生成的录像文件，其全部所有权归对应玩家本人所有。</source>
        <translation>2. 本ソフトで生成したリプレイファイルの所有権は該当プレイヤーに帰属します。</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="522"/>
        <source>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;3. 本项目源代码遵循GPLv3并附加额外条款发布。该额外条款特别禁止任何未经开发团队授权的商业使用行为，并对项目相关收益的分配方式作出明确约定。具体内容详见&lt;a href=&quot;https://github.com/eee555/Metasweeper/blob/master/LICENSE&quot;&gt;&lt;span style=&quot; text-decoration: underline; color:#0000ff;&quot;&gt;LICENSE&lt;/span&gt;&lt;/a&gt;&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</source>
        <translation>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;3. 本プロジェクトのソースコードはGPLv3及び追加条項に従って公開されています。追加条項は、開発チームの許可なき商業利用を禁止し、プロジェクト収益の分配方法を明示します。詳細は&lt;a href=&quot;https://github.com/eee555/Metasweeper/blob/master/LICENSE&quot;&gt;&lt;span style=&quot; text-decoration: underline; color:#0000ff;&quot;&gt;LICENSE&lt;/span&gt;&lt;/a&gt;を参照してください。&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_about.ui" line="481"/>
        <source>协议</source>
        <translation>ライセンス</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_defined_parameter.ui" line="32"/>
        <source>自定义设置</source>
        <translation>カスタム設定</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_defined_parameter.ui" line="114"/>
        <source>行数(row)</source>
        <translation>行数(row)</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_defined_parameter.ui" line="163"/>
        <source>列数(column)</source>
        <translation>列数(column)</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_defined_parameter.ui" line="212"/>
        <source>雷数(number)</source>
        <translation>地雷数(number)</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="434"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="859"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1243"/>
        <location filename="../../uiFiles/ui_record_pop.ui" line="87"/>
        <source>模式：</source>
        <translation>モード：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="472"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="897"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1367"/>
        <source>雷数：</source>
        <translation>地雷数：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="485"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="910"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1096"/>
        <source>高度：</source>
        <translation>高さ：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="523"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="948"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1109"/>
        <source>宽度：</source>
        <translation>幅：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="542"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="967"/>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="1190"/>
        <source>边长：</source>
        <translation>辺長：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="123"/>
        <source>快捷键[4]</source>
        <translation>ショートカット[4]</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="548"/>
        <source>快捷键[5]</source>
        <translation>ショートカット[5]</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_gs_shortcuts.ui" line="973"/>
        <source>快捷键[6]</source>
        <translation>ショートカット[6]</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_score_board.ui" line="84"/>
        <source>计数器</source>
        <translation>カウンター</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="56"/>
        <source>恭喜打破：</source>
        <translation>記録更新おめでとう：</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="97"/>
        <source>未标雷（标准）</source>
        <translation>ノーフラッグ（標準）</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="181"/>
        <source>Time成绩！</source>
        <translation>Time記録！</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="272"/>
        <source>3BV/s成绩！</source>
        <translation>3BV/s記録！</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="363"/>
        <source>STNB成绩！</source>
        <translation>STNB記録！</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="454"/>
        <source>IOE成绩！</source>
        <translation>IOE記録！</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="545"/>
        <source>Path成绩！</source>
        <translation>Path記録！</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="636"/>
        <source>RQP成绩！</source>
        <translation>RQP記録！</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="727"/>
        <location filename="../shared_types/enums.py" line="218"/>
        <source>初级</source>
        <translation>初級</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="759"/>
        <location filename="../../uiFiles/ui_record_pop.ui" line="882"/>
        <location filename="../../uiFiles/ui_record_pop.ui" line="1005"/>
        <source>个人最佳！</source>
        <translation>自己ベスト！</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="850"/>
        <location filename="../shared_types/enums.py" line="220"/>
        <source>中级</source>
        <translation>中級</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_record_pop.ui" line="973"/>
        <location filename="../shared_types/enums.py" line="222"/>
        <source>高级</source>
        <translation>上級</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="14"/>
        <source>高级设置</source>
        <translation>詳細設定</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="32"/>
        <source>插件类</source>
        <translation>プラグイン操作</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="38"/>
        <source>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;插件的控制类命令需要额外在&lt;a href=&quot;plugin:manager&quot;&gt;&lt;span style=&quot; text-decoration: underline; color:#00a2e8;&quot;&gt;插件管理器&lt;/span&gt;&lt;/a&gt;中完成授权后才生效。&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</source>
        <translation>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;プラグインの制御コマンドは、&lt;a href=&quot;plugin:manager&quot;&gt;&lt;span style=&quot; text-decoration: underline; color:#00a2e8;&quot;&gt;プラグインマネージャー&lt;/span&gt;&lt;/a&gt;で別途認可した場合にのみ有効になります。&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="51"/>
        <source>安全控制项</source>
        <translation>安全な制御項目</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="57"/>
        <source>勾选后不会影响录像的公平性，录像仍可计入排名与统计。</source>
        <translation>選択しても録画の公平性には影響せず、ランキングと統計の対象になります。</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="76"/>
        <source>允许初始化翻开(InitOpenCommand)</source>
        <translation>初期開示を許可(InitOpenCommand)</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="86"/>
        <source>不安全控制项</source>
        <translation>不安全な制御項目</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="92"/>
        <source>勾选任意一项后，本局录像将被标记为不公平，不计入排名与统计。</source>
        <translation>いずれかを選択すると、この録画は不公平として記録され、ランキングと統計の対象外になります。</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="111"/>
        <source>允许预设局面(NewPresetGameCommand)</source>
        <translation>プリセット盤面を許可(NewPresetGameCommand)</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="124"/>
        <source>允许鼠标点击(MouseClickCommand)</source>
        <translation>マウスクリックを許可(MouseClickCommand)</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="137"/>
        <source>允许局面更新(BoardUpdateEvent)</source>
        <translation>盤面更新を許可(BoardUpdateEvent)</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="150"/>
        <source>算法类</source>
        <translation>アルゴリズム</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="162"/>
        <source>勾选后永远使用筛选法埋雷，否则会适时改用调整法</source>
        <translation>ONで常にふるい法、OFFで状況に応じ調整法</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_advanced.ui" line="165"/>
        <source>永远使用筛选法埋雷（不推荐）</source>
        <translation>常にふるい法で配置（非推奨）</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_video_control.ui" line="159"/>
        <source>重播</source>
        <translation>再生</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_video_control.ui" line="191"/>
        <source>播放/暂停</source>
        <translation>再生／一時停止</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_video_control.ui" line="232"/>
        <source>滑动滚轮修改播放速度</source>
        <translation>ホイールで速度変更</translation>
    </message>
    <message>
        <location filename="../dialogs/videoControl.py" line="188"/>
        <source>全选</source>
        <translation>すべて選択</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="77"/>
        <source>准备</source>
        <translation>準備</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="83"/>
        <source>游戏中</source>
        <translation>ゲーム中</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="89"/>
        <source>胜利</source>
        <translation>勝利</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="87"/>
        <source>失败</source>
        <translation>敗北</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="81"/>
        <source>显示概率</source>
        <translation>確率表示</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="79"/>
        <source>研究模式</source>
        <translation>研究モード</translation>
    </message>
    <message>
        <location filename="../plugin_sdk/config_types/file_config.py" line="60"/>
        <location filename="../plugin_sdk/config_types/path_config.py" line="53"/>
        <source>浏览</source>
        <translation>参照</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="224"/>
        <source>自定义</source>
        <translation>カスタム</translation>
    </message>
    <message>
        <location filename="../mineSweeperGUI.py" line="938"/>
        <source>标准（盲扫）</source>
        <translation>標準 (ブラインド)</translation>
    </message>
    <message>
        <location filename="../mineSweeperGUIEvent.py" line="210"/>
        <location filename="../mineSweeperGUIEvent.py" line="218"/>
        <source>(是雷的概率)</source>
        <translation>(地雷確率)</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="88"/>
        <source>打开文件</source>
        <translation>ファイルを開く</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="89"/>
        <source>All(*.avf *.evf *.rmv *.mvf *.evfs);;Arbiter video(*.avf);;Metasweeper video(*.evf);;Vienna MineSweeper video(*.rmv);;Minesweeper Clone 0.97(*.mvf);;Metasweeper video set(*.evfs)</source>
        <translation>All(*.avf *.evf *.rmv *.mvf *.evfs);;Arbiter video(*.avf);;Metasweeper video(*.evf);;Vienna MineSweeper video(*.rmv);;Minesweeper Clone 0.97(*.mvf);;Metasweeper video set(*.evfs)</translation>
    </message>
    <message>
        <location filename="../plugin_sdk/config_types/file_config.py" line="73"/>
        <location filename="../plugin_sdk/config_types/file_config.py" line="78"/>
        <source>选择文件</source>
        <translation>ファイル選択</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="85"/>
        <source>作弊中</source>
        <translation>チート中</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="91"/>
        <source>作弊且失败</source>
        <translation>チートで敗北</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="93"/>
        <source>作弊且成功</source>
        <translation>チートで勝利</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="95"/>
        <source>播放录像中</source>
        <translation>リプレイ再生中</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="97"/>
        <source>播放录像时显示概率</source>
        <translation>再生中に確率表示</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="125"/>
        <source>双键抬起</source>
        <translation>両ボタン離す</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="127"/>
        <source>右键按下且标过雷</source>
        <translation>右ボタン押下、フラグ済</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="129"/>
        <source>右键按下且没有标过雷</source>
        <translation>右ボタン押下、未フラグ</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="131"/>
        <source>左键按下</source>
        <translation>左ボタン押下</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="133"/>
        <source>双键按下</source>
        <translation>両ボタン押下</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="135"/>
        <source>双键按下且先按下右键且没有标雷</source>
        <translation>両押下、右優先、未フラグ</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="137"/>
        <source>双击后先弹起右键左键还没有弹起</source>
        <translation>ダブルクリック後右先離し、左未離し</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="139"/>
        <source>未初始化</source>
        <translation>未初期化</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="174"/>
        <source>win7</source>
        <translation>win7</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_video_control.ui" line="262"/>
        <source>显示鼠标轨迹</source>
        <translation>マウス軌跡表示</translation>
    </message>
    <message>
        <location filename="../../uiFiles/ui_video_control.ui" line="294"/>
        <source>显示空</source>
        <translation>空を表示</translation>
    </message>
    <message>
        <location filename="../dialogs/videoControl.py" line="179"/>
        <location filename="../dialogs/videoControl.py" line="634"/>
        <location filename="../dialogs/videoControl.py" line="697"/>
        <source>录像</source>
        <translation>Replay</translation>
    </message>
    <message>
        <location filename="../dialogs/videoControl.py" line="212"/>
        <source>导出选中的录像</source>
        <translation>Export selected replays</translation>
    </message>
    <message>
        <location filename="../dialogs/videoControl.py" line="369"/>
        <location filename="../dialogs/videoControl.py" line="426"/>
        <source>时间</source>
        <translation>時間</translation>
    </message>
    <message>
        <location filename="../dialogs/videoControl.py" line="374"/>
        <location filename="../dialogs/videoControl.py" line="427"/>
        <source>坐标</source>
        <translation>座標</translation>
    </message>
    <message>
        <location filename="../dialogs/videoControl.py" line="385"/>
        <location filename="../dialogs/videoControl.py" line="429"/>
        <source>类型</source>
        <translation>種類</translation>
    </message>
    <message>
        <location filename="../dialogs/videoControl.py" line="390"/>
        <location filename="../dialogs/videoControl.py" line="431"/>
        <source>详情</source>
        <translation>詳細</translation>
    </message>
    <message>
        <location filename="../dialogs/videoControl.py" line="700"/>
        <location filename="../dialogs/videoControl.py" line="788"/>
        <source>目录</source>
        <translation>Directory</translation>
    </message>
    <message>
        <location filename="../shared_types/enums.py" line="172"/>
        <source>UPK</source>
        <translation>UPK</translation>
    </message>
    <message>
        <location filename="../plugin_sdk/config_types/base_config.py" line="170"/>
        <location filename="../plugin_sdk/config_types/base_config.py" line="172"/>
        <location filename="../plugin_sdk/config_types/base_config.py" line="173"/>
        <source>该值无效</source>
        <translation>無効な値</translation>
    </message>
    <message>
        <location filename="../plugin_sdk/config_types/path_config.py" line="65"/>
        <source>选择目录</source>
        <translation>ディレクトリを選択</translation>
    </message>
    <message>
        <location filename="../plugin_sdk/config_types/text_config.py" line="66"/>
        <source>复制</source>
        <translation>コピー</translation>
    </message>
    <message>
        <location filename="../plugin_manager/config_widget.py" line="180"/>
        <source>插件</source>
        <translation>プラグイン</translation>
    </message>
    <message>
        <source>此插件无自定义配置</source>
        <translation>このプラグインにはカスタム設定がありません。</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettings.py" line="115"/>
        <source>文件位置</source>
        <translation>ファイルの場所</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettings.py" line="125"/>
        <source>录像、统计、插件数据与 onnx 模型的保存位置；录像位于其下的 replay 文件夹。修改后重启生效。</source>
        <translation>録画、統計、プラグインデータ、onnx モデルの保存先です。録画はその下の replay フォルダーに保存されます。変更は再起動後に有効になります。</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettings.py" line="130"/>
        <source>选择…</source>
        <translation>選択…</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettings.py" line="134"/>
        <source>默认</source>
        <translation>既定</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettings.py" line="140"/>
        <source>数据目录</source>
        <translation>データディレクトリ</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettings.py" line="154"/>
        <source>选择数据目录</source>
        <translation>データディレクトリを選択</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettings.py" line="160"/>
        <source>目录不可写</source>
        <translation>ディレクトリに書き込みできません</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettings.py" line="161"/>
        <source>该目录不可写，请选择其他位置。</source>
        <translation>このディレクトリには書き込みできません。別の場所を選択してください。</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettings.py" line="177"/>
        <source>浏览器无法访问的位置</source>
        <translation>ブラウザーからアクセスできない場所</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettings.py" line="178"/>
        <source>是否仍要使用该位置？</source>
        <translation>この場所をそのまま使用しますか？</translation>
    </message>
</context>
<context>
    <name>KeyBindings</name>
    <message>
        <location filename="../config/key_bindings.py" line="46"/>
        <source>初级局面 (1)</source>
        <translation>初級面 (1)</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="47"/>
        <source>中级局面 (2)</source>
        <translation>中級面 (2)</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="48"/>
        <source>高级局面 (3)</source>
        <translation>上級面 (3)</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="49"/>
        <source>自定义局面 4</source>
        <translation>カスタム局面 4</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="50"/>
        <source>自定义局面 5</source>
        <translation>カスタム局面 5</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="51"/>
        <source>自定义局面 6</source>
        <translation>カスタム局面 6</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="52"/>
        <source>重新开始一局</source>
        <translation>ゲームを再開</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="53"/>
        <source>回放当前局面</source>
        <translation>現在の局面を再生</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="54"/>
        <source>显示每格雷的概率</source>
        <translation>各マスの地雷確率を表示</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="55"/>
        <source>截屏识别概率 (OBR)</source>
        <translation>画面認識で確率を計算 (OBR)</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="56"/>
        <source>截屏识别概率 (macOS 备用)</source>
        <translation>画面認識で確率を計算 (macOS 代替)</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="58"/>
        <source>隐藏/显示计数器</source>
        <translation>カウンターの表示/非表示</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="60"/>
        <source>复制局面</source>
        <translation>局面をコピー</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="61"/>
        <source>粘贴局面</source>
        <translation>局面を貼り付け</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="62"/>
        <source>锁定/解锁鼠标到棋盘</source>
        <translation>マウスを盤面に固定/解除</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="65"/>
        <source>菜单：新游戏</source>
        <translation>メニュー: 新しいゲーム</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="66"/>
        <source>菜单：初级</source>
        <translation>メニュー: 初級</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="67"/>
        <source>菜单：中级</source>
        <translation>メニュー: 中級</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="68"/>
        <source>菜单：高级</source>
        <translation>メニュー: 上級</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="69"/>
        <source>菜单：自定义</source>
        <translation>メニュー: カスタム</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="70"/>
        <source>菜单：退出</source>
        <translation>メニュー: 終了</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="71"/>
        <source>菜单：游戏设置</source>
        <translation>メニュー: ゲーム設定</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="72"/>
        <source>菜单：关于</source>
        <translation>メニュー: バージョン情報</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="73"/>
        <source>菜单：快捷键设置</source>
        <translation>メニュー: ショートカット設定</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="74"/>
        <source>菜单：打开录像</source>
        <translation>メニュー: リプレイを開く</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="75"/>
        <source>菜单：鼠标设置</source>
        <translation>メニュー: マウス設定</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="76"/>
        <source>菜单：保存录像</source>
        <translation>メニュー: リプレイを保存</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="77"/>
        <source>菜单：播放录像</source>
        <translation>メニュー: リプレイを再生</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="78"/>
        <source>菜单：打开录像目录</source>
        <translation>メニュー: リプレイフォルダーを開く</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="79"/>
        <source>菜单：成就</source>
        <translation>メニュー: 実績</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="80"/>
        <source>菜单：个人记录</source>
        <translation>メニュー: 個人記録</translation>
    </message>
    <message>
        <location filename="../config/key_bindings.py" line="81"/>
        <source>菜单：插件管理</source>
        <translation>メニュー: プラグイン管理</translation>
    </message>
    <message>
        <location filename="../dialogs/keyBindingsEditor.py" line="44"/>
        <source>点击按键框后直接按下想要的组合键；清空输入框可禁用该快捷键。</source>
        <translation>キー入力欄をクリックし、希望のキー組み合わせを押してください。欄を空にするとショートカットを無効にできます。</translation>
    </message>
    <message>
        <location filename="../dialogs/keyBindingsEditor.py" line="48"/>
        <source>恢复默认</source>
        <translation>既定値に戻す</translation>
    </message>
    <message>
        <location filename="../dialogs/keyBindingsEditor.py" line="73"/>
        <source>滚轮缩放棋盘的修饰键：</source>
        <translation>ホイールで盤面を拡大縮小する修飾キー：</translation>
    </message>
    <message>
        <location filename="../dialogs/keyBindingsEditor.py" line="96"/>
        <source>注意：以下快捷键被重复指定：</source>
        <translation>注意: 次のショートカットが重複しています: </translation>
    </message>
    <message>
        <location filename="../dialogs/keyBindingsEditor.py" line="138"/>
        <source>快捷键冲突</source>
        <translation>ショートカットの競合</translation>
    </message>
    <message>
        <location filename="../dialogs/keyBindingsEditor.py" line="139"/>
        <source>以下快捷键被重复指定，请修改后再保存：
</source>
        <translation>次のショートカットが重複しています。保存前に変更してください:
</translation>
    </message>
    <message>
        <location filename="../dialogs/gameSettingShortcuts.py" line="31"/>
        <source>按键自定义</source>
        <translation>キーカスタマイズ</translation>
    </message>
</context>
<context>
    <name>LogViewerDialog</name>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1469"/>
        <source>日志查看</source>
        <translation>ログ表示</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1509"/>
        <source>日志源:</source>
        <translation>ログソース:</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1512"/>
        <source>主进程</source>
        <translation>メインプロセス</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1489"/>
        <source>插件: {name}</source>
        <translation>プラグイン: {name}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1521"/>
        <source>等级:</source>
        <translation>レベル:</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1532"/>
        <source>自动滚动</source>
        <translation>自動スクロール</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1538"/>
        <source>显示来源</source>
        <translation>ソース表示</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1544"/>
        <source>清空</source>
        <translation>クリア</translation>
    </message>
</context>
<context>
    <name>MainWindow</name>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="101"/>
        <source>元扫雷</source>
        <translation>Metasweeper</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="677"/>
        <source>游戏</source>
        <translation>ゲーム</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="780"/>
        <source>导出</source>
        <translation>エクスポート</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="701"/>
        <source>设置</source>
        <translation>設定</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="711"/>
        <source>语言</source>
        <translation>言語</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="733"/>
        <source>帮助</source>
        <translation>ヘルプ</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="752"/>
        <source>查看</source>
        <translation>表示</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="809"/>
        <source>新游戏</source>
        <translation>新規ゲーム</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="826"/>
        <source>初级</source>
        <translation>初級</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="843"/>
        <source>中级</source>
        <translation>中級</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="857"/>
        <source>高级</source>
        <translation>上級</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="871"/>
        <source>自定义</source>
        <translation>カスタム</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="885"/>
        <source>退出</source>
        <translation>終了</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="899"/>
        <source>游戏设置</source>
        <translation>ゲーム設定</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="913"/>
        <source>关于</source>
        <translation>バージョン情報</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="927"/>
        <source>快捷键设置</source>
        <translation>ショートカット設定</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="941"/>
        <source>打开</source>
        <translation>開く</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1007"/>
        <source>鼠标设置</source>
        <translation>マウス設定</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1073"/>
        <source>保存</source>
        <translation>保存</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1081"/>
        <source>回放</source>
        <translation>リプレイ</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1089"/>
        <source>检查更新</source>
        <translation>更新確認</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1103"/>
        <source>录像目录</source>
        <translation>リプレイフォルダ</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1120"/>
        <source>设置目录</source>
        <translation>設定フォルダ</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1131"/>
        <source>成就</source>
        <translation>実績</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1145"/>
        <source>个人纪录</source>
        <translation>個人記録</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1159"/>
        <source>插件</source>
        <translation>プラグイン</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1167"/>
        <source>高级设置</source>
        <translation>詳細設定</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1195"/>
        <source>Arbiter dat</source>
        <translation>Arbiter dat</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="774"/>
        <location filename="../mainWindowGUIImportExport.py" line="188"/>
        <location filename="../mainWindowGUIImportExport.py" line="203"/>
        <source>导入</source>
        <translation>インポート</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="179"/>
        <location filename="../mainWindowGUIImportExport.py" line="196"/>
        <location filename="../mainWindowGUIImportExport.py" line="227"/>
        <source>导入失败</source>
        <translation>インポート失敗</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="215"/>
        <source>导入成功</source>
        <translation>インポート成功</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="170"/>
        <source>选择旧版 stats.dat</source>
        <translation>旧版 stats.dat を選択</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="172"/>
        <source>DAT 文件 (stats.dat *.dat);;所有文件 (*)</source>
        <translation>DAT ファイル (stats.dat *.dat);;すべてのファイル (*)</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="180"/>
        <source>不能导入当前正在使用的 stats.dat</source>
        <translation>現在使用中の stats.dat はインポートできません</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="189"/>
        <source>旧版 stats.dat 中没有有效记录</source>
        <translation>旧版 stats.dat に有効な記録がありません</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="197"/>
        <source>当前 stats.dat 无法读取：{err}</source>
        <translation>現在の stats.dat を読み込めません：{err}</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="204"/>
        <source>共 {n} 条记录，全部与当前重复</source>
        <translation>{n} 件の記録、すべて重複</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="209"/>
        <source>成功导入 {n} 条记录</source>
        <translation>{n} 件の記録をインポートしました</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="212"/>
        <source>，跳过 {n} 条重复</source>
        <translation>、{n} 件の重複をスキップ</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="250"/>
        <location filename="../mainWindowGUIImportExport.py" line="290"/>
        <location filename="../mainWindowGUIImportExport.py" line="303"/>
        <location filename="../mainWindowGUIImportExport.py" line="343"/>
        <location filename="../mainWindowGUIImportExport.py" line="350"/>
        <location filename="../mainWindowGUIImportExport.py" line="376"/>
        <location filename="../mainWindowGUIImportExport.py" line="381"/>
        <location filename="../mainWindowGUIImportExport.py" line="390"/>
        <source>导出失败</source>
        <translation>エクスポート失敗</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="251"/>
        <location filename="../mainWindowGUIImportExport.py" line="304"/>
        <location filename="../mainWindowGUIImportExport.py" line="351"/>
        <source>stats.dat 不存在或为空</source>
        <translation>stats.dat が存在しないか空です</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="259"/>
        <source>导出 Arbiter Textstats CSV（全部）</source>
        <translation>Arbiter Textstats CSV をエクスポート（すべて）</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="262"/>
        <source>Textstats CSV 文件 (*.csv)</source>
        <translation>Textstats CSV ファイル (*.csv)</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="267"/>
        <source>导出 Arbiter Stats CSV</source>
        <translation>Arbiter Stats CSV をエクスポート</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="270"/>
        <source>Stats CSV 文件 (*.csv)</source>
        <translation>Stats CSV ファイル (*.csv)</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="291"/>
        <location filename="../mainWindowGUIImportExport.py" line="338"/>
        <source>导出 CSV 失败：{error}</source>
        <translation>CSV エクスポート失敗: {error}</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="307"/>
        <source>选择 CSV 导出目录</source>
        <translation>CSV 出力先を選択</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="316"/>
        <source>确认覆盖</source>
        <translation>上書きの確認</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="317"/>
        <source>以下文件已存在，是否覆盖？
{paths}</source>
        <translation>次のファイルは既に存在します。上書きしますか？
{paths}</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="332"/>
        <source>{path}：{n} 条记录</source>
        <translation>{path}：{n} 件</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="340"/>
        <source>已导出：</source>
        <translation>エクスポート済み：</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="342"/>
        <source>未导出：</source>
        <translation>未エクスポート：</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="382"/>
        <source>未找到有效的记录</source>
        <translation>有効な記録が見つかりません</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="294"/>
        <location filename="../mainWindowGUIImportExport.py" line="345"/>
        <location filename="../mainWindowGUIImportExport.py" line="404"/>
        <source>导出成功</source>
        <translation>エクスポート成功</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1223"/>
        <location filename="../../uiFiles/main_board.ui" line="1226"/>
        <location filename="../../uiFiles/main_board.ui" line="1229"/>
        <source>导出全部 CSV</source>
        <translation>すべてのCSVをエクスポート</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="295"/>
        <location filename="../mainWindowGUIImportExport.py" line="405"/>
        <source>已导出 {n} 条记录到
{path}</source>
        <translation>{n} 件の記録をエクスポートしました
{path}</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="358"/>
        <source>导出 meta.all.dat</source>
        <translation>meta.all.dat をエクスポート</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="360"/>
        <source>Meta All DAT 文件 (*.all.dat)</source>
        <translation>Meta All DAT ファイル (*.all.dat)</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="365"/>
        <source>导出 meta.dat</source>
        <translation>meta.dat をエクスポート</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="367"/>
        <source>Meta DAT 文件 (*.dat)</source>
        <translation>Meta DAT ファイル (*.dat)</translation>
    </message>
    <message>
        <location filename="../mainWindowGUIImportExport.py" line="391"/>
        <source>未找到记录</source>
        <translation>記録が見つかりません</translation>
    </message>
    <message>
        <location filename="../mineSweeperGUI.py" line="209"/>
        <source>数据目录</source>
        <translation>データディレクトリ</translation>
    </message>
    <message>
        <location filename="../mineSweeperGUI.py" line="1281"/>
        <location filename="../mineSweeperGUI.py" line="1295"/>
        <location filename="../mineSweeperGUI.py" line="1298"/>
        <source>更改数据目录</source>
        <translation>データディレクトリを変更</translation>
    </message>
    <message>
        <location filename="../mineSweeperGUI.py" line="1282"/>
        <source>是否把现有统计、插件数据与录像迁移到新目录？

{path}

选择“否”则新目录只使用默认设置。</source>
        <translation>既存の統計、プラグインデータ、録画を新しいディレクトリへ移行しますか？

{path}

「いいえ」を選ぶと、新しいディレクトリでは既定の設定のみを使用します。</translation>
    </message>
    <message>
        <location filename="../mineSweeperGUI.py" line="1299"/>
        <source>数据目录已设为：
{path}

重启元扫雷后生效。</source>
        <translation>データディレクトリを設定しました：
{path}

Metasweeper の再起動後に有効になります。</translation>
    </message>
    <message>
        <location filename="../mineSweeperGUI.py" line="1831"/>
        <source>粘贴失败</source>
        <translation>貼り付け失敗</translation>
    </message>
    <message>
        <location filename="../mineSweeperGUI.py" line="1832"/>
        <source>剪贴板内容无法识别为扫雷局面</source>
        <translation>クリップボードの内容がマインスイーパ盤面として認識できません</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="770"/>
        <source>数据</source>
        <translation>データ</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="790"/>
        <source>复制局面</source>
        <translation>局面をコピー</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1308"/>
        <source>局面数组</source>
        <translation>局面配列</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1319"/>
        <source>.board 文件（ascii）</source>
        <translation>.boardファイル（ascii）</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1330"/>
        <source>.board 文件（emoji）</source>
        <translation>.boardファイル（emoji）</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1341"/>
        <source>局面图片（png）</source>
        <translation>局面画像（png）</translation>
    </message>
    <message>
        <location filename="../../uiFiles/main_board.ui" line="1352"/>
        <source>局面图片（svg）</source>
        <translation>局面画像（svg）</translation>
    </message>
    <message>
        <location filename="../app/plugin_process.py" line="53"/>
        <location filename="../app/plugin_process.py" line="64"/>
        <source>插件管理器</source>
        <translation>プラグインマネージャー</translation>
    </message>
    <message>
        <location filename="../app/plugin_process.py" line="54"/>
        <source>找不到 plugin_manager.exe：
{path}

插件将被禁用。</source>
        <translation>plugin_manager.exe が見つかりません：
{path}

プラグインは無効になります。</translation>
    </message>
    <message>
        <location filename="../app/plugin_process.py" line="65"/>
        <source>启动 plugin_manager 失败：
{err}</source>
        <translation>plugin_manager の起動に失敗しました：
{err}</translation>
    </message>
</context>
<context>
    <name>PluginDownloadDialog</name>
    <message>
        <source>不能读取 ZIP 文件，压缩包可能已损坏。</source>
        <translation>ZIP ファイルを読み込めませんでした。アーカイブが破損している可能性があります。</translation>
    </message>
    <message>
        <source>ZIP 必须包含一个带有 __init__.py 的插件包。</source>
        <translation>ZIP に __init__.py を含むプラグインパッケージが 1 つ必要です。</translation>
    </message>
    <message>
        <source>无法从 ZIP 中确定有效的插件目录名。</source>
        <translation>ZIP から有効なプラグインフォルダー名を取得できませんでした。</translation>
    </message>
    <message>
        <source>仅支持读取 GitHub 和 Gitee 仓库的 README。</source>
        <translation>GitHub と Gitee のリポジトリの README を読み込めます。</translation>
    </message>
    <message>
        <source>托管平台返回了意外的 README 响应。</source>
        <translation>ホスティングサービスから予期しない README 応答が返されました。</translation>
    </message>
    <message>
        <source>README 文件超过 1 MiB 或响应超过大小限制。</source>
        <translation>README が 1 MiB を超えているか、応答がサイズ上限を超えています。</translation>
    </message>
    <message>
        <source>无法识别 README 所在的仓库分支。</source>
        <translation>README があるブランチを特定できませんでした。</translation>
    </message>
    <message>
        <source>README 不是有效的 UTF-8 文本。</source>
        <translation>README が有効な UTF-8 テキストではありません。</translation>
    </message>
    <message>
        <source>无法解析 GitHub README 响应。</source>
        <translation>GitHub の README 応答を解析できませんでした。</translation>
    </message>
    <message>
        <source>无法读取 Gitee 仓库的版本标签。</source>
        <translation>Gitee リポジトリのバージョンタグを読み込めませんでした。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="59"/>
        <source>自动识别</source>
        <translation>自動判別</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="79"/>
        <source>托管平台</source>
        <translation>ホスティングサービス</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="49"/>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="89"/>
        <source>下载插件</source>
        <translation>プラグインをダウンロード</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="65"/>
        <source>获取标签</source>
        <translation>タグを取得</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="80"/>
        <source>仓库链接</source>
        <translation>リポジトリ URL</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="94"/>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="174"/>
        <source>关闭</source>
        <translation>閉じる</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="143"/>
        <source>取消</source>
        <translation>キャンセル</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="128"/>
        <source>正在获取标签...</source>
        <translation>タグを取得中...</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="134"/>
        <source>正在下载并安装...</source>
        <translation>ダウンロードしてインストール中...</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="177"/>
        <source>操作失败：{error}</source>
        <translation>操作に失敗しました: {error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="179"/>
        <source>已取消。</source>
        <translation>キャンセルしました。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="183"/>
        <source>此仓库没有可用的标签。</source>
        <translation>このリポジトリにはタグがありません。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="187"/>
        <source>已安装到 {path}。重启插件管理器后生效。</source>
        <translation>{path} にインストールしました。プラグインマネージャーを再起動すると有効になります。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_download_dialog.py" line="207"/>
        <source>正在取消...</source>
        <translation>キャンセル中...</translation>
    </message>
    <message>
        <source>GitHub API 匿名请求额度已用完；尝试从标签网页读取版本。</source>
        <translation>GitHub API の匿名リクエスト上限に達したため、タグページからバージョンを取得します。</translation>
    </message>
    <message>
        <source>GitHub API 已限流，且无法从公开标签网页读取版本。</source>
        <translation>GitHub API がレート制限中で、公開タグページからもバージョンを取得できません。</translation>
    </message>
    <message>
        <source>GitHub 搜索 API 已限流，且公开搜索页面无法解析。</source>
        <translation>GitHub 検索 API がレート制限中で、公開検索ページも解析できません。</translation>
    </message>
    <message>
        <source>GitHub 搜索结果不完整，改用公开搜索页面。</source>
        <translation>GitHub の検索結果が不完全なため、公開検索ページを使用します。</translation>
    </message>
    <message>
        <source>下载服务器返回了不完整的重定向。</source>
        <translation>ダウンロードサーバーが不完全なリダイレクトを返しました。</translation>
    </message>
    <message>
        <source>下载重定向到未授权的主机，已拒绝。</source>
        <translation>未許可のホストへのリダイレクトを拒否しました。</translation>
    </message>
    <message>
        <source>下载重定向次数超过限制。</source>
        <translation>ダウンロードのリダイレクト回数が上限を超えました。</translation>
    </message>
    <message>
        <source>下载链接不是 HTTPS，已拒绝。</source>
        <translation>ダウンロード URL が HTTPS ではないため拒否しました。</translation>
    </message>
    <message>
        <source>下载链接使用未授权的端口，已拒绝。</source>
        <translation>未許可のポートを使用するダウンロード URL を拒否しました。</translation>
    </message>
    <message>
        <source>下载链接包含无效端口，已拒绝。</source>
        <translation>ダウンロード URL のポートが無効なため拒否しました。</translation>
    </message>
    <message>
        <source>下载链接包含非法主机，已拒绝。</source>
        <translation>ダウンロード URL のホスト名が無効なため拒否しました。</translation>
    </message>
    <message>
        <source>不支持此托管平台。</source>
        <translation>このホスティングプラットフォームには対応していません。</translation>
    </message>
    <message>
        <source>不支持的插件搜索源：{source}</source>
        <translation>サポートされていないプラグイン検索元: {source}</translation>
    </message>
    <message>
        <source>不能更新非普通插件目录。</source>
        <translation>通常のプラグインディレクトリ以外は更新できません。</translation>
    </message>
    <message>
        <source>仓库或版本不存在，或仓库不是公开仓库。</source>
        <translation>リポジトリまたはバージョンが存在しないか、公開リポジトリではありません。</translation>
    </message>
    <message>
        <source>压缩包包含不安全的路径或符号链接。</source>
        <translation>アーカイブに安全でないパスまたはシンボリックリンクが含まれています。</translation>
    </message>
    <message>
        <source>压缩包必须包含一个仓库根目录。</source>
        <translation>アーカイブにはリポジトリのルートディレクトリが 1 つ必要です。</translation>
    </message>
    <message>
        <source>存在多个同名插件，无法确定更新目标，请先清理重复安装。</source>
        <translation>同名のプラグインが複数あるため、更新対象を特定できません。重複したインストールを先に整理してください。</translation>
    </message>
    <message>
        <source>托管平台拒绝请求或请求次数已达上限，请稍后重试。</source>
        <translation>ホスティングサービスがリクエストを拒否したか、リクエスト上限に達しました。しばらくしてから再試行してください。</translation>
    </message>
    <message>
        <source>插件压缩包超过 100 MiB。</source>
        <translation>プラグインアーカイブが 100 MiB を超えています。</translation>
    </message>
    <message>
        <source>插件来源不匹配，不能自动更新。</source>
        <translation>プラグインの取得元が一致しないため、自動更新できません。</translation>
    </message>
    <message>
        <source>插件目录名相同，但插件标识不匹配，不能覆盖：{path}</source>
        <translation>プラグインディレクトリ名は同じですがプラグイン識別子が一致しないため、上書きできません：{path}</translation>
    </message>
    <message>
        <source>插件目录在导入期间发生变化，请重新导入。</source>
        <translation>インポート中にプラグインディレクトリが変更されました。もう一度インポートしてください。</translation>
    </message>
    <message>
        <source>插件目录已存在，不会覆盖：{path}</source>
        <translation>プラグインディレクトリは既に存在するため上書きしません: {path}</translation>
    </message>
    <message>
        <source>插件目录已存在，且不是受管理的插件，不能覆盖：{path}</source>
        <translation>プラグインディレクトリは既に存在し、管理対象のプラグインではないため上書きできません：{path}</translation>
    </message>
    <message>
        <source>插件索引文件超过 1 MiB。</source>
        <translation>プラグインインデックスファイルが 1 MiB を超えています。</translation>
    </message>
    <message>
        <source>插件解压后超过 500 MiB。</source>
        <translation>展開後のプラグインが 500 MiB を超えています。</translation>
    </message>
    <message>
        <source>无法自动识别此站点，请选择托管平台。</source>
        <translation>このサイトを自動判別できません。ホスティングプラットフォームを選択してください。</translation>
    </message>
    <message>
        <source>无法解析 GitHub 插件搜索结果。</source>
        <translation>GitHub プラグイン検索結果を解析できません。</translation>
    </message>
    <message>
        <source>标签对应的 commit 不是有效的十六进制哈希，拒绝下载可变引用。</source>
        <translation>タグの commit が有効な 16 進数ハッシュではないため、可変参照のダウンロードを拒否しました。</translation>
    </message>
    <message>
        <source>自建站点不允许使用内网或保留 IP 地址。</source>
        <translation>セルフホストのサイトではプライベート IP または予約済み IP を使用できません。</translation>
    </message>
    <message>
        <source>请输入有效的仓库 HTTPS 链接。</source>
        <translation>有効なリポジトリの HTTPS URL を入力してください。</translation>
    </message>
    <message>
        <source>链接与所选托管平台不匹配。</source>
        <translation>URL と選択したホスティングプラットフォームが一致しません。</translation>
    </message>
</context>
<context>
    <name>PluginEnvironmentDialog</name>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1133"/>
        <location filename="../plugin_manager/main_window.py" line="1289"/>
        <source>插件依赖环境</source>
        <translation>プラグイン依存環境</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1141"/>
        <source>依赖下载源（每行一个，第一行为主源，其余为备用源）：</source>
        <translation>依存パッケージのダウンロード元（1行に1つ、先頭がメイン、以降は予備）：</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1150"/>
        <source>当前运行环境：{tag}</source>
        <translation>現在の実行環境：{tag}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1154"/>
        <location filename="../plugin_manager/main_window.py" line="1243"/>
        <source>选择插件依赖环境目录</source>
        <translation>プラグイン依存環境ディレクトリを選択</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1156"/>
        <source>选择…</source>
        <translation>選択…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1171"/>
        <source>查看已安装的包</source>
        <translation>インストール済みパッケージを表示</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1209"/>
        <source>未选择依赖环境目录</source>
        <translation>依存環境ディレクトリが選択されていません</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1211"/>
        <source>所选目录是虚拟环境</source>
        <translation>選択したディレクトリは仮想環境です</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1213"/>
        <source>所选目录不是虚拟环境（可作为普通库目录）</source>
        <translation>選択したディレクトリは仮想環境ではありません（通常のライブラリディレクトリとして使用可能）</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1215"/>
        <source>所选路径不是目录</source>
        <translation>選択したパスはディレクトリではありません</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1219"/>
        <source>目录及其父目录不存在</source>
        <translation>ディレクトリとその親ディレクトリが存在しません</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1223"/>
        <source>无法检查目录：{error}</source>
        <translation>ディレクトリを確認できません：{error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1230"/>
        <source>已安装的包</source>
        <translation>インストール済みパッケージ</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1230"/>
        <source>请先选择依赖目录。</source>
        <translation>先に依存ディレクトリを選択してください。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1235"/>
        <location filename="../plugin_manager/main_window.py" line="1278"/>
        <source>无效的依赖下载源</source>
        <translation>依存パッケージのダウンロード元が無効です</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1255"/>
        <source>目标目录必须为空</source>
        <translation>対象ディレクトリは空である必要があります</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1257"/>
        <source>目标目录的父目录不存在</source>
        <translation>対象ディレクトリの親が存在しません</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1136"/>
        <source>使用当前运行环境安装兼容的 wheel。目录变更后需重启插件管理器。</source>
        <translation>現在の実行環境を使って互換性のある wheel をインストールします。ディレクトリ変更後はプラグインマネージャーを再起動してください。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1159"/>
        <source>恢复默认</source>
        <translation>デフォルトに戻す</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1168"/>
        <source>创建依赖目录</source>
        <translation>依存関係ディレクトリを作成</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1199"/>
        <location filename="../plugin_manager/main_window.py" line="1259"/>
        <source>创建依赖目录失败</source>
        <translation>依存関係ディレクトリの作成に失敗しました</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1221"/>
        <source>目录尚不存在；可点击“创建依赖目录”手动创建</source>
        <translation>ディレクトリはまだ存在しません。「依存関係ディレクトリを作成」をクリックして作成できます。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_lib_env.py" line="76"/>
        <source>Python {major}.{minor} ({bits} 位)</source>
        <translation>Python {major}.{minor}（{bits} ビット）</translation>
    </message>
    <message>
        <location filename="../plugin_manager/settings_manager.py" line="34"/>
        <source>无效的 Python 包源 URL：{url}</source>
        <translation>無効な Python パッケージソース URL: {url}</translation>
    </message>
    <message>
        <source>使用库目录: {path}</source>
        <translation>ライブラリディレクトリを使用: {path}</translation>
    </message>
    <message>
        <source>使用虚拟环境: {path}</source>
        <translation>仮想環境を使用: {path}</translation>
    </message>
    <message>
        <source>使用虚拟环境的依赖目录: {path}</source>
        <translation>仮想環境の依存ディレクトリを使用: {path}</translation>
    </message>
    <message>
        <source>依赖目录不存在或不是目录</source>
        <translation>依存ディレクトリが存在しないか、ディレクトリではありません</translation>
    </message>
    <message>
        <source>创建依赖目录失败: {error}</source>
        <translation>依存ディレクトリを作成できませんでした: {error}</translation>
    </message>
    <message>
        <source>创建虚拟环境失败: {error}</source>
        <translation>仮想環境を作成できませんでした: {error}</translation>
    </message>
    <message>
        <source>已创建虚拟环境: {path}</source>
        <translation>仮想環境を作成しました: {path}</translation>
    </message>
    <message>
        <source>无法确认虚拟环境与当前 {tag} 兼容，请选择普通库目录</source>
        <translation>仮想環境が現在の {tag} と互換か確認できません。通常のライブラリディレクトリを選択してください。</translation>
    </message>
    <message>
        <source>无法读取虚拟环境配置: {error}</source>
        <translation>仮想環境の設定を読み取れません: {error}</translation>
    </message>
    <message>
        <source>未找到与当前 {tag} 匹配的解释器，无法创建虚拟环境</source>
        <translation>現在の {tag} に一致するインタープリターがないため、仮想環境を作成できません。</translation>
    </message>
    <message>
        <source>目录不存在</source>
        <translation>ディレクトリが存在しません</translation>
    </message>
    <message>
        <source>虚拟环境不完整，未找到 Python 解释器</source>
        <translation>仮想環境が不完全です: Python インタープリターが見つかりません</translation>
    </message>
    <message>
        <source>虚拟环境不完整，未找到 site-packages</source>
        <translation>仮想環境が不完全です: site-packages が見つかりません</translation>
    </message>
    <message>
        <source>虚拟环境创建后未找到 site-packages</source>
        <translation>仮想環境の作成後に site-packages が見つかりません</translation>
    </message>
    <message>
        <source>虚拟环境解释器与当前 {tag} 不匹配</source>
        <translation>仮想環境のインタープリターが現在の {tag} と一致しません</translation>
    </message>
</context>
<context>
    <name>PluginInfoDialog</name>
    <message>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="71"/>
        <source>插件详情 - {name}</source>
        <translation>プラグイン詳細 - {name}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="87"/>
        <source>基本信息</source>
        <translation>基本情報</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="89"/>
        <source>名称</source>
        <translation>名前</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="90"/>
        <source>版本</source>
        <translation>バージョン</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="91"/>
        <source>作者</source>
        <translation>作者</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="93"/>
        <source>暂无描述</source>
        <translation>説明なし</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="95"/>
        <source>描述</source>
        <translation>説明</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="100"/>
        <source>订阅的事件</source>
        <translation>購読イベント</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="102"/>
        <source>权限</source>
        <translation>権限</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="124"/>
        <location filename="../plugin_manager/plugin_info_dialog.py" line="191"/>
        <source>无</source>
        <translation>なし</translation>
    </message>
    <message>
        <source>已授予</source>
        <translation>許可済み</translation>
    </message>
    <message>
        <source>未授予</source>
        <translation>未許可</translation>
    </message>
    <message>
        <source>类名:</source>
        <translation>クラス名:</translation>
    </message>
</context>
<context>
    <name>PluginManagerWindow</name>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2160"/>
        <location filename="../plugin_manager/main_window.py" line="2364"/>
        <source>关于</source>
        <translation>バージョン情報</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2773"/>
        <source>关于插件管理器</source>
        <translation>プラグインマネージャーについて</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2772"/>
        <source>版本 {version}</source>
        <translation>バージョン {version}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2087"/>
        <location filename="../plugin_manager/main_window.py" line="2350"/>
        <location filename="../plugin_manager/main_window.py" line="2428"/>
        <source>从 ZIP 导入插件…</source>
        <translation>ZIP からプラグインをインポート…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2430"/>
        <location filename="../plugin_manager/main_window.py" line="2516"/>
        <location filename="../plugin_manager/main_window.py" line="2532"/>
        <location filename="../plugin_manager/main_window.py" line="2554"/>
        <location filename="../plugin_manager/main_window.py" line="2573"/>
        <source>ZIP 压缩包 (*.zip)</source>
        <translation>ZIP アーカイブ (*.zip)</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2104"/>
        <location filename="../plugin_manager/main_window.py" line="2354"/>
        <source>重启插件管理器</source>
        <translation>プラグインマネージャーを再起動</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2460"/>
        <source>导入完成，插件已加入列表。</source>
        <translation>インポートが完了し、一覧にプラグインが追加されました。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2462"/>
        <source>导入完成，重启插件管理器后生效。</source>
        <translation>インポートが完了しました。プラグインを読み込むにはマネージャーを再起動してください。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2464"/>
        <source>插件已安装，但加载失败。请查看插件列表中的详情或日志。</source>
        <translation>プラグインはインストールされましたが、読み込めませんでした。詳細またはログを確認してください。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2199"/>
        <location filename="../plugin_manager/main_window.py" line="2370"/>
        <source>插件市场</source>
        <translation>プラグインマーケット</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2264"/>
        <location filename="../plugin_manager/main_window.py" line="2371"/>
        <source>打开插件市场</source>
        <translation>プラグインマーケットを開く</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3133"/>
        <source>暂无插件</source>
        <translation>プラグインがありません</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3136"/>
        <source>从插件市场查找并安装插件。</source>
        <translation>マーケットでプラグインを探してインストールできます。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3133"/>
        <source>未打开插件窗口</source>
        <translation>開いているプラグインウィンドウがありません</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3135"/>
        <source>双击左侧的就绪插件，或选中后按 Enter。</source>
        <translation>左の一覧で準備完了のプラグインをダブルクリックするか、選択して Enter キーを押してください。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2228"/>
        <location filename="../plugin_manager/main_window.py" line="2372"/>
        <location filename="../plugin_manager/main_window.py" line="3220"/>
        <source>查看详情</source>
        <translation>詳細を表示</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3177"/>
        <source>未启动</source>
        <translation>未起動</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3180"/>
        <source>初始化中</source>
        <translation>初期化中</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3185"/>
        <source>停止中</source>
        <translation>停止中</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3193"/>
        <source>已就绪</source>
        <translation>準備完了</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3195"/>
        <source>已停止</source>
        <translation>停止済み</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3203"/>
        <source>缺少依赖</source>
        <translation>依存関係が不足</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3204"/>
        <source>依赖版本冲突</source>
        <translation>依存関係の競合</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3205"/>
        <source>依赖待检查</source>
        <translation>依存関係が未確認</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3217"/>
        <location filename="../plugin_manager/main_window.py" line="3936"/>
        <source>初始化失败</source>
        <translation>初期化に失敗</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2099"/>
        <location filename="../plugin_manager/main_window.py" line="2353"/>
        <source>自动更新插件</source>
        <translation>プラグインを自動更新</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2645"/>
        <source>已自动更新 {count} 个插件。重启插件管理器后生效。</source>
        <translation>{count} 個のプラグインを自動更新しました。適用するにはプラグインマネージャーを再起動してください。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2663"/>
        <source>正在等待自动更新结束…</source>
        <translation>自動更新の終了を待っています…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2958"/>
        <source>正在自动更新插件…</source>
        <translation>プラグインを自動更新しています…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2084"/>
        <location filename="../plugin_manager/main_window.py" line="2349"/>
        <source>插件市场...</source>
        <translation>プラグインマーケット...</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2023"/>
        <location filename="../plugin_manager/main_window.py" line="2286"/>
        <location filename="../plugin_manager/main_window.py" line="2347"/>
        <location filename="../plugin_manager/main_window.py" line="2614"/>
        <location filename="../plugin_manager/main_window.py" line="2649"/>
        <location filename="../plugin_manager/main_window.py" line="2700"/>
        <location filename="../plugin_manager/main_window.py" line="4000"/>
        <source>插件管理器</source>
        <translation>プラグインマネージャー</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2109"/>
        <location filename="../plugin_manager/main_window.py" line="2355"/>
        <source>设置</source>
        <translation>設定</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2113"/>
        <location filename="../plugin_manager/main_window.py" line="2356"/>
        <source>基础设置...</source>
        <translation>基本設定...</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2126"/>
        <location filename="../plugin_manager/main_window.py" line="2358"/>
        <source>控制授权...</source>
        <translation>認可設定...</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2151"/>
        <location filename="../plugin_manager/main_window.py" line="2361"/>
        <source>启动调试</source>
        <translation>デバッグ開始</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2157"/>
        <location filename="../plugin_manager/main_window.py" line="2363"/>
        <location filename="../plugin_manager/main_window.py" line="2747"/>
        <location filename="../plugin_manager/main_window.py" line="2758"/>
        <location filename="../plugin_manager/main_window.py" line="2766"/>
        <source>插件开发指南</source>
        <translation>開発ガイド</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2144"/>
        <location filename="../plugin_manager/main_window.py" line="2367"/>
        <source>清理全部日志...</source>
        <translation>すべてのログを消去...</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2867"/>
        <location filename="../plugin_manager/main_window.py" line="2890"/>
        <source>清理全部日志</source>
        <translation>すべてのログを消去</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2147"/>
        <location filename="../plugin_manager/main_window.py" line="2369"/>
        <source>清空日志目录下的所有日志文件内容</source>
        <translation>ログディレクトリ内のすべてのログファイルの内容を消去します</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2868"/>
        <source>将清空日志目录下的所有日志文件内容：
{path}

该操作不可撤销，确定继续吗？</source>
        <translation>このディレクトリ内のすべてのログファイルの内容を消去します：
{path}

この操作は元に戻せません。続行しますか？</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2891"/>
        <source>已清理 {n} 个日志文件，{failed} 个清理失败。
文件可能被其它程序占用。</source>
        <translation>{n} 個のログファイルを消去しました（{failed} 個失敗）。
ファイルが他のプログラムで使用されている可能性があります。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2899"/>
        <source>已清理 {n} 个日志文件</source>
        <translation>{n} 個のログファイルを消去しました</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2205"/>
        <location filename="../plugin_manager/main_window.py" line="2207"/>
        <location filename="../plugin_manager/main_window.py" line="2373"/>
        <location filename="../plugin_manager/main_window.py" line="2374"/>
        <source>刷新插件列表</source>
        <translation>プラグイン一覧を更新</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2132"/>
        <location filename="../plugin_manager/main_window.py" line="2194"/>
        <location filename="../plugin_manager/main_window.py" line="2221"/>
        <location filename="../plugin_manager/main_window.py" line="2359"/>
        <location filename="../plugin_manager/main_window.py" line="2375"/>
        <source>插件列表</source>
        <translation>プラグイン一覧</translation>
    </message>
    <message>
        <source>正在连接...</source>
        <translation>接続中...</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2326"/>
        <location filename="../plugin_manager/main_window.py" line="2378"/>
        <source>插件管理器 - 右键打开菜单</source>
        <translation>プラグインマネージャー - 右クリック</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2329"/>
        <location filename="../plugin_manager/main_window.py" line="2379"/>
        <source>显示主窗口</source>
        <translation>ウィンドウ表示</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2333"/>
        <location filename="../plugin_manager/main_window.py" line="2380"/>
        <source>退出</source>
        <translation>終了</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2361"/>
        <location filename="../plugin_manager/main_window.py" line="3014"/>
        <source>调试已启动</source>
        <translation>デバッグ開始済</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2748"/>
        <source>未找到插件开发指南文档：
{path}</source>
        <translation>開発ガイドが見つかりません:
{path}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2759"/>
        <source>无法读取文档：
{error}</source>
        <translation>ドキュメントを読めません:
{error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2816"/>
        <source>设置已保存</source>
        <translation>設定を保存しました</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2082"/>
        <location filename="../plugin_manager/main_window.py" line="2348"/>
        <source>插件</source>
        <translation>プラグイン</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2119"/>
        <location filename="../plugin_manager/main_window.py" line="2357"/>
        <source>插件依赖环境...</source>
        <translation>プラグイン依存環境...</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2138"/>
        <location filename="../plugin_manager/main_window.py" line="2365"/>
        <source>工具</source>
        <translation>ツール</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2139"/>
        <location filename="../plugin_manager/main_window.py" line="2366"/>
        <source>查看日志</source>
        <translation>ログを表示</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2156"/>
        <location filename="../plugin_manager/main_window.py" line="2362"/>
        <source>帮助</source>
        <translation>ヘルプ</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2929"/>
        <source>未连接 (重连 {n} 次)</source>
        <translation>未接続 (再接続 {n})</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2930"/>
        <source>未连接到主进程</source>
        <translation>メインプロセスに未接続</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2810"/>
        <source>依赖环境设置已保存；下载源用于后续手动安装，目录变更重启后生效。</source>
        <translation>依存環境の設定を保存しました。ダウンロード元は今後の手動インストールに適用され、ディレクトリ変更は再起動後に有効になります。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2975"/>
        <location filename="../plugin_manager/main_window.py" line="2983"/>
        <source>安装调试依赖</source>
        <translation>デバッグ依存関係をインストール</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2976"/>
        <source>调试库 debugpy 尚未安装。现在手动安装吗？</source>
        <translation>デバッグライブラリ debugpy がインストールされていません。今すぐインストールしますか？</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3003"/>
        <source>debugpy 安装后仍无法导入：{error}。请重启插件管理器后重试。</source>
        <translation>インストール後も debugpy をインポートできません：{error}。プラグインマネージャーを再起動して再試行してください。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3017"/>
        <source>调试服务已在端口 5678 启动，等待 VS Code 连接。重启插件管理器可关闭调试。</source>
        <translation>ポート5678でデバッグサーバー起動。再起動で終了。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3022"/>
        <source>调试</source>
        <translation>デバッグ</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3023"/>
        <source>启动调试服务失败：{error}</source>
        <translation>デバッグサービスを開始できません：{error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3182"/>
        <source>{name}（初始化中...）</source>
        <translation>{name}（初期化中...）</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3187"/>
        <source>{name}（关闭中...）</source>
        <translation>{name}（終了中...）</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3203"/>
        <source>（缺少依赖）</source>
        <translation>（依存関係不足）</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3204"/>
        <source>（依赖版本冲突）</source>
        <translation>（依存関係のバージョン競合）</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3205"/>
        <source>（依赖待检查）</source>
        <translation>（依存関係が未確認）</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3249"/>
        <source>{name}（加载失败）</source>
        <translation>{name}（読み込み失敗）</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3190"/>
        <source>已禁用</source>
        <translation>無効</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3253"/>
        <source>加载失败</source>
        <translation>読み込みに失敗</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3313"/>
        <source>已安装</source>
        <translation>インストール済み</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3314"/>
        <source>未安装</source>
        <translation>未インストール</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3316"/>
        <source>无法确认</source>
        <translation>確認できません</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3337"/>
        <source>插件加载失败：{error}</source>
        <translation>プラグインの読み込みに失敗しました：{error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3288"/>
        <source>插件依赖</source>
        <translation>プラグインの依存関係</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2494"/>
        <source>部分插件处理失败：
{details}</source>
        <translation>一部のプラグインの処理に失敗しました：
{details}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3300"/>
        <source>依赖</source>
        <translation>依存関係</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3300"/>
        <source>已安装版本</source>
        <translation>インストール済みバージョン</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3300"/>
        <source>状态</source>
        <translation>状態</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3315"/>
        <source>版本不符</source>
        <translation>バージョン不一致</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3317"/>
        <source>不适用</source>
        <translation>対象外</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3325"/>
        <source>—</source>
        <translation>—</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3331"/>
        <source>此插件没有额外依赖。</source>
        <translation>このプラグインに追加の依存関係はありません。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3349"/>
        <source>手动安装此插件依赖</source>
        <translation>このプラグインの依存関係を手動でインストール</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3364"/>
        <source>安装插件依赖</source>
        <translation>プラグインの依存関係をインストール</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3370"/>
        <source>{name} 的依赖已安装。重启插件管理器后重新加载插件。</source>
        <translation>{name} の依存関係をインストールしました。プラグインマネージャーを再起動してプラグインを再読み込みしてください。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3212"/>
        <location filename="../plugin_manager/main_window.py" line="3254"/>
        <location filename="../plugin_manager/main_window.py" line="3395"/>
        <location filename="../plugin_manager/main_window.py" line="3456"/>
        <source>查看依赖详情</source>
        <translation>依存関係の詳細を表示</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3436"/>
        <source>启用</source>
        <translation>有効</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3437"/>
        <source>禁用</source>
        <translation>無効</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3448"/>
        <source>插件详情</source>
        <translation>プラグイン情報</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3417"/>
        <source>打开窗口</source>
        <translation>ウィンドウを開く</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3418"/>
        <source>关闭窗口</source>
        <translation>ウィンドウを閉じる</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3461"/>
        <source>打开日志</source>
        <translation>ログを開く</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3449"/>
        <source>查看 README</source>
        <translation>README を表示</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3468"/>
        <source>一键授权控制权限</source>
        <translation>制御権限を一括で許可</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3429"/>
        <source>设置...</source>
        <translation>設定...</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3648"/>
        <source>已授权 {n} 个控制命令给插件 {name}</source>
        <translation>プラグイン {name} に {n} 個の制御コマンドを許可しました</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3750"/>
        <source>README</source>
        <translation>README</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3751"/>
        <source>读取 README 失败: {err}</source>
        <translation>README の読み込みに失敗: {err}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3811"/>
        <source>插件设置</source>
        <translation>プラグイン設定</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2287"/>
        <location filename="../plugin_manager/main_window.py" line="2615"/>
        <location filename="../plugin_manager/main_window.py" line="3812"/>
        <source>保存插件设置失败：
{err}</source>
        <translation>プラグイン設定の保存に失敗しました：
{err}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="4001"/>
        <source>程序已在系统托盘中运行</source>
        <translation>システムトレイで実行中</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="4010"/>
        <source>确认关闭</source>
        <translation>終了確認</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="4011"/>
        <source>关闭窗口将停止插件管理器，确定吗？</source>
        <translation>終了するとプラグインマネージャーが停止します。よろしいですか？</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2091"/>
        <location filename="../plugin_manager/main_window.py" line="2351"/>
        <location filename="../plugin_manager/main_window.py" line="2515"/>
        <location filename="../plugin_manager/main_window.py" line="2553"/>
        <location filename="../plugin_manager/main_window.py" line="3474"/>
        <source>导出插件数据…</source>
        <translation>プラグインデータをエクスポート…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2095"/>
        <location filename="../plugin_manager/main_window.py" line="2352"/>
        <location filename="../plugin_manager/main_window.py" line="2531"/>
        <location filename="../plugin_manager/main_window.py" line="2572"/>
        <location filename="../plugin_manager/main_window.py" line="3475"/>
        <source>导入插件数据…</source>
        <translation>プラグインデータをインポート…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2482"/>
        <source>数据传输失败：{error}</source>
        <translation>データ転送に失敗しました: {error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2486"/>
        <source>成功：{ok}，失败：{failed}，跳过：{skipped}</source>
        <translation>成功: {ok}、失敗: {failed}、スキップ: {skipped}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2523"/>
        <location filename="../plugin_manager/main_window.py" line="2561"/>
        <source>导出插件数据</source>
        <translation>プラグインデータをエクスポート</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2523"/>
        <location filename="../plugin_manager/main_window.py" line="2561"/>
        <source>正在导出插件数据…</source>
        <translation>プラグインデータをエクスポート中…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2524"/>
        <location filename="../plugin_manager/main_window.py" line="2564"/>
        <source>插件数据导出完成</source>
        <translation>プラグインデータのエクスポートが完了しました</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2536"/>
        <location filename="../plugin_manager/main_window.py" line="2543"/>
        <location filename="../plugin_manager/main_window.py" line="2577"/>
        <location filename="../plugin_manager/main_window.py" line="2584"/>
        <source>导入插件数据</source>
        <translation>プラグインデータをインポート</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2537"/>
        <location filename="../plugin_manager/main_window.py" line="2578"/>
        <source>导入会覆盖归档中包含的插件数据文件，继续吗？</source>
        <translation>アーカイブに含まれるプラグインデータファイルを上書きします。続行しますか？</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2543"/>
        <location filename="../plugin_manager/main_window.py" line="2584"/>
        <source>正在导入插件数据…</source>
        <translation>プラグインデータをインポート中…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2544"/>
        <location filename="../plugin_manager/main_window.py" line="2587"/>
        <source>插件数据导入完成</source>
        <translation>プラグインデータのインポートが完了しました</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="2701"/>
        <source>重启插件管理器失败：{error}</source>
        <translation>プラグインマネージャーの再起動に失敗しました: {error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3218"/>
        <source>{name}（初始化失败）</source>
        <translation>{name}（初期化に失敗）</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3400"/>
        <source>卸载插件…</source>
        <translation>プラグインをアンインストール…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3497"/>
        <source>无法卸载插件</source>
        <translation>プラグインをアンインストールできません</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3506"/>
        <source>卸载 {name}？</source>
        <translation>{name} をアンインストールしますか？</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3508"/>
        <source>此安装目录包含：{names}</source>
        <translation>このインストールディレクトリには次が含まれます: {names}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3511"/>
        <location filename="../plugin_manager/main_window.py" line="3557"/>
        <source>同时清理独享依赖：{packages}</source>
        <translation>専用依存関係も削除: {packages}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3515"/>
        <source>勾选后也会清理这组独享依赖，其中有包缺少安装归属记录：{packages}</source>
        <translation>選択すると次の専用依存関係も削除します。一部のパッケージには所有記録がありません: {packages}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3519"/>
        <source>共享或无法确认归属的依赖将保留：{packages}</source>
        <translation>共有または所有者を確認できない依存関係は保持されます: {packages}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3523"/>
        <source>保留插件配置、历史记录和存档。</source>
        <translation>プラグイン設定、履歴、アーカイブは保持されます。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3525"/>
        <location filename="../plugin_manager/main_window.py" line="3552"/>
        <source>卸载插件</source>
        <translation>プラグインをアンインストール</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3531"/>
        <source>同时清理这组独享依赖</source>
        <translation>これらの専用依存関係も削除</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3533"/>
        <source>卸载</source>
        <translation>アンインストール</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3550"/>
        <source>插件仍在停止，请稍后重试。</source>
        <translation>プラグインはまだ停止中です。後でもう一度お試しください。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3552"/>
        <source>正在卸载…</source>
        <translation>アンインストール中…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3583"/>
        <source>重启后卸载</source>
        <translation>再起動後にアンインストール</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3584"/>
        <source>文件可能正在使用，已恢复原有文件。要现在重启插件管理器并在加载插件前执行同一卸载计划吗？</source>
        <translation>ファイルが使用中の可能性があるため元に戻しました。今すぐ再起動し、プラグイン読み込み前に同じアンインストール計画を実行しますか？</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3592"/>
        <source>无法安排卸载</source>
        <translation>アンインストールを予約できません</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3596"/>
        <location filename="../plugin_manager/main_window.py" line="3630"/>
        <source>卸载失败</source>
        <translation>アンインストールに失敗しました</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3611"/>
        <location filename="../plugin_manager/main_window.py" line="3619"/>
        <source>插件已卸载。请重启插件管理器以刷新运行环境。</source>
        <translation>プラグインをアンインストールしました。実行環境を更新するにはプラグインマネージャーを再起動してください。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3618"/>
        <source>卸载完成</source>
        <translation>アンインストール完了</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="3628"/>
        <source>卸载失败：{error}</source>
        <translation>アンインストールに失敗しました: {error}</translation>
    </message>
    <message>
        <source>Cannot read requirements: {error}</source>
        <translation>requirements.txt を読み取れません: {error}</translation>
    </message>
    <message>
        <source>Cannot verify requirement: {error}</source>
        <translation>依存関係を検証できません: {error}</translation>
    </message>
    <message>
        <source>Direct URLs and extras cannot be verified</source>
        <translation>直接 URL と extras は検証できません</translation>
    </message>
    <message>
        <source>Distribution lists a linked path</source>
        <translation>配布物にリンクされたパスがあります</translation>
    </message>
    <message>
        <source>Distribution lists a non-file path</source>
        <translation>配布物にファイルでないパスがあります</translation>
    </message>
    <message>
        <source>Distribution lists files outside its environment</source>
        <translation>配布物に環境外のファイルがあります</translation>
    </message>
    <message>
        <source>Distribution metadata not found</source>
        <translation>配布メタデータが見つかりません</translation>
    </message>
    <message>
        <source>Distribution metadata unavailable in packaged application</source>
        <translation>パッケージ版では配布メタデータを利用できません</translation>
    </message>
    <message>
        <source>Environment marker does not apply</source>
        <translation>環境マーカーは適用されません</translation>
    </message>
    <message>
        <source>Installed version does not satisfy constraint</source>
        <translation>インストール済みバージョンが条件を満たしていません</translation>
    </message>
    <message>
        <source>Missing distribution file list</source>
        <translation>配布物のファイル一覧がありません</translation>
    </message>
    <message>
        <source>Unsupported or invalid requirement</source>
        <translation>サポートされていないか、無効な依存関係指定です</translation>
    </message>
    <message>
        <source>只支持卸载由管理器安装的用户插件。</source>
        <translation>管理者がインストールしたユーザープラグインのみアンインストールできます。</translation>
    </message>
    <message>
        <source>插件或依赖环境已变化，请重新确认卸载。</source>
        <translation>プラグインまたは依存環境が変更されました。アンインストールを再確認してください。</translation>
    </message>
    <message>
        <source>无效的插件目录</source>
        <translation>無効なプラグインディレクトリ</translation>
    </message>
    <message>
        <source>无法完整核对已安装包的文件清单，已保留共享环境中的包。</source>
        <translation>インストール済みパッケージのファイルを完全に確認できないため、共有環境のパッケージを保持しました。</translation>
    </message>
    <message>
        <source>无法确认依赖关系，已保留共享环境中的包。</source>
        <translation>依存関係を確認できないため、共有環境のパッケージを保持しました。</translation>
    </message>
    <message>
        <source>无法读取插件依赖环境，卸载时会保留其中的包。</source>
        <translation>プラグイン依存環境を読み取れないため、アンインストール時もパッケージを保持します。</translation>
    </message>
    <message>
        <source>部分文件恢复失败，备份仍在原处：
{files}</source>
        <translation>一部のファイルを復元できませんでした。バックアップは元の場所に残っています：
{files}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/restart.py" line="180"/>
        <source>Plugin manager restart failed:
{error}</source>
        <translation>プラグインマネージャーの再起動に失敗しました：
{error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/restart.py" line="182"/>
        <source>Plugin manager</source>
        <translation>プラグインマネージャー</translation>
    </message>
</context>
<context>
    <name>PluginMarketDialog</name>
    <message>
        <source>详情</source>
        <translation>詳細</translation>
    </message>
    <message>
        <source>查看详情</source>
        <translation>詳細を表示</translation>
    </message>
    <message>
        <source>{name} - 插件详情</source>
        <translation>{name} - プラグインの詳細</translation>
    </message>
    <message>
        <source>作者</source>
        <translation>作者</translation>
    </message>
    <message>
        <source>打开仓库</source>
        <translation>リポジトリを開く</translation>
    </message>
    <message>
        <source>正在加载 README…</source>
        <translation>README を読み込み中…</translation>
    </message>
    <message>
        <source>README 加载失败：{error}</source>
        <translation>README を読み込めませんでした: {error}</translation>
    </message>
    <message>
        <source>仓库中未找到 README。</source>
        <translation>リポジトリに README が見つかりませんでした。</translation>
    </message>
    <message>
        <source>插件和依赖安装完成。</source>
        <translation>プラグインと依存関係をインストールしました。</translation>
    </message>
    <message>
        <source>安装完成</source>
        <translation>インストール完了</translation>
    </message>
    <message>
        <source>部分安装完成</source>
        <translation>一部インストール完了</translation>
    </message>
    <message>
        <source>重启</source>
        <translation>再起動</translation>
    </message>
    <message>
        <source>确认</source>
        <translation>確認</translation>
    </message>
    <message>
        <source>未安装</source>
        <translation>未インストール</translation>
    </message>
    <message>
        <source>可更新</source>
        <translation>更新可能</translation>
    </message>
    <message>
        <source>已是最新</source>
        <translation>最新</translation>
    </message>
    <message>
        <source>检查失败</source>
        <translation>確認に失敗</translation>
    </message>
    <message>
        <source>已安装</source>
        <translation>インストール済み</translation>
    </message>
    <message>
        <source>没有可安装的版本。</source>
        <translation>インストール可能なバージョンがありません。</translation>
    </message>
    <message>
        <source>该版本已不在仓库中。</source>
        <translation>このバージョンはリポジトリにありません。</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_updates.py" line="31"/>
        <source>正在安装插件依赖…</source>
        <translation>プラグインの依存関係をインストール中…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_updates.py" line="35"/>
        <source>插件依赖安装失败；插件文件尚未发布：{error}</source>
        <translation>依存関係のインストールに失敗しました。プラグインファイルは公開されていません: {error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_updates.py" line="38"/>
        <source>插件依赖安装完成。</source>
        <translation>プラグインの依存関係をインストールしました。</translation>
    </message>
    <message>
        <source>插件不在受管理的用户插件目录中，无法自动更新。</source>
        <translation>このプラグインは管理対象のユーザープラグインディレクトリにないため、自動更新できません。</translation>
    </message>
    <message>
        <source>插件市场</source>
        <translation>プラグインマーケット</translation>
    </message>
    <message>
        <source>搜索插件名称、说明或作者</source>
        <translation>プラグイン名、説明、作者を検索</translation>
    </message>
    <message>
        <source>全部</source>
        <translation>すべて</translation>
    </message>
    <message>
        <source>插件</source>
        <translation>プラグイン</translation>
    </message>
    <message>
        <source>最新版本</source>
        <translation>最新バージョン</translation>
    </message>
    <message>
        <source>状态</source>
        <translation>状態</translation>
    </message>
    <message>
        <source>说明</source>
        <translation>説明</translation>
    </message>
    <message>
        <source>仓库</source>
        <translation>リポジトリ</translation>
    </message>
    <message>
        <source>安装</source>
        <translation>インストール</translation>
    </message>
    <message>
        <source>安装版本</source>
        <translation>インストールするバージョン</translation>
    </message>
    <message>
        <source>关闭</source>
        <translation>閉じる</translation>
    </message>
    <message>
        <source>正在搜索 GitHub 插件并检查版本...</source>
        <translation>GitHub プラグインを検索し、バージョンを確認中...</translation>
    </message>
    <message>
        <source>操作失败：{error}</source>
        <translation>操作に失敗しました: {error}</translation>
    </message>
    <message>
        <source>共 {total} 个插件，{updatable} 个可更新。</source>
        <translation>プラグイン {total} 件、更新可能 {updatable} 件。</translation>
    </message>
    <message>
        <source>{failed} 个仓库检查失败。</source>
        <translation>{failed} 件のリポジトリを確認できませんでした。</translation>
    </message>
    <message>
        <source>更新</source>
        <translation>更新</translation>
    </message>
    <message>
        <source>重装</source>
        <translation>再インストール</translation>
    </message>
    <message>
        <source>更新插件</source>
        <translation>プラグインを更新</translation>
    </message>
    <message>
        <source>已安装 {current}，更新到 {latest}。现有插件目录会被替换，插件数据目录保留。继续？</source>
        <translation>現在のバージョン {current} から {latest} に更新します。プラグインディレクトリは置き換えられ、プラグインデータは保持されます。続行しますか？</translation>
    </message>
    <message>
        <source>正在安装 {name} ...</source>
        <translation>{name} をインストール中...</translation>
    </message>
    <message>
        <source>没有可更新的插件。</source>
        <translation>更新可能なプラグインはありません。</translation>
    </message>
    <message>
        <source>全部更新</source>
        <translation>すべて更新</translation>
    </message>
    <message>
        <source>将更新 {count} 个插件。继续？</source>
        <translation>プラグイン {count} 件を更新します。続行しますか？</translation>
    </message>
    <message>
        <source>正在取消...</source>
        <translation>キャンセル中...</translation>
    </message>
    <message>
        <source>搜索源</source>
        <translation>検索元</translation>
    </message>
    <message>
        <source>GitHub 主题：metasweeper-plugin</source>
        <translation>GitHub トピック: metasweeper-plugin</translation>
    </message>
    <message>
        <source>Gitee 关键词：metasweeper</source>
        <translation>Gitee キーワード: metasweeper</translation>
    </message>
    <message>
        <source>正在 Gitee 搜索插件并检查版本...</source>
        <translation>Gitee でプラグインを検索し、バージョンを確認中...</translation>
    </message>
    <message>
        <source>刷新</source>
        <translation>更新</translation>
    </message>
    <message>
        <source>不支持的索引版本：{version}</source>
        <translation>サポートされていないインデックスバージョン: {version}</translation>
    </message>
    <message>
        <source>卸载</source>
        <translation>アンインストール</translation>
    </message>
    <message>
        <source>已取消。</source>
        <translation>キャンセルしました。</translation>
    </message>
    <message>
        <source>已安装，但加载失败：{names}。请在插件列表查看依赖详情或日志。</source>
        <translation>インストール済みですが読み込みに失敗しました: {names}。プラグイン一覧で依存関係の詳細またはログを確認してください。</translation>
    </message>
    <message>
        <source>插件已卸载。请重启插件管理器以刷新运行环境。</source>
        <translation>プラグインをアンインストールしました。実行環境を更新するにはプラグインマネージャーを再起動してください。</translation>
    </message>
    <message>
        <source>插件条目缺少 repository</source>
        <translation>プラグイン項目に repository がありません</translation>
    </message>
    <message>
        <source>新插件已加入插件列表，并按启用设置启动。</source>
        <translation>新しいプラグインを一覧に追加し、有効設定に従って起動しました。</translation>
    </message>
    <message>
        <source>有插件需要重启插件管理器后生效。</source>
        <translation>有効にするにはプラグインマネージャーの再起動が必要なプラグインがあります。</translation>
    </message>
    <message>
        <source>索引不是合法的 JSON：{error}</source>
        <translation>インデックスが有効な JSON ではありません: {error}</translation>
    </message>
    <message>
        <source>索引根节点必须是对象</source>
        <translation>インデックスのルートはオブジェクトである必要があります</translation>
    </message>
    <message>
        <source>索引缺少 plugins 列表</source>
        <translation>インデックスに plugins リストがありません</translation>
    </message>
    <message>
        <source>部分插件已安装；后续安装失败：{error}</source>
        <translation>一部のプラグインはインストールされましたが、後続のインストールに失敗しました: {error}</translation>
    </message>
</context>
<context>
    <name>PluginSettingsDialog</name>
    <message>
        <location filename="../plugin_manager/main_window.py" line="820"/>
        <source>插件设置 - {n}</source>
        <translation>プラグイン設定 - {n}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="713"/>
        <source>基本设置</source>
        <translation>基本設定</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="720"/>
        <source>启用插件:</source>
        <translation>プラグイン有効:</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="731"/>
        <source>启动时显示窗口:</source>
        <translation>起動時に表示:</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="726"/>
        <location filename="../plugin_manager/main_window.py" line="730"/>
        <source>仅影响下次启动；打开/关闭当前窗口不会更改此设置</source>
        <translation>次回起動時のみ有効です。現在のウィンドウを開閉してもこの設定は変更されません</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="736"/>
        <source>窗口加载方式</source>
        <translation>ウィンドウ読込方法</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="749"/>
        <source>窗口位置:</source>
        <translation>ウィンドウ位置:</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="753"/>
        <source>日志设置</source>
        <translation>ログ設定</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="766"/>
        <source>日志级别:</source>
        <translation>ログレベル:</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="774"/>
        <source>插件配置</source>
        <translation>プラグイン設定</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="796"/>
        <source>配置文件：{path}</source>
        <translation>設定ファイル：{path}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="844"/>
        <source>{label}：{reason}</source>
        <translation>{label}：{reason}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="852"/>
        <source>配置无效</source>
        <translation>設定が無効です</translation>
    </message>
    <message>
        <source>DEBUG</source>
        <translation>DEBUG</translation>
    </message>
    <message>
        <source>ERROR (仅错误)</source>
        <translation>ERROR（エラーのみ）</translation>
    </message>
    <message>
        <source>INFO (常规)</source>
        <translation>INFO（通常）</translation>
    </message>
    <message>
        <source>TRACE (最详细)</source>
        <translation>TRACE（最も詳細）</translation>
    </message>
    <message>
        <source>WARNING</source>
        <translation>WARNING</translation>
    </message>
    <message>
        <source>不自动加载</source>
        <translation>自動読み込みなし</translation>
    </message>
    <message>
        <source>标签页内</source>
        <translation>タブ内</translation>
    </message>
    <message>
        <source>独立窗口</source>
        <translation>独立ウィンドウ</translation>
    </message>
</context>
<context>
    <name>ReleaseFrame</name>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="69"/>
        <location filename="../dialogs/CheckUpdateGui.py" line="179"/>
        <source>展开</source>
        <translation>展開</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="76"/>
        <source>下载</source>
        <translation>ダウンロード</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="109"/>
        <source>打开外部链接</source>
        <translation>外部リンクを開く</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="111"/>
        <source>项目主页</source>
        <translation>プロジェクトページ</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="112"/>
        <source>文件名</source>
        <translation>ファイル名</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="115"/>
        <source>文件类型</source>
        <translation>ファイルの種類</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="118"/>
        <source>大小</source>
        <translation>サイズ</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="121"/>
        <source>下载次数</source>
        <translation>ダウンロード数</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="124"/>
        <source>发布时间</source>
        <translation>公開日時</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="129"/>
        <source>打开下载链接</source>
        <translation>ダウンロードリンクを開く</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="131"/>
        <source>下载地址</source>
        <translation>ダウンロードURL</translation>
    </message>
    <message>
        <location filename="../dialogs/CheckUpdateGui.py" line="173"/>
        <source>折叠</source>
        <translation>折りたたむ</translation>
    </message>
</context>
<context>
    <name>ReplayAnalysis</name>
    <message>
        <location filename="../replay_analysis/guess.py" line="50"/>
        <source>猜雷</source>
        <translation>推測</translation>
    </message>
    <message>
        <location filename="../replay_analysis/guess.py" line="53"/>
        <source>pluck={pluck}(+{pluck_diff})，雷{mine}，最小{minimum}，密度{density}</source>
        <translation>pluck={pluck}(+{pluck_diff})、地雷 {mine}、最小 {minimum}、密度 {density}</translation>
    </message>
    <message>
        <location filename="../replay_analysis/combo_click.py" line="38"/>
        <source>连击</source>
        <translation>連続クリック</translation>
    </message>
    <message>
        <location filename="../replay_analysis/combo_click.py" line="41"/>
        <source>长度{length}，间隔最大{max_interval}，最小{min_interval}，平均{average_interval}</source>
        <translation>長さ {length}、最大間隔 {max_interval}、最小 {min_interval}、平均 {average_interval}</translation>
    </message>
    <message>
        <location filename="../replay_analysis/flag.py" line="46"/>
        <location filename="../replay_analysis/flag.py" line="73"/>
        <source>标雷</source>
        <translation>旗立て</translation>
    </message>
    <message>
        <location filename="../replay_analysis/flag.py" line="49"/>
        <source>双击{dce}次，解决{bbbv}bv</source>
        <translation>ダブルクリック{dce}回、解決{bbbv}bv</translation>
    </message>
    <message>
        <location filename="../replay_analysis/flag.py" line="76"/>
        <source>取消标雷</source>
        <translation>旗を解除</translation>
    </message>
    <message>
        <location filename="../replay_analysis/one_point_five_click.py" line="45"/>
        <source>右左间隔{right_left}，标双间隔{flag_double}</source>
        <translation>右左間隔 {right_left}、旗ダブル間隔 {flag_double}</translation>
    </message>
</context>
<context>
    <name>SettingsDialog</name>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1331"/>
        <source>基础设置</source>
        <translation>基本設定</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1341"/>
        <source>主进程文件日志</source>
        <translation>メインプロセスファイルログ</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1351"/>
        <location filename="../plugin_manager/main_window.py" line="1368"/>
        <source>日志等级</source>
        <translation>ログレベル</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1352"/>
        <source>主进程日志文件的记录等级</source>
        <translation>メインプロセスログファイルの記録レベル</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1358"/>
        <source>日志查看器</source>
        <translation>ログビューア</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1370"/>
        <source>日志查看器显示的日志等级</source>
        <translation>ログビューアに表示するログレベル</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1376"/>
        <source>自动滚动</source>
        <translation>自動スクロール</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1382"/>
        <source>显示来源</source>
        <translation>ソース表示</translation>
    </message>
</context>
<context>
    <name>Sounds</name>
    <message>
        <location filename="../shared_types/sounds.py" line="76"/>
        <source>默认音效（不替换）</source>
        <translation>既定の効果音（差し替えなし）&gt;</translation>
    </message>
    <message>
        <location filename="../shared_types/sounds.py" line="81"/>
        <source>默认皮肤（不替换）</source>
        <translation>既定のスキン（差し替えなし）&gt;</translation>
    </message>
</context>
<context>
    <name>TaskProgressDialog</name>
    <message>
        <location filename="../shared_types/widgets/task_progress_dialog.py" line="67"/>
        <location filename="../shared_types/widgets/task_progress_dialog.py" line="109"/>
        <source>关闭</source>
        <translation>閉じる</translation>
    </message>
    <message>
        <location filename="../shared_types/widgets/task_progress_dialog.py" line="109"/>
        <source>取消</source>
        <translation>キャンセル</translation>
    </message>
    <message>
        <location filename="../shared_types/widgets/task_progress_dialog.py" line="120"/>
        <source>正在取消…</source>
        <translation>キャンセル中…</translation>
    </message>
</context>
<context>
    <name>VideoLoadProgress</name>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="172"/>
        <source>打开录像</source>
        <translation>リプレイを開く</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="166"/>
        <location filename="../mineSweeperVideoPlayer.py" line="178"/>
        <source>正在打开录像...</source>
        <translation>リプレイを開いています...</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="104"/>
        <source>正在创建录像对象...</source>
        <translation>リプレイオブジェクトを作成しています...</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="110"/>
        <source>正在解析录像集...</source>
        <translation>リプレイセットを解析しています...</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="113"/>
        <source>录像集解析完成</source>
        <translation>リプレイセットの解析が完了しました</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="116"/>
        <source>正在分析录像集...</source>
        <translation>リプレイセットを分析しています...</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="119"/>
        <source>录像集分析完成</source>
        <translation>リプレイセットの分析が完了しました</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="121"/>
        <location filename="../mineSweeperVideoPlayer.py" line="138"/>
        <source>正在计算 pluck...</source>
        <translation>pluck を計算しています...</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="127"/>
        <source>正在解析录像...</source>
        <translation>リプレイを解析しています...</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="130"/>
        <source>录像解析完成</source>
        <translation>リプレイの解析が完了しました</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="133"/>
        <source>正在分析录像...</source>
        <translation>リプレイを分析しています...</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="136"/>
        <source>录像分析完成</source>
        <translation>リプレイの分析が完了しました</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="200"/>
        <source>正在创建录像目录...</source>
        <translation>リプレイディレクトリを作成しています...</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="210"/>
        <source>录像加载完成</source>
        <translation>リプレイの読み込みが完了しました</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="225"/>
        <location filename="../mineSweeperVideoPlayer.py" line="242"/>
        <source>正在分析本地事件...</source>
        <translation>ローカルイベントを分析しています...</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="232"/>
        <source>事件列表创建完成</source>
        <translation>イベントリストを作成しました</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="246"/>
        <source>正在分析本地事件... ({current}/{total})</source>
        <translation>ローカルイベントを分析中... ({current}/{total})</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="260"/>
        <source>打开录像失败</source>
        <translation>リプレイを開けませんでした</translation>
    </message>
    <message>
        <location filename="../mineSweeperVideoPlayer.py" line="261"/>
        <source>录像解析失败：</source>
        <translation>リプレイの解析に失敗しました: </translation>
    </message>
</context>
<context>
    <name>_InstallProgressDialog</name>
    <message>
        <location filename="../plugin_manager/main_window.py" line="939"/>
        <source>正在安装…</source>
        <translation>インストール中…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="966"/>
        <source>安装失败：{error}</source>
        <translation>インストールに失敗しました: {error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="968"/>
        <source>安装完成</source>
        <translation>インストールが完了しました</translation>
    </message>
</context>
<context>
    <name>_InstalledPackagesDialog</name>
    <message>
        <location filename="../plugin_manager/main_window.py" line="981"/>
        <source>已安装的包</source>
        <translation>インストール済みパッケージ</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="989"/>
        <source>包名</source>
        <translation>パッケージ名</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="989"/>
        <source>版本</source>
        <translation>バージョン</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="989"/>
        <source>可用新版本</source>
        <translation>利用可能な更新</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1007"/>
        <source>刷新</source>
        <translation>更新</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1008"/>
        <location filename="../plugin_manager/main_window.py" line="1081"/>
        <source>升级所选包</source>
        <translation>選択したパッケージをアップグレード</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1031"/>
        <source>无法读取包列表：{error}</source>
        <translation>パッケージ一覧を読み込めません: {error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1039"/>
        <location filename="../plugin_manager/main_window.py" line="1069"/>
        <source>已安装 {count} 个包</source>
        <translation>{count} 個のパッケージをインストール済み</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1042"/>
        <source>正在检查可用新版本…</source>
        <translation>更新を確認しています…</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1046"/>
        <location filename="../plugin_manager/main_window.py" line="1061"/>
        <source>检查新版本失败：{error}</source>
        <translation>更新の確認に失敗しました: {error}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/main_window.py" line="1093"/>
        <source>升级完成。重启插件管理器后生效。</source>
        <translation>アップグレードが完了しました。変更を反映するにはプラグインマネージャーを再起動してください。</translation>
    </message>
</context>
<context>
    <name>_PluginReadmeDialog</name>
    <message>
        <location filename="../plugin_manager/plugin_readme_dialog.py" line="254"/>
        <source>README</source>
        <translation>README</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_readme_dialog.py" line="255"/>
        <source>读取文件失败: {err}</source>
        <translation>ファイルの読み込みに失敗: {err}</translation>
    </message>
    <message>
        <location filename="../plugin_manager/plugin_readme_dialog.py" line="296"/>
        <source>该插件目录下未找到 README.md</source>
        <translation>プラグインディレクトリに README.md がありません</translation>
    </message>
    <message>
        <source>{name} - README</source>
        <translation>{name} - README</translation>
    </message>
</context>
<context>
    <name>parent</name>
    <message>
        <location filename="../plugin_manager/plugin_readme_dialog.py" line="53"/>
        <source>{name} - README</source>
        <translation>{name} - README</translation>
    </message>
</context>
</TS>
