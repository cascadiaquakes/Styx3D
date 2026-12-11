# Derived from Qgis2threejs by Minoru Akagi
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from qgis.PyQt.QtWidgets import QAction
from qgis.core import QgsProject
from .utils.logging import configureLoggers
configureLoggers()
from .conf import PLUGIN_NAME
from .core.exportsettings import ExportSettings
from .gui.window import Q3DWindow
from .utils.gui import pluginIcon
from .utils.qgis import settingsFilePath


class Styx3D:
    def __init__(self, iface):
        self.iface = iface
        self.window = None
        self.settings = None
        self.projectPath = None

    def initGui(self):
        self.action = QAction(pluginIcon(), PLUGIN_NAME, self.iface.mainWindow())
        self.action.setObjectName('Styx3D')
        self.action.triggered.connect(self.openViewer)
        self.iface.addWebToolBarIcon(self.action)
        self.iface.addPluginToWebMenu(PLUGIN_NAME, self.action)
        QgsProject.instance().cleared.connect(self.projectCleared)

    def unload(self):
        QgsProject.instance().cleared.disconnect(self.projectCleared)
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
        path = QgsProject.instance().fileName()
        if self.settings is None or path != self.projectPath:
            self.settings = ExportSettings()
            filename = settingsFilePath()
            if filename and os.path.exists(filename):
                self.settings.loadSettingsFromFile(filename)
        self.settings.isPreview = True
        self.settings.requiresJsonSerializable = True
        self.settings.setMapSettings(self.iface.mapCanvas().mapSettings())
        self.settings.updateLayers()
        self.projectPath = path
        self.window = Q3DWindow(self.iface, self.settings, launchBrowser=False)
        self.window.destroyed.connect(self.windowDestroyed)
        self.window.showControls()
        self.window.webView.startPreview()

    def windowDestroyed(self, _=None):
        self.window = None

    def projectCleared(self):
        if self.window:
            self.window.shutdown()
        self.settings = None
        self.projectPath = None
