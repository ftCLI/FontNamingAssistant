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
    highlighted).
  - `UnderlineNav` / `UnderlineNavItem` = UnderlineNav, for the page tabs
    in the header: 32 px tabs, 14 px text, grey fill on hover.
  - `data-table.tsx` = DataTable's header (grey, semibold, muted
    titles, sorted column in the default color, arrow on hover), with
    a line between the titles that drags the width, as in GitHub
    Projects' table view (double click resets; widths remembered).
    Every table header uses HeaderCell, useColumnWidths, gridColumns.
    A title can carry a menu (`menu`, `onContextMenu`): FontThings uses
    it in Fonts.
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

## The rules at their source

The sources of the UI and Usability sections, summarized. Every rule here
holds, also where those sections don't mention it. When unsure, open the
source: the text there wins over the summary, and our choices at the end
of this section win over the source.

### Nielsen: 10 usability heuristics

[Source](https://www.nngroup.com/articles/ten-usability-heuristics/), with
an article on each.

- N1 [Visibility of system status](https://www.nngroup.com/articles/visibility-system-status/):
  what is going on is always said, at once if possible; nothing with
  consequences happens without saying it.
- N2 [Match with the real world](https://www.nngroup.com/articles/match-system-real-world/):
  the words, the concepts and the order of the user, not of the system; no
  word that has to be looked up.
- N3 [User control and freedom](https://www.nngroup.com/articles/user-control-and-freedom/):
  a way out of every action, clear and easy to find: Undo, Redo, Cancel.
- N4 [Consistency and standards](https://www.nngroup.com/articles/consistency-and-standards/):
  the same word, control and action mean the same thing, inside the app
  and as in other apps.
- N5 [Error prevention](https://www.nngroup.com/articles/slips/): first the
  costly errors; good defaults and constraints against slips; Undo and
  warnings against mistakes.
- N6 [Recognition rather than recall](https://www.nngroup.com/articles/recognition-and-recall/):
  elements, actions and options are in sight; nothing to remember from
  one part of the app to another; help where it is needed.
- N7 [Flexibility and efficiency](https://www.nngroup.com/articles/flexibility-efficiency-heuristic/):
  shortcuts for experts that don't get in the way of beginners; what is
  done often can be adapted.
- N8 [Aesthetic and minimalist design](https://www.nngroup.com/articles/aesthetic-minimalist-design/):
  nothing irrelevant or rarely needed: it hides what matters.
- N9 [Recognize, diagnose and recover from errors](https://www.nngroup.com/articles/error-message-guidelines/):
  plain words, no codes; exactly what is wrong; how to solve it, with a
  shortcut to the solution.
- N10 [Help and documentation](https://www.nngroup.com/articles/help-and-documentation/):
  best if not needed; else easy to search, about the task, in its
  context, with the steps to do.

### Shneiderman: 8 golden rules

[Source](https://www.cs.umd.edu/users/ben/goldenrules.html).

- S1 Consistency: the same sequence of actions in similar situations; the
  same terms, colors and layout; few exceptions, easy to understand.
- S2 Universal usability: beginners and experts, any age, disability,
  culture and device: explanations for the first, shortcuts for the others.
- S3 Informative feedback: every action has an answer: modest for the
  small and frequent ones, more substantial for the big and rare ones.
- S4 Dialogs that yield closure: a sequence of actions has a beginning, a
  middle and an end, and the end is said.
- S5 Prevent errors: serious errors can't be made; after an error, nothing
  is lost and the way to recover is simple and specific.
- S6 Easy reversal: every action, or group of actions, can be undone, so
  that the user isn't afraid to explore.
- S7 Users in control: no surprises, no tedious entry of data, nothing
  hard to reach.
- S8 Short-term memory: nothing to carry from one screen to another nor to
  type twice.

### Primer: UI patterns

[Source](https://primer.style/product/ui-patterns/). The sizes, colors and
states of each component are in its page on primer.style.

- [Saving](https://primer.style/product/ui-patterns/saving/): saving is
  explicit for text fields, groups of check boxes and radios; automatic for
  toggle switches, segmented controls and single-choice menus. The two
  aren't mixed in one form. The button has a verb that says what it does
  (never "Done") and is never disabled; one main button per form. In a
  dialog it is at the bottom right, with Cancel on its left. After an error
  the data typed stay.
- [Forms](https://primer.style/product/ui-patterns/forms/): short labels (3
  words) in sentence case; a placeholder is not a label; the caption
  doesn't repeat it. Fields one under the other, as wide as their value,
  the related ones together. A finite set of values is chosen, not typed.
  Every wrong field says why and how to fix it; from 3 errors on, a summary
  at the top.
- [Loading](https://primer.style/product/ui-patterns/loading/): under 1 s
  show nothing; 1–3 s a spinner; from 3 s a progress bar; over 10 s the
  work goes in the background and the user goes on. The indicator is where
  the content will be, without moving the layout. Start, end and failure
  are said, also to a screen reader.
- [Messages](https://primer.style/product/ui-patterns/notification-messaging/):
  a Banner for the page, a section or an error in a dialog, at its top; an
  inline message next to the field or the button it is about. After an
  error in a dialog the dialog stays open. Success is said only when it
  isn't already seen.
- [Empty states](https://primer.style/product/ui-patterns/empty-states/):
  say why it is empty and what to do next, with one main action; for an
  error, a specific text without jargon.
- [Navigation](https://primer.style/product/ui-patterns/navigation/): the
  user always knows where they are; few elements; tabs right over their
  content, UnderlineNav first and SegmentedControl where it doesn't fit;
  keyboard order = visual order; leaving with unsaved changes warns.
- [Progressive disclosure](https://primer.style/product/ui-patterns/progressive-disclosure/):
  only where needed, without moving what the user is looking at. A chevron
  opens and closes, and shows which of the two it is; the kebab ("⋯") and
  the caret are for menus only.
- [Degraded experiences](https://primer.style/product/ui-patterns/degraded-experiences/):
  when a part fails the rest works; the part says so in its place, and
  never looks empty.

### Keyboard and accessibility

- [Keyboard accessibility of Windows apps](https://learn.microsoft.com/en-us/windows/apps/design/accessibility/keyboard-accessibility):
  what the pointer does, the keyboard does (Tab to reach it, Space or Enter
  to run it); in a list or a group the arrows; F6 and Shift+F6 between the
  parts of the window; shortcuts written in tooltips and help; the focus is
  always visible.
- [WCAG 2.2](https://www.w3.org/WAI/WCAG22/quickref/): the whole list, by
  level; the aim is A and AA. Often needed: nothing said by color alone
  (1.4.1), text contrast 4.5:1 (1.4.3), content shown on hover also on
  focus, and closed with Esc (1.4.13), time limits that can be held
  ([2.2.1](https://www.w3.org/WAI/WCAG21/Understanding/timing-adjustable.html)),
  name, role and state of every control (4.1.2).

### Where the sources disagree

- Shneiderman disables what can't be done; Primer doesn't. Here the main
  command is never disabled: clicked, it says what is missing.
- Primer advises against toasts. Here a `Toast` says how a command went,
  because it can be held, offers Undo and keeps the error until closed.
- Primer checks a field when it is left. Here a value is checked while it
  is typed, because its limits are known; what is about the whole value (a
  duplicate) is said when it is complete.
- Primer puts the button of a form at the bottom left. Here the command of
  a page is at the right of the footer, as in the dialogs.

## Usability (Nielsen, Shneiderman)

How the app behaves, by the principles of Nielsen's 10 heuristics (N) and
Shneiderman's 8 golden rules (S). Primer says how a screen looks; this
section says how it behaves. FontThings' CLAUDE.md has the same
principles: its tools (Fonts, Naming, Fix…) behave as this app does.

Before showing a new screen or a change of one (screenshots, a wheel, a
PR), go through the principles below and the rules at their source, and fix
what breaks one. The PR says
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
- A label never counts zero ("Write…", not "Write 0 changed fonts…").
- Not: a field name or an id as the only label.

### 3. Every change can be taken back (N3 · S6)

- Every change is one step of Undo and Redo (buttons with a tooltip that
  says what they take back; Ctrl+Z, Ctrl+Y and Ctrl+Shift+Z, not while
  typing in a field). A change that changes nothing is no step.
- A write over the fonts is a step too: see A write can be taken back.
- Going back to the start (Revert, Rebuild) is in a "Start over" menu,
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
  section 14 of the manual. A key is shown in a `Kbd` (`ui/kbd.tsx` =
  Primer's KeybindingHint).
- `WriteDialog` (`write-dialog.tsx`): the dialog of a write over the
  fonts; `pages/WriteDialog.tsx` gives it the choice of the selected
  fonts and shows the report afterwards. `Missing` (a title, a text, a
  button that gets there) is why a command can't run yet: WriteDialog
  shows it in the place of the choices.

## A write can be taken back

A write over the fonts keeps the bytes of each font before and after
(`history.py`, the same module as FontThings'; `Api._writes`: 10 steps,
1 GB). It ends the steps of the changes, as before, and is itself the step
Undo takes back when no change is left (`travel`): the fonts are put
back, the names wait again and the steps of the changes come back. The
report of the write has its Undo (`undoable`). Copies are no step; a font
changed since can't be put back.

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
