# Tests

See [CONTRIBUTING.md](../CONTRIBUTING.md) for commands and QGIS environment configuration.

- `test_live.py`: real QGIS builders, embedded project settings, Save As and project switching, local usage-guide links and control window hide/end-session lifecycle.
- `docs.spec.mjs`: offline HTML guide, local images/styles, section links and desktop/mobile rendering.
- `test_geometry.py`: projected polygon axes, scene origins and terrain height sampling (upstream issue #428).
- `sectiontexture.test.mjs`: cross-section texture mapping in different directions.
- `viewer.spec.mjs`: real QGIS controller → HTTP/WebSocket → Chromium/Firefox → WebGL rendering, updates, reconnect, PNG downloads and standalone web archive rendering.
- `live_fixture.py`: generated terrain, earthquake and textured polygon data. No downloads needed.

Legacy samples under [`data/`](data/README.md) are retained for manual regression exploration of supported vector/terrain layers. The old exporter/Qt WebEngine test harness has been removed. Browser screenshots are written to `tests/output/`.
