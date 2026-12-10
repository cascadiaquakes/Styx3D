# -*- coding: utf-8 -*-
# (C) 2013 Minoru Akagi
# SPDX-License-Identifier: GPL-2.0-or-later

import os

from qgis.PyQt.QtCore import QDir, QUuid

from ..conf import PLUGIN_NAME


### file / directory path ###
def pluginDir(*subdirs):
    p = os.path.dirname(os.path.dirname(__file__))
    if subdirs:
        return os.path.join(p, *subdirs)
    return p


def temporaryOutputDir(*subdirs):
    temp_dir = QDir.tempPath() + "/" + PLUGIN_NAME
    if subdirs:
        return os.path.join(temp_dir, *subdirs)
    return temp_dir


def pluginIconPath():
    return pluginDir("svg", "styx3d_small.svg")


### conversion ###
def parseInt(string, def_val=None):
    try:
        return int(string)
    except (TypeError, ValueError):
        return def_val


def parseFloat(string, def_val=None):
    try:
        return float(string)
    except (TypeError, ValueError):
        return def_val






### Miscellaneous functions ###
def createUid():
    """Generate a short unique id."""
    return QUuid.createUuid().toString()[1:9]


def noop(*args, **kwargs):
    """A no-operation function that does nothing."""
    pass


class NoopClass:
    def __getattr__(self, name):
        def method(*args, **kwargs):
            return None
        return method
