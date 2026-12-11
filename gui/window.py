# (C) 2016 Minoru Akagi; Styx3D contributors
# SPDX-License-Identifier: GPL-2.0-or-later
import os
from types import SimpleNamespace
from qgis.PyQt.QtCore import Qt, QDir, QEvent, QObject, QSettings, pyqtSignal, pyqtSlot
from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtWidgets import (QAction, QActionGroup, QComboBox, QDialog,
    QDialogButtonBox, QFileDialog, QMainWindow, QMessageBox, QProgressBar)
from qgis.core import QgsProject, QgsApplication
from .proppages import ScenePropertyPage, DEMPropertyPage, VectorPropertyPage
from .ui.propertiesdialog import Ui_PropertiesDialog
from .treeview import Q3DTreeView
from .webview.webbrowserproxy import Q3DWebBrowserProxy
from ..conf import PLUGIN_NAME, PLUGIN_VERSION, RUN_BLDR_IN_BKGND
from ..core.const import LayerType
from ..core.controller.controller import Q3DController
from ..core.exportsettings import Layer
from ..utils.basic import createUid
from ..utils.gui import openHelp, pluginIcon
from ..utils.js import hex_color, js_bool
from ..utils.logging import logger


class Q3DWindow(QMainWindow):
    """QGIS scene controls connected to a live browser viewer."""

    def __init__(self, qgisIface, settings, launchBrowser=True):
        # Keep the external-viewer controls as an independent top-level window,
        # as upstream does, rather than a transient child of the main QGIS window.
        super().__init__(parent=None)
        # This is an auxiliary control window; its close button hides it.
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self._shuttingDown = False
        self.setWindowTitle(PLUGIN_NAME)
        self.setWindowIcon(pluginIcon())
        self.resize(430, 600)
        self.qgisIface, self.settings = qgisIface, settings
        self._conns, self._dialogs = [], {}
        self._isDirty = False
        self.lastDir = None
        self.loadIcons()
        self.ui = SimpleNamespace(treeView=Q3DTreeView(self), statusbar=self.statusBar())
        self.ui.treeView.setHeaderHidden(True)
        self.setCentralWidget(self.ui.treeView)
        self.ui.progressBar = QProgressBar(self)
        self.ui.progressBar.hide()
        self.ui.statusbar.addPermanentWidget(self.ui.progressBar)
        self.webView = Q3DWebBrowserProxy(self)
        self.webPage = self.webView.page()
        self.initializeLayerProperties()
        self.controller = Q3DController(self, settings, self.webPage, useThread=RUN_BLDR_IN_BKGND)
        self._setupMenu()
        self.webView.setup()
        self.ui.treeView.setup(self, self.icons, settings.layers())
        canvas = qgisIface.mapCanvas()
        self._connect([
            (self.controller.statusMessage, self.showStatusMessage),
            (self.controller.progressUpdated, self.progress),
            (self.controller.taskManager.allTasksFinalized, self.hideProgress),
            (self.webPage.bridge.statusMessage, self.showStatusMessage),
            (self.webPage.bridge.controlsRequested, self.showControls),
            (self.webPage.jsErrorWarning, self.onJSErrorWarning),
            (self.webView.closed, lambda: self.showStatusMessage('Browser disconnected. Use Open viewer to reconnect.')),
            (canvas.renderComplete, self.mapCanvasRendered),
            (canvas.extentsChanged, self.setDirty),
            (QgsProject.instance().dirtySet, self.setDirty),
            (QgsProject.instance().layersAdded, lambda _: self.refreshLayers()),
            (QgsProject.instance().layersRemoved, lambda _: self.refreshLayers())
        ])
        self.restoreGeometry(QSettings().value('/Styx3D/windowGeometry', b''))
        if launchBrowser:
            self.webView.startPreview()

    def _setupMenu(self):
        # macOS otherwise moves these menus into the global application menu,
        # where they disappear when the browser becomes the active application.
        self.menuBar().setNativeMenuBar(False)
        def action(menu, label, slot, check=None):
            a = menu.addAction(label)
            if check is not None:
                a.setCheckable(True)
                a.setChecked(check)
            a.triggered.connect(slot)
            return a
        file = self.menuBar().addMenu('Viewer')
        openViewer = action(file, 'Open viewer in browser', lambda: self.webView.startPreview())
        refresh = action(file, 'Refresh scene', self.reloadPage)
        file.addSeparator()
        action(file, 'Load scene settings…', lambda: self.loadSettings())
        action(file, 'Save scene settings…', lambda: self.saveSettings())
        action(file, 'Clear scene settings', self.clearSettings)
        file.addSeparator()
        action(file, 'Export web scene (ZIP)…', self.exportWebScene)
        action(file, 'End viewer session', self.shutdown)
        scene = self.menuBar().addMenu('Scene')
        sceneSettings = action(scene, 'Scene settings…', self.showScenePropertiesDialog)
        self.ui.actionAddPlane = action(scene, 'Add flat plane', self.addPlane)
        action(scene, 'North arrow…', self.showNorthArrowDialog)
        view = self.menuBar().addMenu('View')
        action(view, 'Reset camera', self.controller.resetCameraState)
        group = QActionGroup(self)
        for name, label, checked in [('Perspective', 'Perspective', not self.settings.isOrthoCamera()),
                                      ('Orthographic', 'Orthographic', self.settings.isOrthoCamera())]:
            a = action(view, label, lambda: None, checked)
            group.addAction(a)
            setattr(self.ui, 'action' + name, a)
        group.triggered.connect(self.cameraChanged)
        view.addSeparator()
        group = QActionGroup(self)
        for name in ['Map', 'Orbit']:
            a = action(view, name + ' controls', lambda: None, self.settings.controls() == name)
            group.addAction(a)
            setattr(self.ui, 'action' + name + 'Controls', a)
        group.triggered.connect(self.controlsChanged)
        action(view, 'Navigation widget', self.navStateChanged, self.settings.isNavigationEnabled())
        helpMenu = self.menuBar().addMenu('Help')
        action(helpMenu, 'Usage guide', lambda: openHelp())
        action(helpMenu, 'Viewer controls', self.usage)
        action(helpMenu, 'About Styx3D', self.about)
        toolbar = self.addToolBar('Scene controls')
        toolbar.setObjectName('sceneControls')
        toolbar.setMovable(False)
        toolbar.addActions([openViewer, refresh, sceneSettings])

    def exportWebScene(self):
        filename, _ = QFileDialog.getSaveFileName(
            self, 'Export web scene', self.lastDir or '', 'Web scene (*.zip)')
        if not filename:
            return
        if not filename.lower().endswith('.zip'):
            filename += '.zip'
        self.lastDir = os.path.dirname(filename)
        from ..core.export.export import export_web
        try:
            settings = self.settings.clone()
            settings.setMapSettings(self.qgisIface.mapCanvas().mapSettings())
            self.setEnabled(False)
            export_web(settings, filename, self.progress)
            self.showStatusMessage('Web scene exported: ' + filename, 10000)
        except Exception as error:
            logger.exception('Web scene export failed')
            QMessageBox.warning(self, 'Export failed', str(error))
        finally:
            self.setEnabled(True)
            self.hideProgress()

    def showControls(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def initializeLayerProperties(self):
        for layer in self.settings.layers():
            if layer.visible and not layer.properties:
                layer.properties = self.getDefaultProperties(layer)

    def shutdown(self):
        """End the session even if Qt has already closed/hidden the controls."""
        if self._shuttingDown:
            return
        self._shuttingDown = True
        self.controller.close()
        self.webView.stopPreview()
        for conn in self._conns:
            self.disconnect(conn)
        self._conns.clear()
        self.controller.teardownConnections()
        try:
            self._saveWindowState()
        finally:
            self.controller.teardown()
            for dialog in self.findChildren(QDialog):
                dialog.close()
            self.ui.treeView.teardown()
            self.webView.teardown()
            self.close()
            self.deleteLater()

    def _saveWindowState(self):
        self.settings.saveSettings()
        QSettings().setValue('/Styx3D/windowGeometry', self.saveGeometry())

    def closeEvent(self, event):
        if not self._shuttingDown:
            self._saveWindowState()
            for dialog in self.findChildren(QDialog):
                dialog.close()
        super().closeEvent(event)

    def onJSErrorWarning(self, isError, message, lineNumber, sourceID):
        msg = f'{sourceID}:{lineNumber} {message}'
        (logger.error if isError else logger.warning)(msg)
        if isError:
            self.showStatusMessage('Viewer error: ' + message)

    def _connect(self, signal, slot=None):
        if isinstance(signal, (list, tuple)):
            for sig, slo in signal:
                self._conns.append(sig.connect(slo))
        else:
            self._conns.append(signal.connect(slot))


    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.controller.abort()
        QMainWindow.keyPressEvent(self, event)


    def loadIcons(self):
        self.icons = {
            LayerType.DEM: QgsApplication.getThemeIcon("mIconRaster.svg"),
            LayerType.POINT: QgsApplication.getThemeIcon("mIconPointLayer.svg"),
            LayerType.LINESTRING: QgsApplication.getThemeIcon("mIconLineLayer.svg"),
            LayerType.POLYGON: QgsApplication.getThemeIcon("mIconPolygonLayer.svg")
            # LayerType.POINTCLOUD: QgsApplication.getThemeIcon("mIconPointCloudLayer.svg")
        }


    def runScript(self, string, message="", sourceID="Q3DWindow.py", callback=None, wait=False):
        return self.webPage.runScript(string, message, sourceID, callback, wait)


    def showStatusMessage(self, msg, timeout_ms=0):
        self.ui.statusbar.showMessage(msg, timeout_ms)


    @pyqtSlot(int, int, str)
    def progress(self, current=0, total=100, msg=""):
        self.ui.progressBar.show()
        self.ui.progressBar.setValue(int(current / total * 100))
        if msg:
            self.ui.progressBar.setFormat(msg)


    @pyqtSlot()
    def hideProgress(self):
        self.ui.progressBar.hide()
        self.ui.progressBar.setFormat("")


    @pyqtSlot()
    def mapCanvasRendered(self):
        if self._isDirty:
            self.settings.setMapSettings(self.qgisIface.mapCanvas().mapSettings())
            self.controller.taskManager.addBuildSceneTask()
            self._isDirty = False


    @pyqtSlot()
    def setDirty(self):
        self._isDirty = True


    def _getManagedDialog(self, key):
        return self._dialogs.get(key)


    def _clearManagedDialog(self, key):
        self._dialogs[key] = None


    def _setManagedDialog(self, key, dialog):
        self._dialogs[key] = dialog
        dialog.destroyed.connect(lambda _=None: self._clearManagedDialog(key))


    def _focusManagedDialog(self, key, beforeShow=None):
        dialog = self._getManagedDialog(key)
        if dialog is None:
            return None

        try:
            if beforeShow:
                beforeShow(dialog)

            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
            return dialog

        except RuntimeError:
            self._clearManagedDialog(key)
            return None


    def showLayerPropertiesDialog(self, layer, tab=0):
        def setTab(dlg):
            if hasattr(dlg.page, "tabWidget"):
                dlg.page.tabWidget.setCurrentIndex(tab)

        dialog = self._focusManagedDialog(layer.layerId, beforeShow=setTab)
        if dialog:
            return dialog

        dialog = PropertiesDialog(self, self.settings, self.qgisIface)
        dialog.propertiesAccepted.connect(self.updateLayerProperties)
        self._setManagedDialog(layer.layerId, dialog)

        dialog.showLayerProperties(layer, tab)
        return dialog


    def updateLayerProperties(self, layer):
        orig_layer = self.settings.getLayer(layer.layerId).clone()

        self.settings.setLayer(layer)

        item = self.ui.treeView.itemFromLayerId(layer.layerId)
        if not item:
            logger.warning(f"Tree item for layer '{layer.layerId}' not found.")
            return

        if layer.name != orig_layer.name:
            item.setText(layer.name)

        if layer.properties != orig_layer.properties:
            layer.visible = orig_layer.visible      # respect current visible state

            self.controller.taskManager.addBuildLayerTask(layer)

            if layer.properties.get("materials") != orig_layer.properties.get("materials") or layer.properties.get("mtlId") != orig_layer.properties.get("mtlId"):
                self.ui.treeView.updateLayerMaterials(item, layer)


    def getDefaultProperties(self, layer):
        dialog = PropertiesDialog(self, self.settings, self.qgisIface)
        dialog.setLayer(layer)
        properties = dialog.page.properties()
        dialog.close()
        return properties


    def loadSettings(self, filename=None):
        # open file dialog if filename is not specified
        if not filename:
            directory = self.lastDir or QgsProject.instance().homePath() or QDir.homePath()
            filterString = "Scene settings (*.gdvsettings *.qto3settings);;All files (*.*)"
            filename, _ = QFileDialog.getOpenFileName(self, "Load Scene Settings", directory, filterString)
            if not filename:
                return

        self.lastDir = os.path.dirname(filename)

        self.ui.treeView.uncheckAll()       # hide all 3D objects from the scene
        self.ui.treeView.clearLayers()

        self.settings.initialize(mapSettings=self.qgisIface.mapCanvas().mapSettings(),
                                 isPreview=True,
                                 requiresJsonSerializable=True)
        self.settings.loadSettingsFromFile(filename)
        self.initializeLayerProperties()

        self.ui.treeView.addLayers(self.settings.layers())

        self.controller.taskManager.addReloadPageTask()


    def saveSettings(self, filename=None):
        # open file dialog if filename is not specified
        if not filename:
            directory = self.lastDir or QgsProject.instance().homePath() or QDir.homePath()
            filename, _ = QFileDialog.getSaveFileName(self, "Save Scene Settings", directory, "Settings files (*.gdvsettings)")
            if not filename:
                return

            # append .gdvsettings extension if filename doesn't have
            if os.path.splitext(filename)[1].lower() != ".gdvsettings":
                filename += ".gdvsettings"

        self.settings.saveSettings(filename)

        self.lastDir = os.path.dirname(filename)


    def clearSettings(self):
        if QMessageBox.question(self, PLUGIN_NAME, "Are you sure you want to clear scene settings?") != QMessageBox.StandardButton.Yes:
            return

        self.ui.treeView.uncheckAll()       # hide all 3D objects from the scene
        self.ui.treeView.clearLayers()
        self.ui.actionPerspective.setChecked(True)
        self.ui.actionMapControls.setChecked(True)

        self.settings.initialize(mapSettings=self.qgisIface.mapCanvas().mapSettings(),
                                 isPreview=True,
                                 requiresJsonSerializable=True)
        self.settings.updateLayers()
        self.initializeLayerProperties()

        self.ui.treeView.addLayers(self.settings.layers())

        self.controller.taskManager.addReloadPageTask()


    def showScenePropertiesDialog(self):
        dialog = self._focusManagedDialog("sceneProperties")
        if dialog:
            return dialog

        dialog = PropertiesDialog(self, self.settings, self.qgisIface)
        dialog.propertiesAccepted.connect(self.updateSceneProperties)
        self._setManagedDialog("sceneProperties", dialog)
        dialog.showSceneProperties()
        return dialog


    def updateSceneProperties(self, properties):
        sp = self.settings.sceneProperties()
        if sp == properties:
            return

        w = "radioButton_PtLight"
        isPoint = properties.get(w, False)
        if sp.get(w, False) != isPoint:
            if isPoint:
                sp[w] = isPoint
            else:
                sp.pop(w, 0)

            if sp == properties:
                self.runScript("changeLight('{}')".format("point" if isPoint else "directional"))
                return

        w = "groupBox_Fog"
        reload = bool(sp.get(w) != properties.get(w))

        self.settings.setSceneProperties(properties)
        if reload:
            self.controller.taskManager.addReloadPageTask()
        else:
            self.controller.taskManager.addBuildSceneTask()


    def addPlane(self):
        layerId = "fp:" + createUid()
        layer = Layer(layerId, "Flat Plane", LayerType.DEM)
        layer.properties = self.getDefaultProperties(layer)

        self.settings.addLayer(layer)
        self.controller.taskManager.addBuildLayerTask(layer)

        item = self.ui.treeView.addLayer(layer)
        self.ui.treeView.updateLayerMaterials(item, layer)


    def refreshLayers(self):
        self.controller.abort()
        self.settings.updateLayers()
        self.initializeLayerProperties()
        self.ui.treeView.clearLayers()
        self.ui.treeView.addLayers(self.settings.layers())
        self.reloadPage()

    def reloadPage(self):
        self.settings.setMapSettings(self.qgisIface.mapCanvas().mapSettings())
        self.controller.abort()
        self.controller.taskManager.addReloadPageTask(force_reload=True)


    def cameraChanged(self, action):
        is_ortho = bool(action == self.ui.actionOrthographic)

        self.settings.setCamera(is_ortho)
        self.runScript(f"switchCamera({js_bool(is_ortho)})")


    def controlsChanged(self, action):
        if action == self.ui.actionOrbitControls:
            name = "Orbit"
        else:
            name = "Map"
        self.settings.setControls(name)

        self.controller.taskManager.addReloadPageTask()


    def navStateChanged(self, enabled):
        self.settings.setNavigationEnabled(enabled)
        self.runScript(f"setNavigationEnabled({js_bool(enabled)})")


    def showNorthArrowDialog(self):
        dialog = self._focusManagedDialog("northArrow")
        if dialog:
            return dialog

        dialog = NorthArrowDialog(self, self.settings.widgetProperties("NorthArrow"))
        dialog.propertiesAccepted.connect(lambda p: self.updateWidgetProperties("NorthArrow", p))
        self._setManagedDialog("northArrow", dialog)
        dialog.show()
        dialog.exec()
        return dialog


    def updateWidgetProperties(self, name, properties):
        self.settings.setWidgetProperties(name, properties)
        self.controller.updateWidget(name, properties)


    def usage(self):
        self.runScript("gui.showHelp()")


    def about(self):
        QMessageBox.information(self, PLUGIN_NAME, "Plugin version: {0}".format(PLUGIN_VERSION))


class PropertiesDialog(QDialog):

    propertiesAccepted = pyqtSignal(object)     # dict if scene else Layer

    def __init__(self, parent, settings, qgisIface):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        self.settings = settings
        self.qgisIface = qgisIface
        self.wnd = parent

        self.wheelFilter = WheelEventFilter()

        self.ui = Ui_PropertiesDialog()
        self.ui.setupUi(self)
        self.ui.buttonBox.clicked.connect(self.buttonClicked)

        # restore dialog geometry
        settings = QSettings()
        self.restoreGeometry(settings.value("/Styx3D/propdlg/geometry", b""))

    def teardown(self):
        self.wnd = None

    def closeEvent(self, event):
        settings = QSettings()
        settings.setValue("/Styx3D/propdlg/geometry", self.saveGeometry())

        self.teardown()

        QDialog.closeEvent(self, event)

    def setLayer(self, layer):
        self.layer = layer.clone()      # create a copy of Layer object
        if self.layer.type == LayerType.DEM:
            self.page = DEMPropertyPage(self, self.layer, self.settings, self.qgisIface.mapCanvas().mapSettings())

        else:
            self.page = VectorPropertyPage(self, self.layer, self.settings)

        self.ui.verticalLayout.insertWidget(0, self.page)

        # disable wheel event for ComboBox widgets
        for w in self.page.findChildren(QComboBox):
            w.installEventFilter(self.wheelFilter)

    def buttonClicked(self, button):
        role = self.ui.buttonBox.buttonRole(button)
        match role:
            case QDialogButtonBox.ButtonRole.AcceptRole | QDialogButtonBox.ButtonRole.ApplyRole:
                if isinstance(self.page, ScenePropertyPage):
                    self.propertiesAccepted.emit(self.page.properties())

                else:
                    nw = self.page.lineEdit_Name
                    self.layer.name = nw.text().strip() or nw.placeholderText()
                    self.layer.properties = self.page.properties()
                    self.propertiesAccepted.emit(self.layer)

                    if role == QDialogButtonBox.ButtonRole.ApplyRole:
                        self.setLayerDialogTitle(self.layer)

            case QDialogButtonBox.ButtonRole.HelpRole:
                pageName = type(self.page).__name__.replace("PropertyPage", "").lower()
                tab = self.page.tabWidget.currentIndex() if hasattr(self.page, "tabWidget") else ""
                openHelp(f"dlg={pageName}&tab={tab}")

    def showLayerProperties(self, layer, tab=0):
        self.setLayerDialogTitle(layer)
        self.setLayer(layer)
        if tab and hasattr(self.page, "tabWidget"):
            self.page.tabWidget.setCurrentIndex(tab)

        self.show()

    def setLayerDialogTitle(self, layer):
        if layer.mapLayer:
            name = layer.mapLayer.name()
            if name != layer.name:
                name = f"{layer.name} ({name})"
        else:
            name = layer.name

        self.setWindowTitle("{} - Layer Properties".format(name))

    def showSceneProperties(self):
        self.setWindowTitle("Scene Settings")
        self.page = ScenePropertyPage(self, self.settings.sceneProperties(), self.qgisIface.mapCanvas())
        self.ui.verticalLayout.insertWidget(0, self.page)
        self.show()


class WheelEventFilter(QObject):

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Wheel:
            return True
        return QObject.eventFilter(self, obj, event)


class NorthArrowDialog(QDialog):

    propertiesAccepted = pyqtSignal(dict)

    def __init__(self, parent, properties):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        from .ui.northarrowdialog import Ui_NorthArrowDialog
        self.ui = Ui_NorthArrowDialog()
        self.ui.setupUi(self)
        self.ui.buttonBox.clicked.connect(self.buttonClicked)

        self.ui.groupBox.setChecked(properties.get("visible", False))
        self.ui.colorButton.setColor(QColor(hex_color(properties.get("color", "#666666"), prefix="#")))

    def buttonClicked(self, button):
        role = self.ui.buttonBox.buttonRole(button)
        match role:
            case QDialogButtonBox.ButtonRole.AcceptRole | QDialogButtonBox.ButtonRole.ApplyRole:
                self.propertiesAccepted.emit({
                    "visible": self.ui.groupBox.isChecked(),
                    "color": hex_color(self.ui.colorButton.color().name(), prefix="0x")
                })

            case QDialogButtonBox.ButtonRole.HelpRole:
                openHelp("dlg=northarrow")
