"""Runs the real QGIS controller for Playwright (never opens a desktop browser)."""
import json
import sys
import signal
from pathlib import Path
from live_fixture import Fixture, QgsApplication
from qgis.PyQt.QtCore import QTimer
from qgis.PyQt.QtCore import Qt

app = QgsApplication([], False)
app.initQgis()
fixture = Fixture()
fixture.add_map_raster()
# A wider scene must not stretch the smaller GeoTIFF terrain to its edges.
from qgis.core import QgsRectangle
fixture.iface.canvas.setExtent(QgsRectangle(499930, 5999930, 500170, 6000170))
fixture.settings.setMapSettings(fixture.iface.canvas.mapSettings())
from Styx3D.core.export.export import export_web
import zipfile
export_path = Path(sys.argv[1]).parent / 'web-export'
export_path.mkdir()
archive_path = export_path.parent / 'scene.zip'
export_web(fixture.settings, str(archive_path))
with zipfile.ZipFile(archive_path) as archive:
    assert archive.testzip() is None
    archive.extractall(export_path)
fixture.window.webPage.bridge.controlsRequested.connect(lambda: Path(sys.argv[1]).with_suffix('.controls').write_text(
    json.dumps({'visible': fixture.window.isVisible()})))
Path(sys.argv[1]).write_text(json.dumps({'url': fixture.window.webView.socketServer.url('/preview.html')}))
# Hard deadline prevents an orphaned CI job if the browser test crashes.
QTimer.singleShot(90000, app.quit)
signal.signal(signal.SIGTERM, lambda *_: app.quit())
pulse = QTimer()
command_file = Path(sys.argv[1]).with_suffix('.command')
def handle_command():
    if not command_file.exists():
        return
    command = json.loads(command_file.read_text())
    command_file.unlink()
    window = fixture.window
    if command['action'] == 'closeControls':
        window.close()
        Path(sys.argv[1]).with_suffix('.controls').write_text(json.dumps({
            'visible': window.isVisible(),
            'listening': window.webView.socketServer.server.isListening()
        }))
    elif command['action'] == 'refresh':
        window.reloadPage()
    elif command['action'] == 'hideAll':
        window.ui.treeView.uncheckAll()
    elif command['action'] == 'drapeMap':
        layer = fixture.settings.getLayer(fixture.map_raster.id()).clone()
        layer.properties['rasterDemLayer'] = fixture.terrain.id()
        window.updateLayerProperties(layer)
    elif command['action'] == 'reverse':
        layer = fixture.settings.getLayer(fixture.section.id()).clone()
        layer.properties['mtlWidget1']['checkBox'] = True
        window.updateLayerProperties(layer)
    else:
        item = window.ui.treeView.itemFromLayerId(fixture.section.id())
        item.setCheckState(Qt.CheckState.Checked if command['action'] == 'show' else Qt.CheckState.Unchecked)
pulse.timeout.connect(handle_command)
pulse.start(100)
try:
    app.exec()
finally:
    fixture.close()
    app.exitQgis()
    if fixture.failures:
        raise RuntimeError(str(fixture.failures))
