# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'ui_advanced.ui'
##
## Created by: Qt User Interface Compiler version 6.12.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QCheckBox, QFrame, QGroupBox,
    QHBoxLayout, QLabel, QPushButton, QSizePolicy,
    QVBoxLayout, QWidget)

class Ui_Form(object):
    def setupUi(self, Form):
        if not Form.objectName():
            Form.setObjectName(u"Form")
        Form.resize(580, 485)
        self.verticalLayout = QVBoxLayout(Form)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(18, 18, 18, 18)
        self.groupBox_plugin = QGroupBox(Form)
        self.groupBox_plugin.setObjectName(u"groupBox_plugin")
        self.verticalLayout_plugin = QVBoxLayout(self.groupBox_plugin)
        self.verticalLayout_plugin.setObjectName(u"verticalLayout_plugin")
        self.label_info_text = QLabel(self.groupBox_plugin)
        self.label_info_text.setObjectName(u"label_info_text")
        self.label_info_text.setTextFormat(Qt.TextFormat.RichText)
        self.label_info_text.setWordWrap(True)

        self.verticalLayout_plugin.addWidget(self.label_info_text)

        self.groupBox_safe_controls = QGroupBox(self.groupBox_plugin)
        self.groupBox_safe_controls.setObjectName(u"groupBox_safe_controls")
        self.verticalLayout_safe_controls = QVBoxLayout(self.groupBox_safe_controls)
        self.verticalLayout_safe_controls.setObjectName(u"verticalLayout_safe_controls")
        self.label_safe_note = QLabel(self.groupBox_safe_controls)
        self.label_safe_note.setObjectName(u"label_safe_note")
        self.label_safe_note.setTextFormat(Qt.TextFormat.PlainText)
        self.label_safe_note.setWordWrap(True)

        self.verticalLayout_safe_controls.addWidget(self.label_safe_note)

        self.checkBox_init_open = QCheckBox(self.groupBox_safe_controls)
        self.checkBox_init_open.setObjectName(u"checkBox_init_open")
        self.checkBox_init_open.setMinimumSize(QSize(0, 32))

        self.verticalLayout_safe_controls.addWidget(self.checkBox_init_open)


        self.verticalLayout_plugin.addWidget(self.groupBox_safe_controls)

        self.groupBox_unsafe_controls = QGroupBox(self.groupBox_plugin)
        self.groupBox_unsafe_controls.setObjectName(u"groupBox_unsafe_controls")
        self.verticalLayout_unsafe_controls = QVBoxLayout(self.groupBox_unsafe_controls)
        self.verticalLayout_unsafe_controls.setObjectName(u"verticalLayout_unsafe_controls")
        self.label_unsafe_note = QLabel(self.groupBox_unsafe_controls)
        self.label_unsafe_note.setObjectName(u"label_unsafe_note")
        self.label_unsafe_note.setTextFormat(Qt.TextFormat.PlainText)
        self.label_unsafe_note.setWordWrap(True)

        self.verticalLayout_unsafe_controls.addWidget(self.label_unsafe_note)

        self.checkBox_new_preset_game = QCheckBox(self.groupBox_unsafe_controls)
        self.checkBox_new_preset_game.setObjectName(u"checkBox_new_preset_game")
        self.checkBox_new_preset_game.setMinimumSize(QSize(0, 32))

        self.verticalLayout_unsafe_controls.addWidget(self.checkBox_new_preset_game)

        self.checkBox_mouse_click = QCheckBox(self.groupBox_unsafe_controls)
        self.checkBox_mouse_click.setObjectName(u"checkBox_mouse_click")
        self.checkBox_mouse_click.setMinimumSize(QSize(0, 32))

        self.verticalLayout_unsafe_controls.addWidget(self.checkBox_mouse_click)

        self.checkBox_board_update = QCheckBox(self.groupBox_unsafe_controls)
        self.checkBox_board_update.setObjectName(u"checkBox_board_update")
        self.checkBox_board_update.setMinimumSize(QSize(0, 32))

        self.verticalLayout_unsafe_controls.addWidget(self.checkBox_board_update)


        self.verticalLayout_plugin.addWidget(self.groupBox_unsafe_controls)


        self.verticalLayout.addWidget(self.groupBox_plugin)

        self.groupBox_algo = QGroupBox(Form)
        self.groupBox_algo.setObjectName(u"groupBox_algo")
        self.verticalLayout_algo = QVBoxLayout(self.groupBox_algo)
        self.verticalLayout_algo.setObjectName(u"verticalLayout_algo")
        self.checkBox_filter_forever = QCheckBox(self.groupBox_algo)
        self.checkBox_filter_forever.setObjectName(u"checkBox_filter_forever")
        self.checkBox_filter_forever.setMinimumSize(QSize(0, 32))

        self.verticalLayout_algo.addWidget(self.checkBox_filter_forever)


        self.verticalLayout.addWidget(self.groupBox_algo)

        self.line = QFrame(Form)
        self.line.setObjectName(u"line")
        self.line.setFrameShape(QFrame.Shape.HLine)
        self.line.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout.addWidget(self.line)

        self.widget_buttons = QWidget(Form)
        self.widget_buttons.setObjectName(u"widget_buttons")
        self.horizontalLayout_buttons = QHBoxLayout(self.widget_buttons)
        self.horizontalLayout_buttons.setSpacing(10)
        self.horizontalLayout_buttons.setObjectName(u"horizontalLayout_buttons")
        self.horizontalLayout_buttons.setContentsMargins(0, 0, 0, 0)
        self.pushButton_yes = QPushButton(self.widget_buttons)
        self.pushButton_yes.setObjectName(u"pushButton_yes")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.pushButton_yes.sizePolicy().hasHeightForWidth())
        self.pushButton_yes.setSizePolicy(sizePolicy)
        self.pushButton_yes.setMinimumSize(QSize(184, 36))
        self.pushButton_yes.setMaximumSize(QSize(16777215, 16777215))
        self.pushButton_yes.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.horizontalLayout_buttons.addWidget(self.pushButton_yes)

        self.pushButton_no = QPushButton(self.widget_buttons)
        self.pushButton_no.setObjectName(u"pushButton_no")
        sizePolicy.setHeightForWidth(self.pushButton_no.sizePolicy().hasHeightForWidth())
        self.pushButton_no.setSizePolicy(sizePolicy)
        self.pushButton_no.setMinimumSize(QSize(184, 36))
        self.pushButton_no.setMaximumSize(QSize(16777215, 16777215))
        self.pushButton_no.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.horizontalLayout_buttons.addWidget(self.pushButton_no)


        self.verticalLayout.addWidget(self.widget_buttons)


        self.retranslateUi(Form)
        self.pushButton_no.clicked.connect(Form.close)

        QMetaObject.connectSlotsByName(Form)
    # setupUi

    def retranslateUi(self, Form):
        Form.setWindowTitle(QCoreApplication.translate("Form", u"\u9ad8\u7ea7\u8bbe\u7f6e", None))
        self.groupBox_plugin.setTitle(QCoreApplication.translate("Form", u"\u63d2\u4ef6\u7c7b", None))
        self.label_info_text.setText(QCoreApplication.translate("Form", u"<html><head/><body><p>\u63d2\u4ef6\u7684\u63a7\u5236\u7c7b\u547d\u4ee4\u9700\u8981\u989d\u5916\u5728<a href=\"plugin:manager\"><span style=\" text-decoration: underline; color:#00a2e8;\">\u63d2\u4ef6\u7ba1\u7406\u5668</span></a>\u4e2d\u5b8c\u6210\u6388\u6743\u540e\u624d\u751f\u6548\u3002</p></body></html>", None))
        self.groupBox_safe_controls.setTitle(QCoreApplication.translate("Form", u"\u5b89\u5168\u63a7\u5236\u9879", None))
        self.label_safe_note.setText(QCoreApplication.translate("Form", u"\u52fe\u9009\u540e\u4e0d\u4f1a\u5f71\u54cd\u5f55\u50cf\u7684\u516c\u5e73\u6027\uff0c\u5f55\u50cf\u4ecd\u53ef\u8ba1\u5165\u6392\u540d\u4e0e\u7edf\u8ba1\u3002", None))
        self.checkBox_init_open.setText(QCoreApplication.translate("Form", u"\u5141\u8bb8\u521d\u59cb\u5316\u7ffb\u5f00(InitOpenCommand)", None))
        self.groupBox_unsafe_controls.setTitle(QCoreApplication.translate("Form", u"\u4e0d\u5b89\u5168\u63a7\u5236\u9879", None))
        self.label_unsafe_note.setText(QCoreApplication.translate("Form", u"\u52fe\u9009\u4efb\u610f\u4e00\u9879\u540e\uff0c\u672c\u5c40\u5f55\u50cf\u5c06\u88ab\u6807\u8bb0\u4e3a\u4e0d\u516c\u5e73\uff0c\u4e0d\u8ba1\u5165\u6392\u540d\u4e0e\u7edf\u8ba1\u3002", None))
        self.checkBox_new_preset_game.setText(QCoreApplication.translate("Form", u"\u5141\u8bb8\u9884\u8bbe\u5c40\u9762(NewPresetGameCommand)", None))
        self.checkBox_mouse_click.setText(QCoreApplication.translate("Form", u"\u5141\u8bb8\u9f20\u6807\u70b9\u51fb(MouseClickCommand)", None))
        self.checkBox_board_update.setText(QCoreApplication.translate("Form", u"\u5141\u8bb8\u5c40\u9762\u66f4\u65b0(BoardUpdateEvent)", None))
        self.groupBox_algo.setTitle(QCoreApplication.translate("Form", u"\u7b97\u6cd5\u7c7b", None))
#if QT_CONFIG(tooltip)
        self.checkBox_filter_forever.setToolTip(QCoreApplication.translate("Form", u"\u52fe\u9009\u540e\u6c38\u8fdc\u4f7f\u7528\u7b5b\u9009\u6cd5\u57cb\u96f7\uff0c\u5426\u5219\u4f1a\u9002\u65f6\u6539\u7528\u8c03\u6574\u6cd5", None))
#endif // QT_CONFIG(tooltip)
        self.checkBox_filter_forever.setText(QCoreApplication.translate("Form", u"\u6c38\u8fdc\u4f7f\u7528\u7b5b\u9009\u6cd5\u57cb\u96f7\uff08\u4e0d\u63a8\u8350\uff09", None))
        self.pushButton_yes.setText(QCoreApplication.translate("Form", u"\u786e\u5b9a", None))
#if QT_CONFIG(shortcut)
        self.pushButton_yes.setShortcut(QCoreApplication.translate("Form", u"Return", None))
#endif // QT_CONFIG(shortcut)
        self.pushButton_no.setText(QCoreApplication.translate("Form", u"\u53d6\u6d88", None))
    # retranslateUi

