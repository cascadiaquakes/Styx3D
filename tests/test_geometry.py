"""Coordinate regressions for tessellation, independent of rendering/visibility."""
import unittest
from live_fixture import QgsApplication
from qgis.core import QgsGeometry, QgsPoint, QgsPointXY
from Styx3D.core.geometry import TINGeometry
from Styx3D.core.mapextent import MapExtent
from Styx3D.core.mapto3d import MapTo3D

app = QgsApplication([], False)
app.initQgis()


class PolygonCoordinatesTest(unittest.TestCase):
    def test_projected_vertical_section_preserves_axes_and_scene_origin(self):
        # EPSG:25832-like coordinates from upstream issue #428. Northing must
        # never become elevation, and elevation must never become northing.
        source = QgsGeometry.fromWkt(
            'POLYGON Z ((500000 6000000 100, 500100 6000000 100, '
            '500100 6000000 160, 500000 6000000 160, 500000 6000000 100))')
        extent = MapExtent(QgsPointXY(500050, 6000000), 200, 200)
        transform = MapTo3D(extent, QgsPoint(500050, 6000000, 0), zScale=2)
        mesh = TINGeometry.fromQgsGeometry(source, lambda x, y: 3, transform.transform).toDict()
        vertices = {tuple(mesh['vertices'][i:i + 3]) for i in range(0, len(mesh['vertices']), 3)}
        self.assertEqual(vertices, {(-50, 0, 206), (50, 0, 206), (50, 0, 326), (-50, 0, 326)})
        self.assertEqual(len(mesh['indices']), 6)

    def test_horizontal_polygon_preserves_xyz(self):
        source = QgsGeometry.fromWkt(
            'POLYGON Z ((500000 6000000 100, 500100 6000000 100, '
            '500100 6000080 100, 500000 6000080 100, 500000 6000000 100))')
        mesh = TINGeometry.fromQgsGeometry(source, None, lambda x, y, z: (x, y, z)).toDict()
        vertices = {tuple(mesh['vertices'][i:i + 3]) for i in range(0, len(mesh['vertices']), 3)}
        self.assertEqual(vertices, {(500000, 6000000, 100), (500100, 6000000, 100),
                                    (500100, 6000080, 100), (500000, 6000080, 100)})

    def test_overlay_samples_height_at_original_xy(self):
        source = QgsGeometry.fromWkt(
            'POLYGON Z ((500000 6000000 100, 500100 6000000 100, '
            '500100 6000080 100, 500000 6000080 100, 500000 6000000 100))')
        height = lambda x, y: (x - 500000) / 10 + (y - 6000000) / 10
        mesh = TINGeometry.fromQgsGeometry(source, height, lambda x, y, z: (x, y, z),
                                          drop_z=True, ccw2d=True).toDict()
        vertices = {tuple(mesh['vertices'][i:i + 3]) for i in range(0, len(mesh['vertices']), 3)}
        self.assertEqual(vertices, {(500000, 6000000, 0), (500100, 6000000, 10),
                                    (500100, 6000080, 18), (500000, 6000080, 8)})


if __name__ == '__main__':
    result = unittest.main(exit=False)
    app.exitQgis()
    raise SystemExit(not result.result.wasSuccessful())
