# Architecture

Font Naming Assistant is a front end for the `ftcli assistant` workflow. All the font logic is in [`foundrytools-cli`](https://pypi.org/project/foundrytools-cli/), used as a library: `foundrytools_cli.lib.assistant.session` (`AssistantProject`, `commit_row`) and `foundrytools_cli.lib.batch`. The app never changes that package. If the library lacks something, it is discussed first.

A project is the `ftCLI_files` folder of a fonts folder, the same one that `ftcli assistant` reads and writes, so a project can be opened by either.

## Two halves

| Part | What it holds |
| --- | --- |
| `src/font_naming_assistant/project` | The bridge to `foundrytools_cli.lib.assistant`: opening a project, the names before and after writing, collisions, edits to the rows, writing. Plain Python, tested with pytest. |
| `src/font_naming_assistant/api.py` | `Api`: the methods the page calls. Each returns a JSON snapshot of the whole project; the page keeps no state of its own besides the view (filter, sorting, selection). |
| `src/font_naming_assistant/__main__.py` | Opens the window (pywebview) with `web/index.html` and `Api` as its `js_api`. With `--browser`, `server.py` serves the page and `POST /api/<method>` on 127.0.0.1 instead. |
| `frontend/` | The page: React 19, Vite, Tailwind 4, shadcn/ui components (`src/components/ui`, copied in as shadcn does), TanStack Table for sorting and filtering. `npm run build` writes `src/font_naming_assistant/web/`, which is not committed but goes into the wheel. |

The page calls Python through `frontend/src/lib/api.ts`: `window.pywebview.api.<name>` in the window, `fetch("/api/<name>")` in browser mode.
