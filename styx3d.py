# Derived from Qgis2threejs by Minoru Akagi
# SPDX-License-Identifier: GPL-2.0-or-later
from qgis.PyQt.QtWidgets import QAction
from qgis.core import QgsProject
from .utils.logging import configureLoggers
configureLoggers()
from .conf import PLUGIN_NAME
from .core.exportsettings import ExportSettings
from .gui.window import Q3DWindow
from .utils.gui import pluginIcon


class Styx3D:
    def __init__(self, iface):
        self.iface = iface
        self.window = None
        self.settings = None

    def initGui(self):
        self.action = QAction(pluginIcon(), PLUGIN_NAME, self.iface.mainWindow())
        self.action.setObjectName('Styx3D')
        self.action.triggered.connect(self.openViewer)
        self.iface.addWebToolBarIcon(self.action)
        self.iface.addPluginToWebMenu(PLUGIN_NAME, self.action)
        QgsProject.instance().cleared.connect(self.projectCleared)
        QgsProject.instance().writeProject.connect(self.saveProjectSettings)

    def unload(self):
        QgsProject.instance().cleared.disconnect(self.projectCleared)
        QgsProject.instance().writeProject.disconnect(self.saveProjectSettings)
        self.saveProjectSettings()
        if self.window:
            self.window.shutdown()
        self.iface.removeWebToolBarIcon(self.action)
        self.iface.removePluginWebMenu(PLUGIN_NAME, self.action)
        self.action.deleteLater()

    def openViewer(self):
        if self.window:
            self.window.showControls()
            if self.window.webView.socketServer.sock is None:
                self.window.webView.startPreview()
            return
        if self.settings is None:
            self.settings = ExportSettings()
            self.settings.loadFromProject()
        self.settings.isPreview = True
        self.settings.requiresJsonSerializable = True
        self.settings.setMapSettings(self.iface.mapCanvas().mapSettings())
        self.settings.updateLayers()
        self.window = Q3DWindow(self.iface, self.settings, launchBrowser=False)
        window = self.window
        window.sessionEnded.connect(lambda: self.windowDestroyed(window))
        window.destroyed.connect(lambda _=None: self.windowDestroyed(window))
        self.window.showControls()
        self.window.webView.startPreview()

    def windowDestroyed(self, window):
        if self.window is window:
            self.window = None

    def saveProjectSettings(self, _document=None):
        if self.settings is not None:
            self.settings.saveToProject()

    def projectCleared(self):
        if self.window:
            self.window.shutdown()
        self.settings = None
