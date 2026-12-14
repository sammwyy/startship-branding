import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
RASTER_FORMATS = {"png": "PNG", "jpg": "JPEG", "webp": "WEBP", "ico": "ICO"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_image(path, asset):
    if asset["format"] == "svg":
        root = ElementTree.parse(path).getroot()
        if root.tag != "{http://www.w3.org/2000/svg}svg":
            raise ValueError("expected an SVG document")
        size = int(root.attrib["width"]), int(root.attrib["height"])
        uses_current_color = any(
            element.get(attribute) == "currentColor"
            for element in root.iter()
            for attribute in ("fill", "stroke", "color")
        )
        if uses_current_color != (asset["colorMode"] == "currentColor"):
            raise ValueError("colorMode does not match SVG paint")
    else:
        with Image.open(path) as image:
            if image.format != RASTER_FORMATS[asset["format"]]:
                raise ValueError(f"unexpected image format: {image.format}")
            size = image.size
            image.verify()

    declared = asset["size"]
    if size != (declared["width"], declared["height"]):
        raise ValueError(f"declared size does not match image dimensions {size}")


def validate_webmanifest(path, assets):
    for icon in read_json(path)["icons"]:
        relpath = (path.parent / icon["src"]).relative_to(ROOT).as_posix()
        asset = assets.get(relpath)
        if not asset or asset["format"] != "png" or icon["type"] != "image/png":
            raise ValueError(f"unlisted or invalid PNG icon: {icon['src']}")
        if icon["sizes"] != "{width}x{height}".format(**asset["size"]):
            raise ValueError(f"size does not match PNG icon: {icon['src']}")


def validate():
    schema = read_json(ROOT / "manifest.schema.json")
    manifest = read_json(ROOT / "manifest.json")
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(manifest)

    assets = manifest["assets"]
    indexed = {asset["path"]: asset for asset in assets}
    if len({asset["id"] for asset in assets}) != len(assets):
        raise ValueError("duplicate asset ID")
    if len(indexed) != len(assets):
        raise ValueError("duplicate asset path")

    actual = {
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "assets").rglob("*")
        if path.is_file()
    }
    if actual != indexed.keys():
        raise ValueError(
            f"missing files: {sorted(indexed.keys() - actual)}; "
            f"unlisted files: {sorted(actual - indexed.keys())}"
        )

    for relpath, asset in indexed.items():
        path = ROOT / relpath
        try:
            if path.suffix != f".{asset['format']}":
                raise ValueError("path extension does not match format")
            if asset["size"] is not None:
                validate_image(path, asset)
            elif asset["format"] == "webmanifest":
                validate_webmanifest(path, indexed)
        except (ElementTree.ParseError, KeyError, OSError, SyntaxError, ValueError) as error:
            raise ValueError(f"{relpath}: {error}") from error

    css = (ROOT / "assets/tokens.css").read_text(encoding="utf-8")
    tokens = dict(re.findall(r"--startship-([a-z0-9-]+):\s*(#[0-9A-F]{6});", css))
    if tokens != manifest["tokens"]:
        raise ValueError("CSS custom properties do not match manifest tokens")

    print(f"Validated branding manifest {manifest['version']} and {len(assets)} assets.")


if __name__ == "__main__":
    try:
        validate()
    except ValidationError as error:
        sys.exit(f"Invalid manifest at {error.json_path}: {error.message}")
    except (OSError, ValueError) as error:
        sys.exit(str(error))
