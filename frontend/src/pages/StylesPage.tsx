import { useEffect, useState } from "react"
import { Plus, Trash2 } from "lucide-react"
import type { MappingEntry, MappingKind, Snapshot } from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/card"

const KINDS: { kind: MappingKind; title: string; description: string; first: string }[] = [
  { kind: "weights", title: "Weights", description: "The words of each usWeightClass (1–1000).", first: "Class" },
  { kind: "widths", title: "Widths", description: "The words of each usWidthClass (1–9).", first: "Class" },
  { kind: "slopes", title: "Slopes", description: "The words of italic and oblique fonts.", first: "" },
  { kind: "optical", title: "Optical sizes", description: "From the smallest to the largest.", first: "" },
]

const cell =
  "h-7 w-full min-w-0 rounded-sm border border-transparent bg-transparent px-2 outline-none select-text hover:border-input focus:border-ring"

export function StylesPage(props: {
  snap: Snapshot
  onSet: (kind: MappingKind, entries: MappingEntry[]) => Promise<boolean>
  onReset: (kind: MappingKind) => void
}) {
  return (
    <div className="min-h-0 flex-1 overflow-auto p-4">
      <p className="mb-3 text-muted-foreground">
        The words used for each class. Changing them does not change the rows: use Recalculate on the Fonts page, or edit
        the rows, to apply them.
      </p>
      <div className="grid gap-4 lg:grid-cols-2">
        {KINDS.map((k) => (
          <MappingCard key={k.kind} {...k} entries={props.snap.mapping[k.kind]} onSet={props.onSet} onReset={props.onReset} />
        ))}
      </div>
    </div>
  )
}

function MappingCard(props: {
  kind: MappingKind
  title: string
  description: string
  first: string
  entries: MappingEntry[]
  onSet: (kind: MappingKind, entries: MappingEntry[]) => Promise<boolean>
  onReset: (kind: MappingKind) => void
}) {
  const [draft, setDraft] = useState<MappingEntry[]>(props.entries)
  useEffect(() => setDraft(props.entries), [props.entries])
  const numbered = props.kind === "weights" || props.kind === "widths"
  const fixed = props.kind === "slopes"

  const commit = async (next: MappingEntry[]) => {
    if (JSON.stringify(next) === JSON.stringify(props.entries)) return
    // Rows with an empty word are kept here until both words are there.
    if (next.some(([, s, l]) => !String(s).trim() || !String(l).trim())) return
    if (!(await props.onSet(props.kind, next))) setDraft(props.entries)
  }
  const update = (i: number, j: 0 | 1 | 2, value: string) =>
    setDraft(draft.map((e, k) => (k === i ? (e.map((v, n) => (n === j ? (j === 0 && numbered ? Number(value) : value) : v)) as MappingEntry) : e)))
  const add = () => {
    const last = draft.at(-1)
    const value = numbered ? Math.min(Number(last?.[0] ?? 0) + (props.kind === "weights" ? 50 : 1), props.kind === "weights" ? 1000 : 9) : draft.length + 1
    setDraft([...draft, [value, "", ""]])
  }
  const remove = (i: number) => {
    const next = draft.filter((_, k) => k !== i)
    setDraft(next)
    commit(next)
  }

  return (
    <Card
      title={props.title}
      description={props.description}
      action={
        <Button variant="outline" size="sm" onClick={() => props.onReset(props.kind)}>
          Reset defaults
        </Button>
      }
    >
      <div className="max-h-72 overflow-auto">
        <table className="w-full table-fixed">
          <thead className="sticky top-0 bg-background text-left text-xs text-muted-foreground">
            <tr className="border-b">
              <th className="w-20 py-1.5 pl-2 font-medium">{props.first}</th>
              <th className="py-1.5 pl-2 font-medium">Short word</th>
              <th className="py-1.5 pl-2 font-medium">Long word</th>
              {!fixed && <th className="w-9" />}
            </tr>
          </thead>
          <tbody onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && commit(draft)}>
            {draft.map((entry, i) => (
              <tr key={i} className="group border-b">
                <td className="py-0.5 pl-0">
                  {numbered ? (
                    <input
                      className={`${cell} font-mono tabular-nums`}
                      type="number"
                      value={entry[0]}
                      onChange={(e) => update(i, 0, e.target.value)}
                      aria-label="Class"
                    />
                  ) : (
                    <span className="px-2 text-muted-foreground">{fixed ? (entry[0] === "italic" ? "Italic" : "Oblique") : entry[0]}</span>
                  )}
                </td>
                {([1, 2] as const).map((j) => (
                  <td key={j} className="py-0.5">
                    <input
                      className={cell}
                      value={entry[j]}
                      onChange={(e) => update(i, j, e.target.value)}
                      onKeyDown={(e) => e.key === "Enter" && (e.target as HTMLInputElement).blur()}
                      aria-label={j === 1 ? "Short word" : "Long word"}
                    />
                  </td>
                ))}
                {!fixed && (
                  <td>
                    <button
                      className="grid size-7 place-items-center rounded-sm text-muted-foreground opacity-0 group-hover:opacity-100 hover:bg-muted hover:text-foreground focus:opacity-100"
                      onClick={() => remove(i)}
                      aria-label="Remove"
                    >
                      <Trash2 className="size-3.5" />
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!fixed && (
        <Button variant="ghost" size="sm" className="mt-2" onClick={add}>
          <Plus /> Add
        </Button>
      )}
    </Card>
  )
}
