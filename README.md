# Font Naming Assistant

Font Naming Assistant is a desktop app for the `ftcli assistant` workflow of [ftCLI](https://github.com/ftCLI/FoundryTools-CLI). It names a family of fonts in one go: family and style names, style flags, weight and width classes. You edit a table of the fonts, check a preview of the names, and then write them to the fonts.

All the font logic lives in [`foundrytools-cli`](https://pypi.org/project/foundrytools-cli/), which the app uses as a library. A project is the same `ftCLI_files` folder that `ftcli assistant` uses, so you can switch between the app and the command line.

**Status:** early development. Nothing has been released yet.

## License

MIT. See [LICENSE](LICENSE).

## Development

```sh
uv sync --group dev
uv run font-naming-assistant [FOLDER] [-r]
uv run pytest
```

The package layout and its rules are in [docs/architecture.md](docs/architecture.md).
