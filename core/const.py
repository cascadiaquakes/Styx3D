# -*- coding: utf-8 -*-
# (C) 2018 Minoru Akagi
# SPDX-License-Identifier: GPL-2.0-or-later



class LayerType:
    """Enum for layer type in this plugin"""
    DEM = 0
    POINT = 1
    LINESTRING = 2
    POLYGON = 3
    POINTCLOUD = 4
    RASTER = 5


class DEMMtlType:
    """Enum for DEM material"""
    MAPCANVAS = 0
    LAYER = 1
    FILE = 2
    COLOR = 3

    # paths to icon files
    ICON_PATHS = {
        MAPCANVAS: "mLayoutItemMap.svg",
        LAYER: "algorithms/mAlgorithmMergeLayers.svg",
        FILE: "mLayoutItemPicture.svg"
    }


class ScriptFile:
    """Enum for JavaScript files"""
    OUTLINE = 4
    VIEWHELPER = 5
    BUFGEOMUTILS = 6
    ORBITCONTROLS = 7
    MAPCONTROLS = 8

    MESHLINE = 10
    TILES3D = 11

    PROJ4 = 20

    # type
    TYPE_NON_MODULE = 0
    TYPE_CLASS = 1
    TYPE_NAMESPACE = 2

    THREE_DIR = "three/addons/"
    FILES = {
        OUTLINE: (THREE_DIR + "effects/OutlineEffect.js", TYPE_CLASS),
        VIEWHELPER: (THREE_DIR + "helpers/ViewHelper.js", TYPE_CLASS),
        ORBITCONTROLS: (THREE_DIR + "controls/OrbitControls.js", TYPE_CLASS),
        MAPCONTROLS: (THREE_DIR + "controls/MapControls.js", TYPE_CLASS),

        BUFGEOMUTILS: (THREE_DIR + "utils/BufferGeometryUtils.js", TYPE_NAMESPACE),
        MESHLINE: ("lib/meshline/meshline.js", TYPE_NAMESPACE),
        TILES3D: ("lib/3d-tiles-renderer/3d-tiles-renderer.js", TYPE_NAMESPACE),

        PROJ4: ("lib/proj4js/proj4.js", TYPE_NON_MODULE)
    }


# Layer properties
GEOM_WIDGET_MAX_COUNT = 5
MTL_WIDGET_MAX_COUNT = 2        # excluding color, color2 and opacity


class PropertyID:
    """Enum for property widgets"""
    ALT = 1
    ALT2 = 2

    PATH = 3

    G0 = 10
    G1 = 11
    G2 = 12
    G3 = 13
    G4 = 14

    C = 20
    C2 = 21
    OP = 22

    M0 = 23
    M1 = 24

    LBLH = 30
    LBLTXT = 31

    # widget name
    PID_NAME_DICT = {
        ALT: "fieldExpressionWidget_altitude",
        ALT2: "comboEdit_altitude2",
        PATH: "comboEdit_FilePath",
        C: "comboEdit_Color",
        C2: "comboEdit_Color2",
        OP: "comboEdit_Opacity",
        LBLH: "labelHeightWidget",
        LBLTXT: "expression_Label"
    }


    @classmethod
    def init(cls):
        for i in range(GEOM_WIDGET_MAX_COUNT):
            cls.PID_NAME_DICT[cls.G0 + i] = "geomWidget" + str(i)

        for i in range(MTL_WIDGET_MAX_COUNT):
            cls.PID_NAME_DICT[cls.M0 + i] = "mtlWidget" + str(i)


PropertyID.init()
