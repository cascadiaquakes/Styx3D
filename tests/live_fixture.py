"""Small, generated geological scene shared by QGIS and browser tests."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(os.environ.get('STYX3D_PLUGIN_DIR', Path(__file__).resolve().parents[1]))
spec = importlib.util.spec_from_file_location('Styx3D', ROOT / '__init__.py', submodule_search_locations=[str(ROOT)])
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsFeature,
                       QgsGeometry, QgsProject, QgsRasterLayer, QgsRectangle, QgsVectorLayer)
from qgis.gui import QgsMapCanvas
from qgis.PyQt.QtCore import QSettings, QSize
from qgis.PyQt.QtGui import QColor, QImage
from qgis.PyQt.QtWidgets import QMainWindow
from qgis.PyQt import sip

from Styx3D.utils.logging import configureLoggers
configureLoggers(log_to_stream=True)
from Styx3D.core.exportsettings import ExportSettings
from Styx3D.gui.window import Q3DWindow


class Interface:
    def __init__(self):
        self.main = QMainWindow()
        self.canvas = QgsMapCanvas(self.main)
        self.canvas.resize(640, 480)
        self.actions = []
    def mainWindow(self): return self.main
    def mapCanvas(self): return self.canvas
    def addWebToolBarIcon(self, action): self.actions.append(action)
    def addPluginToWebMenu(self, name, action): pass
    def removeWebToolBarIcon(self, action): self.actions.remove(action)
    def removePluginWebMenu(self, name, action): pass


class Fixture:
    def __init__(self):
        from osgeo import gdal, osr
        gdal.UseExceptions()
        self.temp = tempfile.TemporaryDirectory(prefix='styx3d-test-')
        self.path = Path(self.temp.name)
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(self.path))
        self.iface = Interface()
        project = QgsProject.instance()
        # Use realistic UTM coordinates so swapped axes place the polygon far
        # outside the scene instead of looking plausible near the origin.
        project.setCrs(QgsCoordinateReferenceSystem('EPSG:25832'))
        self.section = QgsVectorLayer('PolygonZ?crs=EPSG:25832&field=name:string', 'Cross-section', 'memory')
        feature = QgsFeature(self.section.fields())
        feature.setGeometry(QgsGeometry.fromWkt('POLYGON Z ((500000 6000020 0, 500100 6000020 0, 500100 6000020 60, 500000 6000020 60, 500000 6000020 0))'))
        feature['name'] = 'Section A'
        self.section.dataProvider().addFeatures([feature])
        self.section.updateExtents()
        self.quakes = QgsVectorLayer('PointZ?crs=EPSG:25832&field=name:string', 'Earthquakes', 'memory')
        feature = QgsFeature(self.quakes.fields())
        feature.setGeometry(QgsGeometry.fromWkt('POINT Z (500050 6000030 -10)'))
        feature['name'] = 'Hypocentre'
        self.quakes.dataProvider().addFeatures([feature])
        self.quakes.updateExtents()
        raster = self.path / 'terrain.tif'
        ds = gdal.GetDriverByName('GTiff').Create(str(raster), 16, 16, 1, gdal.GDT_Float32)
        ds.SetGeoTransform([499970, 10, 0, 6000130, 0, -10])
        srs = osr.SpatialReference(); srs.ImportFromEPSG(25832)
        ds.SetProjection(srs.ExportToWkt()); ds.GetRasterBand(1).Fill(5); ds = None
        self.terrain = QgsRasterLayer(str(raster), 'Topography')
        for layer in [self.section, self.quakes, self.terrain]:
            assert layer.isValid(), layer.name()
            project.addMapLayer(layer)
        canvas = self.iface.canvas
        canvas.setDestinationCrs(project.crs())
        canvas.setLayers([self.section, self.quakes, self.terrain])
        canvas.setExtent(QgsRectangle(499970, 5999970, 500130, 6000130))
        self.settings = ExportSettings()
        self.settings.setMapSettings(canvas.mapSettings())
        self.settings.updateLayers()
        self.window = Q3DWindow(self.iface, self.settings, launchBrowser=False)
        texture = QImage(32, 32, QImage.Format.Format_RGB32)
        texture.fill(QColor('#f5bd44'))
        for x in range(16):
            for y in range(16): texture.setPixelColor(x, y, QColor('#c42b48'))
        self.texture = self.path / 'section.png'
        assert texture.save(str(self.texture))
        for layer in self.settings.layers():
            if layer.layerId == self.section.id():
                layer.properties['mtlWidget0']['editText'] = "'" + str(self.texture) + "'"
                layer.properties['checkBox_ExportAttrs'] = True
        self.window.ui.treeView.clearLayers()
        self.window.ui.treeView.addLayers(self.settings.layers())
        self.failures = []
        self.window.controller.builder.taskFailed.connect(lambda name, error: self.failures.append((name, error)))

    def add_map_raster(self):
        from osgeo import gdal, osr
        path = self.path / 'geologic-map.tif'
        dataset = gdal.GetDriverByName('GTiff').Create(str(path), 8, 6, 3, gdal.GDT_Byte)
        dataset.SetGeoTransform([500010, 10, 0, 6000070, 0, -10])
        srs = osr.SpatialReference(); srs.ImportFromEPSG(25832)
        dataset.SetProjection(srs.ExportToWkt())
        for band, value in enumerate((210, 70, 90), 1):
            dataset.GetRasterBand(band).Fill(value)
        dataset = None
        self.map_raster = QgsRasterLayer(str(path), 'Geologic map')
        assert self.map_raster.isValid()
        QgsProject.instance().addMapLayer(self.map_raster)
        canvas = self.iface.canvas
        canvas.setLayers([self.map_raster] + canvas.layers())
        self.settings.setMapSettings(canvas.mapSettings())
        self.window.refreshLayers()
        return self.settings.getLayer(self.map_raster.id())

    def close(self):
        # Closing controls only hides them; explicitly release test resources.
        if not sip.isdeleted(self.window):
            self.window.shutdown()
        QgsApplication.processEvents()
        self.iface.main.close()
        QgsProject.instance().clear()
        self.temp.cleanup()
