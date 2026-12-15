# 重写QMainWindow
from mineSweeperVideoPlayer import MineSweeperVideoPlayer

from PySide6.QtCore import QTimer, QCoreApplication
import utils
from utils import stats_dat
import ms_toollib as ms
import re
from pathlib import Path
from shared_types.aes_gcm import encrypt_gcm, decrypt_gcm, GCMCipher
from time import perf_counter
from PySide6.QtWidgets import QFileDialog, QMessageBox
from mainWindowGUI import MainWindow
import superGUI

_translate = QCoreApplication.translate

# 主进程中导入导出各种格式的逻辑


class MainWindowGUIImportExport(MineSweeperVideoPlayer):
    def __init__(self, MainWindow: MainWindow, args):
        super(MainWindowGUIImportExport, self).__init__(MainWindow, args)

        self.action_stats_csv.triggered.connect(lambda: self._export_csv())
        self.action_textstats_csv.triggered.connect(
            lambda: self._export_csv(True))
        self.action_export_all_csv.triggered.connect(self._export_all_csv)
        self.action_meta_dat.triggered.connect(lambda: self._export_meta_dat())
        self.action_meta_all_dat.triggered.connect(
            lambda: self._export_meta_dat(True))
        self.action_import_dat.triggered.connect(self._import_stat_dat)

        self.action_copy_array.triggered.connect(lambda: self._copy_board(0))
        self.action_copy_board_file_ascii.triggered.connect(
            lambda: self._copy_board(2, "ascii"))
        self.action_copy_board_file_emoji.triggered.connect(
            lambda: self._copy_board(2, "emoji"))
        self.action_copy_image_png.triggered.connect(self._copy_board_image)
        self.action_copy_image_svg.triggered.connect(self._copy_board_svg)

    # ═══════════════════════════════════════════════════════════
    # 复制局面到剪贴板
    # ═══════════════════════════════════════════════════════════

    def _get_board_data(self):
        if self.game_state in ("playing", "ready"):
            return None
        try:
            board = self.label.ms_board.board
            if isinstance(board, ms.SafeBoard):
                board = board.into_vec_vec()
            game_board = self.label.ms_board.game_board
        except AttributeError:
            return None
        if not board:
            return None
        return board, game_board

    def _copy_board(self, copy_format: int, render: str = "ascii"):
        from utils.board_format import copy_board_to_clipboard
        data = self._get_board_data()
        if data is None:
            return
        board, game_board = data
        copy_board_to_clipboard(
            board, game_board,
            self.row, self.column, self.minenum,
            self.gameMode, copy_format,
            author=self.player_identifier, render=render,
        )

    def _copy_board_image(self):
        if self.game_state in ("playing", "ready"):
            return
        import tempfile
        import os
        from PySide6.QtCore import QMimeData, QUrl, QPoint
        from PySide6.QtGui import QPixmap, QPainter
        from PySide6.QtWidgets import QApplication
        pixmap = QPixmap(self.centralwidget.size())
        pixmap.fill(self.centralwidget.palette().window().color())
        painter = QPainter(pixmap)
        self.centralwidget.render(painter, QPoint(0, 0))
        painter.end()
        path = os.path.join(tempfile.gettempdir(), "metasweeper_board.png")
        pixmap.save(path, "PNG")
        mime = QMimeData()
        mime.setImageData(pixmap.toImage())
        mime.setUrls([QUrl.fromLocalFile(path)])
        QApplication.clipboard().setMimeData(mime)

    def _copy_board_svg(self):
        if self.game_state in ("playing", "ready"):
            return
        import tempfile
        import os
        from PySide6.QtCore import QBuffer, QUrl, QRectF, QMimeData, QPoint
        from PySide6.QtSvg import QSvgGenerator, QSvgRenderer
        from PySide6.QtGui import QPainter, QPixmap
        from PySide6.QtWidgets import QApplication
        label = self.label
        pix_size = label.pixSize
        game_board = label.ms_board.game_board
        rows = len(game_board)
        cols = len(game_board[0])
        cell_paths = {
            0: label.celldown_path, 1: label.cell1_path, 2: label.cell2_path,
            3: label.cell3_path, 4: label.cell4_path, 5: label.cell5_path,
            6: label.cell6_path, 7: label.cell7_path, 8: label.cell8_path,
            10: label.cellup_path, 11: label.cellflag_path,
            14: label.falsemine_path, 15: label.blast_path,
            16: label.cellmine_path, 17: label.cellquestion_path,
            100: label.mine_path,
        }
        renderers = {}
        # 皮肤生效时优先用内存中的原始字节渲染，保证导出与屏幕一致；
        # 未覆盖的格子回退到磁盘默认资源。
        from PySide6.QtCore import QByteArray
        skin_bytes = getattr(label, "skin_source_bytes", None) or {}
        for val, path in cell_paths.items():
            if val in skin_bytes:
                renderers[val] = QSvgRenderer(QByteArray(skin_bytes[val]))
            elif os.path.exists(path):
                renderers[val] = QSvgRenderer(path)
        board_origin = label.mapTo(self.centralwidget, QPoint(0, 0))
        buf = QBuffer()
        buf.open(QBuffer.OpenModeFlag.WriteOnly)
        gen = QSvgGenerator()
        gen.setOutputDevice(buf)
        gen.setSize(self.centralwidget.size())
        gen.setViewBox(self.centralwidget.rect())
        painter = QPainter(gen)
        painter.fillRect(self.centralwidget.rect(),
                         self.centralwidget.palette().window())
        self.centralwidget.render(painter, QPoint(0, 0))
        for i in range(rows):
            for j in range(cols):
                cell = game_board[i][j]
                r = renderers.get(cell)
                if r:
                    x = board_origin.x() + j * pix_size
                    y = board_origin.y() + i * pix_size
                    r.render(painter, QRectF(x, y, pix_size, pix_size))
        painter.end()
        svg_bytes = bytes(buf.data())
        buf.close()
        svg_text = svg_bytes.decode("utf-8")
        svg_path = os.path.join(tempfile.gettempdir(), "metasweeper_board.svg")
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(svg_text)
        preview = QPixmap(self.centralwidget.size())
        preview.fill(self.centralwidget.palette().window().color())
        painter = QPainter(preview)
        self.centralwidget.render(painter, QPoint(0, 0))
        painter.end()
        mime = QMimeData()
        mime.setText(svg_text)
        mime.setImageData(preview.toImage())
        mime.setUrls([QUrl.fromLocalFile(svg_path)])
        QApplication.clipboard().setMimeData(mime)

    # ═══════════════════════════════════════════════════════════
    # 导入 stats.dat（从旧版本导入记录合并到当前 stats.dat）
    # ═══════════════════════════════════════════════════════════

    def _import_stat_dat(self):
        """导入旧版 stats.dat 并合并到当前"""
        file_path, _ = QFileDialog.getOpenFileName(
            self.mainWindow, _translate("MainWindow", "选择旧版 stats.dat"),
            str(self.data_path),
            _translate("MainWindow", "DAT 文件 (stats.dat *.dat);;所有文件 (*)")
        )
        if not file_path:
            return

        old_path = Path(file_path)
        if old_path == self.stats_path:
            QMessageBox.warning(self.mainWindow, _translate(
                "MainWindow", "导入失败"), _translate("MainWindow", "不能导入当前正在使用的 stats.dat"))
            return

        records = self._read_dat_records(old_path)
        if records is None:
            return

        if not records:
            QMessageBox.information(self.mainWindow, _translate(
                "MainWindow", "导入"), _translate("MainWindow", "旧版 stats.dat 中没有有效记录"))
            return

        try:
            existing_md5s = self._read_stats_dat_short_md5s()
        except stats_dat.StatsDatError as exc:
            QMessageBox.warning(
                self.mainWindow, _translate("MainWindow", "导入失败"),
                _translate("MainWindow", "当前 stats.dat 无法读取：{err}").replace(
                    "{err}", str(exc)))
            return
        new_records = [r for r in records if r.short_md5 not in existing_md5s]

        if not new_records:
            QMessageBox.information(self.mainWindow, _translate("MainWindow", "导入"),
                                    _translate("MainWindow", "共 {n} 条记录，全部与当前重复").replace("{n}", str(len(records))))
            return

        count = self._do_import_entries(new_records)

        msg = _translate("MainWindow", "成功导入 {n} 条记录").replace(
            "{n}", str(count))
        if len(records) != len(new_records):
            msg += _translate("MainWindow", "，跳过 {n} 条重复").replace(
                "{n}", str(len(records) - len(new_records)))
        QMessageBox.information(
            self.mainWindow, _translate("MainWindow", "导入成功"), msg)

    def _read_dat_records(self, path: Path) -> list | None:
        """读取外部 stats.dat 的全部记录（版本 0/1 由版本字节分派）。
        返回 None 表示版本不支持或文件损坏（已提示用户），调用方据此中止导入。
        """
        if not path.exists() or path.stat().st_size == 0:
            return []
        try:
            # 与 CSV 导出、去重共用同一条解析路径；版本 0 记录按 nf=(rce==0) 近似解析。
            return stats_dat.read_records(path, superGUI.STATS_DAT_KEY)
        except stats_dat.StatsDatError as exc:
            QMessageBox.warning(self.mainWindow, _translate("MainWindow", "导入失败"),
                                str(exc))
            return None
        except OSError:
            return None

    def _do_import_entries(self, records: list) -> int:
        """将记录列表写入当前 stats.dat，返回成功条数"""
        count = 0
        for rec in records:
            # 追加前会把仍是版本 0 的当前 stats.dat 迁移到当前版本。
            stats_dat.append_record(
                self.stats_path, superGUI.STATS_DAT_KEY, rec)
            count += 1
        return count

    def _export_csv(self, all=False):
        """选择路径后，在后台导出 CSV，界面通过信号更新进度。"""
        from utils.csv_export import CsvExportWorker, CsvExportProgressDialog

        started = perf_counter()
        dat_path = self.stats_path
        if not dat_path.exists() or dat_path.stat().st_size == 0:
            QMessageBox.warning(self.mainWindow, _translate(
                "MainWindow", "导出失败"), _translate("MainWindow", "stats.dat 不存在或为空"))
            return

        dialog_started = perf_counter()
        safe_name = re.sub(r'[\\/:*?"<>|] ', '_', self.player_identifier)
        if all:
            default_name = f"{safe_name}_textstats.csv"
            save_path, _ = QFileDialog.getSaveFileName(
                self.mainWindow, _translate(
                    "MainWindow", "导出 Arbiter Textstats CSV（全部）"),
                str(self.data_path / default_name),
                _translate("MainWindow", "Textstats CSV 文件 (*.csv)")
            )
        else:
            default_name = f"{safe_name}_stats.csv"
            save_path, _ = QFileDialog.getSaveFileName(
                self.mainWindow, _translate(
                    "MainWindow", "导出 Arbiter Stats CSV"),
                str(self.data_path / default_name),
                _translate("MainWindow", "Stats CSV 文件 (*.csv)")
            )
        print(f"[_export_csv] 保存对话框（含用户等待）: {perf_counter() - dialog_started:.6f} s")
        if not save_path:
            return

        dialog = CsvExportProgressDialog(self.mainWindow)
        worker = CsvExportWorker(
            dat_path, save_path, superGUI.STATS_DAT_KEY, all, parent=dialog)
        worker.progress.connect(dialog.update_progress)
        worker.finished.connect(dialog.accept)
        # exec 的事件循环持续处理窗口绘制和进度信号。
        QTimer.singleShot(0, worker.start)
        dialog.exec()
        worker.wait()
        error, record_num = worker.error, worker.record_num
        print(f"[_export_csv] 总耗时（含保存对话框等待）: {perf_counter() - started:.6f} s",
              flush=True)
        dialog.deleteLater()
        if error is not None:
            QMessageBox.warning(self.mainWindow, _translate("MainWindow", "导出失败"),
                                _translate("MainWindow", "导出 CSV 失败：{error}").replace("{error}", error))
            return

        QMessageBox.information(self.mainWindow, _translate("MainWindow", "导出成功"),
                                _translate("MainWindow", "已导出 {n} 条记录到\n{path}").replace("{n}", str(record_num)).replace("{path}", save_path))

    def _export_all_csv(self):
        """选择目录后一次导出两种现有 CSV 格式。"""
        from utils.csv_export import CsvBatchExportWorker, CsvExportProgressDialog

        dat_path = self.stats_path
        if not dat_path.exists() or dat_path.stat().st_size == 0:
            QMessageBox.warning(self.mainWindow, _translate("MainWindow", "导出失败"),
                                _translate("MainWindow", "stats.dat 不存在或为空"))
            return
        directory = QFileDialog.getExistingDirectory(
            self.mainWindow, _translate("MainWindow", "选择 CSV 导出目录"),
            str(self.data_path))
        if not directory:
            return
        safe_name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', '_', self.player_identifier).strip(' .') or 'player'
        targets = [(Path(directory) / f"{safe_name}_stats.csv", False),
                   (Path(directory) / f"{safe_name}_textstats.csv", True)]
        existing = [str(path) for path, _ in targets if path.exists()]
        if existing and QMessageBox.question(
                self.mainWindow, _translate("MainWindow", "确认覆盖"),
                _translate("MainWindow", "以下文件已存在，是否覆盖？\n{paths}")
                .replace("{paths}", "\n".join(existing)),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return

        dialog = CsvExportProgressDialog(self.mainWindow)
        worker = CsvBatchExportWorker(dat_path, targets, superGUI.STATS_DAT_KEY, dialog)
        worker.progress.connect(dialog.update_batch_progress)
        worker.finished.connect(dialog.accept)
        QTimer.singleShot(0, worker.start)
        dialog.exec()
        worker.wait()
        dialog.deleteLater()
        completed = [(path, count) for path, count, published in worker.results if published]
        details = "\n".join(
            _translate("MainWindow", "{path}：{n} 条记录")
            .replace("{path}", str(path)).replace("{n}", str(count))
            for path, count in completed)
        if worker.error is not None:
            pending = "\n".join(str(path) for path, _ in targets
                                if not any(path == done for done, _ in completed))
            message = _translate("MainWindow", "导出 CSV 失败：{error}").replace("{error}", worker.error)
            if details:
                message += "\n" + _translate("MainWindow", "已导出：") + "\n" + details
            if pending:
                message += "\n" + _translate("MainWindow", "未导出：") + "\n" + pending
            QMessageBox.warning(self.mainWindow, _translate("MainWindow", "导出失败"), message)
        else:
            QMessageBox.information(self.mainWindow, _translate("MainWindow", "导出成功"), details)

    def _export_meta_dat(self, all=False):
        dat_path = self.stats_path
        if not dat_path.exists() or dat_path.stat().st_size == 0:
            QMessageBox.warning(self.mainWindow, _translate(
                "MainWindow", "导出失败"), _translate("MainWindow", "stats.dat 不存在或为空"))
            return

        safe_name = self.player_identifier.replace(' ', '_')
        if all:
            default_name = f"{safe_name}_meta_all.dat"
            save_path, _ = QFileDialog.getSaveFileName(
                self.mainWindow, _translate("MainWindow", "导出 meta.all.dat"),
                str(self.data_path / default_name),
                _translate("MainWindow", "Meta All DAT 文件 (*.all.dat)")
            )
        else:
            default_name = f"{safe_name}_meta.dat"
            save_path, _ = QFileDialog.getSaveFileName(
                self.mainWindow, _translate("MainWindow", "导出 meta.dat"),
                str(self.data_path / default_name),
                _translate("MainWindow", "Meta DAT 文件 (*.dat)")
            )
        if not save_path:
            return

        try:
            # 纯只读解析（fail-closed，损坏即中止）；不迁移、不改动 stats.dat。
            records = stats_dat.read_records(dat_path, superGUI.STATS_DAT_KEY)
        except stats_dat.StatsDatError as exc:
            QMessageBox.warning(self.mainWindow, _translate("MainWindow", "导出失败"),
                                str(exc))
            return

        if not records:
            QMessageBox.warning(self.mainWindow, _translate(
                "MainWindow", "导出失败"), _translate("MainWindow", "未找到有效的记录"))
            return

        if not all:
            export_records = [r for r in records if r.game_state == 6]
        else:
            export_records = records
        if not export_records:
            QMessageBox.warning(self.mainWindow, _translate(
                "MainWindow", "导出失败"), _translate("MainWindow", "未找到记录"))
            return

        with open(save_path, 'wb') as f:
            for record in export_records:
                binary_data = record.encode()
                blob = encrypt_gcm(superGUI.STATS_DAT_KEY, binary_data)
                blob_length = len(blob)
                len_bytes = blob_length.to_bytes(
                    2, byteorder="big", signed=False)
                f.write(len_bytes)
                f.write(blob)

        QMessageBox.information(self.mainWindow, _translate("MainWindow", "导出成功"),
                                _translate("MainWindow", "已导出 {n} 条记录到\n{path}").replace("{n}", str(len(export_records))).replace("{path}", save_path))
