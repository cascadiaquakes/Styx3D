# Legacy manual regression data

The automated tests generate their own terrain, earthquake and textured polygon
fixtures in `tests/live_fixture.py`. They do not depend on this directory.

These upstream samples are retained for manual inspection of supported layers
using the current Styx3D controls:

- `testproject1/`: point, line and polygon CSV layers, elevation/map rasters, a
  QGIS project. Project CRS: EPSG:2450.
- `testproject3/`: mountain polygons, elevation raster, a QGIS project.

Open the `.qgs` project in QGIS and repair any historical external paths before
using it. Configure the scene in Styx3D and save the QGIS project. These samples
are not Styx3D defaults or evidence of automated test coverage. The obsolete point-cloud/animation project and old Qt test harness
have been removed; their originals remain in Git history.
