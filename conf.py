# -*- coding: utf-8 -*-
# (C) 2015 Minoru Akagi
# SPDX-License-Identifier: GPL-2.0-or-later
# begin: 2015-03-02

# general
PLUGIN_NAME = "Styx3D"
PLUGIN_VERSION = "0.1.3"
PLUGIN_VERSION_INT = 103
UPSTREAM_VERSION = "3.3"


# dem layer
GRID_DEM_OUTPUT_MODE = "grid"       # "grid" or "mesh"

# vector layer
FEATURES_PER_BLOCK = 500    # max number of features in a data block

# threading
RUN_BLDR_IN_BKGND = True    # If True, builders run in a worker thread


# debugging and testing
DEBUG_MODE = 0
# 1: console logging; 2: schema validation; 3: file logging

IS_TESTING = False                      # logger configuration

# help
HELP_URL_BASE = f"https://minorua.github.io/Qgis2threejs/docs/{UPSTREAM_VERSION}/Exporter.html"


# default scene settings
class DEF_SETS:


    # world
    Z_EXAGGERATION = 1.0
    Z_SHIFT = 0

    CONTROLS = "Map"    # last selected one has priority

    # dem
    TEXTURE_SIZE = 1024
    SIDE_COLOR = "#ccbbaa"
    Z_BOTTOM = 0

    # vector
    LABEL_HEIGHT = 50
    LABEL_COLOR = "#000000"
    OTL_COLOR = "#ffffff"
    BG_COLOR = "#b0ffffff"
    CONN_COLOR = "#c0c0d0"
