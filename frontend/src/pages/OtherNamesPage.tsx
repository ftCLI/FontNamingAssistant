import { useEffect, useRef, useState, type KeyboardEvent, type MouseEvent, type ReactNode, type RefObject } from "react"
import { AlertIcon, TriangleDownIcon, UndoIcon, XIcon } from "@primer/octicons-react"
import { api, type FontRow, type OtherName, type ReplacePreview, type Snapshot } from "@/lib/api"
import { cn } from "@/lib/utils"
import { ChoiceField, FormField } from "@/components/form-field"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { gridColumns, HeaderCell, headerRowClass, useColumnWidths } from "@/components/ui/data-table"
import { Dialog, DialogBody, DialogClose, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { DropdownMenu, DropdownMenuChoice, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { fieldClass, Input } from "@/components/ui/input"
import { PanelResizer, usePanelWidth } from "@/components/ui/panel-resizer"

const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`
const message = (e: unknown) => (e instanceof Error ? e.message : String(e))

/** The fonts as the page Fonts shows them: the same filter, order, groups and selection. */
export type FontList = {
  /** The rows shown, in order. */
  rows: FontRow[]
  grouped: boolean
  selected: Set<number>
  /** Select or deselect fonts. */
  onSelect: (ids: number[], on: boolean) => void
  /** Select or deselect a font; with `range`, those from the last one to it. */
  onCheck: (id: number, on: boolean, range: boolean) => void
  /** The font the keys are on. */
  shownId: number | null
  onShow: (id: number) => void
  rowId: (id: number) => string
  sorted: "asc" | "desc" | false
  onSort: () => void
  box: RefObject<HTMLDivElement | null>
  onKeyDown: (e: KeyboardEvent<HTMLElement>) => void
}

/**
 * The names that are not built from the family and the style (copyright, license, designer...):
 * on the left the fonts, on the right a field per name, for the selected fonts or for all those
 * shown. The changes wait for Write.
 */
export function OtherNamesPage(props: {
  snap: Snapshot
  list: FontList
  /** The filter and Undo, as on the page Fonts. */
  toolbar: ReactNode
  /** A value set in a field: false when it was refused. */
  onEdit: (call: () => Promise<Snapshot>) => Promise<boolean>
  /** A command on the fonts, which says how it went. */
  onCommand: (what: string, ids: number[], call: () => Promise<Snapshot>) => void
  onError: (e: unknown) => void
}) {
  const { snap, list } = props
  const { rows, selected } = list
  const [dialog, setDialog] = useState<"replace" | "delete" | null>(null)
  const [width, setWidth] = usePanelWidth("fna.other-names.width")
  const widths = useColumnWidths("fna.other-names.columns", { file: 280 })
  const panel = useRef<HTMLElement>(null)

  const chosen = rows.filter((r) => selected.has(r.id))
  const ids = (chosen.length ? chosen : rows).map((r) => r.id)
  const what = chosen.length
    ? plural(chosen.length, "selected font")
    : rows.length === snap.rows.length
      ? rows.length === 1
        ? "1 font"
        : `All ${rows.length} fonts`
      : `The ${rows.length === 1 ? "font" : `${rows.length} fonts`} shown`

  // The values with the fonts they are of: a text typed goes to those, also while others are read.
  const [names, setNames] = useState<{ ids: number[]; list: OtherName[] } | null>(null)
  const key = JSON.stringify(ids)
  const error = useRef(props.onError)
  error.current = props.onError
  useEffect(() => {
    let stale = false
    const asked = JSON.parse(key) as number[]
    api.otherNames(asked).then(
      (found) => !stale && setNames({ ids: asked, list: found }),
      (e) => !stale && error.current(e),
    )
    return () => {
      stale = true
    }
  }, [snap, key])

  const tri = (fonts: FontRow[]) => {
    const n = fonts.filter((r) => selected.has(r.id)).length
    return n === 0 ? false : n === fonts.length ? true : ("indeterminate" as const)
  }
  const toggleAll = (fonts: FontRow[]) => list.onSelect(fonts.map((r) => r.id), tri(fonts) !== true)
  const template = { gridTemplateColumns: gridColumns([40, widths.width("file"), { width: 160, fill: true }]) }
  const ranged = useRef(false)
  // The panel edits the fonts selected: here a click on a row selects it.
  const clickRow = (e: MouseEvent, r: FontRow) => {
    list.onShow(r.id)
    if ((e.target as HTMLElement).closest("[role=checkbox]")) return
    list.onCheck(r.id, e.shiftKey || !selected.has(r.id), e.shiftKey)
  }

  const body: ReactNode[] = []
  let family: string | null = null
  for (const r of rows) {
    if (list.grouped && r.family !== family) {
      family = r.family
      const group = rows.filter((x) => x.family === r.family)
      body.push(
        <div key={`g-${family}`} role="row" className="grid h-9 items-center border-b bg-muted" style={template}>
          <div role="gridcell" className="grid place-items-center">
            <Checkbox checked={tri(group)} onCheckedChange={() => toggleAll(group)} aria-label={`Select the fonts of ${family || "no family"}`} />
          </div>
          <div role="rowheader" aria-colspan={2} className="col-[2/-1] flex min-w-0 items-center gap-2 pr-3">
            <span className={cn("truncate font-semibold", !family && "font-normal text-muted-foreground italic")}>{family || "No family"}</span>
            <span className="shrink-0 text-xs text-muted-foreground tabular-nums">{plural(group.length, "font")}</span>
          </div>
        </div>,
      )
    }
    const isSel = selected.has(r.id)
    body.push(
      <div
        key={r.id}
        id={list.rowId(r.id)}
        role="row"
        aria-selected={isSel}
        data-font={r.id}
        onMouseDown={(e) => e.shiftKey && e.preventDefault()}
        onClick={(e) => clickRow(e, r)}
        className={cn(
          "relative grid h-9 items-center border-b hover:bg-accent",
          isSel && "bg-selection hover:bg-selection",
          r.id === list.shownId &&
            "after:pointer-events-none after:absolute after:inset-0 after:z-[3] group-focus-visible/list:after:outline-2 group-focus-visible/list:after:-outline-offset-2 group-focus-visible/list:after:outline-ring group-focus-visible/list:after:outline-solid",
        )}
        style={template}
      >
        <div
          role="gridcell"
          className="grid place-items-center"
          onClickCapture={(e) => {
            ranged.current = e.shiftKey
          }}
        >
          <Checkbox
            checked={isSel}
            onCheckedChange={(v) => {
              list.onCheck(r.id, v === true, ranged.current)
              ranged.current = false
            }}
            aria-label={`Select ${r.file}`}
          />
        </div>
        <div role="rowheader" className={cn("truncate pr-3", !r.checked && "text-muted-foreground")} title={r.path}>
          {r.file}
        </div>
        <div role="gridcell" className="flex min-w-0 items-center gap-2 px-2 text-muted-foreground" title={r.other.join(", ")}>
          {r.other.length > 0 && <Dot />}
          <span className="truncate">{r.other.join(", ")}</span>
        </div>
      </div>,
    )
  }

  const groups = [...new Set(names?.list.map((n) => n.group))]
  return (
    <>
      {props.toolbar}
      <div className="flex min-h-0 flex-1">
        <div
          ref={list.box}
          tabIndex={0}
          onKeyDown={(e) => {
            // The panel is always open here: Enter goes to its first field.
            if (e.key === "Enter" && e.target === e.currentTarget) {
              e.preventDefault()
              panel.current?.querySelector<HTMLElement>("textarea,input")?.focus()
            } else list.onKeyDown(e)
          }}
          className="group/list min-h-0 min-w-0 flex-1 overflow-auto border-y outline-none"
          role="grid"
          aria-label="Fonts"
          aria-multiselectable="true"
          aria-activedescendant={list.shownId === null ? undefined : list.rowId(list.shownId)}
        >
          <div role="presentation" className="min-w-fit">
            <div role="row" className={cn("sticky top-0 z-20 grid items-center", headerRowClass)} style={template}>
              <div role="columnheader" className="grid place-items-center">
                <Checkbox checked={rows.length ? tri(rows) : false} onCheckedChange={() => toggleAll(rows)} aria-label="Select all the fonts shown" />
              </div>
              {chosen.length ? (
                <div role="gridcell" aria-colspan={2} className="col-[2/-1] flex items-center gap-1 font-normal text-foreground">
                  <span className="font-semibold">{chosen.length} selected</span>
                  <Button variant="invisible" size="icon" className="size-7" title="Clear the selection (Esc)" aria-label="Clear the selection" onClick={() => list.onSelect([...selected], false)}>
                    <XIcon />
                  </Button>
                </div>
              ) : (
                <>
                  <HeaderCell className="pr-2 pl-0" sorted={list.sorted} onSort={list.onSort} resize={widths.resize("file", 64)}>
                    File
                  </HeaderCell>
                  <HeaderCell className="px-2" line="none">
                    Names that change
                  </HeaderCell>
                </>
              )}
            </div>
            {body}
            {!rows.length && (
              <div role="row">
                <div role="gridcell" aria-colspan={3} className="p-10 text-center text-muted-foreground">
                  No font matches the filter.
                </div>
              </div>
            )}
          </div>
        </div>

        <aside ref={panel} className="relative flex max-w-[50%] shrink-0 flex-col border-y border-l" style={{ width }} aria-label="Other names">
          <PanelResizer width={width} onResize={setWidth} />
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1 border-b px-4 py-2">
            <h2 className="min-w-0 flex-1 truncate font-semibold">{rows.length ? what : "No font shown"}</h2>
            <Button className="shrink-0" onClick={() => setDialog("replace")}>
              Find and replace…
            </Button>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button className="shrink-0">
                  More <TriangleDownIcon className="text-muted-foreground" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem onSelect={() => props.onCommand("Strip spaces", ids, () => api.stripOtherNames(ids))} title="Take away the spaces at the start and at the end of the names">
                  Strip spaces
                </DropdownMenuItem>
                <DropdownMenuItem variant="danger" onSelect={() => setDialog("delete")}>
                  Delete names…
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
            <p className="w-full truncate text-xs text-muted-foreground">
              {chosen.length ? "A change goes to the selected fonts, when they are written." : "A change goes to every font shown, when they are written."}
            </p>
          </div>
          <div className="min-h-0 flex-1 overflow-auto px-4 pb-6">
            {names &&
              rows.length > 0 &&
              groups.map((g) => {
                const shown = names.list.filter((n) => n.group === g)
                return (
                  <section key={g} className="grid grid-cols-[minmax(0,1fr)] gap-4 border-b py-4 last:border-b-0">
                    <h3 className="text-xs font-semibold text-muted-foreground">
                      {g}
                      {shown[0].cff && <span className="font-normal"> · {plural(shown[0].fonts, "PostScript font")}</span>}
                    </h3>
                    {shown.map((n) => (
                      <NameField
                        key={n.key}
                        name={n}
                        scope={names.ids}
                        onSet={(v) => props.onEdit(() => api.setOtherName(names.ids, n.key, v))}
                        onBack={() => void props.onEdit(() => api.takeBackOtherName(names.ids, n.key))}
                      />
                    ))}
                  </section>
                )
              })}
            {names && rows.length > 0 && !names.list.length && <p className="py-4 text-muted-foreground">{ids.length === 1 ? "The font" : "The fonts"} can't be read.</p>}
          </div>
        </aside>
      </div>
      <ReplaceDialog
        open={dialog === "replace"}
        onClose={() => setDialog(null)}
        what={what}
        ids={ids}
        names={names?.list ?? []}
        onApply={(keys, find, replace) => props.onCommand("Find and replace", ids, () => api.replaceOtherNames(ids, keys, find, replace))}
        onError={props.onError}
      />
      <DeleteDialog
        open={dialog === "delete"}
        onClose={() => setDialog(null)}
        what={what}
        names={names?.list ?? []}
        onApply={(keys) => props.onCommand("Delete names", ids, () => api.deleteOtherNames(ids, keys))}
      />
    </>
  )
}

/** The mark of a changed value, as in Fonts of FontThings. */
const Dot = ({ title }: { title?: string }) => <span className="inline-block size-2 shrink-0 rounded-full bg-primary" title={title} />

const Note = ({ error, children }: { error?: boolean; children: ReactNode }) => (
  <span role={error ? "alert" : undefined} className={cn("flex items-start gap-1 text-xs", error ? "text-destructive" : "text-attention")}>
    <AlertIcon className="mt-0.5 size-3 shrink-0" /> <span className="min-w-0">{children}</span>
  </span>
)

/** Why a text can't be a name of the CFF table (the same rule as Python), or null. */
const cffProblem = (text: string) =>
  text.includes("©")
    ? "CFF names are only plain ASCII: write “(c)” in the place of “©”."
    : /[^\x20-\x7e]/.test(text)
      ? "CFF names are only plain ASCII: no accents, typographic quotes or new lines."
      : null

/**
 * A name of the fonts: the text they share, or how many they have with a menu to give one of them to
 * all. Typed, it is set on leaving the field or with Enter (Shift+Enter for a new line); Esc puts the
 * old one back; emptied, the name is deleted.
 */
function NameField(props: { name: OtherName; scope: number[]; onSet: (value: string) => Promise<boolean>; onBack: () => void }) {
  const { name: n } = props
  const mixed = n.values.length > 1
  const shared = mixed ? "" : (n.values[0][0] ?? "")
  const [text, setText] = useState(shared)
  // What was typed and not set yet; the text of the fonts otherwise.
  const typed = useRef(false)
  const reset = () => {
    typed.current = false
    setText(shared)
  }
  const scope = props.scope.join()
  useEffect(() => {
    typed.current = false
    setText(shared)
  }, [shared, mixed, scope])
  const problem = n.cff && text ? cffProblem(text) : null
  const commit = async () => {
    if (!typed.current || problem) return
    typed.current = false
    // Several values and nothing typed after all: they stay.
    if (text === shared) return
    if (!(await props.onSet(text))) setText(shared)
  }
  const deleted = !mixed && n.values[0][0] === null && n.changed > 0

  const note = problem ? (
    <Note error>{problem}</Note>
  ) : n.url && text.trim() && !/^https?:\/\//i.test(text.trim()) ? (
    <Note>An address starts with http:// or https://.</Note>
  ) : deleted ? (
    `Writing deletes this name${n.languages ? ", in every language" : ""}.`
  ) : n.loses_mac ? (
    <Note>The Macintosh record can't have these characters: it is deleted. The Windows one has them.</Note>
  ) : n.languages ? (
    `Also in ${plural(n.languages, "other language")}, which ${n.languages === 1 ? "stays as it is" : "stay as they are"}.`
  ) : undefined

  // A text on several lines is never put on one: an input would drop the ends of the lines.
  const long = n.lines > 1 || shared.includes("\n")
  const field = {
    value: text,
    placeholder: mixed ? `${n.values.length} values` : deleted ? "Deleted" : n.fonts === 1 ? "Not in the font" : "Not in the fonts",
    "aria-label": n.label,
    "aria-invalid": problem ? true : undefined,
    onChange: (e: { target: { value: string } }) => {
      typed.current = true
      setText(e.target.value)
    },
    onBlur: () => void commit(),
    onKeyDown: (e: KeyboardEvent) => {
      if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
        e.preventDefault()
        void commit()
      } else if (e.key === "Escape") reset()
    },
  }
  return (
    <FormField
      as="div"
      title={n.field}
      label={
        <>
          {n.label}
          {n.changed > 0 && <Dot title={`Changes in ${plural(n.changed, "font")}`} />}
        </>
      }
      help={note}
    >
      <div className="flex items-start gap-1">
        {long ? (
          <textarea
            rows={mixed ? 1 : Math.max(n.lines, 2)}
            {...field}
            className={cn(fieldClass, "h-auto w-full min-w-0 resize-y px-3 py-[5px] leading-5 select-text placeholder:text-muted-foreground")}
          />
        ) : (
          <Input {...field} className={cn(problem && "border-danger-border")} />
        )}
        {mixed && (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button size="icon" className="shrink-0" title="Give one of these values to all the fonts" aria-label={`The values of ${n.label}`}>
                <TriangleDownIcon className="text-muted-foreground" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="max-w-md">
              <DropdownMenuLabel>Give one value to all the fonts</DropdownMenuLabel>
              {n.values.map(([v, count]) => (
                <DropdownMenuChoice key={v ?? "\0none"} checked={false} onSelect={() => void props.onSet(v ?? "")}>
                  <span className="min-w-0 flex-1 truncate" title={v ?? undefined}>
                    {v || <i>No value</i>}
                  </span>
                  <span className="ml-3 shrink-0 text-xs text-muted-foreground">{plural(count, "font")}</span>
                </DropdownMenuChoice>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
        )}
        {n.changed > 0 && (
          <Button size="icon" variant="invisible" className="shrink-0" title={`Take back: ${n.label} as in the ${n.fonts === 1 ? "font" : "fonts"}`} aria-label={`Take back ${n.label}`} onClick={props.onBack}>
            <UndoIcon />
          </Button>
        )}
      </div>
    </FormField>
  )
}

/** A text for another, in the names chosen of the fonts: what changes is shown before. */
function ReplaceDialog(props: {
  open: boolean
  onClose: () => void
  what: string
  ids: number[]
  names: OtherName[]
  onApply: (keys: string[], find: string, replace: string) => void
  onError: (e: unknown) => void
}) {
  const [find, setFind] = useState("")
  const [replace, setReplace] = useState("")
  /** The names left out: at first all of them are searched. */
  const [out, setOut] = useState<Set<string>>(new Set())
  const [found, setFound] = useState<ReplacePreview | null>(null)
  const [asked, setAsked] = useState(false)
  const keys = props.names.map((n) => n.key).filter((k) => !out.has(k))
  const error = useRef(props.onError)
  error.current = props.onError
  useEffect(() => {
    if (!props.open) return
    setFind("")
    setReplace("")
    setOut(new Set())
    setAsked(false)
  }, [props.open])
  const query = JSON.stringify([props.ids, keys, find, replace])
  useEffect(() => {
    if (!props.open || !find) return setFound(null)
    let stale = false
    const [ids, chosen, a, b] = JSON.parse(query) as [number[], string[], string, string]
    // Typed one letter at a time.
    const timer = setTimeout(
      () =>
        api.previewReplace(ids, chosen, a, b).then(
          (r) => !stale && setFound(r),
          (e) => !stale && error.current(message(e)),
        ),
      150,
    )
    return () => {
      stale = true
      clearTimeout(timer)
    }
  }, [props.open, query, find])
  const nowhere = !keys.length
  const apply = () => {
    if (!find || nowhere || (found && !found.fonts)) return setAsked(true)
    props.onApply(keys, find, replace)
    props.onClose()
  }
  return (
    <Dialog open={props.open} onOpenChange={(o) => !o && props.onClose()}>
      <DialogContent className="sm:max-w-xl">
        <form
          className="flex min-h-0 flex-col"
          onSubmit={(e) => {
            e.preventDefault()
            apply()
          }}
        >
          <DialogHeader>
            <DialogTitle>Find and replace</DialogTitle>
            <DialogDescription>{props.what}, in every language. The names built from the family and the style are not touched.</DialogDescription>
          </DialogHeader>
          <DialogBody className="grid grid-cols-[minmax(0,1fr)] gap-4">
            <div className="grid grid-cols-2 gap-3">
              <FormField label="Find" help={asked && !find ? <Note error>Type the text to find.</Note> : "Capitals count"}>
                <Input autoFocus value={find} aria-invalid={asked && !find ? true : undefined} onChange={(e) => setFind(e.target.value)} />
              </FormField>
              <FormField label="Replace with" help="Empty: the text is taken away">
                <Input value={replace} onChange={(e) => setReplace(e.target.value)} />
              </FormField>
            </div>
            <FormField label="In" as="div" help={asked && nowhere ? <Note error>Choose a name at least.</Note> : undefined}>
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button type="button" className="justify-between">
                    {!out.size ? "All the names of this page" : nowhere ? "No name" : plural(keys.length, "name")} <TriangleDownIcon className="text-muted-foreground" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="start">
                  {props.names.map((n) => (
                    <DropdownMenuChoice key={n.key} multiple checked={!out.has(n.key)} onSelect={() => setOut((s) => toggled(s, n.key))}>
                      {n.label}
                    </DropdownMenuChoice>
                  ))}
                </DropdownMenuContent>
              </DropdownMenu>
            </FormField>
            <div className="grid grid-cols-[minmax(0,1fr)] gap-2 border-t pt-3">
              <span role="status" className={cn("text-xs text-muted-foreground", asked && find && !nowhere && found && !found.fonts && "text-destructive")}>
                {!find
                  ? "Type the text to find: what changes is shown here."
                  : !found
                    ? "Looking for it…"
                    : found.fonts
                      ? `${plural(found.fonts, "font changes", "fonts change")}`
                      : found.texts.length
                        ? "No font changes"
                        : "No name has this text"}
              </span>
              {found && found.texts.length > 0 && (
                <ul className="max-h-60 overflow-auto rounded-md border text-xs select-text">
                  {found.texts.map((t) => (
                    <li key={`${t.label}\0${t.old}\0${t.problem}`} className="grid gap-0.5 border-b px-3 py-1.5 last:border-b-0">
                      <div className="text-muted-foreground">
                        {t.label} · {plural(t.fonts, "font")}
                      </div>
                      {t.problem ? (
                        <>
                          <div className="break-words">{t.old}</div>
                          <Note>Stays as it is: {t.problem}</Note>
                        </>
                      ) : (
                        <>
                          <s className="break-words text-muted-foreground decoration-muted-foreground/60">{t.old}</s>
                          <div className="font-semibold break-words">{t.new || <span className="font-normal text-muted-foreground italic">deleted</span>}</div>
                        </>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </DialogBody>
          <DialogFooter>
            <DialogClose asChild>
              <Button type="button">Cancel</Button>
            </DialogClose>
            <Button variant="primary" type="submit">
              Replace
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

const toggled = (set: Set<string>, key: string) => {
  const next = new Set(set)
  if (!next.delete(key)) next.add(key)
  return next
}

/** Delete the names chosen: those that no font has say so. */
function DeleteDialog(props: { open: boolean; onClose: () => void; what: string; names: OtherName[]; onApply: (keys: string[]) => void }) {
  const [keys, setKeys] = useState<Set<string>>(new Set())
  const [asked, setAsked] = useState(false)
  useEffect(() => {
    if (!props.open) return
    setKeys(new Set())
    setAsked(false)
  }, [props.open])
  return (
    <Dialog open={props.open} onOpenChange={(o) => !o && props.onClose()}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Delete names</DialogTitle>
          <DialogDescription>{props.what}. A name goes in every language, when the fonts are written.</DialogDescription>
        </DialogHeader>
        <DialogBody className="grid grid-cols-2 gap-3">
          {props.names.map((n) => {
            const having = n.values.reduce((sum, [v, count]) => sum + (v === null ? 0 : count), 0)
            return (
              <ChoiceField
                key={n.key}
                title={n.field}
                label={n.label}
                help={having ? plural(having, "font has it", "fonts have it") : "No font has it"}
                control={<Checkbox className="mt-0.5" checked={keys.has(n.key)} onCheckedChange={() => setKeys((s) => toggled(s, n.key))} />}
              />
            )
          })}
          {asked && !keys.size && (
            <div className="col-span-2">
              <Note error>Choose the names to delete.</Note>
            </div>
          )}
        </DialogBody>
        <DialogFooter>
          <DialogClose asChild>
            <Button>Cancel</Button>
          </DialogClose>
          <Button
            variant="danger"
            onClick={() => {
              if (!keys.size) return setAsked(true)
              props.onApply([...keys])
              props.onClose()
            }}
          >
            Delete
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
