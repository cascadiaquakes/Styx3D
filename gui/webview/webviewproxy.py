# (C) 2026 Minoru Akagi
# SPDX-License-Identifier: GPL-2.0-or-later
from qgis.PyQt.QtCore import QObject, QUrl, pyqtSignal
from .utils import logger
from .webbridge import WebBridge
from .webviewcommon import Q3DWebPageCommon
from ..ipc.ipc_const import Command, Event, Request


class SendQueueProxy:

    def __init__(self, bridge):
        pass

    def setSocketServer(self, server):
        self.socketServer = server

    def append(self, data):
        self.socketServer.sendCommand(Command.LOAD_DATA, params={
            "data": data,
            "viaQueue": True
        })

    def removeLayer(self, jsLayerId):
        self.socketServer.sendCommand(Command.REMOVE_LAYER_DATA, params={"jsLayerId": jsLayerId})

    def clear(self):
        self.socketServer.sendCommand(Command.CLEAR_QUEUE)

    def dataLoaded(self):
        pass

    def __len__(self):
        return 0


class Q3DWebPageProxy(Q3DWebPageCommon, QObject):

    BridgeClass = WebBridge
    SendQueueClass = SendQueueProxy

    # Browser page lifecycle signals
    loadStarted = pyqtSignal()
    loadFinished = pyqtSignal(bool)

    def __init__(self, parent=None):
        QObject.__init__(self, parent)
        Q3DWebPageCommon.__init__(self, parent)

        self._url = QUrl()

    def setSocketServer(self, server):
        self.socketServer = server
        self.socketServer.eventReceived.connect(self.eventReceived)

        self.sendQueue.setSocketServer(server)

    def eventReceived(self, method, params, payload):
        match method:
            case Event.METHOD_INVOKED:
                name = params.get("name")
                allowed = {"emitInitialized", "emitDataLoaded", "emitDataLoadError",
                           "emitSceneLoaded", "emitScriptReady", "requestTileData",
                           "showStatusMessage", "emitRequestedRenderingFinished", "showControls"}
                if name in allowed:
                    getattr(self.bridge, name)(*params.get("args", []))

            case Event.PAGE_LOAD_STARTED:
                self.loadStarted.emit()

            case Event.PAGE_LOADED:
                self.loadFinished.emit(params.get("ok", False))

            case Event.JS_ERROR_WARNING:
                self.jsErrorWarning.emit(params.get("isError", False), params.get("message", ""), params.get("lineNumber", -1), params.get("sourceID", ""))

    def reload(self):
        self.showStatusMessage("Initializing preview in the browser...")
        Q3DWebPageCommon.reload(self)
        self.socketServer.sendCommand(Command.RELOAD)

    def url(self):
        return self._url

    def setUrl(self, url):
        self._url = url

    def runJavaScript(self, string, callback=None):
        if callback:
            def _callback(msg):
                callback(msg.get("params", {}).get("result"))
        else:
            _callback = None

        self.socketServer.sendRequest(Request.RUN_SCRIPT, params={"script": string}, callback=_callback)

    def sendData(self, data, viaQueue=False):
        logger.debug("Sending {} data to web page...".format(data.get("type")))

        self.socketServer.sendCommand(Command.LOAD_DATA, params={
            "data": data,
            "viaQueue": viaQueue
        })
