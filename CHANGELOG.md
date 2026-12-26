# Changelog

## Unreleased

- **Fonts:** **Recalculate from** is now **Detect style from**, in the toolbar, in the commands of the selected fonts and in the right-click menu: it reads the width, weight, slope and optical size in a name of the fonts. **Rebuild from the fonts…** is now **Read the fonts again…**. Only the labels change.
- **Naming options:** no optical size is left out of the names unless you choose one: **Optical size** in *Elidable words* starts from **None**. *Text* was left out, so *Acme Text* became *Acme*. A project with its options saved keeps the word it has. Needs `foundrytools-cli` 3.11.0.
- **Shorten long names:** the limits follow today's standards: 31 characters for nameID 1 (it was 27), 31 for nameID 4 without counting a final *Regular*, *Bold*, *Italic* or *Bold Italic*, 63 for nameID 6 (it was 29). Fewer names are shortened.
- **PostScript name:** a letter with an accent becomes the plain one (*Söhne* gives `Sohne`; it was `Shne`), and a warning says which characters changed or were left out. A font whose PostScript name would not be valid is not written, and the report says why.
- **Fonts:** a warning when Word on Windows shows several fonts with the same name, as it cuts the names at 31 characters: in the footer (**Same name in Word for N fonts**, with **Show these fonts**), in the table and in the write dialog. The fonts can be written all the same.

## 0.8.0

- **Other names:** a new page for the names that are not built from the family and the style: copyright, trademark, license, manufacturer, designer, their addresses, description, sample text, and the CFF notice and copyright. Each field changes the selected fonts, or all those shown. **Find and replace…**, **Strip spaces** and **Delete names…** act on them all, in every language. The changes wait for **Write**, are saved in `ftCLI_files/other_names.json` (which `ftcli assistant` does not read) and are steps of **Undo**.
- **Clean family names:** optical sizes written as numbers are recognized (*Acme 100*, *Acme 150*), and **Add all** puts all the proposed words in the styles mapping with one click.

## 0.7.0

- **Write:** **Rename the files to match the PostScript name** gives each file the PostScript name of its font, also when the font doesn't change. The dialog lists the new names first; a file never takes the place of another one, and a file that can't get its name keeps its own and says why. The project, **Undo**, **Redo** and **Revert** follow the new names. With copies in a folder, only the copies get them. When there is nothing to write, **Write…** offers to rename the files alone.
- **Fonts:** the last column shows the PostScript name, now and after writing, in the place of the full name. The arrow next to its title chooses between the two, and the choice is remembered.
- **Fonts:** the optical size can be set (in the commands of the selected fonts and in the right-click menu) even when no font has one yet. Before, its menu showed only when a font already had an optical size.
- **Clean family names** recognizes the optical sizes too: *Acme Caption* and *Acme Display*, whose fonts have no `STAT` table, become the family *Acme* with their optical sizes. The words that are not in the styles mapping (*Acme Micro*, *Acme 9pt*) are proposed for it.
- **Naming options:** **Super family** says how many fonts it changes, or why it changes none.
- **Fixed:** a PostScript-flavoured font in a file named `.ttf` is written over itself. It was saved as a new `.otf` file, and the old one stayed as it was.
- **Fixed:** the count of the fonts to change is the number of fonts that **Write** saves. A font where only the WWS consistent or the Regular flag, a flag of `head`, a Macintosh name or a CFF name changes was not counted, but it was written; an oblique font with an old `OS/2` table was counted for ever.

## 0.6.0

- **Menus:** the value in use has a check mark on the left, in every list, and is no longer in bold; the buttons that open a menu have a small triangle.
- **Fonts:** the Width, Weight, Slope and Optical size cells always show their arrow, not only with the pointer on the row.
- **Screen readers:** the lists say which value is in use.
- **Names:** nameID 1, 2, 16 and 17 are now called **Family name**, **Style name**, **OT family name** and **OT style name** (they were *Family*, *Subfamily*, *Typographic family* and *Typographic subfamily*), in the naming options, in Details and in the manual, as in FontThings. nameID 21 and 22 are **WWS family name** and **WWS style name**. In **Recalculate from**, *Family name + Subfamily name* is now **Family + style**, and a collision says *Same family and style*. Only the labels change.

## 0.5.0

- **Write:** a write over the fonts can be taken back. The report has an **Undo** button, and **Undo** in the toolbar (**Ctrl+Z**) does the same after it: the fonts get back the files they had, and the new names wait again in the table, with the changes made before the write as steps of Undo. **Redo** writes the fonts again. The last 10 writes are kept, up to 1 GB, while the folder is open; a font changed since can't be put back.
- **Fonts:** **Other…**, the last item of the Width, Weight, Slope and Optical size lists (in the cells, in the commands of the selected fonts and in the right-click menu), sets a value that is not in the styles mapping: a class or a style flag, with its long and short word. It is only for the fonts it is given to: the styles mapping does not change.
- **Recalculate** uses only the words of the styles mapping, written in any way: `Extra Bold`, `ExtraBold` and `extra-bold` are the same word (*Extra Bold* became *Bold*, *Extra Light* became *Light*). A name with a word that is not in the mapping is not guessed: the values are read from the font. Needs `foundrytools-cli` 3.9.1.
- **Help** in the header (the question mark): the list of the keyboard shortcuts, also with the **?** key, and the user manual, the ftcli documentation and the page of the project, opened in the browser.
- **Keyboard:** **Ctrl+O** opens a folder; **F6** and **Shift+F6** go from one part of the window to the next (header, toolbar, table, Details, footer). On macOS the tooltips and the list name the keys with ⌘ instead of Ctrl.
- **Details** shows the first font of the list until one is clicked, instead of an empty panel.
- **Family rows:** the row of a family is grey, with the name in semibold, as the rows of the groups in FontThings' tables.
- **Messages:** the message after a command no longer leaves while the pointer is on it, or while the keyboard is on its **Undo**: the 5 seconds start again when both have left.
- **Details:** the values of `OS/2`, `head`, `post` and the CFF names are named in words (*Weight class*, *Style flags*, *Italic angle*); the field is in the tooltip (`OS/2.usWeightClass`).
- **Footer:** *N fonts to change* instead of *N changed to write*: on opening a folder nothing was changed yet, these are the fonts that writing would change.
- **Write** is no longer disabled when there are name collisions or nothing to write. Clicked, it says what is missing: the list of the collisions, with **Show the fonts that collide** (it selects them in the table and brings the first one into view), or **Nothing to write**. The button says **Write…**, not *Write 0 changed fonts…*.
- **Write dialog:** the same as in FontThings. New: **Order the tables as the OpenType specification recommends** (on, as before) and **Update the modified date of the fonts written** (`head.modified`, off), both remembered. Copies asked without a folder: the field says so, in red. **Write only the selected fonts** can't be checked when none of the selected fonts changes.
- **Set family** and **Clean family names:** their buttons are no longer disabled with nothing typed or checked: they say what is missing.
- **Screen readers:** the table of the fonts is a grid: its rows have cells, each under its column title, the selected rows say so and the table says which font the arrow keys are on. Nothing changes on screen.
- **User manual:** [docs/manual.md](docs/manual.md) now has the screenshots of the PDF manual, so they show on GitHub too. The changelog no longer has screenshots.

## 0.4.0

- **Undo and Redo** in the toolbar, with **Ctrl+Z** and **Ctrl+Y** on every page: every change to the rows, the styles mapping and the naming options can be taken back, up to 100 steps. The tooltip says what Undo takes back, and the message after a command has an **Undo**. The steps end when another folder is opened, after **Revert** and after writing over the fonts.
- **Revert** is no longer in the footer: it is in the new **Start over ▾** menu of the toolbar, with **Rebuild from the fonts**.
- **Fonts:** with the Details panel open or in a narrow window, the commands for the selected fonts that don't fit in the table header go in a **More** menu, instead of going past the right edge.
- **Fonts:** a click on a row shows its font in Details and no longer selects or deselects it. Rows are selected with their check box, **Ctrl+click** and **Shift+click**; the font shown in Details has a blue bar on the left, and selected rows lose the blue mark (the light blue background stays).
- **Fonts:** the arrow keys, Home and End go from one font to another in Details (with Shift they select the rows on the way), **Space** selects the font shown and **Enter** opens Details.
- **Fonts:** the ✕ that deselects all is next to *N selected*, so it stays in sight when the Details panel leaves little room for the commands.
- **Fonts:** a command on several fonts says how it went: *Recalculated: 2 of 5 fonts changed*, or *nothing to change* when the fonts already had those values. The message stays 5 seconds.
- **Details:** the panel can be made wider or narrower by dragging its left edge; a double click brings back its usual width, and the width is remembered.
- **Details:** the WWS flag of `OS/2.fsSelection` is now named **WWS consistent**.
- **Fonts:** **Group by family** comes before **Only changed**, as in FontThings.
- **Fonts:** a saved project shows the fonts added to the folder since it was saved: they get their rows at the end, read from the fonts. Before, they were left out until **Rebuild from the fonts**.
- **Tables:** a click anywhere on a column title sorts by it, not only on its text.
- **Tables:** a column is never narrower than its title: the sort arrow no longer cuts the title of a narrow column short.

## 0.3.0

- **Styles mapping:** renaming the elidable word (Regular, Normal, Text) left the Naming options on the old word, which was no longer in the lists, and after **Recalculate** the new word was no longer left out of the names. Now the option takes the new word, and the rows that had the old one get the new words at once, so the names don't change; **Reset defaults** brings the old word back the same way. The other words still reach the rows on Recalculate.
- **Look:** the theme switch is now a segmented control as on GitHub (a grey track, the chosen theme on a white tab), and the **Details** toggle, when on, keeps the usual border instead of a dark one, as GitHub's selected buttons do.
- **Look:** the colors now all come from GitHub's Primer. In the dark theme menus and dialogs have GitHub's darker background, and the hover, selection, toggle and selection bar colors match GitHub's. Warnings, errors and the success label use Primer's yellow, red and green.
- **Look:** buttons as on GitHub: 32 px tall with 14 px text, a light shadow, a darker fill while pressed or while their menu is open, GitHub's colors when disabled (a pale green for **Write**), and a blue outline when focused from the keyboard.
- **Look:** fields as on GitHub: checkboxes have a darker border, the radio buttons in the Write dialog look the same on every system, and text fields are 32 px tall with 14 px text, a blue border and outline when focused, and a grey fill when disabled.
- **Look:** the **collision** and **skipped** labels as on GitHub: a colored border and text with no fill (red for **collision**, grey for **skipped**). The number of fonts beside the **Fonts** tab is in a grey pill, as GitHub's counters.
- **Look:** dialogs and menus as on GitHub: a light grey veil behind dialogs instead of a dark one, a title bar with a line under it and an **X** to close, 16 px margins; menus with rounder corners, GitHub's shadow and 32 px items with 14 px text. The message after writing is dark grey, as GitHub's bars.
- **Look:** the page tabs as on GitHub: dark text, the current page in semibold, a grey fill under the pointer and 14 px text.
- **Look:** **Only changed** and **Group by family** are switches as on GitHub: grey when off, blue with the knob on the right when on, so you see at a glance which ones are on.
- **Look:** text at 14 px as on GitHub (was 13 px), titles at 16 px. The status line under the table stays on one line and shortens its last message when the window is narrow.
- **Look:** GitHub's icons (Octicons) instead of lucide's: drawn for 16 px, some of them filled, as on GitHub.
- **Look:** the commands for the selected fonts are in the header of the table, in place of the column titles, as in GitHub's lists, instead of a dark bar floating over the table. The message after **Recalculate** covered that bar; now it covers nothing.
- **Fonts table:** the columns can be resized: drag the line between two column titles (double-click it to go back to the first width). The widths are remembered. The column titles have lines between them, and the arrow of a column you can sort by shows under the pointer, as in GitHub's tables.

## 0.2.0

- **Clean family names (experimental):** fonts without a typographic family keep weights and widths in the family name ("Barlow ExtraBold", "Barlow Condensed"), and the assistant added them again ("Barlow ExtraBold ExtraBold"). A bar above the fonts table now suggests the cleaner family; **Review…** lists each change with an example and applies the chosen ones. Only words at the end of a family are suggested, when they are the font's own width, weight, slope or optical size, or a styles mapping word that the PostScript name confirms. Words not in the styles mapping ("Hairline", "Compressed") are proposed for the mapping when the fonts that have them differ from the rest of the family in one class only. Nothing changes until applied.
- User manual: new section *Clean family names* in [docs/manual.md](docs/manual.md). The manual is now also a PDF with screenshots, [FontNamingAssistant-manual.pdf](https://github.com/ftCLI/FontNamingAssistant/blob/v0.2.0/docs/FontNamingAssistant-manual.pdf), attached to each release.

## 0.1.0

First release of Font Naming Assistant, a desktop app for the `ftcli assistant` workflow, built on `foundrytools-cli` 3.4.1 or later. Downloads for Windows (x64) and macOS (Apple silicon and Intel), plus a Python wheel; not published on PyPI. The builds are not code-signed: on Windows click **More info → Run anyway** in SmartScreen, on macOS right-click the app and choose **Open** the first time.

- **Fonts page:** one row per font with family, width, weight, slope and optical size; the names before and after, live. Rows grouped by family (or a flat table), filter, **Only changed**, selection with check boxes and Shift, a floating bar to edit the selected fonts, menus on each cell and on right-click.
- **Recalculate from** a name of the fonts (file name, family + subfamily, PostScript name, full name, CFF names) and **Rebuild from fonts**.
- **Name collisions** (same PostScript name, or same family and subfamily) listed in the footer and marked on the rows; **Write** stays disabled until they are solved.
- **Details panel:** every name record, the CFF names and the OS/2, head and post flags of a font, before and after.
- **Styles page:** the styles mapping (the words for widths, weights, slopes and optical sizes) with the fonts that use each entry.
- **Naming options page:** elidable words, linked styles (400/700 by default), name IDs and the other `ftcli assistant commit` options, with a live preview.
- **Write:** overwrite the fonts or write copies to a folder; only the changed fonts, or only the selected ones; fonts marked **Don't write** are skipped; a report at the end.
- **Project:** the same `ftCLI_files` folder as `ftcli assistant`, saved automatically after every edit; **Revert** and **Close folder**.
- Light, dark and system themes; Mona Sans and Monaspace Neon as interface fonts; app icon.
- User manual in [docs/manual.md](docs/manual.md).
