"""Build the Styx3D user guide without importing QGIS or the plugin."""
import configparser
from pathlib import Path
import re

from docutils import nodes
from sphinx.util.docutils import SphinxDirective

ROOT = Path(__file__).resolve().parents[1]
metadata = configparser.ConfigParser(interpolation=None)
metadata.read(ROOT / "metadata.txt", encoding="utf-8")
project = "Styx3D"
author = "Richard Styron and contributors"
copyright = "2026, Richard Styron and contributors"
version = release = metadata["general"]["version"]
language = "en"
root_doc = "index"
exclude_patterns = []
html_theme = "alabaster"
html_title = f"Styx3D {release} usage guide"
html_short_title = "Styx3D usage guide"
html_theme_options = {"page_width": "1100px", "sidebar_width": "230px", "fixed_sidebar": True}
html_logo = "../web/styx3d_icon_128.png"
html_favicon = "../web/styx3d_icon_128.png"
html_static_path = ["_static"]
html_css_files = ["guide.css"]
html_sidebars = {"**": ["about.html", "localtoc.html"]}
html_copy_source = False
html_show_sourcelink = False
html_use_index = False
html_domain_indices = False
html_show_sphinx = False


class ControlsReference(SphinxDirective):
    """Reuse the viewer's maintained controls table in the guide."""
    required_arguments = 1

    def run(self):
        mode = self.arguments[0]
        if mode not in ("Map", "Orbit"):
            raise self.error("Controls mode must be Map or Orbit")
        path = ROOT / "web/help" / f"{mode}Controls.html"
        self.env.note_dependency(str(path))
        html = re.sub(r"<h1>.*?</h1>", "", path.read_text(encoding="utf-8"), count=1, flags=re.S)
        return [nodes.raw("", '<div class="controls-reference">' + html + '</div>', format="html")]


def setup(app):
    app.add_directive("controls-reference", ControlsReference)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
