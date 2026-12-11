"""Build/check offline HTML help. Sphinx is required only for the build step."""
import configparser
import hashlib
from html.parser import HTMLParser
import json
from importlib.metadata import distribution
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "web/help/guide"
SECTIONS = {"getting-started", "dem-layer", "vector-layer", "cross-sections",
            "scene-settings", "raster-maps", "north-arrow-dialog", "controls", "settings",
            "exports", "troubleshooting"}


def metadata_version():
    metadata = configparser.ConfigParser(interpolation=None)
    metadata.read(ROOT / "metadata.txt", encoding="utf-8")
    return metadata["general"]["version"]


def source_digest():
    inputs = [p for p in (ROOT / "docsrc").rglob("*") if p.is_file()
              and "__pycache__" not in p.parts and not p.name.startswith(".")
              and p.suffix != ".pyc"]
    inputs += [ROOT / name for name in (
        "metadata.txt", "scripts/build_docs.py", "docs/images/texture-settings.png",
        "web/styx3d_icon_128.png", "web/help/MapControls.html", "web/help/OrbitControls.html")]
    digest = hashlib.sha256()
    for path in sorted(inputs):
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


class HTMLReferences(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(text)

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if "id" in attributes:
            self.ids.add(attributes["id"])
        for key in ("href", "src"):
            if key in attributes:
                self.links.append(attributes[key])


def check_documentation():
    try:
        manifest = json.loads((OUTPUT / "build.json").read_text(encoding="utf-8"))
        if manifest != {"version": metadata_version(), "source_sha256": source_digest()}:
            raise ValueError("generated help is out of date")
        pages = {p.resolve(): HTMLReferences(p.read_text(encoding="utf-8"))
                 for p in OUTPUT.rglob("*.html")}
        index = pages[(OUTPUT / "index.html").resolve()]
        if not SECTIONS.issubset(index.ids):
            raise ValueError("missing guide sections: " + str(SECTIONS - index.ids))
        for page, references in pages.items():
            for link in references.links:
                url = urlsplit(link)
                if url.scheme or url.netloc:
                    continue
                target = (page.parent / unquote(url.path)).resolve() if url.path else page
                if not target.is_relative_to(OUTPUT.resolve()) or not target.is_file():
                    raise ValueError(f"missing/invalid help resource: {page.name}: {link}")
                if url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
                    raise ValueError(f"missing help anchor: {page.name}: {link}")
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Documentation check failed: {error}. "
                         "Run python scripts/build_docs.py in the docs virtual environment.")
    return manifest


def build_documentation():
    build = ROOT / "docs/build"
    build.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="guide-", dir=build) as temp:
        temporary = Path(temp)
        result = subprocess.run([
            sys.executable, "-m", "sphinx", "-b", "html", "-W", "--keep-going", "-n", "-E",
            "-d", str(temporary / "doctrees"), str(ROOT / "docsrc"), str(temporary / "html")
        ], check=False)
        if result.returncode:
            raise SystemExit("Documentation build failed. Install docsrc/requirements.txt "
                             "in a Python 3.12+ virtual environment and resolve the warnings above.")
        # Replace generated output only after Sphinx has built successfully.
        if OUTPUT.exists():
            shutil.rmtree(OUTPUT)
        shutil.copytree(temporary / "html", OUTPUT,
                        ignore=lambda directory, names: [name for name in names if name.startswith(".")])
    # Retain licenses for the theme and generated JavaScript/CSS assets.
    licenses = OUTPUT / "licenses"
    licenses.mkdir()
    for package in ("Sphinx", "alabaster", "Pygments"):
        dependency = distribution(package)
        license_file = next(p for p in dependency.files
                            if p.name.upper() in ("LICENSE", "LICENSE.RST", "LICENSE.TXT"))
        shutil.copyfile(dependency.locate_file(license_file), licenses / f"{package}.txt")
    (OUTPUT / "build.json").write_text(json.dumps({
        "version": metadata_version(), "source_sha256": source_digest()
    }, indent=2) + "\n", encoding="utf-8")
    check_documentation()
    print(f"Local usage guide built: {OUTPUT / 'index.html'}")


if __name__ == "__main__":
    if "--check" in sys.argv[1:]:
        check_documentation()
        print("Documentation source, local links, resources and section targets verified")
    else:
        build_documentation()
