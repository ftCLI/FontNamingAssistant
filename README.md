# Font Naming Assistant

Font Naming Assistant is a desktop app for the `ftcli assistant` workflow of [ftCLI](https://github.com/ftCLI/FoundryTools-CLI). It names a family of fonts in one go: family and style names, style flags, weight and width classes. You edit a table of the fonts, check a preview of the names, and then write them to the fonts.

All the font logic lives in [`foundrytools-cli`](https://pypi.org/project/foundrytools-cli/), which the app uses as a library. A project is the same `ftCLI_files` folder that `ftcli assistant` uses, so you can switch between the app and the command line.

**Status:** early development. Downloads (Windows, macOS Apple silicon and Intel, and a Python wheel) are on the [releases page](https://github.com/ftCLI/FontNamingAssistant/releases); the app is not on PyPI yet.

## Manual

How to use the app, button by button: [docs/manual.md](docs/manual.md), also as a PDF with screenshots: [docs/FontNamingAssistant-manual.pdf](docs/FontNamingAssistant-manual.pdf) (attached to each release too).

## License

MIT. See [LICENSE](LICENSE).

## Development

The window is a web page (React, shadcn/ui, TanStack Table, in `frontend/`) shown by [pywebview](https://pywebview.flowrl.com/); the Python side is in `src/font_naming_assistant`. Build the page once, then run the app:

```sh
cd frontend && npm ci && npm run build && cd ..   # builds src/font_naming_assistant/web
uv sync --group dev
uv run font-naming-assistant [FOLDER] [-r]
uv run pytest
```

To work on the page with live reload, serve the Python side in browser mode and start Vite:

```sh
uv run font-naming-assistant FOLDER --browser      # API on http://127.0.0.1:8765
cd frontend && npm run dev                          # opens the page, calls the API above
```

On Windows the window uses WebView2 (part of Windows 10 and 11); on macOS, WebKit. On Linux pywebview needs GTK or Qt: see the [pywebview installation notes](https://pywebview.flowrl.com/guide/installation.html).

## Builds

The **Build** workflow makes the app as a program to download, for Windows (x64) and macOS (Apple silicon and Intel), on every push and pull request: open the run on GitHub and download the zip from its artifacts. Pushing a `v*` tag (for example `v0.1.0`, matching the version in `pyproject.toml`) also creates a **draft** GitHub release with the three zips, the wheel, the PDF manual and the notes of that version from [CHANGELOG.md](CHANGELOG.md); check it and press Publish. Nothing is published to PyPI. The builds are not code-signed, so Windows SmartScreen and macOS Gatekeeper warn the first time (on macOS, right-click the app and choose Open).

To build locally (needs Node for the interface):

```sh
cd frontend && npm ci && npm run build && cd ..
uv sync --no-default-groups --group build
uv run pyinstaller packaging/font_naming_assistant.spec    # dist/Font Naming Assistant[.app]
```

The spec leaves out modules of `foundrytools-cli` and `fontTools` that the app never imports (lxml, brotli, zopfli, pyclipper, unicodedata2): about 10 MB less. `afdko` and `ttfautohint` are not imported by the app, so PyInstaller does not collect them. Before the app, CI builds `packaging/smoke.py` with the same spec (`FNA_BUNDLE_SMOKE=1`) and runs it on the test fonts, so a module that is still needed fails the build.

The app icon is in `packaging/icon/`: SVG sources (a macOS version on the Dock grid and a full-bleed Windows version, each with a simplified drawing for 16-32 px), their PNG renders, and `app.ico` / `app.icns`, rebuilt from the PNGs by `python packaging/icon/build_icons.py`. The letters are IBM Plex Sans outlines (SIL Open Font License).

The package layout and its rules are in [docs/architecture.md](docs/architecture.md).
