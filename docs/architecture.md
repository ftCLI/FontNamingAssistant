# Architecture

Font Naming Assistant is a Qt (PySide6) front end for the `ftcli assistant` workflow. All the font logic is in [`foundrytools-cli`](https://pypi.org/project/foundrytools-cli/), used as a library: `foundrytools_cli.lib.assistant.session` (`AssistantProject`, `commit_row`) and `foundrytools_cli.lib.batch`. The app never changes that package. If the library lacks something, it is discussed first.

A project is the `ftCLI_files` folder of a fonts folder, the same one that `ftcli assistant` reads and writes, so a project can be opened by either.

## Packages

| Package | What it holds | May import |
| --- | --- | --- |
| `widgets` | Theme, style sheet, icons and reusable widgets, with no font logic | Qt and the standard library |
| `app` | Main window, app setup and look | `widgets`, Qt, `project` (no `foundrytools_cli` or `fontTools`) |
| `project` | The bridge to `foundrytools_cli.lib.assistant`: project state (no Qt in `state.py`), Qt models, workers and the pages | `foundrytools_cli`, `fontTools`, Qt, `widgets` |

`tests/test_layering.py` enforces these rules.
