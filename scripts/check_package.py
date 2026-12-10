"""Check local QGIS submission requirements against the actual release ZIP.

This does not replace the repository's security scan or volunteer review.
See https://plugins.qgis.org/docs/approval and /docs/publish.
"""
import ast
import configparser
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
from urllib.parse import urlsplit
import zipfile

from build_docs import HTMLReferences, SECTIONS


def check_package(filename):
    filename = Path(filename)
    errors = []

    def require(condition, message):
        if not condition:
            errors.append(message)

    require(filename.stat().st_size <= 25 * 1024 * 1024, 'ZIP exceeds 25 MiB')
    prefix = 'Styx3D/'
    with zipfile.ZipFile(filename) as archive:
        names = archive.namelist()
        require(archive.testzip() is None, 'ZIP integrity check failed')
        require(len(names) == len(set(names)), 'Duplicate archive entries')
        for info in archive.infolist():
            parts = PurePosixPath(info.filename).parts
            require(info.filename.startswith(prefix) and '..' not in parts
                    and '\\' not in info.filename, f'Unsafe path: {info.filename}')
            require(not any(p.startswith('.') or p in ('__pycache__', '__MACOSX', 'node_modules')
                            for p in parts), f'Development file: {info.filename}')
            require(not (info.external_attr >> 16) & 0o111,
                    f'Executable permissions: {info.filename}')
            require(PurePosixPath(info.filename).suffix.lower() not in
                    ('.pyc', '.pyo', '.so', '.pyd', '.dll', '.dylib', '.exe', '.zip', '.map'),
                    f'Compiled/development file: {info.filename}')
            if info.filename.endswith('.py'):
                try:
                    ast.parse(archive.read(info), filename=info.filename)
                except SyntaxError as error:
                    errors.append(str(error))

        for name in ('__init__.py', 'styx3d.py', 'metadata.txt', 'LICENSE', 'README.md', 'CHANGELOG.md',
                     'svg/styx3d_small.svg', 'web/styx3d_icon_128.png',
                     'web/help/guide/index.html', 'web/help/guide/build.json',
                     'web/help/guide/licenses/Sphinx.txt', 'web/help/guide/licenses/alabaster.txt',
                     'web/js/lib/three/LICENSE', 'web/js/lib/meshline/LICENSE',
                     'web/js/lib/proj4js/LICENSE.md', 'web/js/lib/3d-tiles-renderer/LICENSE'):
            require(prefix + name in names, f'Missing required asset: {name}')
        if prefix + 'metadata.txt' not in names:
            raise ValueError('\n'.join(errors))
        parser = configparser.ConfigParser(interpolation=None)
        parser.read_string(archive.read(prefix + 'metadata.txt').decode('utf-8'))
        meta = parser['general']
        for field in ('name', 'description', 'about', 'version', 'qgisMinimumVersion',
                      'author', 'email', 'homepage', 'repository', 'tracker', 'license', 'changelog'):
            require(bool(meta.get(field, '').strip()), f'Missing metadata: {field}')
        for field in ('homepage', 'repository', 'tracker'):
            url = urlsplit(meta.get(field, ''))
            require(url.scheme == 'https' and bool(url.netloc), f'Invalid HTTPS {field} link')
        require(meta.get('name') == 'Styx3D', 'Unexpected plugin name')
        require(bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', meta.get('email', ''))),
                'Invalid contact email')
        require(meta.get('license') == 'GPL-3.0-or-later', 'Unexpected distribution license')
        require(meta.get('category') == 'Web', 'Metadata should match the Web menu')
        require(meta.get('qgisMinimumVersion', '').startswith('4.'), 'Requires QGIS 4')
        require(bool(re.fullmatch(r'\d+(?:\.\d+)+', meta.get('version', ''))),
                'Invalid release version')
        for field in ('description', 'about', 'changelog'):
            require(not re.search(r'<[^>]+>', meta.get(field, '')), f'HTML in {field}')

        icon = prefix + meta.get('icon', '')
        require(icon in names, 'Metadata icon is missing')
        if icon in names:
            png = archive.read(icon)
            require(len(png) >= 24 and png[:8] == b'\x89PNG\r\n\x1a\n'
                    and struct.unpack('>II', png[16:24]) == (128, 128),
                    'Listing icon must be the supplied 128 x 128 PNG')
        guide = prefix + 'web/help/guide/'
        if guide + 'index.html' in names and guide + 'build.json' in names:
            build = json.loads(archive.read(guide + 'build.json'))
            require(build == {'version': meta.get('version')},
                    'Usage guide version differs or contains internal build metadata')
            require(SECTIONS.issubset(HTMLReferences(archive.read(guide + 'index.html').decode('utf-8')).ids),
                    'Usage guide is missing required sections')
            require(not any(name.endswith(('.rst', '.doctree', '.pickle')) for name in names
                            if name.startswith(guide)), 'Documentation build sources/caches in ZIP')
        readme = archive.read(prefix + 'README.md').decode('utf-8')
        for target in re.findall(r'!\[[^\]]*\]\(([^)]+)\)', readme):
            if '://' not in target:
                require(prefix + target.removeprefix('./') in names,
                        f'Missing README image: {target}')
        config = ast.parse(archive.read(prefix + 'conf.py'))
        values = {node.targets[0].id: ast.literal_eval(node.value)
                  for node in config.body if isinstance(node, ast.Assign)
                  and isinstance(node.targets[0], ast.Name)
                  and isinstance(node.value, ast.Constant)}
        require(values.get('PLUGIN_VERSION') == meta.get('version'),
                'Python and metadata versions differ')
        for bundle in ('Styx3D', 'preview', 'browserbridge', 'standalone'):
            require(prefix + f'web/js/dist/{bundle}.js' in names, f'Missing bundle: {bundle}')
        js = archive.read(prefix + 'web/js/dist/Styx3D.js').decode('utf-8')
        require(meta.get('version') in js, 'Browser bundle has an outdated version')
        require('styx3d_icon_128.png' in archive.read(prefix + 'web/preview.html').decode('utf-8'),
                'Browser favicon does not use the supplied PNG')

    if errors:
        raise ValueError('\n'.join(errors))
    print(f'Package checks passed: {filename.name}, version {meta["version"]}, '
          f'{len(names)} files, {filename.stat().st_size:,} bytes')


if __name__ == '__main__':
    try:
        check_package(sys.argv[1] if len(sys.argv) > 1 else
                      Path(__file__).resolve().parents[1] / 'Styx3D.zip')
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as error:
        raise SystemExit(str(error))
