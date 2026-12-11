import json
from pathlib import Path
import re
import unittest
import zipfile
from unittest.mock import patch
from live_fixture import Fixture, QgsApplication, QgsProject
from Styx3D.core.build.builder import ThreeJSBuilder
from Styx3D.core.exportsettings import ExportSettings

app = QgsApplication([], False)
app.initQgis()


class LiveViewerTest(unittest.TestCase):
    def setUp(self): self.fixture = Fixture()
    def tearDown(self): self.fixture.close()

    def test_build_geological_scene(self):
        f = self.fixture
        builder = ThreeJSBuilder(None)
        scene = builder.buildScene(f.settings)
        self.assertEqual(scene['type'], 'scene')
        data, failures = [], []
        builder.dataReady.connect(data.append)
        builder.taskFailed.connect(lambda name, error: failures.append((name, error)))
        for layer in f.settings.layers(export_only=True):
            builder.buildLayerSlot(layer, None, f.settings)
        self.assertEqual(failures, [])
        json.dumps(data)  # every message must cross the JSON/WebSocket boundary
        section_id = f.settings.getLayer(f.section.id()).jsLayerId
        section = next(d for d in data if d['type'] == 'layer' and d['id'] == section_id)
        self.assertTrue(section['data']['materials'] if 'data' in section else section['body']['materials'])
        blocks = [d for d in data if d['type'] == 'block' and d['layer'] == section_id]
        geometry = blocks[0]['features'][0]['geom']
        self.assertTrue(geometry['autoUV'])
        self.assertEqual(len(geometry['indices']), 6)
        self.assertTrue(any(d['type'] == 'layer' and d['properties']['type'] == 'dem' for d in data))

    def test_project_settings_round_trip_without_sidecars(self):
        from qgis.PyQt.QtXml import QDomDocument
        f = self.fixture
        project = QgsProject.instance()
        path = f.path / 'project.qgz'
        project.setFileName(str(path))
        f.settings.setControls('Orbit')
        f.settings.setCamera(True)
        f.settings.setWidgetProperties('NorthArrow', {'visible': True, 'color': 0xabcdef})
        f.settings.setSceneProperties({'lineEdit_zFactor': '2.5'})
        f.settings.getLayer(f.quakes.id()).visible = False
        f.settings.setCameraPose({'x': 1, 'y': 2, 'z': 3}, {'x': 4, 'y': 5, 'z': 6})
        expected = f.settings.getLayer(f.section.id()).toDict()
        section_id, quake_id = f.section.id(), f.quakes.id()
        self.assertTrue(f.settings.saveToProject())
        self.assertTrue(project.isDirty())
        self.assertTrue(project.write())
        self.assertFalse(project.isDirty())
        self.assertTrue(f.settings.saveToProject())
        self.assertFalse(project.isDirty(), 'Unchanged settings must not dirty the project')
        with zipfile.ZipFile(path) as archive:
            document = QDomDocument()
            document.setContent(archive.read('project.qgs').decode())
            payload = document.elementsByTagName('Styx3D').at(0).toElement()
            data = json.loads(payload.firstChildElement('settings').text())
            self.assertEqual(data['Format'], 'Styx3D')
            self.assertEqual(data['SchemaVersion'], 1)
            self.assertIn(expected, data['LAYERS'])
        self.assertEqual(sorted(p.name for p in f.path.glob('project*')), ['project.qgz'])
        f.window.shutdown()
        self.assertTrue(project.read(str(path)))
        saved = ExportSettings()
        self.assertTrue(saved.loadFromProject())
        self.assertEqual(saved.getLayer(section_id).toDict(), expected)
        self.assertFalse(saved.getLayer(quake_id).visible)
        self.assertTrue(saved.isOrthoCamera())
        self.assertEqual(saved.controls(), 'Orbit')
        self.assertEqual(saved.sceneProperties()['lineEdit_zFactor'], '2.5')
        self.assertEqual(saved.widgetProperties('NorthArrow')['color'], 0xabcdef)
        self.assertEqual(saved.get('POSE'), f.settings.get('POSE'))

    def test_project_save_captures_live_settings_and_save_as(self):
        from Styx3D import classFactory
        from Styx3D.gui.webview.webbrowserproxy import Q3DWebBrowserProxy
        from qgis.PyQt.QtCore import QCoreApplication, QEvent
        f = self.fixture
        f.window.shutdown()
        plugin = classFactory(f.iface)
        plugin.initGui()
        project = QgsProject.instance()
        try:
            with patch.object(Q3DWebBrowserProxy, 'startPreview'):
                plugin.openViewer()
                settings = plugin.settings
                # Settings are read live at save time, including changes made
                # while the browser and control window remain open.
                settings.setControls('Orbit')
                first = f.path / 'first.qgz'
                self.assertTrue(project.write(str(first)))
                self.assertEqual(json.loads(project.readEntry('Styx3D', 'settings')[0])['CTRL']['name'], 'Orbit')
                self.assertFalse(project.isDirty())
                second = f.path / 'second.qgz'
                self.assertTrue(project.write(str(second)))
                plugin.window.shutdown()
                plugin.openViewer()
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                self.assertIsNotNone(plugin.window, 'Deleting the old window must not clear its replacement')
                self.assertIs(plugin.settings, settings, 'Save As must preserve the current scene')
                self.assertEqual(plugin.settings.controls(), 'Orbit')
                # End the viewer, then save again: settings still belong to the project.
                plugin.window.shutdown()
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                self.assertTrue(project.write())
                project.clear()
                self.assertIsNone(plugin.settings)
                self.assertFalse(project.readEntry('Styx3D', 'settings')[1])
                plugin.openViewer()
                self.assertIsNot(plugin.settings, settings)
                self.assertNotEqual(plugin.settings.get('CTRL'), {'name': 'Orbit'})
                self.assertTrue(project.read(str(second)))
                self.assertIsNone(plugin.settings)
                plugin.openViewer()
                self.assertEqual(plugin.settings.controls(), 'Orbit')
                self.assertEqual(sorted(p.suffix for p in f.path.glob('first*')), ['.qgz'])
        finally:
            plugin.unload()

    def test_scene_edits_dirty_project_and_file_menus_are_removed(self):
        f = self.fixture
        project = QgsProject.instance()
        project.setDirty(False)
        f.window.navStateChanged(False)
        self.assertTrue(project.isDirty())
        self.assertFalse(json.loads(project.readEntry('Styx3D', 'settings')[0])['WIDGETS']['Navi']['enabled'])
        from qgis.PyQt.QtWidgets import QAction
        labels = [a.text() for a in f.window.findChildren(QAction)]
        self.assertFalse(any('Load scene settings' in label or 'Save scene settings' in label for label in labels))

    def test_missing_or_invalid_embedded_settings_use_defaults(self):
        settings = ExportSettings()
        self.assertFalse(settings.loadFromProject())
        self.assertTrue(settings.layers())
        for text in ('{bad json', '[]', '{"Format":"Other","SchemaVersion":1}',
                     '{"Format":"Styx3D","SchemaVersion":999}',
                     '{"Format":"Styx3D","SchemaVersion":1,"LAYERS":[{}]}'):
            with self.subTest(text=text):
                QgsProject.instance().writeEntry('Styx3D', 'settings', text)
                self.assertFalse(settings.loadFromProject())
                self.assertTrue(settings.layers())
                self.assertIsNone(settings.get('CTRL'))

    def test_polygon_without_readable_texture_uses_qgis_fill(self):
        from qgis.core import QgsFillSymbol
        f = self.fixture
        f.section.renderer().setSymbol(QgsFillSymbol.createSimple({'color': '#82b76c'}))
        f.section.setOpacity(0.6)
        layer = f.settings.getLayer(f.section.id())
        not_image = f.path / 'not-an-image.png'
        not_image.write_text('This is not an image')
        paths = ['', '   ', str(f.path / 'missing.png'), str(f.path), str(not_image)]
        for path in paths:
            with self.subTest(path=path):
                layer.properties['mtlWidget0']['editText'] = repr(path)
                builder = ThreeJSBuilder(None)
                builder.buildScene(f.settings)
                data, failures = [], []
                builder.dataReady.connect(data.append)
                builder.taskFailed.connect(lambda name, error: failures.append((name, error)))
                builder.buildLayerSlot(layer, None, f.settings)
                self.assertEqual(failures, [])
                exported = next(d for d in data if d['type'] == 'layer')
                material = exported['body']['materials'][0]
                self.assertEqual(material['c'], 0x82b76c)
                self.assertAlmostEqual(material['o'], 0.6)
                self.assertNotIn('image', material)
                block = next(d for d in data if d['type'] == 'block')
                self.assertNotIn('autoUV', block['features'][0]['geom'])

    def test_browser_exports_without_removed_backends(self):
        f = self.fixture
        from qgis.PyQt.QtWidgets import QAction
        labels = [a.text().lower() for a in f.window.findChildren(QAction)]
        self.assertFalse(any('animation' in x for x in labels))
        self.assertTrue(any('export web scene' in x for x in labels))
        self.assertGreater(f.window.webView.socketServer.port(), 0)
        self.assertFalse(any('QtWebEngine' in name for name in __import__('sys').modules))

    def test_web_export_terrain_modes_and_failure_preserves_destination(self):
        from Styx3D.core.export.export import export_web
        f = self.fixture
        destination = f.path / 'scene.zip'
        original = f.settings.clone()
        for mode in ('simple', 'tiles', 'pyramid'):
            settings = f.settings.clone()
            terrain = settings.getLayer(f.terrain.id())
            terrain.properties['radioButton_Pyramid'] = mode == 'pyramid'
            terrain.properties['radioButton_Tiles'] = mode == 'tiles'
            with self.subTest(mode=mode):
                export_web(settings, str(destination))
                self.assertTrue(settings.isPreview)
                with zipfile.ZipFile(destination) as archive:
                    self.assertIsNone(archive.testzip())
                    data = json.loads(archive.read('data/scene.json'))
                    dem = next(layer for layer in data['layers'] if layer['properties']['type'] == 'dem')
                    self.assertTrue(dem['body']['contents'])
                    self.assertTrue(any(name.endswith('.bin') for name in archive.namelist()))
                    self.assertIn('js/dist/standalone.js', archive.namelist())
                    self.assertIn('styx3d_icon_128.png', archive.namelist())
                    self.assertNotIn('js/dist/GeolDataViewer.js', archive.namelist())
        self.assertEqual(f.settings.getLayer(f.terrain.id()).properties,
                         original.getLayer(f.terrain.id()).properties)
        previous = destination.read_bytes()
        with patch.object(ThreeJSBuilder, 'buildScene', side_effect=RuntimeError('failed')):
            with self.assertRaises(RuntimeError):
                export_web(f.settings, str(destination))
        self.assertEqual(destination.read_bytes(), previous)

    def test_fresh_scene_uses_qgis_layer_visibility_and_defaults(self):
        f = self.fixture
        visible = f.settings.layers(export_only=True)
        self.assertEqual({layer.layerId for layer in visible},
                         {f.section.id(), f.quakes.id(), f.terrain.id()})
        self.assertTrue(all(layer.properties for layer in visible))
        self.assertFalse(f.window.menuBar().isNativeMenuBar())

        QgsProject.instance().layerTreeRoot().findLayer(f.quakes.id()).setItemVisibilityChecked(False)
        fresh = ExportSettings()
        fresh.updateLayers()
        self.assertTrue(fresh.getLayer(f.section.id()).visible)
        self.assertFalse(fresh.getLayer(f.quakes.id()).visible)

    def test_closing_controls_keeps_the_session_alive(self):
        from qgis.PyQt.QtCore import QCoreApplication, QEvent
        f = self.fixture
        server = f.window.webView.socketServer
        f.window.showControls()
        f.window.close()
        visible = f.window.isVisible()
        listening = server.server.isListening()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertFalse(visible)
        self.assertTrue(listening, 'Closing controls must not disconnect the browser')
        self.assertTrue(f.window.controller.enabled)
        self.assertTrue(f.window.controller.thread.isRunning())
        f.window.showControls()
        self.assertTrue(f.window.isVisible())

    def test_end_session_releases_the_server_and_worker(self):
        from qgis.PyQt.QtWidgets import QAction
        f = self.fixture
        server = f.window.webView.socketServer
        worker = f.window.controller.thread
        end = next(a for a in f.window.findChildren(QAction) if a.text() == 'End viewer session')
        end.trigger()
        self.assertFalse(server.server.isListening())
        self.assertFalse(worker.isRunning())
        f.window.shutdown()  # Repeated cleanup is harmless before deferred deletion.

    def test_local_usage_guide_and_property_help(self):
        from qgis.PyQt.QtWidgets import QAction
        from Styx3D.utils.gui import openHelp
        action = next(a for a in self.fixture.window.findChildren(QAction) if a.text() == 'Usage guide')
        with patch('Styx3D.utils.gui.openUrl', return_value=True) as opened:
            action.trigger()
            url = opened.call_args[0][0]
            self.assertTrue(url.isLocalFile())
            guide = Path(url.toLocalFile())
            self.assertTrue(guide.is_file())
            ids = set(re.findall(r'id="([^"]+)"', guide.read_text(encoding='utf-8')))
            for dialog in ('scene', 'dem', 'vector', 'northarrow'):
                openHelp(f'dlg={dialog}&tab=1')
                target = opened.call_args[0][0]
                self.assertEqual(target.toLocalFile(), str(guide))
                self.assertIn(target.fragment(), ids)

    def test_plugin_entry_point_and_unload(self):
        from unittest.mock import patch
        from Styx3D import classFactory
        from Styx3D.gui.webview.webbrowserproxy import Q3DWebBrowserProxy
        plugin = classFactory(self.fixture.iface)
        plugin.initGui()
        self.assertEqual(len(self.fixture.iface.actions), 1)
        self.assertFalse(plugin.action.icon().pixmap(24, 24).isNull())
        with patch.object(Q3DWebBrowserProxy, 'startPreview') as opened:
            plugin.openViewer()
            opened.assert_called_once()
            self.assertTrue(plugin.window.isVisible())
            self.assertTrue(plugin.settings.getLayer(self.fixture.section.id()).visible)
            self.assertTrue(plugin.settings.getLayer(self.fixture.section.id()).properties)
            server = plugin.window.webView.socketServer
            self.assertNotEqual(server.port(), self.fixture.window.webView.socketServer.port())
            plugin.window.close()
            self.assertFalse(plugin.window.isVisible())
            self.assertTrue(server.server.isListening())
            plugin.unload()
            self.assertFalse(server.server.isListening())
        self.assertEqual(self.fixture.iface.actions, [])


if __name__ == '__main__':
    result = unittest.main(exit=False)
    app.exitQgis()
    raise SystemExit(not result.result.wasSuccessful())
