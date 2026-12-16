# Styx3D

![Styx3D Icon](./styx3d_charon.png)

Styx3D is your pathway to the Underworld. Styx3D is a QGIS4 plugin designed to
show subsurface imagery (geologic cross-sections, seismic lines, etc.) and 3D
geologic data (such as faults, stratigraphic horizons, and earthquake
hypocenters) in an interactive viewer along with 2D map data. This is
particularly useful to create 3D vector geologic data (e.g., faults) from
within QGIS using the sister plugins [CrossSectionDigitizer](https://github.com/cascadiaquakes/cross_section_digitizer) and [Contours2Mesh](https://github.com/cascadiaquakes/CFM-QGIS-contours2mesh), all developed by [CRESCENT](https://cascadiaquakes.org/).

The plugin is derived from
[Qgis2threejs](https://github.com/minorua/Qgis2threejs) by Minoru Akagi. Much
of the functionality from that repository remains, although progressive
divergence may occur.

## Using Styx3D

Requires QGIS 4 with Python/Qt6 and a browser supporting WebGL2. Open
**Web → Styx3D** in QGIS. Use the QGIS control window to choose layers and
configure their properties; the linked 3D scene opens in your default browser.
Keep QGIS open while using the live viewer. Closing the control window hides
it without disconnecting the browser; use **Layers & scene settings (QGIS)**
to reopen it. **Viewer → End viewer session** stops the live session.

Geologic maps appear under **Raster maps** with their own finite footprint,
full-extent/view-clipping options, and a choice of fixed elevation or DEM draping.
Reference planes are added explicitly through **Scene → Add flat plane**.

For geological cross-sections, use a projected project CRS and polygons with
Z values. Polygon material settings provide **Texture Image** and
**Reverse UV Mapping** controls:

![Polygon texture settings](docs/images/texture-settings.png)

**Help → Usage guide** opens the complete local guide, including layer setup,
textures, settings, controls, exports and troubleshooting. It works offline.
**Help → Viewer controls** opens the quick mouse/keyboard reference. Scene settings
are stored inside the QGIS project and saved with **Save Project**. The viewer provides PNG
exports; **Viewer → Export web scene (ZIP)…** creates a standalone web viewer.

### Data Preparation

A tutorial to prepare 3D cross-sections for display, and to make 3D fault
surfaces, can be found here: [Making 3D fault geometries from cross-sections
](https://cascadiaquakes.github.io/fault-geometry-building-tutorial/QGIS_plugin.html)


## Project information

- [Development and packaging](CONTRIBUTING.md)
- [Tests](https://github.com/cascadiaquakes/Styx3D/tree/master/tests#readme)
- [Changelog](CHANGELOG.md)
- [Report an issue](https://github.com/cascadiaquakes/Styx3D/issues)

## License and attribution

Styx3D is distributed under GPL-3.0-or-later (`LICENSE`); upstream Python files
retain their GPL-2.0-or-later notices. The bundled three.js, meshline and
Proj4js libraries use MIT licenses, and 3D Tiles Renderer uses Apache-2.0;
their license texts remain in `web/js/lib/*/LICENSE*`. Qgis2threejs's project
history remains available in Git.
