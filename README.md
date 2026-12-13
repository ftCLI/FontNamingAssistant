# Font Naming Assistant

Font Naming Assistant is a desktop app for the `ftcli assistant` workflow of [ftCLI](https://github.com/ftCLI/FoundryTools-CLI). It names a family of fonts in one go: family and style names, style flags, weight and width classes. You edit a table of the fonts, check a preview of the names, and then write them to the fonts.

All the font logic lives in [`foundrytools-cli`](https://pypi.org/project/foundrytools-cli/), which the app uses as a library. A project is the same `ftCLI_files` folder that `ftcli assistant` uses, so you can switch between the app and the command line.

**Status:** early development. Nothing has been released yet.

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

The package layout and its rules are in [docs/architecture.md](docs/architecture.md).
