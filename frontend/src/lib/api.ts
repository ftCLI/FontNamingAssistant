/** The Python side (font_naming_assistant.api.Api): pywebview's bridge in the app window, POST /api/<name> in browser mode. */
export type FontRow = {
  id: number
  file: string
  path: string
  family: string
  width: number
  widthText: string
  weight: number
  weightText: string
  slope: "upright" | "italic" | "oblique"
  slopeText: string
  optical: string
  opticalText: string
  /** The words of each value, short and long. */
  words: Record<Field, [string, string]>
  /** The values that are not in the styles mapping: typed for this font only. */
  own: Field[]
  checked: boolean
  old: string
  new: string
  /** The PostScript name after writing, and now. */
  ps: string
  psOld: string
  changed: boolean
  changes: string[]
  warnings: string[]
  collision: boolean
}
export type Choice = [string | number, string]
export type Field = "width" | "weight" | "slope" | "optical"
export type MappingKind = "weights" | "widths" | "slopes" | "optical"
export type MappingEntry = [string | number, string, string]
export type Options = {
  width_elidable: string
  weight_elidable: string
  optical_elidable: string
  keep_width_elidable: boolean
  keep_weight_elidable: boolean
  keep_optical_elidable: boolean
  linked_styles: [number, number] | null
  exclude_name_ids: number[]
  shorten_width: number[]
  shorten_weight: number[]
  shorten_slope: number[]
  shorten_optical: number[]
  super_family: boolean
  alt_uid: boolean
  oblique_not_italic: boolean
  auto_shorten: boolean
  cff: boolean
}
export type WriteReport = {
  written: number
  /** The files that got the PostScript name of their font. */
  renamed: number
  unchanged: number
  failed: number
  missing: string[]
  /** Whether Undo takes this write back: it was over the fonts. */
  undoable: boolean
  fonts: { file: string; status: "saved" | "unchanged" | "failed"; out_file: string; /** Why the file kept its name, when it was to be renamed. */ name_problem: string; warnings: string[]; error: string }[]
}
/** A file whose name is not the PostScript name of its font: the new name, or why it keeps its own (`problem`). */
export type FileName = { id: number; file: string; name: string; problem: string }
export type Preview = { lines: { label: string; old: string; new: string; changed: boolean; field?: string }[]; warnings: string[] }
/** `field`: where the value is in the font (OS/2.usWeightClass), for the tooltip of a label in words. */
export type DetailLine = { label: string; old: string; new: string; changed: boolean; other_platform: boolean; field: string }
export type Details = {
  file: string
  error?: string
  summary?: [string, string][]
  sections?: { title: string; note: string; compact: boolean; lines: DetailLine[] }[]
  warnings?: string[]
}
export type FamilySuggestion = {
  key: string
  old: string
  new: string
  rows: number[]
  reasons: string[]
  example: { file: string; before: string; after: string }
}
export type FamilyProposal = {
  key: string
  word: string
  kind: "weight" | "width" | "optical"
  value: number
  /** The long word the class has now; empty when it has none. */
  replaces: string
  families: string[]
  rows: number[]
}
/** Style words already in the family names (experimental): suggestions, never applied by themselves. */
export type FamilyNames = {
  dismissed: boolean
  suggestions: FamilySuggestion[]
  proposals: FamilyProposal[]
  kept: string[]
}
export type Snapshot = {
  folder: string
  source: string
  /** Saved since the folder was opened: Revert puts the files back. */
  revertable: boolean
  /** What Undo and Redo would take back or do again, or null. */
  undo: string | null
  redo: string | null
  /** Why the last automatic save failed. */
  save_error: string
  rows: FontRow[]
  collisions: string[]
  errors: string[]
  family_names: FamilyNames
  /** Some row has an optical size: the table has its column. */
  uses_optical: boolean
  /** How many fonts the Super family option gives other names; possible: some would, if all the names were written. */
  super_family: { fonts: number; possible: boolean }
  choices: Record<Field | "recalc", Choice[]>
  mapping: Record<MappingKind, MappingEntry[]>
  options: Options
  default_options: Options
  name_ids: Record<"all" | "shorten_width" | "shorten_weight" | "shorten_slope" | "shorten_optical", number[]>
}

declare global {
  interface Window {
    pywebview?: { api: Record<string, (...args: unknown[]) => Promise<unknown>> }
    FNA_BROWSER?: number
  }
}

const inBrowser = () => Boolean(window.FNA_BROWSER || import.meta.env.DEV)

async function call<T>(name: string, ...args: unknown[]): Promise<T> {
  if (!inBrowser()) return (await window.pywebview!.api[name](...args)) as T
  const response = await fetch(`/api/${name}`, { method: "POST", body: JSON.stringify(args) })
  const body = await response.json()
  if (!response.ok) throw new Error(body.error ?? response.statusText)
  return body as T
}

/** Resolves when the Python side can be called. */
export function ready(): Promise<void> {
  // pywebview creates window.pywebview.api empty, then fills it and fires "pywebviewready":
  // wait for the functions themselves, not for the object.
  const filled = () => typeof window.pywebview?.api?.initial === "function"
  if (inBrowser() || filled()) return Promise.resolve()
  return new Promise((resolve) => {
    const done = () => {
      if (!filled()) return
      window.removeEventListener("pywebviewready", done)
      clearInterval(timer)
      resolve()
    }
    window.addEventListener("pywebviewready", done)
    const timer = setInterval(done, 50)
  })
}

export const isBrowserMode = inBrowser

export const api = {
  initial: () => call<Snapshot | null>("initial"),
  pickFolder: (recursive: boolean) => call<Snapshot | null>("pick_folder", recursive),
  open: (folder: string, recursive: boolean) => call<Snapshot>("open", folder, recursive),
  close: () => call<null>("close"),
  setChecked: (ids: number[], value: boolean) => call<Snapshot>("set_checked", ids, value),
  edit: (ids: number[], field: Field | "family", value: string | number) => call<Snapshot>("edit", ids, field, value),
  /** A value the styles mapping doesn't have, for these fonts only: a class or a slope (null for an optical size) and its words. */
  editWords: (ids: number[], field: Field, value: string | number | null, short: string, long: string) =>
    call<Snapshot>("edit_words", ids, field, value, short, long),
  preview: (id: number) => call<Preview>("preview", id),
  details: (id: number) => call<Details>("details", id),
  recalc: (ids: number[], source: number) => call<Snapshot>("recalc", ids, source),
  rebuild: () => call<Snapshot>("rebuild"),
  revert: () => call<Snapshot>("revert"),
  /** Undo (back) or Redo the last change to the rows, the styles mapping or the options. */
  travel: (back: boolean) => call<Snapshot>("travel", back),
  setMapping: (kind: MappingKind, entries: MappingEntry[]) => call<Snapshot>("set_mapping", kind, entries),
  resetMapping: (kind: MappingKind) => call<Snapshot>("reset_mapping", kind),
  setOptions: (options: Options) => call<Snapshot>("set_options", options),
  resetOptions: () => call<Snapshot>("reset_options"),
  applyFamilyNames: (keys: string[]) => call<Snapshot>("apply_family_names", keys),
  acceptFamilyProposal: (key: string) => call<Snapshot>("accept_family_proposal", key),
  dismissFamilyNames: (value: boolean) => call<Snapshot>("dismiss_family_names", value),
  pickOutputFolder: () => call<string | null>("pick_output_folder"),
  /** A page of the documentation, in the browser of the system (in browser mode, a new tab). */
  openLink: (url: string) => (inBrowser() ? Promise.resolve(void window.open(url, "_blank", "noopener")) : call<{ ok: boolean }>("open_link", url).then(() => undefined)),
  /** The files a write with `rename` gives another name, with the same choices of folder and fonts. */
  fileNames: (outputDir: string | null, ids: number[] | null) => call<FileName[]>("file_names", outputDir, ids),
  /** Without ids, every checked font that changes; with ids, only those among them. */
  write: (outputDir: string | null, ids: number[] | null = null, reorderTables = true, stamp = false, rename = false) =>
    call<{ report: WriteReport; snapshot: Snapshot }>("write", outputDir, ids, reorderTables, stamp, rename),
}
