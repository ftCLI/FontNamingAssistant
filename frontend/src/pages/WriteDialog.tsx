import { useEffect, useState } from "react"
import { AlertIcon, CheckCircleIcon, DashIcon, UndoIcon, XCircleIcon } from "@primer/octicons-react"
import { api, type Snapshot, type WriteReport } from "@/lib/api"
import { FileNamesList, useFileNames } from "@/components/file-names"
import { ChoiceField } from "@/components/form-field"
import type { SaveChoices } from "@/components/save-options"
import { SimilarNames } from "@/components/similar-names"
import { Banner } from "@/components/ui/banner"
import { Button } from "@/components/ui/button"
import { Dialog, DialogBody, DialogClose, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Checkbox } from "@/components/ui/checkbox"
import { WriteDialog as SharedWriteDialog, type Missing } from "@/components/write-dialog"
import { keyText } from "@/lib/keys"

const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`

/**
 * Write the fonts that change (not the skipped ones): the write dialog shared with FontThings
 * (over the fonts or copies in a folder, how they are saved), with the choice of writing only
 * the selected fonts; then the report.
 */
export function WriteDialog(props: {
  open: boolean
  onOpenChange: (open: boolean) => void
  snap: Snapshot
  count: number
  /** Why nothing can be written: name collisions, or no font that changes. */
  missing: Missing | null
  /** The selected rows. */
  selectedIds: number[]
  onWritten: (snapshot: Snapshot) => void
  /** Take back the write just made over the fonts (the Undo of the report). */
  onUndo: () => void
  onError: (message: string) => void
}) {
  const [onlySelected, setOnlySelected] = useState(false)
  const [rename, setRename] = useState(() => localStorage.getItem("fna.rename-files") === "1")
  useEffect(() => localStorage.setItem("fna.rename-files", rename ? "1" : "0"), [rename])
  /** "Rename N files…": no font changes, only the files do. */
  const [filesOnly, setFilesOnly] = useState(false)
  const renames = rename || filesOnly
  // Every file with another name to get: asked on opening, so that with no font to write the
  // dialog can offer to rename them.
  const allNames = useFileNames(props.open, null, null, props.onError)
  const files = (allNames ?? []).filter((n) => !n.problem)
  const toRename = new Set(renames ? files.map((n) => n.id) : [])
  const writes = new Set(props.snap.rows.filter((r) => r.checked && r.changed).map((r) => r.id))
  /** The selected fonts that a write changes, or whose file it renames. */
  const selectedCount = props.selectedIds.filter((id) => writes.has(id) || toRename.has(id)).length
  const selection = onlySelected && selectedCount > 0
  const count = selection ? props.selectedIds.filter((id) => writes.has(id)).length : props.count
  const [writing, setWriting] = useState(false)
  const [report, setReport] = useState<WriteReport | null>(null)
  useEffect(() => {
    if (props.open) return
    setReport(null)
    setFilesOnly(false)
  }, [props.open])

  const write = async (outputDir: string | null, save: SaveChoices) => {
    setWriting(true)
    try {
      const result = await api.write(outputDir, selection ? props.selectedIds : null, save.reorderTables, save.stamp, renames)
      props.onWritten(result.snapshot)
      setReport(result.report)
    } catch (e) {
      props.onOpenChange(false)
      props.onError(e instanceof Error ? e.message : String(e))
    } finally {
      setWriting(false)
    }
  }

  if (report)
    return (
      <Dialog open={props.open} onOpenChange={props.onOpenChange}>
        <DialogContent className="sm:max-w-xl">
          <Report
            report={report}
            onUndo={() => {
              props.onOpenChange(false)
              props.onUndo()
            }}
          />
        </DialogContent>
      </Dialog>
    )
  // With nothing to write, the files can still be renamed (not with name collisions).
  const nothing = props.missing !== null && props.count === 0 && !props.snap.collisions.length
  const missing =
    nothing && files.length
      ? renames
        ? null
        : {
            ...props.missing!,
            text: (
              <>
                {props.missing!.text} {plural(files.length, "file doesn't", "files don't")} have the PostScript name of {files.length === 1 ? "its font" : "their fonts"}.
              </>
            ),
            // The dialog closes on a click of its button: it stays open, on the files.
            action: {
              label: `Rename ${plural(files.length, "file")}…`,
              run: () => {
                setFilesOnly(true)
                props.onOpenChange(true)
              },
            },
          }
      : props.missing
  const fileNames = (copies: boolean, folder: string) => (
    <FileNames
      names={{ ids: selection ? props.selectedIds : null, folder: copies ? folder : null }}
      checked={renames}
      // With no font to write the files are all there is to do: nothing to choose.
      onChecked={count ? setRename : undefined}
      disabled={writing}
      onError={props.onError}
    />
  )
  return (
    <SharedWriteDialog
      open={props.open && allNames !== null}
      onOpenChange={(o) => !writing && props.onOpenChange(o)}
      missing={missing}
      title={count ? `Write ${plural(count, "changed font")}` : "Rename the files"}
      notes={fileNames}
      filesOnly={!count}
      description={
        count
          ? WRITES
          : "The files get the PostScript name of their fonts. The fonts have their names, style flags and classes already: what is in them does not change."
      }
      folder={props.snap.folder}
      copiesName="named"
      copiesNote=""
      action={count ? (writing ? "Writing…" : "Write") : writing ? "Renaming…" : "Rename"}
      busy={writing}
      onWrite={(outputDir, save) => void write(outputDir, save)}
      onError={props.onError}
    >
      {count > 0 && props.snap.similar.length > 0 && (
        <Banner variant="warning">
          <SimilarNames names={props.snap.similar} />
        </Banner>
      )}
      {props.selectedIds.length > 0 && (
        <ChoiceField
          className="border-b pb-3"
          control={<Checkbox className="mt-0.5" checked={selection} disabled={writing || !selectedCount} onCheckedChange={(v) => setOnlySelected(v === true)} />}
          label="Write only the selected fonts"
          help={
            selectedCount
              ? `${selectedCount} of the ${plural(props.selectedIds.length, "selected font")} ${selectedCount === 1 ? "changes" : "change"}`
              : `${props.selectedIds.length === 1 ? "The selected font doesn't change" : `None of the ${props.selectedIds.length} selected fonts changes`}`
          }
          disabled={!selectedCount}
        />
      )}
    </SharedWriteDialog>
  )
}

const WRITES =
  "The new names, style flags and classes are written to the fonts that change. Skipped fonts and fonts that would not change are left as they are. The project files are saved first."

/** The files renamed to match the PostScript name: the choice (without `onChecked` there is none) and what each becomes. */
function FileNames(props: { names: { ids: number[] | null; folder: string | null }; checked: boolean; onChecked?: (checked: boolean) => void; disabled: boolean; onError: (message: string) => void }) {
  const names = useFileNames(props.checked && props.names.folder !== "", props.names.ids, props.names.folder, props.onError)
  const renamed = (names ?? []).filter((n) => !n.problem).length
  const kept = (names ?? []).length - renamed
  const said = !props.checked
    ? "Also the files of the fonts that don't change. Undo gives them their names back."
    : names === null
      ? undefined
      : [renamed || !kept ? (renamed ? `${plural(renamed, "file gets", "files get")} a new name` : "The files have these names already") : "", kept ? `${plural(kept, "file keeps its", "files keep their")} name` : ""].filter(Boolean).join(" · ")
  return (
    <div className="grid gap-2 border-t pt-3">
      {props.onChecked ? (
        <ChoiceField
          control={<Checkbox className="mt-0.5" checked={props.checked} disabled={props.disabled} onCheckedChange={(v) => props.onChecked?.(v === true)} />}
          label="Rename the files to match the PostScript name"
          help={said}
          disabled={props.disabled}
        />
      ) : (
        <span className="text-xs text-muted-foreground">{said}</span>
      )}
      {names !== null && names.length > 0 && <FileNamesList names={names} />}
    </div>
  )
}

function Report({ report, onUndo }: { report: WriteReport; onUndo: () => void }) {
  const parts = [
    `${report.written} written`,
    report.renamed ? `${report.renamed} renamed` : "",
    `${report.fonts.filter((f) => f.status === "unchanged" && !f.out_file).length} unchanged`,
    report.failed ? `${report.failed} failed` : "",
    report.missing.length ? `${report.missing.length} missing` : "",
  ].filter(Boolean)
  return (
    <>
      <DialogHeader>
        <DialogTitle>{report.failed ? "Written, with errors" : "Done"}</DialogTitle>
        <DialogDescription>{parts.join(" · ")}</DialogDescription>
      </DialogHeader>
      <DialogBody>
        <div className="rounded-md border">
          {report.fonts.map((f) => (
            <div key={f.file + f.out_file} className="flex gap-2.5 border-b px-3 py-2 last:border-b-0">
              {f.status === "saved" || (f.status === "unchanged" && f.out_file) ? (
                <CheckCircleIcon className="mt-0.5 size-4 shrink-0 text-primary" />
              ) : f.status === "failed" ? (
                <XCircleIcon className="mt-0.5 size-4 shrink-0 text-destructive" />
              ) : (
                <DashIcon className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
              )}
              <div className="min-w-0 flex-1 select-text">
                <div className="flex items-baseline gap-2">
                  <span className="truncate">{f.file}</span>
                  <span className="text-xs text-muted-foreground">{f.status === "saved" ? "written" : f.status === "unchanged" && f.out_file ? "renamed" : f.status}</span>
                </div>
                {f.out_file && (
                  <div className="truncate font-mono text-xs text-muted-foreground" title={f.out_file}>
                    {f.out_file}
                  </div>
                )}
                {f.name_problem && (
                  <div className="flex items-start gap-1 text-xs text-attention">
                    <AlertIcon className="mt-px size-3 shrink-0" /> The file keeps its name: {f.name_problem}
                  </div>
                )}
                {f.error && <div className="text-xs text-destructive">{f.error}</div>}
                {f.warnings.map((w) => (
                  <div key={w} className="flex items-start gap-1 text-xs text-attention">
                    <AlertIcon className="mt-px size-3 shrink-0" /> {w}
                  </div>
                ))}
              </div>
            </div>
          ))}
          {report.missing.map((m) => (
            <div key={m} className="flex gap-2.5 border-b px-3 py-2 text-muted-foreground last:border-b-0">
              <XCircleIcon className="mt-0.5 size-4 shrink-0" /> {m}: file not found
            </div>
          ))}
        </div>
      </DialogBody>
      <DialogFooter>
        {/* Written over the fonts: Undo puts them back, and the names wait again. */}
        {report.undoable && (
          <Button onClick={onUndo} title={`Put the fonts back as they were before this write (${keyText("Ctrl+Z")})`}>
            <UndoIcon /> Undo
          </Button>
        )}
        <DialogClose asChild>
          <Button>Close</Button>
        </DialogClose>
      </DialogFooter>
    </>
  )
}
