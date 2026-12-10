# -*- coding: utf-8 -*-
# (C) 2016 Minoru Akagi
# SPDX-License-Identifier: GPL-2.0-or-later
# begin: 2016-02-10

from qgis.PyQt.QtCore import QObject, QVariant, pyqtSignal, pyqtSlot


class WebBridge(QObject):

    # signals - Python to JS
    sendData = pyqtSignal(QVariant, bool)           # data, viaQueue

    # signals - Bridge to Python (window, web page, etc.)
    initialized = pyqtSignal()
    dataLoaded = pyqtSignal()
    dataLoadError = pyqtSignal()                    # not used yet
    sceneLoaded = pyqtSignal()
    scriptFileLoaded = pyqtSignal(int)              # scriptFileId
    requestedRenderingFinished = pyqtSignal()       # -> WebPage
    resized = pyqtSignal(int, int)                  # width, height
    statusMessage = pyqtSignal(str, int)

    tileDataRequest = pyqtSignal(str)               # url
    controlsRequested = pyqtSignal()

    def __init__(self, parent):
        super().__init__(parent)

    @pyqtSlot()
    def emitInitialized(self):
        self.initialized.emit()

    @pyqtSlot()
    def showControls(self):
        self.controlsRequested.emit()

    @pyqtSlot()
    def emitDataLoaded(self):
        self.dataLoaded.emit()

    @pyqtSlot()
    def emitDataLoadError(self):
        self.dataLoadError.emit()

    @pyqtSlot()
    def emitSceneLoaded(self):
        self.sceneLoaded.emit()

    @pyqtSlot(int)
    def emitScriptReady(self, scriptFileId):
        self.scriptFileLoaded.emit(scriptFileId)

    @pyqtSlot(str)
    def requestTileData(self, url):
        self.tileDataRequest.emit(url)

    @pyqtSlot(str, int)
    def showStatusMessage(self, message, timeout_ms=0):
        self.statusMessage.emit(message, timeout_ms)

    @pyqtSlot()
    def emitRequestedRenderingFinished(self):
        self.requestedRenderingFinished.emit()
