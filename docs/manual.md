# Font Naming Assistant: user manual

Font Naming Assistant names a family of fonts in one go: the family and style names in the `name` table, the style flags (bold, italic, oblique), and the weight and width classes. You describe each font in a table (its family, width, weight, slope and optical size), check what the names will become, and then write them to the fonts.

The app is a front end for the `ftcli assistant` workflow of [FoundryTools-CLI](https://github.com/ftCLI/FoundryTools-CLI). The names are built by the same code, and the project is the same `ftCLI_files` folder, so you can move between the app and the command line at any time.

- [1. Key ideas](#1-key-ideas)
- [2. Installing and starting the app](#2-installing-and-starting-the-app)
- [3. The window](#3-the-window)
- [4. Opening a fonts folder](#4-opening-a-fonts-folder)
- [5. The Fonts page](#5-the-fonts-page)
- [6. Detect style from](#6-detect-style-from)
- [7. Read the fonts again](#7-read-the-fonts-again)
- [8. Name collisions](#8-name-collisions)
- [9. The Details panel](#9-the-details-panel)
- [10. The Styles page](#10-the-styles-page)
- [11. The Naming options page](#11-the-naming-options-page)
- [12. The Other names page](#12-the-other-names-page)
- [13. Writing the fonts](#13-writing-the-fonts)
- [14. The project: autosave, Undo, Start over, Close folder](#14-the-project-autosave-undo-start-over-close-folder)
- [15. Keyboard shortcuts](#15-keyboard-shortcuts)
- [16. Troubleshooting](#16-troubleshooting)

## 1. Key ideas

**A row per font.** Each static font in the folder is a row with five values: **family**, **width**, **weight**, **slope** and, when the family has them, **optical size**. The names are not typed by hand: they are built from these values and from the naming options.

**Words.** Width, weight, slope and optical size are each a number or a kind plus two words, a short one and a long one: weight 700 is *Bold* (*Bd*), width 3 is *Condensed* (*Cn*), italic is *Italic* (*It*). The words come from the **styles mapping** (the Styles page). The long words go in the names; the short words are used only where you ask for them, or when a name is too long.

**Nothing is written to the fonts until you press Write.** Every edit changes the project, not the fonts. The project is saved at once in the `ftCLI_files` folder next to the fonts, so you can close the app and go on later. **Undo** (**Ctrl+Z**) takes back the last change, also a write over the fonts, and **Start over ▾ → Revert** puts the project back as it was when you opened the folder.

**The fonts are the starting point.** When a folder has no project yet, the rows are read from the fonts: the family from the `name` table, the classes from `OS/2`, the slope from the style flags. From then on the rows are the project's: the fonts are read again only when you ask (**Detect style from**, **Read the fonts again**).

## 2. Installing and starting the app

### The app (Windows and macOS)

The app comes as a zip: a folder with `Font Naming Assistant.exe` on Windows (x64), `Font Naming Assistant.app` on macOS (Apple silicon and Intel). Unzip it anywhere and start the app from there; nothing else is needed. On Windows the window uses WebView2, which is part of Windows 10 and 11.

The builds are not signed, so the system warns the first time:

- **Windows:** SmartScreen says *Windows protected your PC*. Click **More info**, then **Run anyway**.
- **macOS:** Gatekeeper says the app cannot be opened because the developer cannot be verified. Right-click (or Control-click) the app in the Finder, choose **Open**, then **Open** again in the dialog. On recent macOS versions you may have to allow it in **System Settings → Privacy & Security** instead (**Open Anyway**). This is needed only once.

### The Python package

The app is also a Python package, `font-naming-assistant`, which needs **Python 3.12 or later**. It is not on PyPI yet: install the wheel (`.whl`) attached to the release on GitHub:

```sh
pip install font_naming_assistant-0.9.0-py3-none-any.whl
font-naming-assistant
```

From the command line you can open a folder directly:

```text
font-naming-assistant [FOLDER] [-r]
```

| Option | What it does |
| --- | --- |
| `FOLDER` | Opens this fonts folder at start. |
| `-r`, `--recursive` | Includes the fonts in the subfolders (as **Open folder and subfolders…**). |
| `--version` | Prints the version. |

On Linux, pywebview needs GTK or Qt to show the window: see the [pywebview installation notes](https://pywebview.flowrl.com/guide/installation.html).

## 3. The window

The window opens maximized. Without a folder, it shows **Open folder…** and **Open folder and subfolders…**. With a folder open, it has three parts.

<img src="images/start.png" alt="The start screen." width="349">

*The start screen.*

**The header**, from left to right:

- the four pages: **Fonts** (with the number of fonts), **Styles**, **Naming options** and **Other names**;
- the theme switch: **System**, **Light**, **Dark** (System follows the operating system);
- **Help** (the question mark): **Keyboard shortcuts** shows the list of the keys (the **?** key does the same), **User manual** opens this manual, **ftcli documentation** the one of the command line, and **Font Naming Assistant on GitHub** the page of the project, all three in the browser;
- the name of the open folder (the whole path is in its tooltip);
- **Close folder**, and **Open folder… ▾** to open another folder (with or without its subfolders).

<img src="images/help-menu.png" alt="The Help menu." width="218">

*The Help menu.*

**The page.** The Fonts page is described in sections 5 to 9, the Styles page in section 10, the Naming options page in section 11, the Other names page in section 12.

<img src="images/fonts-family-set.png" alt="The Fonts page, with the families grouped. The footer counts the fonts to write and shows the collisions and the save status." width="800">

*The Fonts page, with the families grouped. The footer counts the fonts to write and shows the collisions and the save status.*

**The footer**, on every page:

- **N fonts to change** (the fonts that writing would change; **No fonts to change** when there are none), followed by **· N skipped** when some fonts are set not to be written, and by **· N shown** on the Fonts and the Other names pages when the filter hides some fonts;
- the collisions status: **No name collisions**, or **N name collisions: nothing can be written** in red (click it for the list, see section 8);
- the save status: **Changes saved in ftCLI_files**, or where the project comes from (see section 4), or why the last save failed;
- **Write N changed fonts…** (section 13).

<img src="images/dark.png" alt="The same page with the dark theme." width="800">

*The same page with the dark theme.*

## 4. Opening a fonts folder

Choose **Open folder…** and pick the folder that holds the fonts. **Open folder and subfolders…** also takes the fonts in all the subfolders.

- Only static fonts are listed: variable fonts are left out. OpenType (`.otf`) and TrueType (`.ttf`) fonts are read; web fonts (WOFF, WOFF2) too.
- A font that cannot be read is reported in a red box above the table, **N problems reading the project**: click it for the list. The other fonts are listed as usual.

The footer says where the rows come from:

| Footer text | Meaning |
| --- | --- |
| **New project: read from the fonts, nothing saved yet** | The folder had no `ftCLI_files/fonts_data.json`. The rows were read from the fonts. Nothing is written in the folder until your first change. |
| **Project in ftCLI_files** | The rows come from `ftCLI_files/fonts_data.json`: the project you (or `ftcli assistant`) left there. A font added to the folder since, which the project doesn't list, gets its row at the end, read from the font. |
| **Project from fonts_data.csv: it is saved as JSON** | The folder has only the `fonts_data.csv` of FoundryTools-CLI 1.x to 3.0. It is read, and saved as `fonts_data.json` at the first change. The CSV file is never deleted. |

<img src="images/fonts-new.png" alt="A new project, read from the fonts: each weight of Barlow is a family of its own (Barlow Light, Barlow Medium…), as the fonts name them, and Barlow Condensed gets “Condensed” twice." width="800">

*A new project, read from the fonts: each weight of Barlow is a family of its own (Barlow Light, Barlow Medium…), as the fonts name them, and Barlow Condensed gets “Condensed” twice.*

How a font is read into a row:

| Value | Read from |
| --- | --- |
| Family | The best family name of the font: the WWS family name (nameID 21), else the OT family name (16), else the family name (1). |
| Width | `OS/2.usWidthClass`, with its words from the styles mapping. |
| Weight | `OS/2.usWeightClass`, with its words from the styles mapping. |
| Slope | The oblique flag (`fsSelection` bit 9) gives **Oblique**; otherwise the italic flag gives **Italic**; otherwise **Upright**. |
| Optical size | The `STAT` table: the name of the single value of the `opsz` axis, when the font has exactly one (as static fonts cut from a variable font do). An elidable value (usually *Text*) gives no optical size. |

A class that the styles mapping has no words for (for example weight 450) uses the number as its words, until you add words for it on the Styles page.

Fonts without an OT family name (nameID 16) may have styles in their family name (*Barlow ExtraBold*): the app suggests cleaner families, see *Clean family names* in section 5.

## 5. The Fonts page

### The table

One row per font. The columns:

| Column | What it shows |
| --- | --- |
| Check box | Selects the row (see *Selecting fonts* below). On its own it does not decide what is written (see section 13). |
| **File** | The font file, relative to the folder. Grey when the font is skipped. |
| **Family** | Only when the table is not grouped by family (see below). |
| **Width**, **Weight** | The class and its long word, with the short word in brackets: `700 · Bold (Bd)`. |
| **Slope** | Italic, Oblique, or empty for upright. |
| **Optical size** | Only when at least one font has an optical size. To give the first one, select the fonts and use **Optical size ▾** (see *Changing the values* below): the column then shows. |
| **PostScript name · now → after writing** | The PostScript name (nameID 6) the font has now, struck through, and the one it will have after writing, in bold. The arrow next to the title chooses the name shown: **PostScript name** or **Full name** (nameID 4). When that name stays the same but something else changes, the name is in semibold followed by **N other changes**. A font that writing does not change shows only its name, in grey. |

Hover the last column for a summary: every name, class and flag that writing changes (`label (ID): now → after`, `usWidthClass: 5 → 4`), or *Writing changes nothing.*, then the warnings, and the other name it will get (the full name, or the PostScript name). Badges in this column: **collision** (section 8), **skipped** (see *Don't write* below), and a yellow warning triangle when writing the font gives a warning (for example a name longer than its limit) or when Word on Windows shows it with the same name as another font (section 8).

Click a column header, anywhere on it, to sort by it; click it again to reverse the order. Fonts with the same value stay sorted by file name. Drag the line between two column titles to make a column wider or narrower; double-click the line to give the column back its first width. The app remembers the widths, and the name shown in the last column, which takes the rest of the window.

<img src="images/name-column.png" alt="The menu of the last column: the name shown now and after writing." width="325">

*The menu of the last column: the name shown now and after writing.*

### Group by family

**Group by family** (on by default) puts the fonts under a header row for each family, with the number of fonts. The header row has:

- a check box that selects or deselects all the fonts of the family (it shows a dash when only some of them are selected);
- **Rename…**, shown when you hover the header: it sets a new family name for all the fonts of the family.

With **Group by family** off, the family is a column of its own, after the file.

<img src="images/ungrouped.png" alt="Group by family off: the family is a column." width="800">

*Group by family off: the family is a column.*

### Filter and Only changed

The filter box (**Ctrl+F**) shows only the fonts whose file, family, values or names (now or after writing) contain the text. **Only changed** shows only the fonts that writing would change.

The commands that act on "all the fonts" act on the fonts **shown**: the check box in the column header selects the fonts shown, **Ctrl+A** too, and **Detect style from** with nothing selected acts on the fonts shown.

<img src="images/selection-groups.png" alt="The fonts of six families selected with the check boxes of their header rows." width="800">

*The fonts of six families selected with the check boxes of their header rows.*

### Selecting fonts

- Click a row to show its font in the Details panel (section 9): the click does not select it.
- Click the check box of a row, or **Ctrl+click** the row (**Cmd+click** on macOS), to select it or deselect it. Several rows can be selected this way, one click each.
- **Shift+click**, on a row or on its check box, selects all the rows between the last row selected and this one.
- The check box in the column header selects all the fonts shown, or deselects them.
- **Ctrl+A** (**Cmd+A** on macOS) selects all the fonts shown; **Escape** clears the selection.

Selected rows have a light blue background. The font shown in Details has a blue bar on the left. The selection only says which fonts the next command acts on: it is not saved, and it decides which fonts are written only if you choose **Write only the selected fonts** when writing (section 13).

### Changing the values

**One font, or the selected fonts, from the table.** A Width, Weight, Slope or Optical size cell has an arrow: click the cell to choose a value from the list (the current one has a check mark). If the row is selected, the value goes to **all the selected rows**; if it is not, only to that row.

The lists come from the styles mapping: the weights and widths it has, *Upright / Italic / Oblique*, and *None* plus the optical sizes. Choosing a value also sets its words, so the names use the words the mapping has now.

<img src="images/cell-menu.png" alt="The menu of a Weight cell." width="208">

*The menu of a Weight cell.*

**Other values.** For a style that is not in the styles mapping, or that the names can't tell apart, choose **Other…**, the last item of the list. It opens a dialog where you type the class (width 1 to 9, weight 1 to 1000) or, for a slope, the style flag (Italic or Oblique), with a long and a short word; an optical size has only the words. The value goes to that font, or to all the selected ones, and the styles mapping does not change. The two words are both needed: the names use the longer one, and the shorter one where a short word is asked for. A font with such a value has the check mark on **Other…** in its list. **Detect style from** and **Read the fonts again** replace it, so type it after them.

<img src="images/other-weight.png" alt="Other weight: a class and two words for this font only." width="257">

*Other weight: a class and two words for this font only.*

**The family.** With the table grouped, use **Rename…** on the family header. Without grouping, click the Family cell. Both open **Set family**: type the name and press Enter. The family is the part of the names before the style words: for *Acme Sans Condensed Bold*, the family is *Acme Sans* and *Condensed* comes from the width. An empty family is not accepted: the field says so.

<img src="images/family-dialog.png" alt="Set family: the six Barlow families become one." width="257">

*Set family: the six Barlow families become one.*

**The commands in the table header.** When fonts are selected, the header of the table shows the commands for them in place of the column titles, as on GitHub. The column titles, and sorting by them, come back when nothing is selected.

| Command | What it does |
| --- | --- |
| **N selected** | How many fonts the commands act on. The **✕** next to it deselects all. |
| **Family…** | Sets the family of the selected fonts. |
| **Width ▾**, **Weight ▾**, **Slope ▾**, **Optical size ▾** | Set that value for all the selected fonts. When they all have the same value, the button shows it; with no value (upright, no optical size) it keeps its name. |
| **Detect style from ▾** | Detects the style of the selected fonts in one of their names (section 6). |
| **Don't write** / **Write again** | Sets the selected fonts to be skipped when writing, or to be written again (see below). |
| **More ▾** | Only when the commands don't all fit, with the Details panel open or in a narrow window: the last ones go in this menu. |

A command on several fonts says how it went in a message at the bottom of the window: *Style detected: 2 of 5 fonts changed*, *Weight: all 3 fonts changed*, or *Style detected: nothing to change in the 2 fonts* when the fonts already had those values. **Don't write** and **Write again** say how many fonts they mark. A value chosen in one cell shows itself and gives no message. The message leaves after 5 seconds, but stays as long as the pointer is on it, or the keyboard is on its **Undo**.

<img src="images/selection-bar.png" alt="The commands for the selected fonts, in the table header." width="800">

*The commands for the selected fonts, in the table header.*

**The right-click menu** has the same commands for the selected fonts: **Set family of…**, the **Width**, **Weight**, **Slope** and **Optical size** submenus, **Detect style from**, and **Don't write** / **Write again**. Right-clicking a row that is not selected selects it alone first.

<img src="images/context-menu.png" alt="The right-click menu, with the Detect style from submenu." width="391">

*The right-click menu, with the Detect style from submenu.*

### Clean family names (experimental)

Fonts without an OT family name (nameID 16) give the app their nameID 1, where the styles that are not Regular, Italic, Bold or Bold Italic are part of the family: *Barlow ExtraBold*, *Barlow Condensed*. Each weight then becomes a family of its own, and the app adds the style again: *Barlow ExtraBold ExtraBold*, *Barlow Condensed Condensed Bold*. Static fonts downloaded from the Google Fonts web API are often like this.

When some families look like this, a blue bar above the table says how many (**N family names already contain a style word**), with an example. **Dismiss** hides it until the folder is opened again; **Review…** opens **Clean family names**:

<img src="images/family-names-banner.png" alt="The bar above the table, for the Barlow fonts from Google Fonts." width="800">

*The bar above the table, for the Barlow fonts from Google Fonts.*

- **Families**: each family that can be cleaned, with the new family, the number of fonts, why, and the full name of one font before and after. All are checked; uncheck the ones to leave as they are. **Apply to N fonts** sets the new families. Nothing changes until you apply.
- **Words for the styles mapping**: words that are not in the styles mapping but look like a style, with a button to add them (see below).
- **N words left in the family**: words that look like styles but are left, and why.

<img src="images/family-names-dialog.png" alt="Clean family names: the Barlow weights and Barlow Condensed become one family, Barlow." width="449">

*Clean family names: the Barlow weights and Barlow Condensed become one family, Barlow.*

Only the words at the **end** of a family are considered, never the whole family, and spaces and case are ignored (*Semi Condensed* is *SemiCondensed*). A word is removed when:

1. it is a word (short or long) of the font's own width, weight, slope or optical size in the styles mapping: *Barlow ExtraBold* at weight 800, *Barlow Condensed* at width 3. The app adds it back where it belongs, so *Barlow Condensed* keeps *Condensed* in its names, now from the width;
2. it is a word of the styles mapping that the font's values do not explain, the PostScript name has it after the dash, and the font has no value of that kind yet (for example *Barlow Poster* without an optical size, PostScript name *Barlow-Poster*). The font gets the value (optical size *Poster*). When the font already has another value (*Barlow Bold* at weight 400), the word is left and listed;
3. it is an optical size of the styles mapping, and the fonts of the folder have at least two optical sizes after the same family (*Acme Caption* and *Acme Display*). The fonts get their optical size and become one family, *Acme*. One optical size alone (*Roboto Text*) is left.

A word that is **not** in the styles mapping (*Barlow Hairline* at weight 100, *Barlow Compressed* at width 2) is proposed for the mapping when other fonts of the folder have the rest of the family (*Barlow*) and the fonts with the word differ from them in one class only. **Add to the mapping** adds it for that class; when the class already has words (width 2 is *ExtraCondensed*), the button is **Use instead of ExtraCondensed** and replaces them. The styles mapping is the project's: every font of that class gets the new word. After that, the family is in the list of families to clean, checked. In a family with at least two optical sizes, a word that is not in the mapping (*Acme Micro*, *Acme 9pt*) is proposed as an optical size, added at the end of the list. Numbers alone are optical sizes too (*Acme 100*, *Acme 150*), when two of them have a font of the same weight, width and slope: in *Univers 45* and *Univers 55* the number is the weight, and it is left. **Add all N**, over the list, adds together the words that don't replace another one. Words with nothing to go by (*Barlow Backslant*, or *Brand Hairline* with no other *Brand* font) stay in the family.

Families whose real name ends with such a word (*Roboto Mono*, *Big Shoulders Display*, *Black Ops One*) are not touched, as long as the word is not the font's own class. When it is, uncheck the family before applying.

### Don't write: skipped fonts

**Don't write** marks fonts to be left out when writing. They stay in the table, in grey, with the **skipped** badge, and the footer counts them (**· N skipped**). Skipped fonts:

- are not written, even if their names change;
- are not checked for name collisions;
- keep their values, so you can still edit them.

**Write again** puts them back. The mark is saved in the project (it is the `selected` value of `fonts_data.json`, the same one `ftcli assistant` uses).

<img src="images/skipped.png" alt="Lora marked Don't write: grey, with the skipped badge, and counted in the footer." width="800">

*Lora marked Don't write: grey, with the skipped badge, and counted in the footer.*

Use it for fonts that are already fine or that belong to another family. To write a family in parts just once, select the fonts and use **Write only the selected fonts** instead (section 13).

### What "changed" means

A font **changed** is a font that writing would change: one of the names the app writes (nameID 1 to 6, 16, 17, 21, 22), in the Windows or in the Macintosh records, `usWeightClass`, `usWidthClass`, one of the style flags (bold, italic, oblique, regular and WWS consistent in `OS/2`, bold and italic in `head`) or, with **Write CFF names** on, a CFF name differs from what it has now. So does a name changed on the page Other names (section 12). This is what the footer counts (**N fonts to change**, among the fonts not skipped), what **Only changed** shows and what **Write** writes. A font whose PostScript name changes from `AcmeSans-It` to `AcmeSans-Italic`, with the same full name, is changed too.

## 6. Detect style from

**Detect style from** reads a name of each font again, recognizes the style words in it, and sets width, weight, slope and optical size from them. It is the quickest way to fix many rows at once when the fonts' classes or flags are wrong but their names (or file names) are right, or after you add words to the styles mapping.

### Where it is and which fonts it acts on

- **Detect style from ▾** in the toolbar above the table. It acts on the **selected** fonts; with nothing selected, on **all the fonts shown** (all the fonts, unless the filter or **Only changed** hides some). The top of its menu says which: *N selected fonts*, *All N fonts* or *The N fonts shown*.
- **Detect style from ▾** in the table header, and **Detect style from** in the right-click menu: on the selected fonts.

<img src="images/recalc-menu.png" alt="Detect style from with nothing selected: the top of the menu says it acts on all the fonts." width="191">

*Detect style from with nothing selected: the top of the menu says it acts on all the fonts.*

<img src="images/recalc-menu-selected.png" alt="With one font selected, it acts on that font only." width="214">

*With one font selected, it acts on that font only.*

The style of skipped fonts is detected too when they are among the fonts it acts on; their **Don't write** mark does not change.

### The sources

You choose which name of the font to read:

| Source | The text read | Example |
| --- | --- | --- |
| **File name** | The file name, without the extension. | `AcmeSans-CondensedBoldItalic` |
| **Family + style** | The family and style, joined by a dash: nameID 21 and 22 when the font has them, else 16 and 17, else 1 and 2. | `Acme Sans-Condensed Bold Italic` |
| **PostScript name** | nameID 6. | `AcmeSans-CondensedBoldItalic` |
| **Full font name** | nameID 4. | `Acme Sans Condensed Bold Italic` |
| **CFF fontNames** | The font name in the `CFF` table. | `AcmeSans-CondensedBoldItalic` |
| **CFF FullName** | The FullName of the `CFF` table. | `Acme Sans Condensed Bold Italic` |

The two CFF sources are for PostScript-flavoured fonts (`.otf` with a `CFF` table). For TrueType fonts they read **Family + style** instead.

All the sources read the font **as it is on disk now**, not the project: if you have already written the fonts, the names read are the new ones. The same goes for **File name** after the files were renamed (section 13).

### How the words are recognized

The styles mapping is the dictionary: only its words are styles, and nothing is guessed.

1. **The family name is removed** from the text first: the one of the row or, if that finds nothing, the one in the font. With the family *Acme Sans*, `AcmeSans-CondensedBoldItalic` leaves `CondensedBoldItalic`. In a name like `Family-Style`, what follows the dash is tried too, for when the family name in it is another one.
2. **The rest must be made only of words of the styles mapping**, short and long words alike. Case, spaces, dashes, dots and underscores don't count: `ExtraBold`, `Extra Bold` and `extra-bold` are the same word. The longest words win: in `ExtraBoldItalic` the words are *ExtraBold* and *Italic*, even if *Extra* is a word too.
3. **If something is left that is not in the mapping, no word is recognized**, and all the values are read from the font (see below). `Acme-DemiBold.otf` is not taken for *Bold*: it is a style only if one of the two words of a weight is *DemiBold*.
4. **Two different weights in the same name** (`Light Bold`), or two widths, count as none: that value is read from the font.

Your own style names go on the Styles page: add them there, then detect the style again. For a single font whose name the words can't tell, set the value by hand with **Other…** (section 5).

### What it sets, and what it overwrites

| Value | Found in the text | Not found in the text |
| --- | --- | --- |
| Weight | The class of the word, with its words. | **The `usWeightClass` of the font**, with its words. |
| Width | The class of the word, with its words. | **The `usWidthClass` of the font**, with its words. |
| Slope | Italic or Oblique. | The italic and oblique flags of the font. |
| Optical size | The optical size of the word. | The optical size in the font's `STAT` table, or none. |

Two consequences:

- **A value that is not in the text is read from the font, not kept from the row.** If you set a font's weight to 300 by hand and then detect the style from a file name that has no weight word (`AcmeSans-Italic`), the weight goes back to the font's `usWeightClass`. Detect the style first, then make your edits by hand.
- **Detect style from never makes a font upright.** A font becomes italic (or oblique) when either the text or the font's flags say so. To make an italic font upright, set its slope to *Upright* by hand.

What Detect style from does **not** touch: the **family**, the **Don't write** mark, the styles mapping and the naming options. A font that cannot be read is listed in the problems box and left as it was.

### Example

The family *Acme Sans*, with weights set wrongly in the fonts (all `usWeightClass` 400, no italic flag), and correct file names:

| File | Before | After **Detect style from → File name** |
| --- | --- | --- |
| `AcmeSans-Light.otf` | 400 · Regular | 300 · Light |
| `AcmeSans-LightItalic.otf` | 400 · Regular | 300 · Light, Italic |
| `AcmeSans-SemiBold.otf` | 400 · Regular | 600 · SemiBold |
| `AcmeSans-Text.otf` | 400 · Regular | 400 · Regular (no weight word: read from the font) |

## 7. Read the fonts again

**Start over ▾ → Read the fonts again…** (toolbar, with a confirmation) throws the rows away and reads all of them again from the fonts, exactly as when a folder without a project is opened (see the table in section 4).

<img src="images/rebuild-dialog.png" alt="It asks first." width="257">

*It asks first.*

What it does:

- **every row is read again**: family, width, weight, slope and optical size come back to what the fonts have now. **All the edits to the rows are lost, the family names too**;
- **every font is set to be written again**: the **Don't write** marks are cleared;
- **the list of fonts is read again** from the folder: fonts added since the project was made appear, fonts deleted or renamed disappear. With a folder opened with its subfolders, the subfolders are read too;
- the words of the rows are taken from the styles mapping as it is now.

What it keeps: the **styles mapping** and the **naming options**.

Like every change, the rows read again are saved at once, and **Undo** brings back the rows as they were just before (section 14).

When to use it:

- the folder changed: fonts were added, removed or renamed;
- you want to start the rows over, from what the fonts say;
- after writing, to see the fonts as they are now (the rows then match the fonts, and nothing is left to write).

### Detect style from or Read the fonts again?

| | Detect style from | Read the fonts again |
| --- | --- | --- |
| Fonts it acts on | The selected fonts, or all the fonts shown | All the fonts of the folder |
| Reads | One name of each font (you choose which), plus its classes and flags where the name says nothing | The classes, flags, family name and `STAT` of each font |
| Family | Kept | Read from the font (your changes are lost) |
| Width, weight, slope, optical size | From the words in the name; else from the font | From the font |
| Don't write marks | Kept | Cleared |
| Fonts added to or removed from the folder | Not seen | Added and removed |
| Styles mapping, naming options | Kept | Kept |

In short: **Detect style from** fixes the values of some fonts from their names; **Read the fonts again** starts the whole project over from the fonts.

## 8. Name collisions

Two fonts must not end up with the same names, or applications would take one for the other. When two fonts that are not skipped would get:

- the same **PostScript name** (nameID 6), or
- the same **family and style** (nameID 16 and 17, or 1 and 2 where 16 and 17 are not written),

the footer says **N name collisions: nothing can be written**. Click the footer text for the list: `Same PostScript name 'AcmeSans-Bold' for: AcmeSans-Bold.otf, AcmeSans-Heavy.otf`. In the table, the fonts whose new full name or PostScript name is the same as another's get the **collision** badge.

**Write** stays enabled: clicked, it writes nothing and shows the same list, with **Show the fonts that collide**. That button goes to the Fonts page, clears the filter, selects the fonts that collide and brings the first one into view.

<img src="images/collision.png" alt="Barlow Medium set to 400 by mistake: it collides with Barlow Regular." width="800">

*Barlow Medium set to 400 by mistake: it collides with Barlow Regular.*

<img src="images/collisions-menu.png" alt="The list of the collisions, from the footer." width="800">

*The list of the collisions, from the footer.*

<img src="images/write-collisions.png" alt="Write with name collisions: nothing is written, and the dialog says why." width="385">

*Write with name collisions: nothing is written, and the dialog says why.*

### Fonts that Word shows with the same name

Word on Windows shows only the first 31 characters of the OT family and style names (nameID 16 and 17): *Acme Grotesque Display Condensed Light* and *Acme Grotesque Display Condensed Medium* look the same in its menu. When there are no collisions but some fonts are cut alike, the footer says **Same name in Word for N fonts**: click it for the list, and for **Show these fonts**, which selects them. They have the yellow triangle in the table, and the write dialog lists them too.

<img src="images/same-name-in-word.png" alt="Three fonts that Word shows with the same name, from the footer." width="800">

*Three fonts that Word shows with the same name, from the footer.*

It is only a warning: the fonts can be written. A shorter family name, or the short words for nameID 16 or 17 (section 11), make the names differ within 31 characters.

Collisions usually come from:

- two fonts with the same weight, width, slope and optical size (for example two weights left at 400 because their files have no weight word): give each its own value;
- two classes with the same words in the styles mapping (for example 850 and 900 both *Black*): change the words on the Styles page, then detect the style again or set the values again;
- an elidable word that removes the difference (for example optical size *Text* chosen as the word to leave out, next to a font without optical size): see the elidable words in section 11;
- short words used where they are the same for two values.

If one of the two fonts should not be written at all, mark it **Don't write**: skipped fonts are not checked.

## 9. The Details panel

**Details** in the toolbar (**Ctrl+I**) opens a panel on the right with the details of one font: the last one you clicked, or the first selected one, or the first of the list until you click one. A click on a row shows its font without selecting it, and the arrow keys go from one font to the next.

<img src="images/details.png" alt="The Details panel of Barlow SemiBold Italic." width="800">

*The Details panel of Barlow SemiBold Italic.*

At the top: the file, the kind of outlines (TrueType, PostScript CFF or CFF2), the number of glyphs and the family. Below, what the font has now and what it will have after writing, as **old → new** (struck through, then in bold):

| Section | What it shows |
| --- | --- |
| **Names written** | The name IDs the app writes: 1, 2, 3, 4, 5, 6, 16, 17, 21, 22. A name that writing removes says *removed*. |
| **Other names** | The other name records (copyright, designer, license…), one line each, closed until you open it. Writing never changes them. |
| **CFF names** | For PostScript fonts: PostScript name (`FontName`), Full name, Family name, Weight, Version, Notice, Copyright. When **Write CFF names** is off in the naming options, they do not change, and the section says so. |
| **OS/2** | Weight class (`usWeightClass`), Width class (`usWidthClass`), Style flags (`fsSelection`: the bits that are set), Vendor (`achVendID`), Embedding (`fsType`), Version. |
| **head** | Style flags (`macStyle`), Revision (`fontRevision`). |
| **post** | Italic angle (`italicAngle`), Fixed pitch (`isFixedPitch`). |

The values are named in words; point at a name to read the field of the table it is in (`OS/2.usWeightClass`).

Each section says how many values change. Two options above the sections:

- **Only what changes** hides the values that stay as they are;
- **Other platforms** (shown when the font has them) also lists the name records other than Windows English, for example the Macintosh ones.

Drag the left edge of the panel to make it wider or narrower (up to half of the window); a double click on the edge brings back its usual width. The app remembers the width.

The warnings that writing would give are at the bottom. The panel is computed by running the real write on a copy of the font in memory: what it shows is what **Write** does.

## 10. The Styles page

The styles mapping holds the words of the names: two words, short and long, for each weight class, each width class, the italic and oblique slopes and each optical size. It is used to:

- give words to the values chosen in the table;
- recognize words in **Detect style from** (section 6);
- fill the lists of the table and of the naming options.

It is saved in `ftCLI_files/styles_mapping.json`, the same file that `ftcli assistant` uses.

The list on the left has the four kinds, with the number of entries. A yellow triangle marks a kind with classes used by the fonts but missing from the mapping.

| Kind | Entries |
| --- | --- |
| **Weights** | A `usWeightClass` (1 to 1000) and its words. |
| **Widths** | A `usWidthClass` (1 to 9) and its words. |
| **Slopes** | Italic and Oblique: their words only. |
| **Optical sizes** | Words only, in order from the smallest size to the largest. |

Each entry shows **Short word**, **Long word**, **Fonts** (how many fonts use it; hover for the list) and **Example** (the family followed by the long word). To edit an entry, click a word and type; the change is saved when you leave the field or press Enter. Of the two words, the shorter one is always taken as the short word.

- **Add** adds an entry (the next weight, +50, or the next width).
- The bin icon, shown when you hover an entry, removes it. Weights and widths must keep at least one entry.
- **Reset defaults** puts back the default entries of the kind shown.
- **Used by the fonts, without words**: when fonts use a class that has no entry, a yellow box lists it with the number of fonts; click it to add an entry for it, then type its words.

<img src="images/styles-missing.png" alt="After removing 600: the fonts that use it are listed, with a button to add it back." width="800">

*After removing 600: the fonts that use it are listed, with a button to add it back.*

A class cannot be used twice, and an entry needs both words.

<img src="images/styles-weights.png" alt="The weights of the styles mapping." width="800">

*The weights of the styles mapping.*

The default mapping:

| Weight | Words | Width | Words |
| --- | --- | --- | --- |
| 250 | Th / Thin | 1 | UltCn / UltraCondensed |
| 275 | XLt / ExtraLight | 2 | XCn / ExtraCondensed |
| 300 | Lt / Light | 3 | Cn / Condensed |
| 350 | Bk / Book | 4 | SCn / SemiCondensed |
| 400 | Rg / Regular | 5 | Nor / Normal |
| 500 | Md / Medium | 6 | SExp / SemiExpanded |
| 600 | SBd / SemiBold | 7 | Exp / Expanded |
| 700 | Bd / Bold | 8 | XExp / ExtraExpanded |
| 800 | XBd / ExtraBold | 9 | UltExp / UltraExpanded |
| 850 | Hvy / Heavy | | |
| 900 | Blk / Black | | |
| 950 | Ult / Ultra | | |

Slopes: It / Italic, Obl / Oblique. Optical sizes: Caption, Small, Text, Subhead, Display, Headline, Poster (short words Capt, Sm, Txt, Subh, Disp, Hdln, Pstr). Thin and ExtraLight are 250 and 275, not 100 and 200, on purpose: old Windows versions make fonts with a weight class below 250 look bold.

**Changing the words does not change the rows.** The rows keep the words they were given. To apply the new words, set the values again in the table or with the commands in its header, or use **Detect style from**.

Only the elidable word (section 11) follows at once: rename *Normal* to *Standard* in the widths, and the Width option becomes *Standard*, and so do the rows that had *Normal*, so it is still left out of their names. **Reset** of the widths brings *Normal* back the same way.

## 11. The Naming options page

The naming options decide how the names are built from the rows. They are saved in `ftCLI_files/assistant_options.json` when they differ from the defaults; `ftcli assistant commit` reads the same file.

On the left, the four sections; a blue dot marks a section changed from the defaults, and **Reset** puts back its defaults. On the right, the **Preview**: pick a font, and see every name, class and flag it will get with the options as they are now, and how many fonts change.

<img src="images/options-elidable.png" alt="Naming options: the elidable words, with the preview on the right." width="800">

*Naming options: the elidable words, with the preview on the right.*

The examples below are for a family *Acme Sans* with the default options, unless said otherwise.

### Elidable words

The elidable words are left out of the names, as people say *Acme Sans Italic*, not *Acme Sans Regular Italic*.

| Option | Default | Effect |
| --- | --- | --- |
| **Width** | Normal | Left out of all the names. Width 5 gives *Acme Sans Bold*, not *Acme Sans Normal Bold*. |
| **Weight** | Regular | Left out of the style when another word is there: *Acme Sans Italic*. Alone it stays: *Acme Sans Regular*. |
| **Optical size** | None | Every optical size is in the names: *Acme Sans Text*, *Acme Sans Caption*. A font of the standard size has no optical size, so no word to leave out. Choose a word (*Text*) to leave it out of all the names. |
| **Keep it in the names** | off | Keeps that word in the names anyway: with it on for Width, *Acme Sans Normal Regular*. |

The word is compared with the long word of each font, without regard to case. Each list offers the long words of the styles mapping; when that word is renamed on the Styles mapping page, the option takes the new word.

### Linked styles

**Link a regular and a bold weight** (on by default, 400 and 700) makes the two weights, and their italics, one style-linked family (*RIBBI*: Regular, Italic, Bold, Bold Italic), as old applications (Word's font menu, for example) show families:

- the two weights share the family name (nameID 1), without the weight word;
- the bold weight gets the bold flags (`fsSelection` and `macStyle`) and the style name *Bold* or *Bold Italic*;
- every other weight has its weight word in nameID 1, and style name *Regular* or *Italic*.

Only the bold weight of the pair gets the bold flag: a font marked bold in the project but not linked has the flag cleared (the report says so).

| Font | nameID 1 | nameID 2 | nameID 4 | Bold flag |
| --- | --- | --- | --- | --- |
| 400 | Acme Sans | Regular | Acme Sans Regular | no |
| 400 Italic | Acme Sans | Italic | Acme Sans Italic | no |
| 700 | Acme Sans | Bold | Acme Sans Bold | yes |
| 700 Italic | Acme Sans | Bold Italic | Acme Sans Bold Italic | yes |
| 300 | Acme Sans Light | Regular | Acme Sans Light | no |
| 600 Italic | Acme Sans SemiBold | Italic | Acme Sans SemiBold Italic | no |

<img src="images/options-linked.png" alt="Linked styles: 400 and 700 by default." width="800">

*Linked styles: 400 and 700 by default.*

Choose other weights for families whose regular and bold are not 400 and 700. With **300** and **600**, *Acme Sans Light* and *Acme Sans SemiBold* become the regular and bold of nameID 1 *Acme Sans*. With linking off, no font gets the bold flag and every weight has its own nameID 1 (*Acme Sans Regular*, *Acme Sans Bold*…).

The OT family name and OT style name (16 and 17) are the same in all cases: *Acme Sans* and *Light*, *Bold Italic*… Applications that read them group all the weights in one family.

### Name IDs

The table lists the names the app writes, with one row each:

| Name ID | Name | Example (700 Italic, width 3) |
| --- | --- | --- |
| 1 | Family name | Acme Sans Condensed |
| 2 | Style name | Bold Italic |
| 3 | Unique ID | 1.000;ACME;AcmeSansCondensed-BoldItalic |
| 4 | Full name | Acme Sans Condensed Bold Italic |
| 5 | Version | Version 1.000 |
| 6 | PostScript name | AcmeSansCondensed-BoldItalic |
| 16 | OT family name | Acme Sans Condensed |
| 17 | OT style name | Bold Italic |
| 21 | WWS family name | (see *Super family* below) |
| 22 | WWS style name | (see *Super family* below) |

<img src="images/options-nameids.png" alt="The name IDs: which are written and where the short words go." width="800">

*The name IDs: which are written and where the short words go.*

- **Write**: uncheck a name ID to leave it as it is in the font. An excluded nameID 4 or 6 keeps the font's value, which nameID 3 and the CFF names then use.
- **Short width / weight / slope / optical size**: use the short word of that kind in that name ID. For example **Short weight** and **Short slope** in nameID 6 give `AcmeSansCondensed-BdIt`. Only the name IDs where a short word makes sense have a check box.

Other things to know about the names written:

- nameID 3 is `version;vendor;PostScript name`, from `head.fontRevision` and `OS/2.achVendID`; nameID 5 is `Version` plus the revision with three decimals, followed by what the old version string had after a semicolon, if anything.
- nameID 16 and 17 are removed when they are the same as nameID 1 and 2 (for 400, 700 and their italics with the default options), as the OpenType specification recommends.
- nameID 21 and 22 are written only when needed (see *Super family*); otherwise they are removed.
- The names are written for Windows (platform 3). Macintosh names (platform 1) are updated only when the font already has them.
- The PostScript name keeps only the characters allowed there: no spaces, no `[](){}<>/%`, no `.,:;-` (except the dash between family and style). A letter with an accent becomes the plain one (*Café* gives `Cafe`, *Söhne* gives `Sohne`), and a warning says so. Letters that have no plain one, such as the Cyrillic ones, are left out, with a warning. The CFF names follow the same rule. The other names keep their accents.
- A font whose PostScript name would not be valid (longer than 63 characters, or with no character of the family name left) is not written: the report says **failed**, with the reason.

### Other options

| Option | Default | Effect |
| --- | --- | --- |
| **Shorten long names** | on | When nameID 1 or nameID 4 is longer than 31 characters (for nameID 4 a final *Regular*, *Bold*, *Italic* or *Bold Italic* is not counted), or nameID 6 longer than 63, use the short words, one kind at a time (slope, then weight, optical size, width) until the name fits. With it off, the long names are written and a warning is given. |
| **Super family** | off | Width and optical size words go in the style names instead of the family names, so that all the widths are one family in applications that read nameID 16. |
| **Oblique is not italic** | off | Oblique fonts don't get the italic flags, and *Oblique* goes in nameID 1. For families that have both italic and oblique fonts. |
| **Alternative unique ID** | off | nameID 3 as `Manufacturer: Family-Style: Year` (manufacturer from nameID 8 or 9, else the vendor ID; year of `head.created`). |
| **Write CFF names** | off | For PostScript fonts, also write the names of the `CFF` table: FontName (= nameID 6), FullName (= nameID 4), FamilyName, Weight (the long weight word) and version. |

<img src="images/options-other.png" alt="The other options." width="800">

*The other options.*

**Shorten long names**, for *Acme Grotesque Display*, width 2, weight 800, Italic:

| | Off | On |
| --- | --- | --- |
| nameID 1 | Acme Grotesque Display ExtraCondensed ExtraBold | Acme Grotesque Display XCn XBd |
| nameID 4 | Acme Grotesque Display ExtraCondensed ExtraBold Italic | Acme Grotesque Display XCn XBd Italic |
| nameID 6 | AcmeGrotesqueDisplayExtraCondensed-ExtraBoldItalic | the same (50 characters: up to 63 it is not shortened) |

**Super family**, for width 3, 700 Italic:

| | Off | On |
| --- | --- | --- |
| nameID 16 | Acme Sans Condensed | Acme Sans |
| nameID 17 | Bold Italic | Condensed Bold Italic |
| nameID 6 | AcmeSansCondensed-BoldItalic | AcmeSans-CondensedBoldItalic |

nameID 1 keeps the width (*Acme Sans Condensed*), so that old applications still see each width as a family.

Under the option the page says how many fonts it changes. Only the fonts with a width or an optical size in their names change: with **No effect now**, set the width or the optical size of the fonts in Fonts, or clean the family names when the word is only there (*Acme Caption*, see section 5). The change shows in the PostScript name (the last column of the Fonts page) and in the OT family and OT style names (in Details, and in the preview next to the options); the full name (nameID 4) often stays the same.

With **Super family** and an optical size, nameID 17 holds a word that is not a weight, width or slope (*Condensed Caption*). The font is then not *WWS-consistent*: the app clears `fsSelection` bit 8 and writes nameID 21 and 22 (*Acme Sans Caption* and *Condensed*), as in the OpenType specification. In every other case bit 8 is set and nameID 21 and 22 are removed. Bits 8 and 9 exist only in `OS/2` version 4 and later: for older fonts they are not set, and an oblique font gives a warning.

**Oblique is not italic**, for an oblique 400:

| | Off | On |
| --- | --- | --- |
| nameID 1 | Acme Sans | Acme Sans Oblique |
| nameID 2 | Italic | Regular |
| Italic flag | yes | no |
| Oblique flag | yes | yes |

## 12. The Other names page

This page has the names that the app does not build from the family and the style: the copyright, the license, the designer and the like. The names built by the app are changed on the Fonts page, the others here, so each name has one place.

<img src="images/other-names.png" alt="The Other names page: on the left the fonts, with the names that change; on the right the names of the four selected fonts." width="800">

*The Other names page: on the left the fonts, with the names that change; on the right the names of the four selected fonts.*

**On the left** there are the fonts, with the filter, the groups, the order and the selection of the Fonts page. **Names that change** lists, with a blue dot, the names that writing changes. Here a click on a font selects it, and another click deselects it.

**On the right** there is a field for each name, for **the selected fonts**, or for **all the fonts shown** when none is selected. The title says which.

| Group | Names |
| --- | --- |
| Rights | **Copyright** (name ID 0), **Trademark** (7), **License** (13), **License URL** (14) |
| Authors | **Manufacturer** (8), **Designer** (9), **Vendor URL** (11), **Designer URL** (12) |
| Description | **Description** (10), **Sample text** (19) |
| CFF names | **CFF notice** and **CFF copyright**, only for the PostScript fonts |

### Changing a name

- Type the text and press **Enter**, or click elsewhere. **Shift+Enter** starts a new line in the fields that have several, **Esc** puts the old text back.
- When the fonts have different texts, the field says how many (**3 values**), and the arrow next to it lists them: choose one to give it to all the fonts. A text typed goes to all of them too.
- An **emptied field deletes the name** from the fonts, in every language. The field then says **Deleted**.
- A changed name has a **blue dot**, and the arrow at the end of its field takes the change back.

The changes wait for **Write**, as all the others: they count in **N fonts to change**, the Details panel shows them now and after, and each one is a step of Undo. After a write over the fonts they no longer wait; if you take the write back, they wait again. With copies in a folder the fonts are not changed, so the changes still wait.

### Find and replace, Strip spaces, Delete names

These commands act on the same fonts as the fields.

- **Find and replace…** changes a text in all the names of this page, or in those chosen under **In**. The dialog shows each name that changes, before and after. Capitals count. The names built by the app are not touched.
- **More ▾ → Strip spaces** takes away the spaces at the start and at the end of the names.
- **More ▾ → Delete names…** deletes the names you choose.

<img src="images/other-names-replace.png" alt="Find and replace shows what changes before it is applied." width="384">

*Find and replace shows what changes before it is applied.*

### Languages and characters

- A field shows the English name of the Windows platform, or the first one there is. Typing a text changes that one, and the Macintosh English one if the font has it.
- When a name is there in other languages too, the line under the field says so: they stay as they are. **Find and replace** and **Strip spaces** act on every language, and deleting a name deletes them all.
- An old Macintosh record can't have every character. When it can't have the text you type, it is deleted, and the field says so; the Windows one has the whole text.
- The CFF names are only plain ASCII: write “(c)” in the place of “©”. A text with other characters is not set, and the field says why.
- An address that does not start with `http://` or `https://` gets a warning, but it can be written.

### With the other tools

The changes that wait are saved in `ftCLI_files/other_names.json`. `ftcli assistant commit` does not read this file: from the command line, they are not written. The option **Alternative unique ID** takes the manufacturer (or the designer, without one) that you set here.

## 13. Writing the fonts

**Write N changed fonts…** (footer) opens the write dialog. The button is never disabled for having nothing to write: with name collisions the dialog lists them (section 8), and when no font changes the button is only **Write…** and the dialog says **Nothing to write**. If some files don't have the PostScript name of their fonts, that dialog offers **Rename N files…** (see *Renaming the files* below).

- **Overwrite the fonts**: the fonts are changed in place.
- **Save copies in a folder**: the written fonts are saved in another folder (by default `named` inside the fonts folder; **Browse…** to choose another). The original fonts are not touched. Without a folder, **Write** writes nothing and the field says so. With a folder opened with its subfolders, each copy goes in the same subfolder under the output folder. A copy replaces a file of the same name already there. Fonts that do not change are not copied, unless their copy gets a new name.
- **Rename the files to match the PostScript name** (off the first time, then remembered): see below.

- **Write only the selected fonts** (shown only when fonts are selected on the Fonts page, off by default): write only the selected fonts, not all the changed ones. Under it, how many of the selected fonts change (*3 of the 5 selected fonts change*; a file to rename counts too); the title of the dialog counts them too. When none of them changes, the box can't be checked. Selected fonts marked **Don't write** are still left out.
- **Order the tables as the OpenType specification recommends** (on by default, as before): the tables of the written fonts are saved in the recommended order. Off, each font keeps the order it has.
- **Update the modified date of the fonts written** (off by default): the written fonts get the current time as `head.modified`, as `ftcli` does with `-rts`. Off, the date in the font stays as it is.

The last two choices are remembered. They are the same as in the write dialogs of FontThings.

<img src="images/write-dialog-selected.png" alt="The write dialog, with two fonts selected and Write only the selected fonts on." width="385">

*The write dialog, with two fonts selected and Write only the selected fonts on.*

Press **Write**. The project is saved first. Then every font that is not skipped (and, with **Write only the selected fonts**, is selected) is written:

- the names of the Name IDs section (section 11);
- the style flags: bold and italic in `OS/2.fsSelection` and `head.macStyle`, the regular bit, and, in `OS/2` version 4 and later, the oblique and WWS bits;
- `OS/2.usWeightClass` and `OS/2.usWidthClass`;
- the CFF names, when **Write CFF names** is on.

Nothing else in the font changes. A font that would not change is not saved again, so its file and date stay as they are.

<img src="images/write-report.png" alt="The report: two copies written." width="385">

*The report: two copies written.*

The report lists each font:

| Status | Meaning |
| --- | --- |
| **written** | The font changed and was saved (with the path of the copy, when copies are saved). |
| **renamed** | The font already had these names and flags; only its file has a new name (its path is shown). |
| **unchanged** | The font already had these names and flags: left as it was. |
| **failed** | The font could not be written: the error is shown. The other fonts are written. |
| **file not found** | The font of the row is no longer in the folder. Read the fonts again (section 7). |

Under a font, the warnings in yellow: a name too long, characters changed or left out in the PostScript name, a bold flag set or cleared because of the linked styles, an `OS/2` version too old for the oblique bit.

After writing over the fonts, their names are the new ones: the table shows nothing more to write, and **Detect style from** reads the new names.

### Renaming the files

With **Rename the files to match the PostScript name**, each file gets the PostScript name (nameID 6) its font has after writing: *Barlow-Bold.ttf* for the font *Barlow-Bold*. The files of the fonts that don't change are renamed too; those of the fonts marked **Don't write** are not. The extension stays as it is.

The dialog lists the new names before anything is written.

<img src="images/write-dialog-rename.png" alt="The new names of the files, before writing." width="385">

*The new names of the files, before writing.*

A file is never put in the place of another one. A file that can't get its name keeps the one it has: it comes first in the list, in yellow, with the reason, and its font is written all the same. The reasons:

- another file of the folder has that name already (upper and lower case don't count);
- two fonts would get the same name, for example the `.ttf` and a copy of it;
- the font has no PostScript name, or one that a file can't have.

The project follows the files: the rows keep their values and their **Don't write** marks under the new names, and **Revert** still works. With **Save copies in a folder** only the copies get the new names.

The CSS files, web pages and documents that name the old files are not changed.

When there is nothing to write, **Write… → Rename N files…** renames the files alone. If the box was on the last time, **Write…** goes straight to the list of the names.

### Taking a write back

A write over the fonts can be taken back: the report has an **Undo** button, and after it is closed **Undo** in the toolbar (**Ctrl+Z**) does the same; its tooltip says *Undo: Write to 3 fonts* (*Write to 3 fonts, rename 3 files*). The fonts get back what they had before the write, byte for byte, and the files get their old names; the new names wait again in the table, so you can change them, or write copies in a folder instead. **Redo** writes the fonts again.

The app keeps the files as they were for this, while the folder is open: the last 10 writes, up to 1 GB. A font that changed after the write (another program wrote it, or it was moved) can't be put back, nor a file whose old name another file has taken: the app says which, and leaves every font as it is. Copies in a folder are not taken back: the original fonts were not touched.

## 14. The project: autosave, Undo, Start over, Close folder

### Autosave and the ftCLI_files folder

Every change is saved at once, in the `ftCLI_files` folder inside the fonts folder. There is no Save button and no "unsaved changes" question. The footer says **Changes saved in ftCLI_files**, or in red why the project could not be saved (a read-only folder, for example; the changes are kept in the app until you close it).

| File | What it holds |
| --- | --- |
| `fonts_data.json` | The rows: file, family, classes, words, flags, and whether the font is skipped. |
| `styles_mapping.json` | The styles mapping. |
| `assistant_options.json` | The naming options, only when they differ from the defaults (or the file already exists). |
| `other_names.json` | The changes to the other names that wait for a write (section 12), only when there are any. |

The first three are the files of `ftcli assistant`: `ftcli assistant commit FOLDER` writes the fonts as the app does, and the app opens a project made with `ftcli assistant init` or `ftcli assistant ui`. Opening a folder writes nothing: the folder is created at the first change.

### Undo and Redo

**Undo** and **Redo**, in the toolbar of the Fonts page, take back the last change and do it again, as in a text editor. **Ctrl+Z** and **Ctrl+Y** (or **Ctrl+Shift+Z**) do the same on every page, but not while you type in a field, where they act on the text. The tooltip of the button says what it takes back (*Undo: Weight of 2 fonts*), and the message after a command has an **Undo** of its own.

Every change is a step: an edit to the rows, a **Don't write** mark, **Detect style from**, **Clean family names**, **Read the fonts again**, a change to the styles mapping or to the naming options, and their **Reset defaults**, a change to the other names. A change that changes nothing is no step. Undo, too, is saved at once in `ftCLI_files`.

The steps last while the folder is open, up to 100. Opening a folder starts with none, and so does **Revert**. A write over the fonts ends them too, and becomes the step that Undo takes back: the fonts are put back as they were (section 13), and then the changes made before the write can be taken back again, one by one. Writing copies in another folder keeps the steps.

In a narrow window the buttons of the toolbar show only their icon; the tooltip says what they do.

### Start over: Revert and Read the fonts again

**Start over ▾** in the toolbar of the Fonts page has two commands, each with a confirmation:

<img src="images/start-over-menu.png" alt="Undo and Redo, and the Start over menu, in the toolbar of the Fonts page (only their icons in a narrow window)." width="198">

*Undo and Redo, and the Start over menu, in the toolbar of the Fonts page (only their icons in a narrow window).*

- **Revert to the project as opened…** (see below);
- **Read the fonts again…**, which reads the rows from the fonts again (section 7).

### Revert

**Revert** puts the project back as it was **when the folder was opened**: the rows, the styles mapping, the naming options and the other names, in `ftCLI_files` too. Files that did not exist then are removed, and so is `ftCLI_files` if it is left empty. It is disabled until something is saved.

Revert does not touch the fonts: **fonts already written stay written**, and files renamed keep their new names, which the project then uses. To take back a write over the fonts, use **Undo** while the folder is still open (section 13); after closing it, you need a copy of the original fonts (or write copies in a folder to begin with).

<img src="images/revert-dialog.png" alt="Revert asks first." width="343">

*Revert asks first.*

### Close folder

**Close folder** goes back to the start screen. There is nothing to save: the changes are already in `ftCLI_files`. When you open the folder again, the project is there as you left it, and Revert then goes back to that point.

## 15. Keyboard shortcuts

The same list is in the app: press **?**, or choose **Help → Keyboard shortcuts**. On macOS, use Cmd instead of Ctrl: the app shows the keys as your computer names them (⌘Z).

<img src="images/shortcuts.png" alt="The list of the keys, from Help or with the ? key." width="513">

*The list of the keys, from Help or with the ? key.*

| Keys | On every page |
| --- | --- |
| ? | Show the list of the keys (not while typing in a field). |
| Ctrl+O | Open a folder. |
| F6, Shift+F6 | Go to the next or the previous part of the window: the header, the toolbar, the table, the Details panel, the footer. |

| Keys | Fonts page (those of the table and the filter, on Other names too) |
| --- | --- |
| Ctrl+Z | Undo the last change, or the last write over the fonts when no change is left (on every page). |
| Ctrl+Y, Ctrl+Shift+Z | Redo (on every page). |
| Ctrl+F | Go to the filter. |
| Ctrl+A | Select all the fonts shown. |
| Escape | Clear the selection (after closing an open menu or dialog). |
| Ctrl+click | Select or deselect a row. |
| Shift+click | Select a range of rows. |
| ↑ ↓, Home, End | Show the next, previous, first or last font in Details (click the table first). With Shift, select the rows on the way. |
| Space | Select or deselect the font shown in Details. |
| Ctrl+I | Show or hide the Details panel. |
| Enter | In the table: open the Details panel; on Other names, go to the first field. In a dialog or a word of the styles mapping: confirm. |

## 16. Troubleshooting

**The weight of some fonts is wrong after Detect style from.** The text read has no weight word, or it has a word that the styles mapping does not have (even one that is not a weight): the weight was taken from the font. Add the word to the mapping (as the short or long word of the class) and detect the style again, or set the weight by hand. Try another source: the file name and the PostScript name are often more reliable than the old family names.

**A font stays italic.** Detect style from keeps the italic flag the font has. Set the slope to *Upright* by hand.

**A family name I typed came back as it was.** **Read the fonts again** reads the families from the fonts again: **Undo** brings them back. Use **Detect style from** to fix the values without losing the families.

**Write writes nothing.** There are name collisions (section 8), or no font is to be written: the dialog that **Write** opens says which.

**Fonts are missing from the table.** Variable fonts are not listed. Fonts in subfolders need **Open folder and subfolders…**. Fonts added after the project was made appear after **Start over ▾ → Read the fonts again**.

**I changed the words on the Styles page but the names did not change.** The rows keep their words: set the values again or detect the style again (section 10).

**The app does not start on Windows.** Check that the Microsoft Edge WebView2 Runtime is installed (it is part of Windows 10 and 11; it can be installed from Microsoft's site).
