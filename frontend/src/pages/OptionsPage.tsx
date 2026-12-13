import { useEffect, useState } from "react"
import type { Options, Snapshot } from "@/lib/api"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Card } from "@/components/card"

const NAME_ID_LABELS: Record<number, string> = {
  1: "Family",
  2: "Subfamily",
  3: "Unique ID",
  4: "Full name",
  5: "Version",
  6: "PostScript name",
  16: "Typographic family",
  17: "Typographic subfamily",
  21: "WWS family",
  22: "WWS subfamily",
}

const ELIDABLE = [
  { key: "width_elidable", keep: "keep_width_elidable", title: "Width" },
  { key: "weight_elidable", keep: "keep_weight_elidable", title: "Weight" },
  { key: "optical_elidable", keep: "keep_optical_elidable", title: "Optical size" },
] as const

const SHORTEN = [
  { key: "shorten_width", title: "Width" },
  { key: "shorten_weight", title: "Weight" },
  { key: "shorten_slope", title: "Slope" },
  { key: "shorten_optical", title: "Optical size" },
] as const

const FLAGS: { key: keyof Options; title: string; description: string }[] = [
  { key: "auto_shorten", title: "Shorten long names", description: "Use the short words, one kind at a time, when a name is too long." },
  { key: "super_family", title: "Super family", description: "Width and optical size words go in the subfamily names instead of the family names." },
  { key: "oblique_not_italic", title: "Oblique is not italic", description: "Don't set the italic flags on oblique fonts (for families with italic and oblique)." },
  { key: "alt_uid", title: "Alternative unique ID", description: "nameID 3 as “Manufacturer: Family-Subfamily: Year”." },
  { key: "cff", title: "Write CFF names", description: "Also write the names in the CFF table of PostScript fonts." },
]

export function OptionsPage(props: { snap: Snapshot; onSet: (options: Options) => Promise<boolean>; onReset: () => void }) {
  const options = props.snap.options
  const [draft, setDraft] = useState<Options>(options)
  useEffect(() => setDraft(options), [options])

  const commit = async (next: Options) => {
    setDraft(next)
    if (JSON.stringify(next) === JSON.stringify(options)) return
    if (!(await props.onSet(next))) setDraft(options)
  }
  const toggleIn = (list: number[], id: number, on: boolean) => (on ? [...list, id].sort((a, b) => a - b) : list.filter((x) => x !== id))
  const linked = draft.linked_styles
  const linkedEqual = linked !== null && linked[0] === linked[1]

  return (
    <div className="min-h-0 flex-1 overflow-auto p-4">
      <div className="mb-3 flex items-baseline gap-3">
        <p className="flex-1 text-muted-foreground">
          How the names are built. They are saved in ftCLI_files/assistant_options.json, the file that{" "}
          <span className="font-mono text-xs">ftcli assistant commit</span> reads too.
        </p>
        <Button variant="outline" size="sm" onClick={props.onReset}>
          Reset defaults
        </Button>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Elidable words" description="Words left out of the names, as “Regular” in “Family Italic” instead of “Family Regular Italic”.">
          <div className="grid grid-cols-[110px_1fr_auto] items-center gap-x-3 gap-y-2">
            {ELIDABLE.map((e) => (
              <div key={e.key} className="contents">
                <label htmlFor={e.key} className="text-muted-foreground">
                  {e.title}
                </label>
                <Input
                  id={e.key}
                  className="h-8"
                  value={draft[e.key]}
                  onChange={(ev) => setDraft({ ...draft, [e.key]: ev.target.value })}
                  onBlur={() => commit(draft)}
                  onKeyDown={(ev) => ev.key === "Enter" && (ev.target as HTMLInputElement).blur()}
                />
                <label className="flex items-center gap-2">
                  <Checkbox checked={draft[e.keep]} onCheckedChange={(v) => commit({ ...draft, [e.keep]: v === true })} />
                  Keep it in the names
                </label>
              </div>
            ))}
          </div>
        </Card>

        <Card title="Linked styles" description="The regular and bold weights of a family, linked by the style-map bits (RIBBI).">
          <label className="flex items-center gap-2">
            <Checkbox
              checked={linked !== null}
              onCheckedChange={(v) => commit({ ...draft, linked_styles: v === true ? [400, 700] : null })}
            />
            Link a regular and a bold weight
          </label>
          <div className={cn("mt-3 flex items-center gap-3", linked === null && "opacity-50")}>
            {(["Regular", "Bold"] as const).map((title, i) => (
              <label key={title} className="flex items-center gap-2">
                <span className="text-muted-foreground">{title}</span>
                <Input
                  type="number"
                  min={1}
                  max={1000}
                  step={50}
                  className="h-8 w-24 font-mono tabular-nums"
                  disabled={linked === null}
                  value={linked?.[i] ?? ""}
                  onChange={(ev) => {
                    const pair = [...(linked ?? [400, 700])] as [number, number]
                    pair[i] = Number(ev.target.value)
                    setDraft({ ...draft, linked_styles: pair })
                  }}
                  onBlur={() => !linkedEqual && commit(draft)}
                  onKeyDown={(ev) => ev.key === "Enter" && (ev.target as HTMLInputElement).blur()}
                />
              </label>
            ))}
          </div>
          {linkedEqual && <p className="mt-2 text-xs text-destructive">The regular and the bold weight must differ.</p>}
        </Card>

        <Card
          title="Name IDs"
          description="Which names are written, and where the short words are used instead of the long ones."
          className="lg:col-span-2"
        >
          <div className="overflow-auto">
            <table className="w-full min-w-[640px]">
              <thead className="text-left text-xs text-muted-foreground">
                <tr className="border-b">
                  <th className="py-1.5 font-medium">Name</th>
                  <th className="w-20 py-1.5 text-center font-medium">Write</th>
                  {SHORTEN.map((s) => (
                    <th key={s.key} className="w-28 py-1.5 text-center font-medium">
                      Short {s.title.toLowerCase()}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {props.snap.name_ids.all.map((id) => {
                  const written = !draft.exclude_name_ids.includes(id)
                  return (
                    <tr key={id} className="border-b last:border-b-0">
                      <td className="py-1.5">
                        <span className="inline-block w-8 font-mono text-xs text-muted-foreground tabular-nums">{id}</span>
                        <span className={cn(!written && "text-muted-foreground line-through")}>{NAME_ID_LABELS[id] ?? `Name ${id}`}</span>
                      </td>
                      <td className="text-center">
                        <Checkbox
                          checked={written}
                          aria-label={`Write name ID ${id}`}
                          onCheckedChange={(v) => commit({ ...draft, exclude_name_ids: toggleIn(draft.exclude_name_ids, id, v !== true) })}
                        />
                      </td>
                      {SHORTEN.map((s) =>
                        props.snap.name_ids[s.key].includes(id) ? (
                          <td key={s.key} className="text-center">
                            <Checkbox
                              checked={draft[s.key].includes(id)}
                              disabled={!written}
                              aria-label={`Short ${s.title.toLowerCase()} word in name ID ${id}`}
                              onCheckedChange={(v) => commit({ ...draft, [s.key]: toggleIn(draft[s.key], id, v === true) })}
                            />
                          </td>
                        ) : (
                          <td key={s.key} className="text-center text-muted-foreground/50">
                            ·
                          </td>
                        ),
                      )}
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </Card>

        <Card title="Other options" className="lg:col-span-2">
          <div className="grid gap-3 md:grid-cols-2">
            {FLAGS.map((f) => (
              <label key={f.key} className="flex items-start gap-2.5">
                <Checkbox className="mt-0.5" checked={draft[f.key] === true} onCheckedChange={(v) => commit({ ...draft, [f.key]: v === true })} />
                <span>
                  <span className="font-medium">{f.title}</span>
                  <span className="block text-xs text-muted-foreground">{f.description}</span>
                </span>
              </label>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}
