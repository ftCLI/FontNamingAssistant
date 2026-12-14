# Changelog

## Unreleased

- **Clean family names (experimental):** fonts without a typographic family keep weights and widths in the family name ("Barlow ExtraBold", "Barlow Condensed"), and the assistant added them again ("Barlow ExtraBold ExtraBold"). A bar above the fonts table now suggests the cleaner family; **Review…** lists each change with an example and applies the chosen ones. Only words at the end of a family are suggested, in full or abbreviated ("Cond", "Smbd", "XBd"), when they are the font's own width, weight, slope or optical size, or a slope or optical size that the PostScript name, the CFF FontName or FullName or the full name confirm. Weight and width words of a class without words in the styles mapping ("Thin" at 100), and unknown words ("Hairline", "Compressed") on fonts that differ from the rest of the family in one class only, are proposed for the mapping. Nothing changes until applied.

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
