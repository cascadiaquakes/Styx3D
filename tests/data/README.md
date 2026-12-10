# Legacy manual regression data

The automated tests generate their own terrain, earthquake and textured polygon
fixtures in `tests/live_fixture.py`. They do not depend on this directory.

These upstream samples are retained for manual inspection of supported layers
and explicit import of old Qgis2threejs scene settings:

- `testproject1/`: point, line and polygon CSV layers, elevation/map rasters, a
  QGIS project and scene settings. Project CRS: EPSG:2450.
- `testproject3/`: mountain polygons, elevation raster, a QGIS project and pyramid
  terrain settings, including a shifted scene origin.

Open the `.qgs` project in QGIS and repair any historical external paths before
using it. Import `.qto3settings` through **Load scene settings**; Styx3D saves
its own `.gdvsettings` file and discards unsupported animation/export/model
options. These samples are not Styx3D defaults or evidence of automated test
coverage. The obsolete point-cloud/animation project and old Qt test harness
have been removed; their originals remain in Git history.
