# Contributing

Keep Styx3D focused on the QGIS-connected browser viewer, geological textures,
and standalone web, model and image exports. Preserve upstream attribution and
Git ancestry. Do not restore animation, imported models, point-cloud viewers,
custom elevation-provider plugins or Qt browser backends when merging fixes.

## Development environment

Use Node.js 24 and Python supplied/configured by QGIS 4. The Python environment
must import `qgis`, `qgis.PyQt` and `osgeo`; a general system Python is usually
insufficient. Runtime JavaScript libraries are vendored in `web/js/lib/`.
Node, TypeScript, esbuild and Playwright are development dependencies only.

```sh
npm ci
npm run typecheck
npm test
npm run build
python3 scripts/build_docs.py
QT_QPA_PLATFORM=offscreen python3 tests/test_live.py
QT_QPA_PLATFORM=offscreen python3 tests/test_geometry.py
npx playwright install chromium
QGIS_PYTHON=/path/to/qgis-python npm run test:browser
python3 scripts/package.py
```

Use your QGIS Python executable in place of `python3` for the integration tests.
`QGIS_PYTHON` may be an executable wrapper that sets QGIS's library, plugin and
Python paths. `CHROMIUM_PATH` optionally selects a local Chromium executable.
Use `STYX3D_BROWSER=firefox npm run test:browser` to run the same tests with
Playwright Firefox after `npx playwright install firefox`.
The Chromium tests use Metal on macOS and SwiftShader on Linux. Linux Firefox
CI uses Mesa software rendering and runs headed under Xvfb so WebGL2 has a display.
After installing `xvfb`, `xauth`, `libgl1-mesa-dri`, `libglx-mesa0` and `libegl1`,
run it locally with:

```sh
LIBGL_ALWAYS_SOFTWARE=1 STYX3D_BROWSER=firefox xvfb-run -a npm run test:browser -- --headed
```

Test output and screenshots go to `tests/output/` and are not committed.

The Qt Designer `.ui` files and generated Python forms must stay synchronized.
The `scripts/pyuic6*.bat` and `scripts/qt6-designer.bat` helpers target OSGeo4W on
Windows. `scripts/debugpy_OSGeo4W.py` is an optional developer debugger helper;
its `debugpy` dependency is not needed by plugin users. `utils/debug.py` provides
optional object-lifecycle diagnostics from the QGIS Python console.

## Documentation

The plugin usage guide lives in `docsrc/index.rst`. It describes using Styx3D;
it is not a developer guide. Its controls tables reuse `web/help/MapControls.html`
and `web/help/OrbitControls.html`, and its screenshot reuses `docs/images/`.
Keep the guide aligned with the actual menus, supported layers and exports.

Sphinx and Alabaster are documentation **build** dependencies only. Build the
guide in a separate Python 3.12+ environment; QGIS itself is not required:

```sh
python3 -m venv .venv-docs
.venv-docs/bin/python -m pip install -r docsrc/requirements.txt
.venv-docs/bin/python scripts/build_docs.py
```

On Windows, use `.venv-docs\Scripts\python.exe` in place of
`.venv-docs/bin/python`. To use the short `npm run docs` command or
`scripts/local_build.sh`, activate this environment first so `python3` resolves
to it. Alternatively, invoke each build command with its explicit Python path.
Run QGIS integration tests with your separate QGIS Python environment.

Open `web/help/guide/index.html` directly in a browser to preview it, including
without a network connection. Generated HTML is ignored by Git; the plugin ZIP
contains the HTML, CSS, JavaScript, images and applicable asset licenses.
`python3 scripts/build_docs.py --check` verifies freshness, local links and help
anchors without needing Sphinx installed. Packaging refuses missing or stale
help. Source changes require rebuilding the guide before packaging. Source
fingerprints stay in the CI artifact; only the guide version is included in
the installed help metadata.

CI builds the guide in its own Python job, then downloads the generated artifact
into the QGIS jobs; Sphinx is not installed in the QGIS runtime. The same HTML
output can later be deployed to a static host. No web deployment is configured.

## Packaging and validation

`bash scripts/local_build.sh` checks types, rebuilds the viewer and usage guide, and creates
`Styx3D.zip` from the **working tree**, including uncommitted changes. The
packager validates the ZIP automatically; `npm run check:package` repeats those
checks. Compiled Python, caches, obsolete viewer bundles, test inputs, source
artwork and development tools are excluded from the distribution. The README
logo and screenshot are included so its relative image links work in the ZIP.

Set `STYX3D_PLUGIN_DIR` to an extracted ZIP's `Styx3D` directory to run the QGIS
and browser tests against that package rather than the checkout. Run Bandit,
detect-secrets and Flake8 on the extracted package before repository submission.
Keep version numbers in `metadata.txt`, `conf.py` and `web/src/Styx3D.ts` aligned.
Add changes to the Styx3D section of `CHANGELOG.md`, retaining upstream history.

The workflow in `.github/workflows/viewer.yml` builds, tests and packages against
stable/nightly QGIS images on Linux. It runs after publication to GitHub with
Actions enabled. Local verification currently covers macOS; remote CI results
and Windows smoke testing must be assessed before claiming those platforms
validated. No workflow merges or publishes a plugin release automatically.

## Upstream fixes

`upstream.json` records the latest reviewed upstream revision, not necessarily
the newest available commit. The scheduled check reports changes for review.
For a maintenance update, create a review branch, fetch upstream and merge it:

```sh
git fetch https://github.com/minorua/Qgis2threejs.git master
git merge --no-commit FETCH_HEAD
```

Resolve against Styx3D's scope, run the tests, review the result, then commit and
update `upstream.json`. Isolated fixes may be cherry-picked with `-x`. The UV
mapping work by Richard Styron and Loic Bachelot remains part of the ancestry
and attribution. The QGIS 4.2 Z-up fix is covered by `tests/test_geometry.py`;
texture projection is maintained in `web/src/sectiontexture.ts`.

Before submitting to the QGIS plugin repository, publish matching source at the
repository linked in `metadata.txt`, verify its homepage and issue tracker,
and complete the required external scan/review. Local package validation does
not grant QGIS repository approval.
