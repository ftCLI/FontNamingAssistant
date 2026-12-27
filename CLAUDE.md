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
  - Button: the variants have Primer's names (`primary` green,
    `default`, `invisible`, `danger`), plus `selected` = a toggle that
    is on (pressed fill, normal border). Sizes: `default` = Primer's
    medium (32 px, 14 px text), `sm` = small (28 px, 12 px), `lg` = large.
  - `.segmented` in `index.css` = SegmentedControl.
  - ToggleSwitch = ToggleSwitch (small, label on the left): for an
    option that is on or off and applies at once (Only changed, Group
    by family). A Button `selected` stays for toggles that open a
    panel (Details).
  - Checkbox = Checkbox, Radio = Radio (never the system's radio),
    Input = TextInput, Select = Select (never a bare `<select>`).
  - Badge = Label (small, 20 px; variants `default`, `secondary`,
    `accent`, `success`, `attention`, `danger`: border and text colored,
    no fill) for states; Counter = CounterLabel (grey) for numbers.
    No hand-made pills.
  - Dialog = Dialog: DialogHeader (title 14 px semibold, DialogDescription
    = 12 px subtitle, line under it, X), DialogBody (16 px), DialogFooter.
    A confirmation puts its text in DialogMessage, in the body.
  - Banner = Banner (`info`, `success`, `warning`, `critical`: the muted
    fill, the border and the icon of the variant): what to know before
    going on, in a dialog over the fields it is about. No hand-made boxes
    in a dialog.
  - dropdown-menu and context-menu = ActionMenu: items 32 px with 14 px
    text, `variant="danger"` for what deletes (red only when
    highlighted). An item that can be on is a `DropdownMenuChoice` (or
    `ContextMenuChoice`): the current one of several has the check mark on
    the left, in normal weight; `multiple` has a check box and keeps the
    menu open. The arrow of a menu button is `TriangleDownIcon`, never a
    chevron, and is always in sight, in the cells of the table too.
  - `UnderlineNav` / `UnderlineNavItem` = UnderlineNav, for the page tabs
    in the header: 32 px tabs, 14 px text, grey fill on hover.
  - `data-table.tsx` = DataTable's header (grey, semibold, muted
    titles, sorted column in the default color, arrow on hover), with
    a line between the titles that drags the width, as in GitHub
    Projects' table view (double click resets; widths remembered).
    Every table header uses HeaderCell, useColumnWidths, gridColumns.
    A title can carry a menu (`menu`, `onContextMenu`): FontThings uses
    it in Fonts; here the last column has one, always in sight next to
    its title (`menuBeside`), for the name it shows.
  - Selected rows: their commands take the place of the column titles
    in the table header, as in GitHub's issue list. No floating bars.
- Sizes: controls 32 px, radius 6, dialogs 12.
- Text: Primer's scale only (12, 14, 16, 20, 32 px). Body 14 px
  (`text-sm`, set on `body`), small 12 px (`text-xs`), titles 16 px
  (`text-base`) or 20 px (`text-xl`); no `text-[Npx]`. Section titles
  12 px semibold in sentence case, never uppercase.
- Focus: a 2 px solid outline in `ring`: inside buttons and text
  inputs, outside checkboxes and radios.
- Current items (tab, toggle) keep their width when their weight
  changes: a hidden semibold copy (`data-text` + `::after`).
- Icons: GitHub's Octicons (`@primer/octicons-react`, `XxxIcon`), 16 px;
  `size={24}` for a large one (start screen) so it uses the 24 px
  drawing. Don't add lucide icons.

## Usability (Nielsen, Shneiderman)

How the app behaves, by the principles of Nielsen's 10 heuristics (N) and
Shneiderman's 8 golden rules (S). Primer says how a screen looks; this
section says how it behaves. FontThings' CLAUDE.md has the same
principles: its tools (Fonts, Naming, Fix…) behave as this app does.

Before showing a new screen or a change of one (screenshots, a wheel, a
PR), go through the principles below and fix what breaks one. The rules
of Nielsen, Shneiderman and Primer in full, with their links, are in
`docs/usability-rules.md`: read it for a new screen or when in doubt. The PR says
which principles the change touches. A mistake found once goes under
"Not" of its principle, so that it is not made again.

### 1. The state is always in sight (N1 · S3, S4)

- A command on several fonts says how it went (`outcome`: "N of M fonts
  changed", or "nothing to change"), in a message of 5 s (`Toast`,
  `components/toast.tsx`); when it changed something the message offers
  Undo. The message stays while the pointer is on it or the keyboard in
  it, and an error until it is closed. A value chosen in one cell gives
  no message.
- The footer counts the fonts a write would change ("8 fonts to
  change"): on opening nothing was changed yet.
- A panel that shows a font shows the first of the list until one is
  clicked: it never opens empty.
- Not: a result that only the log tells; a count that says 0 on opening.

### 2. The words of the user, not of the file (N2)

- A value is named in words ("Weight class"), with its field in the
  tooltip (`OS/2.usWeightClass`): in Details, `LABELS` of
  `project/details.py` and the `field` of a line.
- The names have one label each: "Family name" and "Style name" are IDs 1
  and 2, "OT family name" and "OT style name" are IDs 16 and 17, "WWS
  family name" and "WWS style name" are IDs 21 and 22. Family and Style
  alone are the full ones of the font (21/22, or 16/17, or 1/2).
- A label never counts zero ("Write…", not "Write 0 changed fonts…").
- Not: a field name or an id as the only label.

### 3. Every change can be taken back (N3 · S6)

- Every change is one step of Undo and Redo (buttons with a tooltip that
  says what they take back; Ctrl+Z, Ctrl+Y and Ctrl+Shift+Z, not while
  typing in a field). A change that changes nothing is no step.
- A write over the fonts is a step too: see A write can be taken back.
- Going back to the start (Revert, Read the fonts again) is in a "Start over" menu,
  each with a confirmation.
- Esc leaves a field as it was, closes a dialog or a menu, clears the
  selection.
- Not: a confirmation dialog in the place of an Undo.

### 4. The same thing is done the same way (N4 · S1)

- The controls are the shared components (see Reuse, don't rebuild) and
  look as Primer says: a control is never rebuilt so that it only looks
  the same.
- The row of a group (a family) is grey, 36 px high, with the name in
  semibold and its count in 12 px muted, as in FontThings' tables.
- A click on a row shows its font in the panel; it doesn't select it. The
  check box, Ctrl+click and Shift+click (a range) select.
  On the page Other names it does: there the panel edits the selected
  fonts (or all those shown), not the font clicked.
- The ✕ that clears the selection is next to "N selected", so it stays in
  sight when a panel leaves little room for the commands.
- The command of the app (Write) is at the right of the footer.
- Side panels are resized by dragging their edge (`PanelResizer`,
  `usePanelWidth` with a key of their own; double click resets).
- Not: a second menu of the row that differs from its right-click menu.

### 5. Errors are prevented (N5 · S5)

- A typed value is checked in its field while it is typed: under it the
  field says what the value can be and, in red, why the one typed can't
  be it. A number is a `NumberField` in a `FormField`; the rules are in
  `lib/typed.ts` (`limits`, `typedProblem`).
- A value with a few right values is chosen from a menu, not typed; a
  value the menu doesn't have is "Other…" at its end (`ValueDialog`).
- Write is never disabled for having nothing to do: only while its own
  work runs. Clicked, it says what is missing (`Missing`: name
  collisions, no font that changes), with a button that gets there when
  a click can. The same in a dialog: a value missing is said under its
  field when the button is clicked.
- Not: a field narrower than what it has to say; a problem said while the
  value is still being typed when it is only about the whole of it (a
  duplicate).

### 6. Seen, not remembered (N6 · S8)

- What a write will do is shown before it runs: the new names in the
  table, Details before and after, the collisions.
- The filter field finds a font by what the user sees of it (its file,
  its family, its names).
- Not: a choice that has to be typed from memory (an id) when a menu can
  list it.

### 7. Fast for who knows (N7 · S2)

- The keys of the whole window (`lib/keys.ts`): "?" shows the list of the
  keys, Ctrl+O opens a folder, F6 and Shift+F6 go from one part of the
  window to the next (`nextRegion`: the header, a `nav`, a toolbar marked
  `data-region`, a table of fonts, an `aside`, the footer). A new
  shortcut is added in `lib/shortcuts.ts`; in a tooltip or in the list it
  is written with Ctrl and shown with `keyText` or `Kbd`: on macOS it
  reads ⌘.
- In the table the arrows, Home and End move the font shown (with Shift
  they select), Space selects it, Enter opens the panel, Esc clears the
  selection.

### 8. Only what is needed (N8)

- The commands of the selection that don't fit go in "More", by the width
  measured (not by fixed breakpoints). Buttons of a toolbar that would not
  fit keep only their icon, with an `aria-label` and the tooltip.
- Not: the same information in the table and in the panel.

### 9. An error says what happened and what to do (N9)

- The reason is said where the error is: under the field, in the dialog,
  in the row; the report of a write lists each font not saved with why.
- A problem that a click can fix has the button that fixes it (`Missing`
  with `action`).
- Not: an error only in the log; "Failed" with no reason.

### 10. Help is a click away (N10)

- Help in the header (`HelpMenu`): the list of the keys and the manual.
- The manual (`docs/manual.md`) follows every change of the UI (see Docs).

### 11. The user is in control (S7)

- Nothing is written without a click on Write; what waits for it says so.

## Reuse, don't rebuild

Before writing a control, find the same control elsewhere in the app (or
in FontThings, whose `components` hold `FormField`, `ChoiceField` and
`NumberField`) and use its component. If it has none, make one in
`frontend/src/components` and use it everywhere. Never copy a layout so
it only looks the same. Each proposal lists the components it reuses.

The same files as in FontThings' `frontend/src/components`:

- `FormField` and `ChoiceField` (`form-field.tsx`): a label over its
  field; a Checkbox or a Radio with its label and its help.
- `OutputTarget` and `SaveChoicesFields` (`save-options.tsx`): where a
  write saves the fonts (over them or copies in a folder) and how.
- `Toast` (`toast.tsx`): the message of a command, over the footer.
- `HelpMenu` and `ShortcutsDialog` (`help.tsx`): Help in the header: the
  list of the keys (also with "?") and the pages of the documentation
  (`open_link`, only the addresses of `HELP_LINKS` in `api.py`). The keys
  are in `lib/shortcuts.ts`: a new shortcut is added there and to
  section 15 of the manual. A key is shown in a `Kbd` (`ui/kbd.tsx` =
  Primer's KeybindingHint).
- `WriteDialog` (`write-dialog.tsx`): the dialog of a write over the
  fonts; `pages/WriteDialog.tsx` gives it the choice of the selected
  fonts and shows the report afterwards. `Missing` (a title, a text, a
  button that gets there) is why a command can't run yet: WriteDialog
  shows it in the place of the choices.
- `SimilarNames` (`similar-names.tsx`): the names that Word on Windows shows
  for several fonts (`snap.similar`), in the menu of the footer and in a
  Banner of the write dialog. Only a warning: it never keeps from writing.

## A write can be taken back

A write over the fonts keeps the bytes of each font before and after
(`history.py`, FontThings' module plus the files renamed; `Api._writes`: 10 steps,
1 GB). It ends the steps of the changes, as before, and is itself the step
Undo takes back when no change is left (`travel`): the fonts are put
back, the names wait again and the steps of the changes come back. The
report of the write has its Undo (`undoable`). Copies are no step; a font
changed since can't be put back.

## Files that follow the PostScript name

Write can also rename the files (`project/file_names.py` plans the names,
`moves.py` moves them, `FileNamesList` shows them). A file never replaces
another one: the one that can't get its name keeps its own, with the
reason, and its font is written all the same. After a rename the rows,
the saved project, Undo and Revert must name the new file
(`Api._follow_renamed`): what keeps a path of a font goes through it.
Compare two names as text (`str`): on Windows `Path("font") ==
Path("Font")`, and a change of case is a rename.

## Other names

The names that `commit` doesn't write (`project/other_names.py`,
`pages/OtherNamesPage.tsx`): each name is edited in one place, here or on
the page Fonts. The changes wait in `ProjectState.other` by the file name of
the row, and are saved in `ftCLI_files/other_names.json`, not in
`fonts_data.json`, which ftcli and FontThings write again without the
fields they don't know. They are written before the names built
(`write_other_names` before `commit_row`): the alternative Unique ID takes
the manufacturer. The table, Details and Write all start from
`values_with`: a change to what is written goes there. FontThings doesn't
have this page: its Fonts tool edits these names.

## Same UI as FontThings

FontThings (ftCLI/FontThings) has this app as its Naming tool
(`src/font_naming_assistant/project` = its `src/font_things/naming`,
`frontend/src/pages` = its `frontend/src/tools/naming`). A change to the
tokens, `components/ui` or the pages goes to both repos.

## Docs

- `docs/manual.md` describes the UI: update it with every UI change.
  `docs/FontNamingAssistant-manual.pdf` is built from it; rebuild it
  when the manual changes. Its screenshots are in `docs/images` and in
  the manual itself (`<img src="images/NAME.png" alt=… width=…>` and the
  caption in italics under it); the CHANGELOG has no images.
- Note user-visible changes under "Unreleased" in `CHANGELOG.md`.

## Code

- Never return a value from a `useEffect` arrow: some calls return a
  Promise in WebView2, and React then calls it as a cleanup.
- Python: `uv run ruff format`, `uv run ruff check .`, `uv run mypy src`;
  tests with `uv run pytest`. Frontend: `npm run typecheck` in `frontend`.
- Don't run `prettier`: the repo has no config, and its defaults rewrite
  whole files (semicolons, 80 columns). Match the style by hand.
- An icon inside a menu item needs a `text-` class of its own: the
  menu colors every svg without one muted (and sizes it 16 px).
- Don't commit `frontend/tsconfig.tsbuildinfo`.
- Change foundrytools-cli only when the change is also useful to the
  command line alone.
