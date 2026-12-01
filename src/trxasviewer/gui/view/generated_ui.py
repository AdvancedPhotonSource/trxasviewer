# -*- coding: utf-8 -*-
# Copyright © UChicago Argonne LLC
# See LICENSE file for details

################################################################################
## Form generated from reading UI file 'viewer.ui'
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
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox,
    QDoubleSpinBox, QGridLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow,
    QMenuBar, QProgressBar, QPushButton, QRadioButton,
    QSizePolicy, QSpinBox, QSplitter, QStatusBar,
    QTabWidget, QToolButton, QTreeView, QVBoxLayout,
    QWidget)

from pyqtgraph import (ImageView, PlotWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1758, 882)
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.gridLayout_19 = QGridLayout(self.centralwidget)
        self.gridLayout_19.setObjectName(u"gridLayout_19")
        self.gridLayout_19.setContentsMargins(2, 2, 2, 2)
        self.splitter_2 = QSplitter(self.centralwidget)
        self.splitter_2.setObjectName(u"splitter_2")
        self.splitter_2.setOrientation(Qt.Orientation.Horizontal)
        self.layoutWidget = QWidget(self.splitter_2)
        self.layoutWidget.setObjectName(u"layoutWidget")
        self.verticalLayout = QVBoxLayout(self.layoutWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(0, 0, 0, 0)
        self.groupBox_2 = QGroupBox(self.layoutWidget)
        self.groupBox_2.setObjectName(u"groupBox_2")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(1)
        sizePolicy.setHeightForWidth(self.groupBox_2.sizePolicy().hasHeightForWidth())
        self.groupBox_2.setSizePolicy(sizePolicy)
        self.groupBox_2.setMaximumSize(QSize(1200, 16777215))
        self.gridLayout_2 = QGridLayout(self.groupBox_2)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.gridLayout_2.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.pushButton_select_rawfolder = QPushButton(self.groupBox_2)
        self.pushButton_select_rawfolder.setObjectName(u"pushButton_select_rawfolder")

        self.horizontalLayout.addWidget(self.pushButton_select_rawfolder)

        self.lineEdit_rawfolder = QLineEdit(self.groupBox_2)
        self.lineEdit_rawfolder.setObjectName(u"lineEdit_rawfolder")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.lineEdit_rawfolder.sizePolicy().hasHeightForWidth())
        self.lineEdit_rawfolder.setSizePolicy(sizePolicy1)

        self.horizontalLayout.addWidget(self.lineEdit_rawfolder)

        self.toolButton_refresh = QToolButton(self.groupBox_2)
        self.toolButton_refresh.setObjectName(u"toolButton_refresh")

        self.horizontalLayout.addWidget(self.toolButton_refresh)


        self.gridLayout_2.addLayout(self.horizontalLayout, 0, 0, 1, 1)

        self.treeView_fs = QTreeView(self.groupBox_2)
        self.treeView_fs.setObjectName(u"treeView_fs")
        sizePolicy2 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        sizePolicy2.setHorizontalStretch(0)
        sizePolicy2.setVerticalStretch(2)
        sizePolicy2.setHeightForWidth(self.treeView_fs.sizePolicy().hasHeightForWidth())
        self.treeView_fs.setSizePolicy(sizePolicy2)
        self.treeView_fs.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.treeView_fs.header().setCascadingSectionResizes(False)
        self.treeView_fs.header().setMinimumSectionSize(30)

        self.gridLayout_2.addWidget(self.treeView_fs, 1, 0, 1, 1)


        self.verticalLayout.addWidget(self.groupBox_2)

        self.groupBox_5 = QGroupBox(self.layoutWidget)
        self.groupBox_5.setObjectName(u"groupBox_5")
        sizePolicy3 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        sizePolicy3.setHorizontalStretch(1)
        sizePolicy3.setVerticalStretch(0)
        sizePolicy3.setHeightForWidth(self.groupBox_5.sizePolicy().hasHeightForWidth())
        self.groupBox_5.setSizePolicy(sizePolicy3)
        self.gridLayout_4 = QGridLayout(self.groupBox_5)
        self.gridLayout_4.setObjectName(u"gridLayout_4")
        self.gridLayout_4.setContentsMargins(2, 2, 2, 2)
        self.groupBox_6 = QGroupBox(self.groupBox_5)
        self.groupBox_6.setObjectName(u"groupBox_6")
        sizePolicy4 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        sizePolicy4.setHorizontalStretch(0)
        sizePolicy4.setVerticalStretch(0)
        sizePolicy4.setHeightForWidth(self.groupBox_6.sizePolicy().hasHeightForWidth())
        self.groupBox_6.setSizePolicy(sizePolicy4)
        self.gridLayout_11 = QGridLayout(self.groupBox_6)
        self.gridLayout_11.setObjectName(u"gridLayout_11")
        self.gridLayout_11.setContentsMargins(2, 2, 2, 2)
        self.gridLayout_3 = QGridLayout()
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.doubleSpinBox_kinetics_edelta1 = QDoubleSpinBox(self.groupBox_6)
        self.doubleSpinBox_kinetics_edelta1.setObjectName(u"doubleSpinBox_kinetics_edelta1")
        sizePolicy5 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        sizePolicy5.setHorizontalStretch(0)
        sizePolicy5.setVerticalStretch(0)
        sizePolicy5.setHeightForWidth(self.doubleSpinBox_kinetics_edelta1.sizePolicy().hasHeightForWidth())
        self.doubleSpinBox_kinetics_edelta1.setSizePolicy(sizePolicy5)
        self.doubleSpinBox_kinetics_edelta1.setDecimals(4)
        self.doubleSpinBox_kinetics_edelta1.setSingleStep(0.001000000000000)

        self.gridLayout_3.addWidget(self.doubleSpinBox_kinetics_edelta1, 1, 1, 1, 1)

        self.doubleSpinBox_kinetics_ecenter1 = QDoubleSpinBox(self.groupBox_6)
        self.doubleSpinBox_kinetics_ecenter1.setObjectName(u"doubleSpinBox_kinetics_ecenter1")
        sizePolicy5.setHeightForWidth(self.doubleSpinBox_kinetics_ecenter1.sizePolicy().hasHeightForWidth())
        self.doubleSpinBox_kinetics_ecenter1.setSizePolicy(sizePolicy5)
        self.doubleSpinBox_kinetics_ecenter1.setDecimals(4)
        self.doubleSpinBox_kinetics_ecenter1.setSingleStep(0.001000000000000)

        self.gridLayout_3.addWidget(self.doubleSpinBox_kinetics_ecenter1, 0, 1, 1, 1)

        self.checkBox_kinetics_roi4 = QCheckBox(self.groupBox_6)
        self.checkBox_kinetics_roi4.setObjectName(u"checkBox_kinetics_roi4")
        sizePolicy5.setHeightForWidth(self.checkBox_kinetics_roi4.sizePolicy().hasHeightForWidth())
        self.checkBox_kinetics_roi4.setSizePolicy(sizePolicy5)

        self.gridLayout_3.addWidget(self.checkBox_kinetics_roi4, 2, 4, 1, 1)

        self.checkBox_kinetics_roi1 = QCheckBox(self.groupBox_6)
        self.checkBox_kinetics_roi1.setObjectName(u"checkBox_kinetics_roi1")
        sizePolicy5.setHeightForWidth(self.checkBox_kinetics_roi1.sizePolicy().hasHeightForWidth())
        self.checkBox_kinetics_roi1.setSizePolicy(sizePolicy5)
        self.checkBox_kinetics_roi1.setChecked(True)

        self.gridLayout_3.addWidget(self.checkBox_kinetics_roi1, 2, 1, 1, 1)

        self.doubleSpinBox_kinetics_edelta2 = QDoubleSpinBox(self.groupBox_6)
        self.doubleSpinBox_kinetics_edelta2.setObjectName(u"doubleSpinBox_kinetics_edelta2")
        sizePolicy5.setHeightForWidth(self.doubleSpinBox_kinetics_edelta2.sizePolicy().hasHeightForWidth())
        self.doubleSpinBox_kinetics_edelta2.setSizePolicy(sizePolicy5)
        self.doubleSpinBox_kinetics_edelta2.setDecimals(4)
        self.doubleSpinBox_kinetics_edelta2.setSingleStep(0.001000000000000)

        self.gridLayout_3.addWidget(self.doubleSpinBox_kinetics_edelta2, 1, 2, 1, 1)

        self.checkBox_kinetics_roi3 = QCheckBox(self.groupBox_6)
        self.checkBox_kinetics_roi3.setObjectName(u"checkBox_kinetics_roi3")
        sizePolicy5.setHeightForWidth(self.checkBox_kinetics_roi3.sizePolicy().hasHeightForWidth())
        self.checkBox_kinetics_roi3.setSizePolicy(sizePolicy5)

        self.gridLayout_3.addWidget(self.checkBox_kinetics_roi3, 2, 3, 1, 1)

        self.doubleSpinBox_kinetics_ecenter2 = QDoubleSpinBox(self.groupBox_6)
        self.doubleSpinBox_kinetics_ecenter2.setObjectName(u"doubleSpinBox_kinetics_ecenter2")
        sizePolicy5.setHeightForWidth(self.doubleSpinBox_kinetics_ecenter2.sizePolicy().hasHeightForWidth())
        self.doubleSpinBox_kinetics_ecenter2.setSizePolicy(sizePolicy5)
        self.doubleSpinBox_kinetics_ecenter2.setDecimals(4)
        self.doubleSpinBox_kinetics_ecenter2.setSingleStep(0.001000000000000)

        self.gridLayout_3.addWidget(self.doubleSpinBox_kinetics_ecenter2, 0, 2, 1, 1)

        self.label_8 = QLabel(self.groupBox_6)
        self.label_8.setObjectName(u"label_8")
        sizePolicy5.setHeightForWidth(self.label_8.sizePolicy().hasHeightForWidth())
        self.label_8.setSizePolicy(sizePolicy5)

        self.gridLayout_3.addWidget(self.label_8, 0, 0, 1, 1)

        self.doubleSpinBox_kinetics_ecenter4 = QDoubleSpinBox(self.groupBox_6)
        self.doubleSpinBox_kinetics_ecenter4.setObjectName(u"doubleSpinBox_kinetics_ecenter4")
        self.doubleSpinBox_kinetics_ecenter4.setEnabled(False)
        sizePolicy5.setHeightForWidth(self.doubleSpinBox_kinetics_ecenter4.sizePolicy().hasHeightForWidth())
        self.doubleSpinBox_kinetics_ecenter4.setSizePolicy(sizePolicy5)
        self.doubleSpinBox_kinetics_ecenter4.setDecimals(4)
        self.doubleSpinBox_kinetics_ecenter4.setSingleStep(0.001000000000000)

        self.gridLayout_3.addWidget(self.doubleSpinBox_kinetics_ecenter4, 0, 4, 1, 1)

        self.label_4 = QLabel(self.groupBox_6)
        self.label_4.setObjectName(u"label_4")
        sizePolicy5.setHeightForWidth(self.label_4.sizePolicy().hasHeightForWidth())
        self.label_4.setSizePolicy(sizePolicy5)

        self.gridLayout_3.addWidget(self.label_4, 2, 0, 1, 1)

        self.doubleSpinBox_kinetics_ecenter3 = QDoubleSpinBox(self.groupBox_6)
        self.doubleSpinBox_kinetics_ecenter3.setObjectName(u"doubleSpinBox_kinetics_ecenter3")
        self.doubleSpinBox_kinetics_ecenter3.setEnabled(False)
        sizePolicy5.setHeightForWidth(self.doubleSpinBox_kinetics_ecenter3.sizePolicy().hasHeightForWidth())
        self.doubleSpinBox_kinetics_ecenter3.setSizePolicy(sizePolicy5)
        self.doubleSpinBox_kinetics_ecenter3.setDecimals(4)
        self.doubleSpinBox_kinetics_ecenter3.setSingleStep(0.001000000000000)

        self.gridLayout_3.addWidget(self.doubleSpinBox_kinetics_ecenter3, 0, 3, 1, 1)

        self.checkBox_kinetics_roi2 = QCheckBox(self.groupBox_6)
        self.checkBox_kinetics_roi2.setObjectName(u"checkBox_kinetics_roi2")
        sizePolicy5.setHeightForWidth(self.checkBox_kinetics_roi2.sizePolicy().hasHeightForWidth())
        self.checkBox_kinetics_roi2.setSizePolicy(sizePolicy5)
        self.checkBox_kinetics_roi2.setChecked(True)

        self.gridLayout_3.addWidget(self.checkBox_kinetics_roi2, 2, 2, 1, 1)

        self.doubleSpinBox_kinetics_edelta4 = QDoubleSpinBox(self.groupBox_6)
        self.doubleSpinBox_kinetics_edelta4.setObjectName(u"doubleSpinBox_kinetics_edelta4")
        self.doubleSpinBox_kinetics_edelta4.setEnabled(False)
        sizePolicy5.setHeightForWidth(self.doubleSpinBox_kinetics_edelta4.sizePolicy().hasHeightForWidth())
        self.doubleSpinBox_kinetics_edelta4.setSizePolicy(sizePolicy5)
        self.doubleSpinBox_kinetics_edelta4.setDecimals(4)
        self.doubleSpinBox_kinetics_edelta4.setSingleStep(0.001000000000000)

        self.gridLayout_3.addWidget(self.doubleSpinBox_kinetics_edelta4, 1, 4, 1, 1)

        self.doubleSpinBox_kinetics_edelta3 = QDoubleSpinBox(self.groupBox_6)
        self.doubleSpinBox_kinetics_edelta3.setObjectName(u"doubleSpinBox_kinetics_edelta3")
        self.doubleSpinBox_kinetics_edelta3.setEnabled(False)
        sizePolicy5.setHeightForWidth(self.doubleSpinBox_kinetics_edelta3.sizePolicy().hasHeightForWidth())
        self.doubleSpinBox_kinetics_edelta3.setSizePolicy(sizePolicy5)
        self.doubleSpinBox_kinetics_edelta3.setDecimals(4)
        self.doubleSpinBox_kinetics_edelta3.setSingleStep(0.001000000000000)

        self.gridLayout_3.addWidget(self.doubleSpinBox_kinetics_edelta3, 1, 3, 1, 1)

        self.label_12 = QLabel(self.groupBox_6)
        self.label_12.setObjectName(u"label_12")
        sizePolicy5.setHeightForWidth(self.label_12.sizePolicy().hasHeightForWidth())
        self.label_12.setSizePolicy(sizePolicy5)

        self.gridLayout_3.addWidget(self.label_12, 1, 0, 1, 1)


        self.gridLayout_11.addLayout(self.gridLayout_3, 0, 0, 1, 2)


        self.gridLayout_4.addWidget(self.groupBox_6, 3, 0, 1, 5)

        self.groupBox_8 = QGroupBox(self.groupBox_5)
        self.groupBox_8.setObjectName(u"groupBox_8")
        self.gridLayout_9 = QGridLayout(self.groupBox_8)
        self.gridLayout_9.setObjectName(u"gridLayout_9")
        self.gridLayout_9.setContentsMargins(2, 2, 2, 2)
        self.spinBox_groundstate_number = QSpinBox(self.groupBox_8)
        self.spinBox_groundstate_number.setObjectName(u"spinBox_groundstate_number")
        sizePolicy6 = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        sizePolicy6.setHorizontalStretch(0)
        sizePolicy6.setVerticalStretch(0)
        sizePolicy6.setHeightForWidth(self.spinBox_groundstate_number.sizePolicy().hasHeightForWidth())
        self.spinBox_groundstate_number.setSizePolicy(sizePolicy6)
        self.spinBox_groundstate_number.setMinimum(1)
        self.spinBox_groundstate_number.setMaximum(999999)
        self.spinBox_groundstate_number.setValue(5)

        self.gridLayout_9.addWidget(self.spinBox_groundstate_number, 0, 3, 1, 1)

        self.label_groundstate_num = QLabel(self.groupBox_8)
        self.label_groundstate_num.setObjectName(u"label_groundstate_num")

        self.gridLayout_9.addWidget(self.label_groundstate_num, 0, 2, 1, 1)

        self.comboBox_groundstate_method = QComboBox(self.groupBox_8)
        self.comboBox_groundstate_method.addItem("")
        self.comboBox_groundstate_method.addItem("")
        self.comboBox_groundstate_method.setObjectName(u"comboBox_groundstate_method")

        self.gridLayout_9.addWidget(self.comboBox_groundstate_method, 0, 1, 1, 1)

        self.label_5 = QLabel(self.groupBox_8)
        self.label_5.setObjectName(u"label_5")
        sizePolicy7 = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        sizePolicy7.setHorizontalStretch(0)
        sizePolicy7.setVerticalStretch(0)
        sizePolicy7.setHeightForWidth(self.label_5.sizePolicy().hasHeightForWidth())
        self.label_5.setSizePolicy(sizePolicy7)

        self.gridLayout_9.addWidget(self.label_5, 0, 0, 1, 1)

        self.tabWidget_binning = QTabWidget(self.groupBox_8)
        self.tabWidget_binning.setObjectName(u"tabWidget_binning")
        self.tabWidget_binning.setTabShape(QTabWidget.TabShape.Rounded)
        self.tabWidget_binning.setElideMode(Qt.TextElideMode.ElideRight)
        self.tab_3 = QWidget()
        self.tab_3.setObjectName(u"tab_3")
        self.gridLayout_15 = QGridLayout(self.tab_3)
        self.gridLayout_15.setObjectName(u"gridLayout_15")
        self.label_7 = QLabel(self.tab_3)
        self.label_7.setObjectName(u"label_7")

        self.gridLayout_15.addWidget(self.label_7, 1, 0, 1, 1)

        self.spinBox_binning_linnum = QSpinBox(self.tab_3)
        self.spinBox_binning_linnum.setObjectName(u"spinBox_binning_linnum")
        self.spinBox_binning_linnum.setMinimum(1)
        self.spinBox_binning_linnum.setMaximum(99999)
        self.spinBox_binning_linnum.setValue(5)

        self.gridLayout_15.addWidget(self.spinBox_binning_linnum, 1, 1, 1, 1)

        self.label_binning_linmsg = QLabel(self.tab_3)
        self.label_binning_linmsg.setObjectName(u"label_binning_linmsg")

        self.gridLayout_15.addWidget(self.label_binning_linmsg, 0, 0, 1, 1)

        self.tabWidget_binning.addTab(self.tab_3, "")
        self.tab_4 = QWidget()
        self.tab_4.setObjectName(u"tab_4")
        self.gridLayout_18 = QGridLayout(self.tab_4)
        self.gridLayout_18.setObjectName(u"gridLayout_18")
        self.label_binning_logmsg = QLabel(self.tab_4)
        self.label_binning_logmsg.setObjectName(u"label_binning_logmsg")

        self.gridLayout_18.addWidget(self.label_binning_logmsg, 0, 0, 1, 2)

        self.label_11 = QLabel(self.tab_4)
        self.label_11.setObjectName(u"label_11")

        self.gridLayout_18.addWidget(self.label_11, 1, 0, 1, 1)

        self.spinBox_binning_lognum = QDoubleSpinBox(self.tab_4)
        self.spinBox_binning_lognum.setObjectName(u"spinBox_binning_lognum")
        self.spinBox_binning_lognum.setDecimals(3)
        self.spinBox_binning_lognum.setMinimum(1.000000000000000)
        self.spinBox_binning_lognum.setSingleStep(0.010000000000000)
        self.spinBox_binning_lognum.setValue(1.200000000000000)

        self.gridLayout_18.addWidget(self.spinBox_binning_lognum, 1, 1, 1, 1)

        self.tabWidget_binning.addTab(self.tab_4, "")
        self.tab_5 = QWidget()
        self.tab_5.setObjectName(u"tab_5")
        self.gridLayout_16 = QGridLayout(self.tab_5)
        self.gridLayout_16.setObjectName(u"gridLayout_16")
        self.label_binbunches = QLabel(self.tab_5)
        self.label_binbunches.setObjectName(u"label_binbunches")

        self.gridLayout_16.addWidget(self.label_binbunches, 4, 0, 1, 1)

        self.label_anchorbunch = QLabel(self.tab_5)
        self.label_anchorbunch.setObjectName(u"label_anchorbunch")

        self.gridLayout_16.addWidget(self.label_anchorbunch, 3, 0, 1, 1)

        self.label_rtime3 = QLabel(self.tab_5)
        self.label_rtime3.setObjectName(u"label_rtime3")

        self.gridLayout_16.addWidget(self.label_rtime3, 0, 4, 1, 1)

        self.spinBox_numb1 = QSpinBox(self.tab_5)
        self.spinBox_numb1.setObjectName(u"spinBox_numb1")
        self.spinBox_numb1.setMinimum(-1)
        self.spinBox_numb1.setMaximum(99999)
        self.spinBox_numb1.setValue(1)

        self.gridLayout_16.addWidget(self.spinBox_numb1, 4, 2, 1, 1)

        self.spinBox_numb0 = QSpinBox(self.tab_5)
        self.spinBox_numb0.setObjectName(u"spinBox_numb0")
        self.spinBox_numb0.setMinimum(0)
        self.spinBox_numb0.setMaximum(99999)
        self.spinBox_numb0.setValue(0)

        self.gridLayout_16.addWidget(self.spinBox_numb0, 4, 1, 1, 1)

        self.spinBox_anchor4 = QSpinBox(self.tab_5)
        self.spinBox_anchor4.setObjectName(u"spinBox_anchor4")
        self.spinBox_anchor4.setMinimum(1)
        self.spinBox_anchor4.setMaximum(999999)
        self.spinBox_anchor4.setValue(1024)

        self.gridLayout_16.addWidget(self.spinBox_anchor4, 3, 5, 1, 1)

        self.spinBox_numb3 = QSpinBox(self.tab_5)
        self.spinBox_numb3.setObjectName(u"spinBox_numb3")
        self.spinBox_numb3.setMinimum(-1)
        self.spinBox_numb3.setMaximum(99999)
        self.spinBox_numb3.setValue(16)

        self.gridLayout_16.addWidget(self.spinBox_numb3, 4, 4, 1, 1)

        self.label_rtime2 = QLabel(self.tab_5)
        self.label_rtime2.setObjectName(u"label_rtime2")

        self.gridLayout_16.addWidget(self.label_rtime2, 0, 3, 1, 1)

        self.spinBox_numb2 = QSpinBox(self.tab_5)
        self.spinBox_numb2.setObjectName(u"spinBox_numb2")
        self.spinBox_numb2.setMinimum(-1)
        self.spinBox_numb2.setMaximum(99999)
        self.spinBox_numb2.setValue(4)
        self.spinBox_numb2.setDisplayIntegerBase(10)

        self.gridLayout_16.addWidget(self.spinBox_numb2, 4, 3, 1, 1)

        self.spinBox_anchor1 = QSpinBox(self.tab_5)
        self.spinBox_anchor1.setObjectName(u"spinBox_anchor1")
        self.spinBox_anchor1.setMinimum(1)
        self.spinBox_anchor1.setMaximum(999999)
        self.spinBox_anchor1.setValue(4)

        self.gridLayout_16.addWidget(self.spinBox_anchor1, 3, 2, 1, 1)

        self.spinBox_anchor2 = QSpinBox(self.tab_5)
        self.spinBox_anchor2.setObjectName(u"spinBox_anchor2")
        self.spinBox_anchor2.setMinimum(1)
        self.spinBox_anchor2.setMaximum(999999)
        self.spinBox_anchor2.setValue(32)

        self.gridLayout_16.addWidget(self.spinBox_anchor2, 3, 3, 1, 1)

        self.label_rtime1 = QLabel(self.tab_5)
        self.label_rtime1.setObjectName(u"label_rtime1")

        self.gridLayout_16.addWidget(self.label_rtime1, 0, 2, 1, 1)

        self.label_18 = QLabel(self.tab_5)
        self.label_18.setObjectName(u"label_18")

        self.gridLayout_16.addWidget(self.label_18, 0, 0, 1, 1)

        self.spinBox_anchor3 = QSpinBox(self.tab_5)
        self.spinBox_anchor3.setObjectName(u"spinBox_anchor3")
        self.spinBox_anchor3.setMinimum(1)
        self.spinBox_anchor3.setMaximum(999999)
        self.spinBox_anchor3.setValue(256)

        self.gridLayout_16.addWidget(self.spinBox_anchor3, 3, 4, 1, 1)

        self.label_rtime4 = QLabel(self.tab_5)
        self.label_rtime4.setObjectName(u"label_rtime4")

        self.gridLayout_16.addWidget(self.label_rtime4, 0, 5, 1, 1)

        self.label_rtime0 = QLabel(self.tab_5)
        self.label_rtime0.setObjectName(u"label_rtime0")

        self.gridLayout_16.addWidget(self.label_rtime0, 0, 1, 1, 1)

        self.spinBox_anchor0 = QSpinBox(self.tab_5)
        self.spinBox_anchor0.setObjectName(u"spinBox_anchor0")
        self.spinBox_anchor0.setMinimum(1)
        self.spinBox_anchor0.setMaximum(9999)
        self.spinBox_anchor0.setValue(1)

        self.gridLayout_16.addWidget(self.spinBox_anchor0, 3, 1, 1, 1)

        self.spinBox_numb4 = QSpinBox(self.tab_5)
        self.spinBox_numb4.setObjectName(u"spinBox_numb4")
        self.spinBox_numb4.setMinimum(-1)
        self.spinBox_numb4.setMaximum(99999)
        self.spinBox_numb4.setValue(64)

        self.gridLayout_16.addWidget(self.spinBox_numb4, 4, 5, 1, 1)

        self.tabWidget_binning.addTab(self.tab_5, "")

        self.gridLayout_9.addWidget(self.tabWidget_binning, 1, 0, 1, 4)


        self.gridLayout_4.addWidget(self.groupBox_8, 2, 0, 1, 5)

        self.groupBox_10 = QGroupBox(self.groupBox_5)
        self.groupBox_10.setObjectName(u"groupBox_10")
        self.gridLayout_12 = QGridLayout(self.groupBox_10)
        self.gridLayout_12.setObjectName(u"gridLayout_12")
        self.gridLayout_12.setContentsMargins(2, 2, 2, 2)
        self.radioButton_selection_by_index = QRadioButton(self.groupBox_10)
        self.radioButton_selection_by_index.setObjectName(u"radioButton_selection_by_index")
        self.radioButton_selection_by_index.setEnabled(True)
        sizePolicy6.setHeightForWidth(self.radioButton_selection_by_index.sizePolicy().hasHeightForWidth())
        self.radioButton_selection_by_index.setSizePolicy(sizePolicy6)

        self.gridLayout_12.addWidget(self.radioButton_selection_by_index, 0, 1, 1, 1)

        self.radioButton_selection_by_mouse = QRadioButton(self.groupBox_10)
        self.radioButton_selection_by_mouse.setObjectName(u"radioButton_selection_by_mouse")
        sizePolicy6.setHeightForWidth(self.radioButton_selection_by_mouse.sizePolicy().hasHeightForWidth())
        self.radioButton_selection_by_mouse.setSizePolicy(sizePolicy6)
        self.radioButton_selection_by_mouse.setChecked(True)

        self.gridLayout_12.addWidget(self.radioButton_selection_by_mouse, 0, 0, 1, 1)

        self.spinBox_fileindex_max = QSpinBox(self.groupBox_10)
        self.spinBox_fileindex_max.setObjectName(u"spinBox_fileindex_max")
        self.spinBox_fileindex_max.setEnabled(False)
        sizePolicy6.setHeightForWidth(self.spinBox_fileindex_max.sizePolicy().hasHeightForWidth())
        self.spinBox_fileindex_max.setSizePolicy(sizePolicy6)
        self.spinBox_fileindex_max.setMaximum(9999)

        self.gridLayout_12.addWidget(self.spinBox_fileindex_max, 0, 4, 1, 1)

        self.spinBox_fileindex_min = QSpinBox(self.groupBox_10)
        self.spinBox_fileindex_min.setObjectName(u"spinBox_fileindex_min")
        self.spinBox_fileindex_min.setEnabled(False)
        sizePolicy6.setHeightForWidth(self.spinBox_fileindex_min.sizePolicy().hasHeightForWidth())
        self.spinBox_fileindex_min.setSizePolicy(sizePolicy6)
        self.spinBox_fileindex_min.setMaximum(9999)

        self.gridLayout_12.addWidget(self.spinBox_fileindex_min, 0, 3, 1, 1)

        self.comboBox_fileindex_prefix = QComboBox(self.groupBox_10)
        self.comboBox_fileindex_prefix.setObjectName(u"comboBox_fileindex_prefix")
        sizePolicy8 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        sizePolicy8.setHorizontalStretch(0)
        sizePolicy8.setVerticalStretch(0)
        sizePolicy8.setHeightForWidth(self.comboBox_fileindex_prefix.sizePolicy().hasHeightForWidth())
        self.comboBox_fileindex_prefix.setSizePolicy(sizePolicy8)
        self.comboBox_fileindex_prefix.setMinimumSize(QSize(0, 0))

        self.gridLayout_12.addWidget(self.comboBox_fileindex_prefix, 0, 2, 1, 1)


        self.gridLayout_4.addWidget(self.groupBox_10, 5, 0, 1, 5)

        self.pushButton_replot = QPushButton(self.groupBox_5)
        self.pushButton_replot.setObjectName(u"pushButton_replot")

        self.gridLayout_4.addWidget(self.pushButton_replot, 7, 4, 1, 1)

        self.pushButton_select_savefname = QPushButton(self.groupBox_5)
        self.pushButton_select_savefname.setObjectName(u"pushButton_select_savefname")

        self.gridLayout_4.addWidget(self.pushButton_select_savefname, 7, 2, 1, 1)

        self.progressBar = QProgressBar(self.groupBox_5)
        self.progressBar.setObjectName(u"progressBar")
        sizePolicy8.setHeightForWidth(self.progressBar.sizePolicy().hasHeightForWidth())
        self.progressBar.setSizePolicy(sizePolicy8)
        self.progressBar.setValue(0)

        self.gridLayout_4.addWidget(self.progressBar, 7, 1, 1, 1)

        self.groupBox_3 = QGroupBox(self.groupBox_5)
        self.groupBox_3.setObjectName(u"groupBox_3")
        self.gridLayout_21 = QGridLayout(self.groupBox_3)
        self.gridLayout_21.setObjectName(u"gridLayout_21")
        self.gridLayout_21.setContentsMargins(2, 2, 2, 2)
        self.label_6 = QLabel(self.groupBox_3)
        self.label_6.setObjectName(u"label_6")
        sizePolicy7.setHeightForWidth(self.label_6.sizePolicy().hasHeightForWidth())
        self.label_6.setSizePolicy(sizePolicy7)

        self.gridLayout_21.addWidget(self.label_6, 1, 1, 1, 1)

        self.doubleSpinBox_outlier_threshold = QDoubleSpinBox(self.groupBox_3)
        self.doubleSpinBox_outlier_threshold.setObjectName(u"doubleSpinBox_outlier_threshold")
        self.doubleSpinBox_outlier_threshold.setValue(3.000000000000000)

        self.gridLayout_21.addWidget(self.doubleSpinBox_outlier_threshold, 1, 4, 1, 1)

        self.comboBox_outlier_method = QComboBox(self.groupBox_3)
        self.comboBox_outlier_method.addItem("")
        self.comboBox_outlier_method.addItem("")
        self.comboBox_outlier_method.setObjectName(u"comboBox_outlier_method")

        self.gridLayout_21.addWidget(self.comboBox_outlier_method, 1, 2, 1, 1)

        self.checkBox_outlier = QCheckBox(self.groupBox_3)
        self.checkBox_outlier.setObjectName(u"checkBox_outlier")
        self.checkBox_outlier.setChecked(True)

        self.gridLayout_21.addWidget(self.checkBox_outlier, 1, 0, 1, 1)

        self.label_13 = QLabel(self.groupBox_3)
        self.label_13.setObjectName(u"label_13")
        sizePolicy7.setHeightForWidth(self.label_13.sizePolicy().hasHeightForWidth())
        self.label_13.setSizePolicy(sizePolicy7)

        self.gridLayout_21.addWidget(self.label_13, 1, 3, 1, 1)

        self.label_14 = QLabel(self.groupBox_3)
        self.label_14.setObjectName(u"label_14")
        sizePolicy7.setHeightForWidth(self.label_14.sizePolicy().hasHeightForWidth())
        self.label_14.setSizePolicy(sizePolicy7)

        self.gridLayout_21.addWidget(self.label_14, 0, 0, 1, 1)

        self.comboBox_channel2signal_method = QComboBox(self.groupBox_3)
        self.comboBox_channel2signal_method.addItem("")
        self.comboBox_channel2signal_method.addItem("")
        self.comboBox_channel2signal_method.setObjectName(u"comboBox_channel2signal_method")

        self.gridLayout_21.addWidget(self.comboBox_channel2signal_method, 0, 1, 1, 4)


        self.gridLayout_4.addWidget(self.groupBox_3, 0, 0, 1, 5)

        self.groupBox_timing = QGroupBox(self.groupBox_5)
        self.groupBox_timing.setObjectName(u"groupBox_timing")
        self.gridLayout_5 = QGridLayout(self.groupBox_timing)
        self.gridLayout_5.setObjectName(u"gridLayout_5")
        self.gridLayout_5.setContentsMargins(2, 2, 2, 2)
        self.spinBox_syncbunch_number = QSpinBox(self.groupBox_timing)
        self.spinBox_syncbunch_number.setObjectName(u"spinBox_syncbunch_number")
        self.spinBox_syncbunch_number.setMaximum(999999)
        self.spinBox_syncbunch_number.setValue(1820)

        self.gridLayout_5.addWidget(self.spinBox_syncbunch_number, 0, 3, 1, 1)

        self.radioButton_sync_bunch = QRadioButton(self.groupBox_timing)
        self.radioButton_sync_bunch.setObjectName(u"radioButton_sync_bunch")
        self.radioButton_sync_bunch.setChecked(True)

        self.gridLayout_5.addWidget(self.radioButton_sync_bunch, 0, 2, 1, 1)

        self.radioButton_sync_time = QRadioButton(self.groupBox_timing)
        self.radioButton_sync_time.setObjectName(u"radioButton_sync_time")

        self.gridLayout_5.addWidget(self.radioButton_sync_time, 0, 0, 1, 1)

        self.doubleSpinBox_sync_time_us = QDoubleSpinBox(self.groupBox_timing)
        self.doubleSpinBox_sync_time_us.setObjectName(u"doubleSpinBox_sync_time_us")
        self.doubleSpinBox_sync_time_us.setEnabled(False)
        self.doubleSpinBox_sync_time_us.setDecimals(6)
        self.doubleSpinBox_sync_time_us.setMaximum(999999.000000000000000)

        self.gridLayout_5.addWidget(self.doubleSpinBox_sync_time_us, 0, 1, 1, 1)


        self.gridLayout_4.addWidget(self.groupBox_timing, 1, 0, 1, 5)

        self.label_2 = QLabel(self.groupBox_5)
        self.label_2.setObjectName(u"label_2")
        sizePolicy7.setHeightForWidth(self.label_2.sizePolicy().hasHeightForWidth())
        self.label_2.setSizePolicy(sizePolicy7)

        self.gridLayout_4.addWidget(self.label_2, 7, 0, 1, 1)

        self.pushButton_model = QPushButton(self.groupBox_5)
        self.pushButton_model.setObjectName(u"pushButton_model")

        self.gridLayout_4.addWidget(self.pushButton_model, 7, 3, 1, 1)


        self.verticalLayout.addWidget(self.groupBox_5)

        self.splitter_2.addWidget(self.layoutWidget)
        self.splitter = QSplitter(self.splitter_2)
        self.splitter.setObjectName(u"splitter")
        self.splitter.setOrientation(Qt.Orientation.Vertical)
        self.groupBox = QGroupBox(self.splitter)
        self.groupBox.setObjectName(u"groupBox")
        sizePolicy9 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sizePolicy9.setHorizontalStretch(2)
        sizePolicy9.setVerticalStretch(2)
        sizePolicy9.setHeightForWidth(self.groupBox.sizePolicy().hasHeightForWidth())
        self.groupBox.setSizePolicy(sizePolicy9)
        self.gridLayout_14 = QGridLayout(self.groupBox)
        self.gridLayout_14.setObjectName(u"gridLayout_14")
        self.gridLayout_14.setContentsMargins(0, 0, 0, 0)
        self.label_9 = QLabel(self.groupBox)
        self.label_9.setObjectName(u"label_9")
        sizePolicy10 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Preferred)
        sizePolicy10.setHorizontalStretch(0)
        sizePolicy10.setVerticalStretch(0)
        sizePolicy10.setHeightForWidth(self.label_9.sizePolicy().hasHeightForWidth())
        self.label_9.setSizePolicy(sizePolicy10)

        self.gridLayout_14.addWidget(self.label_9, 0, 2, 1, 1)

        self.label_3 = QLabel(self.groupBox)
        self.label_3.setObjectName(u"label_3")
        sizePolicy10.setHeightForWidth(self.label_3.sizePolicy().hasHeightForWidth())
        self.label_3.setSizePolicy(sizePolicy10)

        self.gridLayout_14.addWidget(self.label_3, 0, 4, 1, 1)

        self.comboBox_target = QComboBox(self.groupBox)
        self.comboBox_target.addItem("")
        self.comboBox_target.addItem("")
        self.comboBox_target.addItem("")
        self.comboBox_target.setObjectName(u"comboBox_target")
        self.comboBox_target.setMinimumSize(QSize(120, 0))

        self.gridLayout_14.addWidget(self.comboBox_target, 0, 1, 1, 1)

        self.comboBox_channel_num = QComboBox(self.groupBox)
        self.comboBox_channel_num.addItem("")
        self.comboBox_channel_num.addItem("")
        self.comboBox_channel_num.addItem("")
        self.comboBox_channel_num.setObjectName(u"comboBox_channel_num")
        self.comboBox_channel_num.setEnabled(False)
        sizePolicy6.setHeightForWidth(self.comboBox_channel_num.sizePolicy().hasHeightForWidth())
        self.comboBox_channel_num.setSizePolicy(sizePolicy6)

        self.gridLayout_14.addWidget(self.comboBox_channel_num, 0, 3, 1, 1)

        self.gridLayout_13 = QGridLayout()
        self.gridLayout_13.setObjectName(u"gridLayout_13")
        self.groupBox_data = QGroupBox(self.groupBox)
        self.groupBox_data.setObjectName(u"groupBox_data")
        sizePolicy11 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy11.setHorizontalStretch(4)
        sizePolicy11.setVerticalStretch(3)
        sizePolicy11.setHeightForWidth(self.groupBox_data.sizePolicy().hasHeightForWidth())
        self.groupBox_data.setSizePolicy(sizePolicy11)
        self.gridLayout_6 = QGridLayout(self.groupBox_data)
        self.gridLayout_6.setObjectName(u"gridLayout_6")
        self.gridLayout_6.setContentsMargins(0, 0, 0, 0)
        self.pg_hdl_img2d = ImageView(self.groupBox_data)
        self.pg_hdl_img2d.setObjectName(u"pg_hdl_img2d")
        sizePolicy12 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sizePolicy12.setHorizontalStretch(4)
        sizePolicy12.setVerticalStretch(3)
        sizePolicy12.setHeightForWidth(self.pg_hdl_img2d.sizePolicy().hasHeightForWidth())
        self.pg_hdl_img2d.setSizePolicy(sizePolicy12)

        self.gridLayout_6.addWidget(self.pg_hdl_img2d, 0, 0, 1, 1)


        self.gridLayout_13.addWidget(self.groupBox_data, 0, 0, 1, 1)

        self.groupBox_vlinecut = QGroupBox(self.groupBox)
        self.groupBox_vlinecut.setObjectName(u"groupBox_vlinecut")
        sizePolicy13 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sizePolicy13.setHorizontalStretch(1)
        sizePolicy13.setVerticalStretch(3)
        sizePolicy13.setHeightForWidth(self.groupBox_vlinecut.sizePolicy().hasHeightForWidth())
        self.groupBox_vlinecut.setSizePolicy(sizePolicy13)
        self.gridLayout_8 = QGridLayout(self.groupBox_vlinecut)
        self.gridLayout_8.setObjectName(u"gridLayout_8")
        self.gridLayout_8.setContentsMargins(0, 0, 0, 0)
        self.pg_hdl_vline = PlotWidget(self.groupBox_vlinecut)
        self.pg_hdl_vline.setObjectName(u"pg_hdl_vline")
        sizePolicy14 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy14.setHorizontalStretch(1)
        sizePolicy14.setVerticalStretch(3)
        sizePolicy14.setHeightForWidth(self.pg_hdl_vline.sizePolicy().hasHeightForWidth())
        self.pg_hdl_vline.setSizePolicy(sizePolicy14)

        self.gridLayout_8.addWidget(self.pg_hdl_vline, 0, 0, 1, 1)


        self.gridLayout_13.addWidget(self.groupBox_vlinecut, 0, 1, 1, 1)

        self.groupBox_hlinecut = QGroupBox(self.groupBox)
        self.groupBox_hlinecut.setObjectName(u"groupBox_hlinecut")
        sizePolicy15 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy15.setHorizontalStretch(4)
        sizePolicy15.setVerticalStretch(1)
        sizePolicy15.setHeightForWidth(self.groupBox_hlinecut.sizePolicy().hasHeightForWidth())
        self.groupBox_hlinecut.setSizePolicy(sizePolicy15)
        self.gridLayout = QGridLayout(self.groupBox_hlinecut)
        self.gridLayout.setObjectName(u"gridLayout")
        self.gridLayout.setContentsMargins(0, 0, 0, 0)
        self.pg_hdl_hline = PlotWidget(self.groupBox_hlinecut)
        self.pg_hdl_hline.setObjectName(u"pg_hdl_hline")
        sizePolicy15.setHeightForWidth(self.pg_hdl_hline.sizePolicy().hasHeightForWidth())
        self.pg_hdl_hline.setSizePolicy(sizePolicy15)

        self.gridLayout.addWidget(self.pg_hdl_hline, 0, 0, 1, 1)


        self.gridLayout_13.addWidget(self.groupBox_hlinecut, 1, 0, 1, 1)

        self.groupBox_4 = QGroupBox(self.groupBox)
        self.groupBox_4.setObjectName(u"groupBox_4")
        sizePolicy16 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sizePolicy16.setHorizontalStretch(1)
        sizePolicy16.setVerticalStretch(1)
        sizePolicy16.setHeightForWidth(self.groupBox_4.sizePolicy().hasHeightForWidth())
        self.groupBox_4.setSizePolicy(sizePolicy16)
        self.gridLayout_10 = QGridLayout(self.groupBox_4)
        self.gridLayout_10.setObjectName(u"gridLayout_10")
        self.gridLayout_10.setContentsMargins(0, 0, 0, 0)
        self.pg_hdl_zoomin = PlotWidget(self.groupBox_4)
        self.pg_hdl_zoomin.setObjectName(u"pg_hdl_zoomin")
        sizePolicy17 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy17.setHorizontalStretch(1)
        sizePolicy17.setVerticalStretch(0)
        sizePolicy17.setHeightForWidth(self.pg_hdl_zoomin.sizePolicy().hasHeightForWidth())
        self.pg_hdl_zoomin.setSizePolicy(sizePolicy17)

        self.gridLayout_10.addWidget(self.pg_hdl_zoomin, 0, 0, 1, 1)


        self.gridLayout_13.addWidget(self.groupBox_4, 1, 1, 1, 1)


        self.gridLayout_14.addLayout(self.gridLayout_13, 1, 0, 1, 11)

        self.label_10 = QLabel(self.groupBox)
        self.label_10.setObjectName(u"label_10")
        sizePolicy10.setHeightForWidth(self.label_10.sizePolicy().hasHeightForWidth())
        self.label_10.setSizePolicy(sizePolicy10)

        self.gridLayout_14.addWidget(self.label_10, 0, 0, 1, 1)

        self.checkBox_kinetics_errorbar = QCheckBox(self.groupBox)
        self.checkBox_kinetics_errorbar.setObjectName(u"checkBox_kinetics_errorbar")

        self.gridLayout_14.addWidget(self.checkBox_kinetics_errorbar, 0, 10, 1, 1)

        self.spinBox_roiy = QSpinBox(self.groupBox)
        self.spinBox_roiy.setObjectName(u"spinBox_roiy")
        self.spinBox_roiy.setMinimum(5)
        self.spinBox_roiy.setMaximum(999999)
        self.spinBox_roiy.setSingleStep(200)

        self.gridLayout_14.addWidget(self.spinBox_roiy, 0, 9, 1, 1)

        self.spinBox_roix = QSpinBox(self.groupBox)
        self.spinBox_roix.setObjectName(u"spinBox_roix")
        self.spinBox_roix.setMinimum(5)
        self.spinBox_roix.setMaximum(999999)

        self.gridLayout_14.addWidget(self.spinBox_roix, 0, 8, 1, 1)

        self.label = QLabel(self.groupBox)
        self.label.setObjectName(u"label")
        sizePolicy10.setHeightForWidth(self.label.sizePolicy().hasHeightForWidth())
        self.label.setSizePolicy(sizePolicy10)

        self.gridLayout_14.addWidget(self.label, 0, 7, 1, 1)

        self.comboBox_cmap = QComboBox(self.groupBox)
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.addItem("")
        self.comboBox_cmap.setObjectName(u"comboBox_cmap")
        sizePolicy6.setHeightForWidth(self.comboBox_cmap.sizePolicy().hasHeightForWidth())
        self.comboBox_cmap.setSizePolicy(sizePolicy6)
        self.comboBox_cmap.setMaximumSize(QSize(80, 16777215))

        self.gridLayout_14.addWidget(self.comboBox_cmap, 0, 5, 1, 1)

        self.splitter.addWidget(self.groupBox)
        self.groupBox_11 = QGroupBox(self.splitter)
        self.groupBox_11.setObjectName(u"groupBox_11")
        sizePolicy18 = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sizePolicy18.setHorizontalStretch(0)
        sizePolicy18.setVerticalStretch(0)
        sizePolicy18.setHeightForWidth(self.groupBox_11.sizePolicy().hasHeightForWidth())
        self.groupBox_11.setSizePolicy(sizePolicy18)
        self.gridLayout_7 = QGridLayout(self.groupBox_11)
        self.gridLayout_7.setObjectName(u"gridLayout_7")
        self.gridLayout_7.setContentsMargins(0, 0, 0, 0)
        self.splitter_3 = QSplitter(self.groupBox_11)
        self.splitter_3.setObjectName(u"splitter_3")
        self.splitter_3.setOrientation(Qt.Orientation.Horizontal)
        self.pg_hdl_kinetics = PlotWidget(self.splitter_3)
        self.pg_hdl_kinetics.setObjectName(u"pg_hdl_kinetics")
        sizePolicy19 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy19.setHorizontalStretch(2)
        sizePolicy19.setVerticalStretch(1)
        sizePolicy19.setHeightForWidth(self.pg_hdl_kinetics.sizePolicy().hasHeightForWidth())
        self.pg_hdl_kinetics.setSizePolicy(sizePolicy19)
        self.gridLayout_17 = QGridLayout(self.pg_hdl_kinetics)
        self.gridLayout_17.setObjectName(u"gridLayout_17")
        self.splitter_3.addWidget(self.pg_hdl_kinetics)
        self.pg_hdl_kinetics_err = PlotWidget(self.splitter_3)
        self.pg_hdl_kinetics_err.setObjectName(u"pg_hdl_kinetics_err")
        sizePolicy20 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy20.setHorizontalStretch(1)
        sizePolicy20.setVerticalStretch(1)
        sizePolicy20.setHeightForWidth(self.pg_hdl_kinetics_err.sizePolicy().hasHeightForWidth())
        self.pg_hdl_kinetics_err.setSizePolicy(sizePolicy20)
        self.gridLayout_20 = QGridLayout(self.pg_hdl_kinetics_err)
        self.gridLayout_20.setObjectName(u"gridLayout_20")
        self.splitter_3.addWidget(self.pg_hdl_kinetics_err)

        self.gridLayout_7.addWidget(self.splitter_3, 0, 0, 1, 1)

        self.splitter.addWidget(self.groupBox_11)
        self.splitter_2.addWidget(self.splitter)

        self.gridLayout_19.addWidget(self.splitter_2, 0, 0, 1, 1)

        MainWindow.setCentralWidget(self.centralwidget)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 1758, 23))
        MainWindow.setMenuBar(self.menubar)

        self.retranslateUi(MainWindow)
        self.set_tool_tips()
        self.checkBox_kinetics_roi1.toggled.connect(self.doubleSpinBox_kinetics_edelta1.setEnabled)
        self.checkBox_kinetics_roi1.toggled.connect(self.doubleSpinBox_kinetics_ecenter1.setEnabled)
        self.checkBox_kinetics_roi2.toggled.connect(self.doubleSpinBox_kinetics_edelta2.setEnabled)
        self.checkBox_kinetics_roi2.toggled.connect(self.doubleSpinBox_kinetics_ecenter2.setEnabled)
        self.checkBox_kinetics_roi3.toggled.connect(self.doubleSpinBox_kinetics_edelta3.setEnabled)
        self.checkBox_kinetics_roi3.toggled.connect(self.doubleSpinBox_kinetics_ecenter3.setEnabled)
        self.checkBox_kinetics_roi4.toggled.connect(self.doubleSpinBox_kinetics_edelta4.setEnabled)
        self.checkBox_kinetics_roi4.toggled.connect(self.doubleSpinBox_kinetics_ecenter4.setEnabled)
        self.radioButton_selection_by_index.toggled.connect(self.spinBox_fileindex_min.setEnabled)
        self.radioButton_selection_by_index.toggled.connect(self.spinBox_fileindex_max.setEnabled)
        self.checkBox_outlier.toggled.connect(self.comboBox_outlier_method.setEnabled)
        self.checkBox_outlier.toggled.connect(self.doubleSpinBox_outlier_threshold.setEnabled)

        self.tabWidget_binning.setCurrentIndex(2)
        self.comboBox_outlier_method.setCurrentIndex(1)
        self.comboBox_channel2signal_method.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"TrXASViewer", None))
        self.groupBox_2.setTitle(QCoreApplication.translate("MainWindow", u"Rawdata", None))
        self.pushButton_select_rawfolder.setText(QCoreApplication.translate("MainWindow", u"select", None))
        self.toolButton_refresh.setText(QCoreApplication.translate("MainWindow", u"Refresh", None))
        self.groupBox_5.setTitle(QCoreApplication.translate("MainWindow", u"Settings", None))
        self.groupBox_6.setTitle(QCoreApplication.translate("MainWindow", u"Kinetics-Modeling", None))
        self.checkBox_kinetics_roi4.setText(QCoreApplication.translate("MainWindow", u"ROI4", None))
        self.checkBox_kinetics_roi1.setText(QCoreApplication.translate("MainWindow", u"ROI1", None))
        self.checkBox_kinetics_roi3.setText(QCoreApplication.translate("MainWindow", u"ROI3", None))
        self.label_8.setText(QCoreApplication.translate("MainWindow", u"E (keV)", None))
        self.label_4.setText(QCoreApplication.translate("MainWindow", u"Enable", None))
        self.checkBox_kinetics_roi2.setText(QCoreApplication.translate("MainWindow", u"ROI2", None))
        self.label_12.setText(QCoreApplication.translate("MainWindow", u"\u00b1\u03b4E (keV)", None))
        self.groupBox_8.setTitle(QCoreApplication.translate("MainWindow", u"Ground State Normalization and Binning", None))
        self.label_groundstate_num.setText(QCoreApplication.translate("MainWindow", u"Number of orbitals ", None))
        self.comboBox_groundstate_method.setItemText(0, QCoreApplication.translate("MainWindow", u"orbital-average", None))
        self.comboBox_groundstate_method.setItemText(1, QCoreApplication.translate("MainWindow", u"bunch-average", None))

        self.label_5.setText(QCoreApplication.translate("MainWindow", u"Method", None))
        self.label_7.setText(QCoreApplication.translate("MainWindow", u"Number of bunches", None))
        self.label_binning_linmsg.setText(QCoreApplication.translate("MainWindow", u"Linear Binning:", None))
        self.tabWidget_binning.setTabText(self.tabWidget_binning.indexOf(self.tab_3), QCoreApplication.translate("MainWindow", u"Linear", None))
        self.label_binning_logmsg.setText(QCoreApplication.translate("MainWindow", u"Logarithmic binning:", None))
        self.label_11.setText(QCoreApplication.translate("MainWindow", u"Number of bunches Base", None))
        self.tabWidget_binning.setTabText(self.tabWidget_binning.indexOf(self.tab_4), QCoreApplication.translate("MainWindow", u"Log", None))
        self.label_binbunches.setText(QCoreApplication.translate("MainWindow", u"Bin Bunchs", None))
        self.label_anchorbunch.setText(QCoreApplication.translate("MainWindow", u"Anchor Bunch", None))
        self.label_rtime3.setText("")
        self.label_rtime2.setText("")
        self.label_rtime1.setText("")
        self.label_18.setText(QCoreApplication.translate("MainWindow", u"Rel-Time (\u03bcs)", None))
        self.label_rtime4.setText("")
        self.label_rtime0.setText("")
        self.tabWidget_binning.setTabText(self.tabWidget_binning.indexOf(self.tab_5), QCoreApplication.translate("MainWindow", u"Manual", None))
        self.groupBox_10.setTitle(QCoreApplication.translate("MainWindow", u"File Selection", None))
        self.radioButton_selection_by_index.setText(QCoreApplication.translate("MainWindow", u"Index", None))
        self.radioButton_selection_by_mouse.setText(QCoreApplication.translate("MainWindow", u"Mouse", None))
        self.pushButton_replot.setText(QCoreApplication.translate("MainWindow", u"Process", None))
        self.pushButton_select_savefname.setText(QCoreApplication.translate("MainWindow", u"Save", None))
        self.groupBox_3.setTitle(QCoreApplication.translate("MainWindow", u"Preprocessing", None))
        self.label_6.setText(QCoreApplication.translate("MainWindow", u"Method:", None))
        self.comboBox_outlier_method.setItemText(0, QCoreApplication.translate("MainWindow", u"ScaledMedianAbsoluteDeviation", None))
        self.comboBox_outlier_method.setItemText(1, QCoreApplication.translate("MainWindow", u"StandardDeviation", None))

        self.checkBox_outlier.setText(QCoreApplication.translate("MainWindow", u"Fix bunch outliers", None))
        self.label_13.setText(QCoreApplication.translate("MainWindow", u"Threshold:", None))
        self.label_14.setText(QCoreApplication.translate("MainWindow", u"Channel-Signal:", None))
        self.comboBox_channel2signal_method.setItemText(0, QCoreApplication.translate("MainWindow", u"Averaged Signal: s = (ch1 + ch2) / (2ch0)", None))
        self.comboBox_channel2signal_method.setItemText(1, QCoreApplication.translate("MainWindow", u"Separated Signals: s1 = ch1 / ch0, s2=ch2/ch0", None))

        self.groupBox_timing.setTitle(QCoreApplication.translate("MainWindow", u"Sync Timing", None))
        self.radioButton_sync_bunch.setText(QCoreApplication.translate("MainWindow", u"Bunch", None))
        self.radioButton_sync_time.setText(QCoreApplication.translate("MainWindow", u"Time", None))
        self.doubleSpinBox_sync_time_us.setSuffix(QCoreApplication.translate("MainWindow", u" \u03bcs", None))
        self.label_2.setText(QCoreApplication.translate("MainWindow", u"Progress:", None))
        self.pushButton_model.setText(QCoreApplication.translate("MainWindow", u"Model", None))
        self.groupBox.setTitle(QCoreApplication.translate("MainWindow", u"Time-resolved XAS", None))
        self.label_9.setText(QCoreApplication.translate("MainWindow", u"Channel", None))
        self.label_3.setText(QCoreApplication.translate("MainWindow", u"Cmap", None))
        self.comboBox_target.setItemText(0, QCoreApplication.translate("MainWindow", u"normalized", None))
        self.comboBox_target.setItemText(1, QCoreApplication.translate("MainWindow", u"normalized-GS", None))
        self.comboBox_target.setItemText(2, QCoreApplication.translate("MainWindow", u"raw", None))

        self.comboBox_channel_num.setItemText(0, QCoreApplication.translate("MainWindow", u"1", None))
        self.comboBox_channel_num.setItemText(1, QCoreApplication.translate("MainWindow", u"2", None))
        self.comboBox_channel_num.setItemText(2, QCoreApplication.translate("MainWindow", u"0", None))

        self.groupBox_data.setTitle(QCoreApplication.translate("MainWindow", u"Data", None))
        self.groupBox_vlinecut.setTitle(QCoreApplication.translate("MainWindow", u"Vertical Linecut", None))
        self.groupBox_hlinecut.setTitle(QCoreApplication.translate("MainWindow", u"Horizontal Linecut", None))
        self.groupBox_4.setTitle(QCoreApplication.translate("MainWindow", u"Zoomin", None))
        self.label_10.setText(QCoreApplication.translate("MainWindow", u"Target", None))
        self.checkBox_kinetics_errorbar.setText(QCoreApplication.translate("MainWindow", u"Errorbar", None))
        self.label.setText(QCoreApplication.translate("MainWindow", u"ROI(x-y)", None))
        self.comboBox_cmap.setItemText(0, QCoreApplication.translate("MainWindow", u"bwr", None))
        self.comboBox_cmap.setItemText(1, QCoreApplication.translate("MainWindow", u"jet", None))
        self.comboBox_cmap.setItemText(2, QCoreApplication.translate("MainWindow", u"Spectral", None))
        self.comboBox_cmap.setItemText(3, QCoreApplication.translate("MainWindow", u"coolwarm", None))
        self.comboBox_cmap.setItemText(4, QCoreApplication.translate("MainWindow", u"seismic", None))
        self.comboBox_cmap.setItemText(5, QCoreApplication.translate("MainWindow", u"viridis", None))
        self.comboBox_cmap.setItemText(6, QCoreApplication.translate("MainWindow", u"plasma", None))
        self.comboBox_cmap.setItemText(7, QCoreApplication.translate("MainWindow", u"inferno", None))
        self.comboBox_cmap.setItemText(8, QCoreApplication.translate("MainWindow", u"magma", None))
        self.comboBox_cmap.setItemText(9, QCoreApplication.translate("MainWindow", u"Greys", None))
        self.comboBox_cmap.setItemText(10, QCoreApplication.translate("MainWindow", u"Blues", None))

        self.groupBox_11.setTitle(QCoreApplication.translate("MainWindow", u"Kinetics", None))
    # retranslateUi

    def set_tool_tips(self):
        # File loading
        self.pushButton_select_rawfolder.setToolTip(u"Choose the folder containing raw scan files.")
        self.lineEdit_rawfolder.setToolTip(u"Path to the current raw data folder.")
        self.toolButton_refresh.setToolTip(u"Load (or rescan) the folder named in the box: the one remembered from the last session, or a folder with new or changed files.")
        self.treeView_fs.setToolTip(u"Browse scan files; select one or more to load (when Mouse selection is active).")

        # Sync Timing
        self.radioButton_sync_bunch.setToolTip(u"Set time-zero using a bunch index.")
        self.radioButton_sync_time.setToolTip(u"Set time-zero using an absolute time value.")
        self.spinBox_syncbunch_number.setToolTip(u"Bunch index where the laser fires — the time-zero reference for all kinetics.")
        self.doubleSpinBox_sync_time_us.setToolTip(u"Laser-fire time (time-zero reference), in μs from orbit start.")

        # File Selection
        self.radioButton_selection_by_mouse.setToolTip(u"Select scan files by clicking them in the file tree.")
        self.radioButton_selection_by_index.setToolTip(u"Select a range of scan files by index instead of clicking.")
        self.comboBox_fileindex_prefix.setToolTip(u"Filename prefix and scan type to select a series of scans from.")
        self.spinBox_fileindex_min.setToolTip(u"Lowest scan index to include for the selected prefix.")
        self.spinBox_fileindex_max.setToolTip(u"Highest scan index to include for the selected prefix.")

        # Preprocessing
        self.checkBox_outlier.setToolTip(u"Detect and replace outlier bunches in the background channel before normalization.")
        self.comboBox_channel2signal_method.setToolTip(u"How the two sample channels become the signal: one averaged signal (ch1+ch2)/2ch0, or ch1/ch0 and ch2/ch0 kept separate (no average, since the two DAQs record different kinds of signal) and overlaid on twin axes so they can be compared.")
        self.comboBox_outlier_method.setToolTip(u"Outlier detection statistic: scaled Median Absolute Deviation (1.4826 \u00d7 MAD) or Standard Deviation.")
        self.doubleSpinBox_outlier_threshold.setToolTip(u"Number of standard deviations (for MAD, \u03c3 = 1.4826 \u00d7 MAD) beyond which a bunch is flagged as an outlier.")

        # Ground State Normalization and Binning
        self.comboBox_groundstate_method.setToolTip(u"How the pre-time-zero ground state is averaged: orbital-average (whole orbits before time-zero) or bunch-average (nearby bunches).")
        self.spinBox_groundstate_number.setToolTip(u"Number of orbits (or bunches) before time-zero to average for the ground state.")
        self.spinBox_binning_linnum.setToolTip(u"Number of evenly spaced bins after time-zero.")
        self.spinBox_binning_lognum.setToolTip(u"Growth factor between consecutive bins after time-zero — bin width grows geometrically with bin index.")
        for _n in range(5):
            getattr(self, f"spinBox_numb{_n}").setToolTip(u"Bunches merged per bin in this range (-1 disables this and later levels; 0 collapses the whole range into one point).")
            getattr(self, f"spinBox_anchor{_n}").setToolTip(u"Bunch offset from time-zero marking the end of this binning range.")

        # Kinetics-Modeling ROI
        for _n in range(1, 5):
            getattr(self, f"checkBox_kinetics_roi{_n}").setToolTip(f"Enable energy ROI {_n} for kinetics extraction.")
            getattr(self, f"doubleSpinBox_kinetics_ecenter{_n}").setToolTip(f"Center energy of ROI {_n}, in keV.")
            getattr(self, f"doubleSpinBox_kinetics_edelta{_n}").setToolTip(f"Half-width (±δE) of ROI {_n}, in keV.")

        # Actions / Progress
        self.pushButton_select_savefname.setToolTip(u"Choose a folder and file formats to save the current results.")
        self.pushButton_replot.setToolTip(u"Process the selected scans with the current settings.")
        self.pushButton_model.setToolTip(u"Open the kinetic modeler on the current results.")
        self.progressBar.setToolTip(u"Progress of the current processing or save operation.")

        # Rawdata / Plot Display
        self.comboBox_target.setToolTip(u"Data to display: raw, normalized, or normalized minus ground state (normalized-GS enables the diff map, kinetics, and saving).")
        self.comboBox_channel_num.setToolTip(u"Signal shown in the 2D map and line cuts: a raw channel when Target = raw, otherwise the normalized signal (with Separated Signals: ch1/ch0, ch2/ch0 or their average).")
        self.comboBox_cmap.setToolTip(u"Colormap for the 2D image display.")
        self.spinBox_roix.setToolTip(u"Width, in pixels, of the draggable zoom ROI on the 2D image.")
        self.spinBox_roiy.setToolTip(u"Height, in pixels, of the draggable zoom ROI on the 2D image.")
        self.checkBox_kinetics_errorbar.setToolTip(u"Show error bars on the kinetics plot.")
        self.pg_hdl_img2d.setToolTip(u"2D energy-vs-time (or delay) map of the selected target data.")
        self.pg_hdl_vline.setToolTip(u"Vertical line-cut through the 2D map at the crosshair position.")
        self.pg_hdl_hline.setToolTip(u"Horizontal line-cut through the 2D map at the crosshair position.")
        self.pg_hdl_zoomin.setToolTip(u"Zoomed-in view of the region inside the ROI box.")
        self.pg_hdl_kinetics.setToolTip(u"Kinetics trace(s) averaged within the enabled energy ROIs.")
        self.pg_hdl_kinetics_err.setToolTip(u"Normalized kinetics uncertainty vs. number of scans averaged.")
    # set_tool_tips
