# Font Naming Assistant

Desktop app (pywebview + React) for the `ftcli assistant` workflow of
foundrytools-cli. Python in `src/font_naming_assistant`, frontend in
`frontend/src`. Run it in a browser with
`uv run font-naming-assistant FOLDER --browser`.

## UI follows GitHub Primer

The UI copies GitHub's design system, Primer (primer.style).
Before adding or changing UI, find the matching Primer component
and copy its sizes, colors and states. Don't invent new styles.

- Colors: only the tokens in `frontend/src/index.css`, light and dark,
  taken from @primer/primitives. No hex values and no Tailwind palette
  colors (amber-*, emerald-*) in components. If a token is missing,
  add it with the Primer value for both themes.
- Status colors are tokens too: `success`, `attention` (with `-muted`,
  `-border`, `-emphasis`) and `danger-muted`, `danger-border`.
- `accent` (hover) and dark `selection` are translucent, as in Primer.
  A sticky cell over them needs an opaque base: `bg-background` plus the
  color as a `linear-gradient` image.
- Components in `frontend/src/components/ui` and their Primer twins:
  - Button: `default` (green) = primary, `outline` = default,
    `ghost` = invisible, `selected` = a toggle that is on
    (pressed fill, normal border).
  - `.segmented` in `index.css` = SegmentedControl.
  - Badge = Label, dialog = Dialog, dropdown-menu and context-menu =
    ActionMenu, page tabs = UnderlineNav.
- Sizes: our `sm` button (32 px) is Primer's medium button. Radius 6,
  dialogs 12. Text 13 px, small text 12 px.
- Current items (tab, toggle) keep their width when their weight
  changes: a hidden semibold copy (`data-text` + `::after`).
- Icons: lucide, 16 px. Pick the one closest to the matching Octicon.

## Same UI as FontThings

FontThings (ftCLI/FontThings) has this app as its Naming tool
(`src/font_naming_assistant/project` = its `src/font_things/naming`,
`frontend/src/pages` = its `frontend/src/tools/naming`). A change to the
tokens, `components/ui` or the pages goes to both repos.

## Docs

- `docs/manual.md` describes the UI: update it with every UI change.
  `docs/FontNamingAssistant-manual.pdf` is built from it; rebuild it
  when the manual changes.
- Note user-visible changes under "Unreleased" in `CHANGELOG.md`.

## Code

- Never return a value from a `useEffect` arrow: some calls return a
  Promise in WebView2, and React then calls it as a cleanup.
- Python: `uv run ruff format`, `uv run ruff check .`, `uv run mypy src`;
  tests with `uv run pytest`. Frontend: `npm run typecheck` in `frontend`.
- Don't run `prettier --write` on the whole frontend.
- Don't commit `frontend/tsconfig.tsbuildinfo`.
- Change foundrytools-cli only when the change is also useful to the
  command line alone.
