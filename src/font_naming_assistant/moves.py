"""
Renaming several files at once: a file can take the name that another one of them leaves, also
when two of them swap their names. No file is ever replaced.
"""

import uuid
from pathlib import Path


def same_file(a: Path, b: Path) -> bool:
    """Whether two paths are one file: names that differ only by case are, on Windows and macOS."""
    try:
        return a.samefile(b)
    except OSError:
        return False


def move_all(moves: dict[Path, Path]) -> dict[Path, str]:
    """
    Rename each file to the path it goes to. A file that can't be renamed keeps its name; the
    others go on.

    :return: The files not renamed, with the reason.
    """
    failed: dict[Path, str] = {}
    # As text: on Windows two paths that differ only by case are equal.
    waiting = {source: target for source, target in moves.items() if str(source) != str(target)}
    # Where each file is now: a file of a cycle waits under a name of its own.
    now = {source: source for source in waiting}

    def give_up(source: Path, reason: str) -> None:
        failed[source] = reason
        del waiting[source]
        if now[source] != source and not source.exists():
            now[source].rename(source)

    while waiting:
        ready = [s for s, t in waiting.items() if not t.exists() or same_file(now[s], t)]
        for source in ready:
            target = waiting[source]
            try:
                # Two files of the batch can ask for one name: the first has it.
                if target.exists() and not same_file(now[source], target):
                    continue
                now[source].rename(target)
                del waiting[source]
            except OSError as e:
                give_up(source, e.strerror or str(e))
        if ready:
            continue
        held = {now[s] for s in waiting}
        blocked = [s for s, t in waiting.items() if not any(same_file(t, other) for other in held)]
        if blocked:
            for source in blocked:
                give_up(source, f"{waiting[source].name} is there already")
            continue
        # Only cycles are left: one file steps aside, so that the others can go.
        source = next(iter(waiting))
        aside = source.with_name(f".{uuid.uuid4().hex}{source.suffix}")
        try:
            now[source].rename(aside)
            now[source] = aside
        except OSError as e:
            give_up(source, e.strerror or str(e))
    return failed
