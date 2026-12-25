import { useEffect, useState } from "react"
import { AlertIcon, ArrowRightIcon } from "@primer/octicons-react"
import { api, type FileName } from "@/lib/api"

/**
 * The files that a write renames to match the PostScript name of their fonts, as Python plans them:
 * for some fonts only (`ids`), or for the copies in a folder. Null until they are known, or while
 * `active` is off; the last ones stay while others are asked.
 */
export function useFileNames(active: boolean, ids: number[] | null, outputDir: string | null, onError: (message: string) => void): FileName[] | null {
  const [names, setNames] = useState<FileName[] | null>(null)
  const key = JSON.stringify([outputDir, ids])
  useEffect(() => {
    if (!active) {
      setNames(null)
      return
    }
    let stale = false
    const [folder, chosen] = JSON.parse(key) as [string | null, number[] | null]
    // A folder is typed one letter at a time.
    const timer = setTimeout(
      () => {
        api.fileNames(folder, chosen).then(
          (n) => !stale && setNames(n),
          (e) => {
            if (stale) return
            setNames([])
            onError(e instanceof Error ? e.message : String(e))
          },
        )
      },
      folder === null ? 0 : 250,
    )
    return () => {
      stale = true
      clearTimeout(timer)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, key])
  return names
}

/** The files with a new name, now and after; the ones that keep theirs come first, with the reason. */
export function FileNamesList({ names }: { names: FileName[] }) {
  const sorted = [...names].sort((a, b) => Number(Boolean(b.problem)) - Number(Boolean(a.problem)))
  return (
    <ul aria-label="File names" tabIndex={0} className="max-h-44 overflow-auto rounded-md border text-xs outline-none select-text focus-visible:outline-2 focus-visible:outline-solid focus-visible:outline-ring">
      {sorted.map((n) => (
        <li key={n.id} className="border-b px-3 py-1.5 last:border-b-0">
          {n.problem ? (
            <>
              <div className="truncate" title={n.file}>
                {n.file}
              </div>
              <div className="flex items-start gap-1 text-attention">
                <AlertIcon className="mt-0.5 size-3 shrink-0" /> Keeps its name: {n.problem}
              </div>
            </>
          ) : (
            <div className="flex min-w-0 items-center gap-2" title={`${n.file} → ${n.name}`}>
              <s className="truncate text-muted-foreground decoration-muted-foreground/60">{n.file}</s>
              <ArrowRightIcon className="size-3 shrink-0 text-muted-foreground" />
              <span className="truncate font-semibold">{n.name}</span>
            </div>
          )}
        </li>
      ))}
    </ul>
  )
}
