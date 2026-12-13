import type { ReactNode } from "react"
import { cn } from "@/lib/utils"

/** A titled section of a page: a hairline border, no fill. */
export function Card(props: { title: string; description?: string; action?: ReactNode; className?: string; children: ReactNode }) {
  return (
    <section className={cn("flex min-h-0 flex-col rounded-lg border", props.className)}>
      <header className="flex items-start gap-3 border-b px-4 py-3">
        <div className="flex-1">
          <h2 className="font-semibold">{props.title}</h2>
          {props.description && <p className="text-xs text-muted-foreground">{props.description}</p>}
        </div>
        {props.action}
      </header>
      <div className="min-h-0 flex-1 p-4">{props.children}</div>
    </section>
  )
}
