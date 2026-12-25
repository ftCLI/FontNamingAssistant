import type { HelpLink, ShortcutGroup } from "@/components/help"

/** The keys of the app, for the list of Help: a new shortcut is added here, and to section 15 of the manual. */
export const SHORTCUTS: ShortcutGroup[] = [
  {
    title: "Everywhere",
    keys: [
      ["?", "Show this list"],
      ["Ctrl+O", "Open a folder"],
      ["F6, Shift+F6", "Go to the next or the previous part of the window"],
      ["Ctrl+Z", "Undo the last change, or the last write over the fonts"],
      ["Ctrl+Y, Ctrl+Shift+Z", "Redo"],
      ["Esc", "Close a menu or a dialog"],
      ["Enter", "In a dialog or a word of the styles mapping: confirm"],
    ],
  },
  {
    title: "Other names page",
    keys: [
      ["Enter", "Set the name, or go from the table to the first one"],
      ["Shift+Enter", "A new line, in the names with several"],
      ["Esc", "Put the old text of the name back"],
    ],
  },
  {
    title: "Fonts page",
    keys: [
      ["Ctrl+F", "Go to the filter"],
      ["Ctrl+I", "Show or hide Details"],
      ["↑, ↓", "Show the previous or the next font"],
      ["Home, End", "Show the first or the last font"],
      ["Shift+↑, Shift+↓", "Select the fonts on the way"],
      ["Space", "Select or deselect the font shown"],
      ["Ctrl+A", "Select all the fonts shown"],
      ["Ctrl+click", "Select or deselect a font"],
      ["Shift+click", "Select a range of fonts"],
      ["Enter", "Open Details"],
      ["Esc", "Clear the selection"],
    ],
  },
]

export const HELP_LINKS: HelpLink[] = [
  { label: "User manual", url: "https://github.com/ftCLI/FontNamingAssistant/blob/main/docs/manual.md" },
  { label: "ftcli documentation", url: "https://foundrytools-cli.readthedocs.io/en/stable/" },
  { label: "Font Naming Assistant on GitHub", url: "https://github.com/ftCLI/FontNamingAssistant" },
]
