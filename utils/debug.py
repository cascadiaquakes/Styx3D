# -*- coding: utf-8 -*-
# (C) 2024 Minoru Akagi
# SPDX-License-Identifier: GPL-2.0-or-later
# begin: 2024-10-28

import sys
import weakref

from qgis.PyQt.QtCore import QDir, QObject

from .basic import temporaryOutputDir
from .logging import logger
from .gui import openDirectory

USE_OBJGRAPH = False

if USE_OBJGRAPH:
    import objgraph

num_destroyed = 0   # number of destroyed Qt object instances
num_finalized = 0   # number of Python objects that all references are gone


def objectsOfInterest(wnd):
    return [
        ("live viewer", wnd),
        ("controller", wnd.controller),
        ("builder", wnd.controller.builder),
        ("thread", wnd.controller.thread),
        ("web view", wnd.webView),
        ("web page", wnd.webPage),
        ("tree view", wnd.ui.treeView)
    ]


def setupDestructionLogging(wnd):
    global num_destroyed, num_finalized
    num_destroyed = num_finalized = 0

    for name, obj in objectsOfInterest(wnd):
        if obj:
            if isinstance(obj, QObject):
                obj.destroyed.connect(objectDestroyed)
            weakref.finalize(obj, objectFinalized, f"{name} finalized (Python).")


def objectDestroyed(obj):
    global num_destroyed
    num_destroyed += 1
    logger.debug(f"[{num_destroyed}] {obj.metaObject().className()} {obj.objectName()} destroyed (C++).")


def objectFinalized(msg):
    global num_finalized
    num_finalized += 1
    logger.debug(f"<{num_finalized}> {msg}")
