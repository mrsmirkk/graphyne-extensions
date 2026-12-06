# Graphyne extensions

The catalog of the **Gallery** on [Graphyne](https://github.com/mrsmirkk/graphyne)'s Plugins page.
Graphyne reads [`extensions.json`](extensions.json) from here; the packages themselves are zips
anywhere on the web over https — ours are in this repository's
[Releases](https://github.com/mrsmirkk/graphyne-extensions/releases), and their sources in
[`extensions/`](extensions).

## Installing

⚙ (top right) → **Plugins** → **Gallery** → **Install**. Graphyne downloads the package for your computer,
checks it against the SHA-256 listed here and against its entry (the same name, version and
permissions), and shows what it asks for before anything is installed. Permissions are off until
you tick them.

Newer versions of installed extensions are looked for at start and twice a day (Settings →
Check for updates): a dot appears on the ⚙, and **Update to …** on the extension's card. An update that asks for nothing new goes in at once; one that asks for a new
permission is shown first, with the new permission off.

## Adding an extension

1. **Write it**: a folder with `plugin.json` and `init.lua` — see the
   [extension guide](https://github.com/mrsmirkk/graphyne/blob/main/extensions/README.md).
   Try it with **Install from file…** on the Plugins page.
2. **Zip it** with the folder inside (`my-extension/plugin.json`, `my-extension/init.lua`, …) and
   publish the zip at a permanent https address — a release of your own repository works.
   Native libraries (a tree-sitter grammar) are built per platform: one zip per platform.
3. **Open a pull request** that adds your entry to `extensions.json`. The check runs on it (see
   below); then the code is read before it is merged.
4. **A new version** is a new zip at a new address — never replace a published file: its SHA-256
   would no longer match, and nobody could install it. Change `version`, `url`, `sha256` and
   `size` of your entry in a pull request.

### An entry

```json
{
  "id": "zig",
  "name": "Zig",
  "version": "0.1.0",
  "description": "Zig language support: highlighting, the zls language server and Run.",
  "author": "Graphyne examples",
  "homepage": "https://github.com/mrsmirkk/graphyne/tree/main/extensions/zig",
  "permissions": ["native"],
  "min_graphyne": "0.1.0-alpha.21",
  "downloads": {
    "windows-x64": {
      "url": "https://github.com/mrsmirkk/graphyne-extensions/releases/download/zig-0.1.0/zig-0.1.0-windows-x64.zip",
      "sha256": "f5e472f195203a5096c2eca906f5289a91ee3f925c8569644a2829f2548260cf",
      "size": 108002
    }
  }
}
```

| Field | |
| --- | --- |
| `id` | The extension's folder in `plugins\`: its `name` in lowercase, words joined by `-` ("Nord Theme" → `nord-theme`). |
| `name`, `version`, `description`, `author` | As in its `plugin.json`. The version is `MAJOR.MINOR.PATCH`. |
| `homepage` | Optional: its source, shown as **Source** on the card. |
| `permissions` | Exactly what its `plugin.json` asks for: `os`, `io`, `ffi`, `native`. |
| `min_graphyne` | Optional: the oldest Graphyne it works with; older ones show it as not installable. |
| `downloads` | A package per platform: `windows-x64`, `windows-arm64`, `linux-x64`, `linux-arm64`, `macos-x64`, `macos-arm64` — or `any` for an extension without native code. Graphyne takes its own platform's, else `any`. `sha256` is the zip's (`Get-FileHash -Algorithm SHA256`, `sha256sum`), `size` its bytes. |

## The check

`python scripts/check.py` (Python 3, nothing to install) runs on every push and pull request. It
checks each entry's fields, downloads every package and makes sure that:

- it matches its `sha256` and `size`;
- it is an extension (one folder with `init.lua`), whose `plugin.json` gives the same folder name,
  version and permissions as the entry;
- native libraries (`.dll`, `.so`, `.dylib`) are only in a package for one platform that asks
  for `native`.

`python scripts/check.py --offline` checks the entries without downloading.

## What the check doesn't do

It proves a package is the one that was listed, not that it is harmless. Extensions run in a Lua
sandbox; `os`, `io` and `ffi` let one out of it, and `native` loads machine code that can do
anything your account can. Read the code of an extension that asks for them — or don't allow
them.

## Your own catalog

A team can keep its own `extensions.json` in the same format (on an internal server, a private
repository's raw address) and point Graphyne at it: Settings → **Extension gallery**.

## License

The catalog and the check: [MIT](LICENSE). Each extension has its own licence — see its homepage.
