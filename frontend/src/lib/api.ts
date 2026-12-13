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
  checked: boolean
  old: string
  new: string
  ps: string
  changed: boolean
  changes: string[]
  warnings: string[]
  collision: boolean
}
export type Choice = [string | number, string]
export type Field = "width" | "weight" | "slope" | "optical"
export type Snapshot = {
  folder: string
  source: string
  dirty: boolean
  rows: FontRow[]
  collisions: string[]
  errors: string[]
  uses_optical: boolean
  choices: Record<Field | "recalc", Choice[]>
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
  if (inBrowser() || window.pywebview?.api) return Promise.resolve()
  return new Promise((resolve) => window.addEventListener("pywebviewready", () => resolve(), { once: true }))
}

export const isBrowserMode = inBrowser

export const api = {
  initial: () => call<Snapshot | null>("initial"),
  pickFolder: (recursive: boolean) => call<Snapshot | null>("pick_folder", recursive),
  open: (folder: string, recursive: boolean) => call<Snapshot>("open", folder, recursive),
  setChecked: (ids: number[], value: boolean) => call<Snapshot>("set_checked", ids, value),
  edit: (ids: number[], field: Field | "family", value: string | number) => call<Snapshot>("edit", ids, field, value),
  recalc: (ids: number[], source: number) => call<Snapshot>("recalc", ids, source),
  rebuild: () => call<Snapshot>("rebuild"),
  save: () => call<Snapshot>("save"),
}
