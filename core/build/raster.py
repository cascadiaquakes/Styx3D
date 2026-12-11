# SPDX-License-Identifier: GPL-2.0-or-later
"""Finite, styled raster maps at an elevation or draped over a selected DEM."""
from qgis.PyQt.QtCore import QSize
from qgis.core import QgsCoordinateTransform, QgsProject

from .dem.builder import DEMLayerBuilder, BuildTask, ContentIdTask
from .dem.dem_builder import DEMResampBuilder
from .dem.demprovider import FlatDEMProvider
from .dem.material_builder import DEMMaterialBuilder
from .exceptions import BuilderError
from .layerbuilderbase import LayerBuilderBase
from ..const import DEMMtlType, LayerType
from ..exportsettings import BuildDEMOptions, calculateGridSegments
from ..mapextent import MapExtent


class RasterMaterialBuilder(DEMMaterialBuilder):
    def build(self):
        material = super().build()
        # Keep a draped map visible when the DEM surface is also enabled.
        if self.layer.properties.get('rasterDemLayer'):
            material['polygonOffset'] = True
        return material


class RasterLayerBuilder(DEMLayerBuilder):
    def __init__(self, layer, settings, imageManager, buildOptions=None, assetDestination=None, progress=None, log=None):
        # Keep the ordinary surface machinery private to this builder; a map
        # layer has its own controls, not a reference plane's material list.
        layer = layer.clone()
        layer.properties['materials'] = [{
            'id': 'raster', 'name': layer.name, 'type': DEMMtlType.LAYER,
            'properties': {
                'layerIds': [layer.layerId], 'radioButton_PNG': True,
                'checkBox_TransparentBackground': True, 'checkBox_Shading': False,
                'comboBox_TextureSize': layer.properties.get('comboBox_TextureSize', '2048'),
                'spinBox_Opacity': layer.properties.get('spinBox_Opacity', 100)
            }
        }]
        layer.properties['mtlId'] = 'raster'
        LayerBuilderBase.__init__(self, layer, settings, imageManager, buildOptions, assetDestination, progress, log)
        self.buildOptions = buildOptions or BuildDEMOptions()
        self.mtlBuilder = RasterMaterialBuilder(layer, settings, imageManager, assetDestination)
        dem_id = self.properties.get('rasterDemLayer')
        if dem_id:
            dem = settings.getLayer(dem_id)
            if dem is None or dem.type != LayerType.DEM or dem.mapLayer is None:
                raise BuilderError('The selected DEM is unavailable. Choose a DEM or use a fixed elevation.')
            self.provider = settings.demProviderByLayerId(dem_id)
        else:
            try:
                self.provider = FlatDEMProvider(float(self.properties.get('lineEdit_Altitude', 0)))
            except ValueError as error:
                raise BuilderError('Raster elevation must be a number.') from error

    def build(self, build_contents=False):
        data = {'type': 'layer', 'id': self.layer.jsLayerId, 'properties': self.layerProperties()}
        if build_contents:
            data['body'] = {'contents': list(self.buildContents())}
        return data

    def buildTasks(self):
        yield from self._buildTasks_Simple()

    def _buildTasks_Resamp(self):
        project = QgsProject.instance()
        transform = QgsCoordinateTransform(self.layer.mapLayer.crs(), self.settings.crs, project)
        rect = transform.transformBoundingBox(self.layer.mapLayer.extent())
        if self.properties.get('rasterExtentMode', 'full') == 'view':
            rect = rect.intersect(self.settings.mapSettings.extent())
        dem_id = self.properties.get('rasterDemLayer')
        if dem_id:
            dem = project.mapLayer(dem_id)
            transform = QgsCoordinateTransform(dem.crs(), self.settings.crs, project)
            rect = rect.intersect(transform.transformBoundingBox(dem.extent()))
        if rect.isEmpty():
            return
        extent = MapExtent.fromRect(rect)
        segments = calculateGridSegments(extent, self.properties.get('horizontalSlider_DEMSize', 2)) if dem_id else QSize(1, 1)
        self.mtlBuilder.setup(0, extent)
        yield ContentIdTask.fromBlockIndex(self.layer, 0)
        yield BuildTask(self.mtlBuilder)
        if not self.buildOptions.onlyMaterial:
            builder = DEMResampBuilder(self.layer, self.settings, self.provider, self.mtlBuilder.materialManager, self.assetDestination)
            builder.setup(0, extent, self.settings.mapTo3d().origin, segments)
            yield BuildTask(builder)
