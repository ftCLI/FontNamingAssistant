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
  /** The names of the page Other names that writing changes, by label. */
  other: string[]
  warnings: string[]
  collision: boolean
  /** Word on Windows shows another checked font with the same name (its first 31 characters). */
  similar: boolean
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
/** A name of the page Other names, for some fonts: each value after writing with how many fonts have it (null: none), the most common first. */
export type OtherName = {
  key: string
  label: string
  /** Where it is in the font (name ID 13), for the tooltip. */
  field: string
  group: string
  lines: number
  url: boolean
  cff: boolean
  /** The fonts that can have it: only the PostScript ones for the CFF names. */
  fonts: number
  values: [string | null, number][]
  changed: number
  /** The languages other than English that the fonts have it in. */
  languages: number
  /** The fonts whose old Macintosh record goes, because it can't have the characters typed. */
  loses_mac: number
}
/** What Find and replace would do: the fonts it changes, and each text (`problem`: why it stays). */
export type ReplacePreview = { fonts: number; texts: { label: string; old: string; new: string; problem: string; fonts: number }[] }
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
  /** After a command of Other names: how many fonts it changed. */
  edited?: number
  rows: FontRow[]
  collisions: string[]
  /** The names Word on Windows shows for several fonts, with their files: they can be written. */
  similar: string[]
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
  acceptFamilyProposals: (keys: string[]) => call<Snapshot>("accept_family_proposals", keys),
  dismissFamilyNames: (value: boolean) => call<Snapshot>("dismiss_family_names", value),
  otherNames: (ids: number[]) => call<OtherName[]>("other_names", ids),
  /** Empty, the name is deleted. */
  setOtherName: (ids: number[], key: string, value: string) => call<Snapshot>("set_other_name", ids, key, value),
  takeBackOtherName: (ids: number[], key: string) => call<Snapshot>("take_back_other_name", ids, key),
  deleteOtherNames: (ids: number[], keys: string[]) => call<Snapshot>("delete_other_names", ids, keys),
  stripOtherNames: (ids: number[]) => call<Snapshot>("strip_other_names", ids),
  replaceOtherNames: (ids: number[], keys: string[], find: string, replace: string) => call<Snapshot>("replace_other_names", ids, keys, find, replace),
  previewReplace: (ids: number[], keys: string[], find: string, replace: string) => call<ReplacePreview>("preview_replace", ids, keys, find, replace),
  pickOutputFolder: () => call<string | null>("pick_output_folder"),
  /** A page of the documentation, in the browser of the system (in browser mode, a new tab). */
  openLink: (url: string) => (inBrowser() ? Promise.resolve(void window.open(url, "_blank", "noopener")) : call<{ ok: boolean }>("open_link", url).then(() => undefined)),
  /** The files a write with `rename` gives another name, with the same choices of folder and fonts. */
  fileNames: (outputDir: string | null, ids: number[] | null) => call<FileName[]>("file_names", outputDir, ids),
  /** Without ids, every checked font that changes; with ids, only those among them. */
  write: (outputDir: string | null, ids: number[] | null = null, reorderTables = true, stamp = false, rename = false) =>
    call<{ report: WriteReport; snapshot: Snapshot }>("write", outputDir, ids, reorderTables, stamp, rename),
}
