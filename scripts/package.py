"""Package the current working tree as an installable, separately named QGIS plugin."""
from pathlib import Path
import json
import zipfile

from check_package import check_package
from build_docs import check_documentation

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'Styx3D.zip'
check_documentation()
REQUIRED = ['web/js/dist/Styx3D.js', 'web/js/dist/preview.js', 'web/js/dist/browserbridge.js', 'web/js/dist/standalone.js']
for name in REQUIRED:
    if not (ROOT / name).is_file():
        raise SystemExit('Missing built viewer assets. Run npm ci && npm run build first.')

files = [ROOT / name for name in ['__init__.py', 'styx3d.py', 'conf.py', 'metadata.txt', 'README.md', 'LICENSE', 'CONTRIBUTORS.md', 'CONTRIBUTING.md', 'CHANGELOG.md', 'styx3d_full.png']]
for directory in ['core', 'gui', 'utils']:
    files.extend(p for p in (ROOT / directory).rglob('*.py') if p != ROOT / 'utils/debug.py')
files.extend((ROOT / 'gui/ui').glob('*.ui'))
for directory in ['web/css', 'web/help', 'web/js/lib', 'web/js/dist']:
    files.extend(p for p in (ROOT / directory).rglob('*') if p.is_file() and p.suffix != '.map')
files += [ROOT / 'web/preview.html', ROOT / 'web/styx3d_icon_128.png', ROOT / 'svg/styx3d_small.svg', ROOT / 'docs/images/texture-settings.png']
# Do not package stale bundles left by a previous upstream build.
files = [p for p in files if p.parent != ROOT / 'web/js/dist' or str(p.relative_to(ROOT)) in REQUIRED]
with zipfile.ZipFile(OUTPUT, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(set(files)):
        entry = zipfile.ZipInfo('Styx3D/' + path.relative_to(ROOT).as_posix())
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        entry.compress_type = zipfile.ZIP_DEFLATED
        content = path.read_bytes()
        if path == ROOT / 'web/help/guide/build.json':
            # The source fingerprint belongs to CI, not the installed help.
            content = (json.dumps({'version': json.loads(content)['version']}, indent=2) + '\n').encode('utf-8')
        archive.writestr(entry, content)
check_package(OUTPUT)
