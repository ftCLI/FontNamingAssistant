import { useEffect, useState } from "react"
import { AlertIcon, CheckCircleIcon, DashIcon, UndoIcon, XCircleIcon } from "@primer/octicons-react"
import { api, type Snapshot, type WriteReport } from "@/lib/api"
import { ChoiceField } from "@/components/form-field"
import type { SaveChoices } from "@/components/save-options"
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
  /** The selected rows, and how many of them would be written (checked and changed). */
  selectedIds: number[]
  selectedCount: number
  onWritten: (snapshot: Snapshot) => void
  /** Take back the write just made over the fonts (the Undo of the report). */
  onUndo: () => void
  onError: (message: string) => void
}) {
  const [onlySelected, setOnlySelected] = useState(false)
  const selection = onlySelected && props.selectedCount > 0
  const count = selection ? props.selectedCount : props.count
  const [writing, setWriting] = useState(false)
  const [report, setReport] = useState<WriteReport | null>(null)
  useEffect(() => {
    if (props.open) setReport(null)
  }, [props.open])

  const write = async (outputDir: string | null, save: SaveChoices) => {
    setWriting(true)
    try {
      const result = await api.write(outputDir, selection ? props.selectedIds : null, save.reorderTables, save.stamp)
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
  return (
    <SharedWriteDialog
      open={props.open}
      onOpenChange={(o) => !writing && props.onOpenChange(o)}
      missing={props.missing}
      title={`Write ${plural(count, "changed font")}`}
      description="The new names, style flags and classes are written to the fonts that change. Skipped fonts and fonts that would not change are left as they are. The project files are saved first."
      folder={props.snap.folder}
      copiesName="named"
      copiesNote=""
      action={writing ? "Writing…" : "Write"}
      busy={writing}
      onWrite={(outputDir, save) => void write(outputDir, save)}
      onError={props.onError}
    >
      {props.selectedIds.length > 0 && (
        <ChoiceField
          className="border-b pb-3"
          control={<Checkbox className="mt-0.5" checked={selection} disabled={writing || !props.selectedCount} onCheckedChange={(v) => setOnlySelected(v === true)} />}
          label="Write only the selected fonts"
          help={
            props.selectedCount
              ? `${props.selectedCount} of the ${plural(props.selectedIds.length, "selected font")} ${props.selectedCount === 1 ? "changes" : "change"}`
              : `${props.selectedIds.length === 1 ? "The selected font doesn't change" : `None of the ${props.selectedIds.length} selected fonts changes`}`
          }
          disabled={!props.selectedCount}
        />
      )}
    </SharedWriteDialog>
  )
}

function Report({ report, onUndo }: { report: WriteReport; onUndo: () => void }) {
  const parts = [
    `${report.written} written`,
    `${report.unchanged} unchanged`,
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
              {f.status === "saved" ? (
                <CheckCircleIcon className="mt-0.5 size-4 shrink-0 text-primary" />
              ) : f.status === "failed" ? (
                <XCircleIcon className="mt-0.5 size-4 shrink-0 text-destructive" />
              ) : (
                <DashIcon className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
              )}
              <div className="min-w-0 flex-1 select-text">
                <div className="flex items-baseline gap-2">
                  <span className="truncate">{f.file}</span>
                  <span className="text-xs text-muted-foreground">{f.status === "saved" ? "written" : f.status}</span>
                </div>
                {f.status === "saved" && f.out_file && (
                  <div className="truncate font-mono text-xs text-muted-foreground" title={f.out_file}>
                    {f.out_file}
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
