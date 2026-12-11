# -*- coding: utf-8 -*-
# (C) 2014 Minoru Akagi
# SPDX-License-Identifier: GPL-2.0-or-later
# begin: 2014-01-16

from copy import deepcopy
from dataclasses import dataclass
import json

from qgis.PyQt.QtCore import QSettings, QSize
from qgis.core import QgsMapSettings, QgsPoint, QgsPointXY, QgsProject

from .const import LayerType
from .mapextent import MapExtent
from .mapto3d import MapTo3D
from .build.dem.demprovider import FlatDEMProvider, GDALDEMProvider     # QGISRasterDEMProvider
from ..conf import DEF_SETS
from ..utils.basic import createUid, parseFloat
from ..utils.logging import logger
from ..utils.qgis import getLayersInProject, layerTypeFromMapLayer


class BuildOptions:
    def __getattr__(self, name):
        return None


@dataclass
class BuildDEMOptions(BuildOptions):

    onlyMaterial: bool = False
    allMaterials: bool = False


class Layer:

    def __init__(self, layerId, name, layerType, properties=None, visible=True):
        self.layerId = layerId
        self.name = name
        self.type = layerType           # const.LayerType
        self.properties = properties or {}
        self.visible = visible

        # internal use
        self.jsLayerId = None
        self.mapLayer = None

    def material(self, mtlId):
        for mtl in self.properties.get("materials", []):
            if mtl.get("id") == mtlId:
                return mtl
        return {}

    def mtlIndex(self, mtlId):
        for i, mtl in enumerate(self.properties.get("materials", [])):
            if mtl.get("id") == mtlId:
                return i
        return None

    def clone(self):
        c = Layer(self.layerId, self.name, self.type, deepcopy(self.properties), self.visible)
        c.jsLayerId = self.jsLayerId
        c.mapLayer = self.mapLayer
        return c

    def copyTo(self, t):
        t.layerId = self.layerId
        t.name = self.name
        t.type = self.type
        t.properties = deepcopy(self.properties)
        t.visible = self.visible

        t.jsLayerId = self.jsLayerId
        t.mapLayer = self.mapLayer

    def toDict(self):
        return {"layerId": self.layerId,
                "name": self.name,
                "type": self.type,
                "properties": self.properties,
                "visible": self.visible}

    @classmethod
    def fromDict(cls, obj):
        id = obj["layerId"]
        t = obj["type"]

        lyr = Layer(id, obj["name"], t, obj["properties"], obj["visible"])
        lyr.mapLayer = QgsProject.instance().mapLayer(id)

        return lyr

    @classmethod
    def fromQgsMapLayer(cls, mapLayer):
        layerType = layerTypeFromMapLayer(mapLayer)
        node = QgsProject.instance().layerTreeRoot().findLayer(mapLayer.id())
        lyr = Layer(mapLayer.id(), mapLayer.name(), layerType, visible=bool(node and node.isVisible()))
        lyr.mapLayer = mapLayer

        return lyr

    def __deepcopy__(self, memo):
        return self.clone()


class ExportSettings:

    SCENE = "SCENE"
    CAMERA = "CAMERA"
    CAMERA_POSE = "POSE"
    CONTROLS = "CTRL"
    LAYERS = "LAYERS"
    WIDGETS = "WIDGETS"

    WIDGET_LIST = ["Navi", "NorthArrow"]

    def __init__(self):
        # flag
        self._updated = False   # set to True when data, mapSettings or crs is updated

        self.clear()

    def clear(self):
        self.data = {}
        self.mapSettings = None
        self.crs = None

        self.isPreview = True
        self.requiresJsonSerializable = True
        self.localMode = False

        self.nextJsLayerId = 0

        # cache
        self._baseExtent = None
        self._mapTo3d = None

        self._updated = True

    def isUpdated(self):
        return self._updated

    def clearUpdatedFlag(self):
        self._updated = False

    def clone(self):
        s = ExportSettings()
        self.copyTo(s)
        return s

    def copyTo(self, t):
        t.data = deepcopy(self.data)
        t.mapSettings = QgsMapSettings(self.mapSettings) if self.mapSettings else None
        t.crs = self.crs
        t.isPreview = self.isPreview
        t.requiresJsonSerializable = self.requiresJsonSerializable
        t.localMode = self.localMode
        t.nextJsLayerId = self.nextJsLayerId

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
        self._updated = True

    def initialize(self, mapSettings=None, isPreview=True, requiresJsonSerializable=True):
        self.clear()

        if mapSettings:
            self.setMapSettings(mapSettings)

        self.isPreview = isPreview
        self.requiresJsonSerializable = requiresJsonSerializable

    def saveToProject(self):
        """Store scene settings in the project; QGIS writes them on Save Project."""
        def default(obj):
            if isinstance(obj, Layer):
                return obj.toDict()
            raise TypeError(repr(obj) + " is not JSON serializable")

        data = dict(self.data, Format="Styx3D", SchemaVersion=1)
        text = json.dumps(data, ensure_ascii=False, default=default, sort_keys=True)
        project = QgsProject.instance()
        previous, _ = project.readEntry("Styx3D", "settings")
        if previous != text:
            return project.writeEntry("Styx3D", "settings", text)
        return True

    def loadFromProject(self):
        """Read only the embedded Styx3D schema; no external settings imports."""
        text, found = QgsProject.instance().readEntry("Styx3D", "settings")
        self.clear()
        if not found:
            self.updateLayers()
            return False
        try:
            data = json.loads(text)
            if data.get("Format") != "Styx3D" or data.get("SchemaVersion") != 1:
                raise ValueError("Unsupported Styx3D settings format")
            data[self.LAYERS] = [Layer.fromDict(layer) for layer in data.get(self.LAYERS, [])]
            self.data = data
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            logger.error(f"Failed to load project scene settings: {error}")
            self.updateLayers()
            return False
        self.updateLayers()
        return True

    def setMapSettings(self, settings):
        """settings: QgsMapSettings"""
        self.mapSettings = settings
        self._baseExtent = None
        self._mapTo3d = None
        self._updated = True

        self.setCrs(settings.destinationCrs())

    def setCrs(self, crs):
        self.crs = crs
        self._updated = True

    def baseExtent(self):
        if self._baseExtent:
            return self._baseExtent

        sp = self.sceneProperties()
        if sp.get("radioButton_FixedExtent", False):
            try:
                self._baseExtent = MapExtent(
                    QgsPointXY(
                        float(sp.get("lineEdit_CenterX", 0)),
                        float(sp.get("lineEdit_CenterY", 0))
                    ),
                    float(sp.get("lineEdit_Width", 0)),
                    float(sp.get("lineEdit_Height", 0))
                )
            except ValueError:
                logger.warning("Invalid extent. Check out scene properties.")

        elif self.mapSettings:
            self._baseExtent = MapExtent.fromMapSettings(
                self.mapSettings,
                square=sp.get("checkBox_FixAspectRatio", True),
                ignoreRotation=True
            )

        return self._baseExtent

    def mapTo3d(self) -> MapTo3D:
        if self._mapTo3d:
            return self._mapTo3d

        be = self.baseExtent()
        if be is None:
            return None

        sp = self.sceneProperties()
        try:
            zScale = float(sp.get("lineEdit_zFactor", DEF_SETS.Z_EXAGGERATION))
            zShift = DEF_SETS.Z_SHIFT

        except ValueError:
            zScale = DEF_SETS.Z_EXAGGERATION
            zShift = DEF_SETS.Z_SHIFT
            logger.warning("Invalid z exaggeration. Check out scene properties.")

        if sp.get("comboBox_xyShift", True):
            origin = QgsPoint(be.center().x(), be.center().y(), -zShift)
        else:
            origin = QgsPoint(0, 0, -zShift)

        self._mapTo3d = MapTo3D(be, origin, zScale)

        return self._mapTo3d

    def checkValidity(self):
        """check validity of scene settings. return error message as str. return None if valid."""
        return None


    # scene
    def sceneProperties(self):
        return self.data.get(ExportSettings.SCENE, {})

    def setSceneProperties(self, properties):
        self.set(ExportSettings.SCENE, properties)
        self._baseExtent = None
        self._mapTo3d = None

    def materialType(self):
        return self.sceneProperties().get("comboBox_MaterialType", 0)

    def useOutlineEffect(self):
        return self.sceneProperties().get("checkBox_Outline", False)

    def coordDisplay(self):
        return not self.sceneProperties().get("radioButton_NoCoords", False)

    def isCoordLatLon(self):
        return self.sceneProperties().get("radioButton_WGS84", False)

    def needsProjString(self):
        return self.isCoordLatLon()

    # camera
    def isOrthoCamera(self):
        return (self.data.get(ExportSettings.CAMERA) == "ORTHO")

    def setCamera(self, is_ortho):
        self.set(ExportSettings.CAMERA, "ORTHO" if is_ortho else "PERSPECTIVE")

    # camera pose
    def cameraPose(self):
        """return (position, target): QgsPoint"""
        p = self.data.get(ExportSettings.CAMERA_POSE, {})
        pos = p.get("position")
        tgt = p.get("target")
        return (QgsPoint(pos[0], pos[1], pos[2]) if pos else None,
                QgsPoint(tgt[0], tgt[1], tgt[2]) if tgt else None)

    def setCameraPose(self, position, target):
        """position, target: dict with x, y, z keys"""
        p = self.data.get(ExportSettings.CAMERA_POSE, {})
        p["position"] = [position["x"], position["y"], position["z"]]
        p["target"] = [target["x"], target["y"], target["z"]]
        self.set(ExportSettings.CAMERA_POSE, p)

    # controls
    def controls(self):
        ctrl = self.data.get(ExportSettings.CONTROLS, {}).get("name")
        if ctrl:
            return ctrl
        return QSettings().value("/Styx3D/lastControls", DEF_SETS.CONTROLS, type=str)

    def setControls(self, name):
        self.set(ExportSettings.CONTROLS, {"name": name})

    # layer
    def layers(self, export_only=False):
        layers = self.data.get(ExportSettings.LAYERS, [])
        if export_only:
            return [lyr for lyr in layers if lyr.visible]

        return layers

    def layerIdsToExport(self):
        return [lyr.layerId for lyr in self.layers(export_only=True)]

    def updateLayers(self):
        """Updates layer objects in settings using current project layer structure.
           Adds layer objects newly added to the project and removes layer objects
           deleted from the project. Layer IDs are renumbered."""

        layers = []

        # DEM and vector layers in QGIS project
        for mapLayer in getLayersInProject():
            layerType = layerTypeFromMapLayer(mapLayer)
            if layerType is None:
                continue

            layer = self.getLayer(mapLayer.id())
            if layer:
                # update layer and layer name
                layer.mapLayer = mapLayer
                layer.name = layer.properties.get("lineEdit_Name") or mapLayer.name()
            else:
                layer = Layer.fromQgsMapLayer(mapLayer)

            if layer:
                if layer.properties.get("comboBox_ObjectType") == "3D Model":
                    logger.warning(f"{layer.name}: imported model objects are not supported; layer disabled.")
                    layer.properties = {}
                    layer.visible = False
                layers.append(layer)

        # Additional flat planes
        if len(self.layers()):
            layers += [lyr for lyr in self.layers() if lyr.layerId.startswith("fp:")]

        else:
            layerId = "fp:" + createUid()
            layer = Layer(layerId, "Flat Plane", LayerType.DEM, visible=False)
            layers.append(layer)

        # renumber jsLayerId
        self.nextJsLayerId = 0
        for layer in layers:
            layer.jsLayerId = self.nextJsLayerId
            self.nextJsLayerId += 1

        self.set(ExportSettings.LAYERS, layers)

    def getLayer(self, layerId):
        if layerId:
            for layer in self.layers():
                if layer.layerId == layerId:
                    return layer

    def getLayerByJSLayerId(self, jsLayerId):
        if jsLayerId is None:
            return None

        for layer in self.layers():
            if layer.jsLayerId == jsLayerId:
                return layer

    def setLayer(self, layer):
        """update layer in layer list"""
        target = self.getLayer(layer.layerId)
        if target:
            layer.copyTo(target)
            self._updated = True

    def addLayer(self, layer):
        """append an additional layer to layer list"""
        layer.jsLayerId = self.nextJsLayerId
        self.nextJsLayerId += 1

        layers = self.layers()
        layers.append(layer)
        self.set(ExportSettings.LAYERS, layers)
        return layer

    def removeLayer(self, layerId):
        """remove layer with given layer ID from layer list"""
        self.set(ExportSettings.LAYERS, [lyr for lyr in self.layers() if lyr.layerId != layerId])

    # layer - DEM
    def demProviderByLayerId(self, id):
        if id.startswith("fp:"):
            layer = self.getLayer(id)
            alt = parseFloat(layer.properties.get("lineEdit_Altitude", 0)) if layer else 0
            return FlatDEMProvider(alt or 0)

        layer = QgsProject.instance().mapLayer(id)
        if layer:
            return GDALDEMProvider(layer.source(), str(self.crs.toWkt()), source_wkt=str(layer.crs().toWkt()))

        return FlatDEMProvider()

    def demGridSegments(self, layerId):
        if layerId.startswith("fp:"):
            return QSize(1, 1)

        layer = self.getLayer(layerId)
        if layer:
            return calculateGridSegments(self.baseExtent(),
                                         layer.properties.get("horizontalSlider_DEMSize", 2),
                                         layer.properties.get("spinBox_Roughening", 0) if layer.properties.get("checkBox_Tiles") else 0)
        return QSize(1, 1)

    # widgets
    def widgetProperties(self, name):
        """name: widget name. Navi, NorthArrow or Label."""
        widgets = self.data.get(ExportSettings.WIDGETS, {})

        return widgets.get(name, {})

    def setWidgetProperties(self, name, properties):
        widgets = self.data.get(ExportSettings.WIDGETS, {})
        widgets[name] = properties
        self.set(ExportSettings.WIDGETS, widgets)

    def isNavigationEnabled(self):
        return self.widgetProperties("Navi").get("enabled", True)

    def setNavigationEnabled(self, enabled):
        self.setWidgetProperties("Navi", {"enabled": enabled})

    def headerLabel(self):
        return self.widgetProperties("Label").get("Header", "")

    def setHeaderLabel(self, text):
        p = self.widgetProperties("Label")
        p["Header"] = str(text)
        self.setWidgetProperties("Label", p)

    def footerLabel(self):
        return self.widgetProperties("Label").get("Footer", "")

    def setFooterLabel(self, text):
        p = self.widgetProperties("Label")
        p["Footer"] = str(text)
        self.setWidgetProperties("Label", p)


def calculateGridSegments(extent, sizeLevel, roughness=0):
    width, height = extent.width(), extent.height()
    size = 100 * sizeLevel
    s = (size * size / (width * height)) ** 0.5
    width = round(width * s)
    height = round(height * s)

    if roughness:
        if width % roughness != 0:
            width = int(width / roughness + 0.9999) * roughness

        if height % roughness != 0:
            height = int(height / roughness + 0.9999) * roughness

    return QSize(width, height)


def deepcopyExcept(obj, keys_to_remove):
    if isinstance(obj, dict):
        return {k: deepcopyExcept(v, keys_to_remove) if isinstance(v, (dict, list)) else v for k, v in obj.items() if k not in keys_to_remove}

    elif isinstance(obj, list):
        return [deepcopyExcept(v, keys_to_remove) if isinstance(v, (dict, list)) else v for v in obj]

    return obj
