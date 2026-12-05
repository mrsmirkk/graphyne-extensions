#!/usr/bin/env python3
"""Checks extensions.json, the catalog of Graphyne's extension gallery.

Every entry must be well formed, and every package must download, match its SHA-256 and size,
and be the extension the entry says it is: the same folder name (id), version and permissions,
with native libraries only in a package for one platform that asks for "native".

    python scripts/check.py              # the whole catalog, with downloads
    python scripts/check.py --offline    # the entries only
    python scripts/check.py --catalog other.json
"""

import argparse
import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile

PERMISSIONS = {"os", "io", "ffi", "native"}
PLATFORMS = {"any", "windows-x64", "windows-arm64", "linux-x64", "linux-arm64", "macos-x64", "macos-arm64"}
FIELDS = {"id", "name", "version", "description", "author", "homepage", "permissions", "min_graphyne", "downloads"}
REQUIRED = ["id", "name", "version", "description", "author", "downloads"]
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
VERSION = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
NATIVE = (".dll", ".so", ".dylib")
MAX_SIZE = 50 * 1024 * 1024


def slug(name):
    """The folder name Graphyne gives an extension: its name, lowercase, words joined by '-'."""
    out = ""
    for ch in name.lower():
        if ch.isascii() and ch.isalnum():
            out += ch
        elif out and not out.endswith("-"):
            out += "-"
    return out.rstrip("-") or "plugin"


def check_entry(e, errors):
    """The entry's own fields."""
    where = f"entry {e.get('id', '?')!r}"
    if not isinstance(e, dict):
        errors.append(f"{where}: not an object")
        return
    for key in sorted(set(e) - FIELDS):
        errors.append(f"{where}: unknown field {key!r}")
    for key in REQUIRED:
        if key not in e:
            errors.append(f"{where}: no {key!r}")
    for key in ["id", "name", "version", "description", "author", "homepage", "min_graphyne"]:
        if key in e and (not isinstance(e[key], str) or not e[key].strip()):
            errors.append(f"{where}: {key!r} must be a non-empty string")
    if isinstance(e.get("id"), str):
        if not ID.match(e["id"]):
            errors.append(f"{where}: the id must be lowercase words joined by '-' (like nord-theme)")
        if isinstance(e.get("name"), str) and slug(e["name"]) != e["id"]:
            errors.append(f"{where}: the id must be the name as Graphyne makes it a folder name: {slug(e['name'])!r}")
    for key in ["version", "min_graphyne"]:
        if isinstance(e.get(key), str) and not VERSION.match(e[key]):
            errors.append(f"{where}: {key!r} must be a version like 1.0.0")
    if isinstance(e.get("homepage"), str) and not e["homepage"].startswith("https://"):
        errors.append(f"{where}: the homepage must be an https:// address")
    perms = e.get("permissions", [])
    if not isinstance(perms, list) or any(p not in PERMISSIONS for p in perms) or len(set(perms)) != len(perms):
        errors.append(f"{where}: permissions must be a list of distinct {sorted(PERMISSIONS)}")
    downloads = e.get("downloads")
    if not isinstance(downloads, dict) or not downloads:
        errors.append(f"{where}: 'downloads' must name at least one package")
        return
    for platform, d in downloads.items():
        at = f"{where}, {platform}"
        if platform not in PLATFORMS:
            errors.append(f"{at}: unknown platform (one of {sorted(PLATFORMS)})")
        if not isinstance(d, dict):
            errors.append(f"{at}: not an object")
            continue
        for key in sorted(set(d) - {"url", "sha256", "size"}):
            errors.append(f"{at}: unknown field {key!r}")
        if not str(d.get("url", "")).startswith("https://"):
            errors.append(f"{at}: the url must be an https:// address")
        if not SHA256.match(str(d.get("sha256", ""))):
            errors.append(f"{at}: sha256 must be 64 lowercase hex digits")
        if "size" in d and (not isinstance(d["size"], int) or d["size"] <= 0):
            errors.append(f"{at}: size must be the number of bytes")


def find_root(names):
    """The folder of the package that has init.lua, as Graphyne looks for it."""
    files = set(names)
    if "init.lua" in files:
        return ""
    tops = sorted({n.split("/")[0] for n in names if "/" in n})
    found = [t + "/" for t in tops if f"{t}/init.lua" in files]
    if not found and len(tops) == 1:
        inner = sorted({"/".join(n.split("/")[:2]) for n in names if n.count("/") >= 2})
        found = [i + "/" for i in inner if f"{i}/init.lua" in files]
    if len(found) != 1:
        raise ValueError("no init.lua in it" if not found else "several extensions in one package")
    return found[0]


def check_package(e, platform, d, errors):
    """Download one package and compare it with the entry."""
    at = f"entry {e['id']!r}, {platform}"
    before = len(errors)
    request = urllib.request.Request(d["url"], headers={"User-Agent": "graphyne-extensions-check"})
    try:
        with urllib.request.urlopen(request, timeout=60) as r:
            data = r.read(MAX_SIZE + 1)
    except Exception as ex:  # noqa: BLE001 — any failure is reported
        errors.append(f"{at}: can't download {d['url']}: {ex}")
        return
    if len(data) > MAX_SIZE:
        errors.append(f"{at}: larger than {MAX_SIZE // (1024 * 1024)} MB")
        return
    sha = hashlib.sha256(data).hexdigest()
    if sha != d["sha256"]:
        errors.append(f"{at}: the download's SHA-256 is {sha}, the entry says {d['sha256']}")
    if "size" in d and d["size"] != len(data):
        errors.append(f"{at}: the download is {len(data)} bytes, the entry says {d['size']}")
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = [i.filename for i in z.infolist() if not i.is_dir()]
        bad = [n for n in names if "\\" in n or n.startswith("/") or ".." in n.split("/")]
        if bad:
            errors.append(f"{at}: entries Graphyne won't unpack as they are: {bad[:3]}")
        root = find_root(names)
        manifest = json.loads(z.read(root + "plugin.json")) if root + "plugin.json" in names else {}
    except Exception as ex:  # noqa: BLE001
        errors.append(f"{at}: not an extension package: {ex}")
        return
    name = manifest.get("name") or root.rstrip("/").split("/")[-1]
    if slug(name) != e["id"]:
        errors.append(f"{at}: plugin.json's name {name!r} makes the folder {slug(name)!r}, not {e['id']!r}")
    if manifest.get("version") != e["version"]:
        errors.append(f"{at}: plugin.json says version {manifest.get('version')!r}, the entry {e['version']!r}")
    if sorted(manifest.get("permissions", [])) != sorted(e.get("permissions", [])):
        errors.append(f"{at}: plugin.json asks for {manifest.get('permissions', [])}, the entry lists {e.get('permissions', [])}")
    native = [n for n in names if n.lower().endswith(NATIVE)]
    if native and "native" not in e.get("permissions", []):
        errors.append(f"{at}: it holds native libraries ({native[0]}) but doesn't ask for 'native'")
    if native and platform == "any":
        errors.append(f"{at}: native libraries run on one platform only: list the package under its platform, not 'any'")
    if len(errors) == before:
        print(f"ok  {e['id']} {e['version']} {platform}: {len(data)} bytes, {len(names)} files")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", default="extensions.json")
    parser.add_argument("--offline", action="store_true", help="check the entries only, download nothing")
    args = parser.parse_args()
    errors = []
    with open(args.catalog, encoding="utf-8") as f:
        catalog = json.load(f)
    if catalog.get("schema") != 1 or not isinstance(catalog.get("extensions"), list):
        sys.exit('the catalog must be { "schema": 1, "extensions": [ ... ] }')
    entries = catalog["extensions"]
    seen = set()
    for e in entries:
        check_entry(e, errors)
        if isinstance(e, dict) and e.get("id") in seen:
            errors.append(f"entry {e['id']!r}: listed twice")
        seen.add(e.get("id") if isinstance(e, dict) else None)
    if not errors and not args.offline:
        for e in entries:
            for platform, d in e["downloads"].items():
                check_package(e, platform, d, errors)
    for error in errors:
        print(f"error: {error}")
    print(f"{len(entries)} extensions, {len(errors)} problems")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
