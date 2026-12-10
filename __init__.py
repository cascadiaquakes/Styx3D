# -*- coding: utf-8 -*-
# (C) 2013 Minoru Akagi
# SPDX-License-Identifier: GPL-2.0-or-later
# begin: 2013-12-21

def classFactory(iface):
    from .styx3d import Styx3D
    return Styx3D(iface)
