# (C) 2014 Minoru Akagi; Styx3D contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""Build a portable web viewer archive using the shared scene builders."""
import json
import os
from pathlib import Path
import tempfile
import zipfile

from ..build.builder import ThreeJSBuilder, LayerBuilderFactory
from ..build.datamanager.image import ImageManager
from ..exportsettings import BuildDEMOptions
from ..storagelocation import StorageLocation
from ...utils.basic import pluginDir
from ...utils.js import int_color


def export_web(settings, filename, progress=None):
    """Export enabled QGIS layers, assets and runtime as a self-contained ZIP.

    Build in a temporary directory so a failed export leaves the destination
    untouched. The live settings and layer properties are never modified.
    """
    settings = settings.clone()
    settings.isPreview = False
    settings.requiresJsonSerializable = True
    with tempfile.TemporaryDirectory(prefix='styx3d-export-') as temp:
        root = Path(temp)
        data_dir = root / 'data'
        data_dir.mkdir()
        scene = ThreeJSBuilder(None).buildScene(settings)
        scene['layers'] = []
        images = ImageManager(settings.mapSettings)
        layers = settings.layers(export_only=True)
        for i, layer in enumerate(layers):
            if progress:
                progress(i, len(layers), f'Exporting {layer.name}…')
            destination = StorageLocation(str(data_dir), './data/', f'{i}_')
            builder = LayerBuilderFactory[layer.type](
                layer.clone(), settings, images, BuildDEMOptions(allMaterials=True), destination)
            data = builder.build(build_contents=True)
            if data:
                scene['layers'].append(data)
        (data_dir / 'scene.json').write_text(json.dumps(scene), encoding='utf-8')
        sp = settings.sceneProperties()
        config = {
            'orthoCamera': settings.isOrthoCamera(),
            'navigation': {'enabled': settings.isNavigationEnabled()},
            'coord': {'visible': settings.coordDisplay(), 'latlon': settings.isCoordLatLon()},
            'outline': settings.useOutlineEffect(),
        }
        if sp.get('radioButton_Color'):
            config['bgColor'] = int_color(sp.get('colorButton_Color', 0))
        north = settings.widgetProperties('NorthArrow')
        config['northArrow'] = {'enabled': bool(north.get('visible')), 'color': int_color(north.get('color', 0))}
        pos, target = settings.cameraPose()
        if pos and target:
            config['viewpoint'] = {'preset': {
                'pos': dict(zip(('x', 'y', 'z'), (pos.x(), pos.y(), pos.z()))),
                'lookAt': dict(zip(('x', 'y', 'z'), (target.x(), target.y(), target.z())))}}
        (data_dir / 'config.json').write_text(json.dumps({
            'conf': config, 'controls': settings.controls(),
            'header': settings.headerLabel(), 'footer': settings.footerLabel()
        }), encoding='utf-8')
        web = Path(pluginDir('web'))
        html = (web / 'preview.html').read_text(encoding='utf-8')
        html = html.replace('./js/dist/browserbridge.js', './js/dist/standalone.js')
        html = html.replace('  import * as exports from "./js/dist/preview.js";\n  Object.assign(globalThis, exports);', '')
        html = html.replace('<button id="qgis-controls" type="button">Layers &amp; scene settings (QGIS)</button>',
                            '<button id="layerbtn" type="button">Layers</button>')
        html = html.replace('<div id="view"></div>', '<div id="view"></div><div id="layerpanel"></div>')
        (root / 'index.html').write_text(html, encoding='utf-8')
        (root / 'README.txt').write_text(
            'Styx3D web export\n\nExtract this entire archive. In its folder, run:\n'
            '  python3 -m http.server 8000 --bind 127.0.0.1\n'
            'Then open http://127.0.0.1:8000/ in a WebGL2 browser.\n'
            'You can also upload the folder to a static web host. QGIS is not required.\n'
            'Opening index.html directly as a file is not supported.\n', encoding='utf-8')
        # Write beside the target, then atomically replace it on success.
        fd, staged = tempfile.mkstemp(suffix='.zip', dir=Path(filename).resolve().parent)
        os.close(fd)
        try:
            with zipfile.ZipFile(staged, 'w', zipfile.ZIP_DEFLATED) as archive:
                for path in root.rglob('*'):
                    if path.is_file():
                        archive.write(path, path.relative_to(root).as_posix())
                for directory in ('css', 'help', 'js/lib', 'js/dist'):
                    for path in (web / directory).rglob('*'):
                        if path.is_file() and path.suffix != '.map':
                            if directory == 'js/dist' and path.name not in (
                                    'Styx3D.js', 'preview.js', 'browserbridge.js', 'standalone.js'):
                                continue
                            archive.write(path, path.relative_to(web).as_posix())
                archive.write(web / 'styx3d_icon_128.png', 'styx3d_icon_128.png')
                archive.write(pluginDir('LICENSE'), 'LICENSE')
            os.replace(staged, filename)
        finally:
            if os.path.exists(staged):
                os.unlink(staged)
