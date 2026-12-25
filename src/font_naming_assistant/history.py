"""
The writes over the fonts that can be taken back (FontThings' module, plus the files renamed).

A write that saves fonts over themselves keeps, for each font, the bytes of its file before and
after (a *step*): Undo puts the bytes before back, Redo the bytes after, the last write first. A
font that changed since its step (another program wrote it, or it was moved) keeps the step from
being taken back. A font that the write renamed gets its name back too.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from font_naming_assistant.moves import move_all, same_file

#: The steps kept: each holds its fonts twice.
STEPS = 10
#: And the bytes they may hold together: the oldest steps go first.
BYTES = 1024 * 1024 * 1024


@dataclass(frozen=True)
class Written:
    """A font written over itself: its file, as it was before and as it is after."""

    path: Path
    before: bytes
    after: bytes
    #: Its new file, when the write renamed it.
    renamed: Path | None = None

    @property
    def path_after(self) -> Path:
        return self.renamed or self.path


@dataclass(frozen=True)
class Step:
    #: What Undo and Redo say they take back: "Fix: Style flags on 3 fonts".
    title: str
    fonts: tuple[Written, ...]
    #: What the tool that wrote needs to be as it was before the write (Fonts: the edits that
    #: waited), if it keeps anything.
    extra: Any = None

    @property
    def size(self) -> int:
        return sum(len(f.before) + len(f.after) for f in self.fonts)


@dataclass
class WriteHistory:
    """The steps of Undo and of Redo, the last one at the end."""

    undo: list[Step] = field(default_factory=list)
    redo: list[Step] = field(default_factory=list)

    def record(
        self,
        title: str | Callable[[int], str],
        before: dict[Path, bytes],
        extra: Any = None,
        renamed: dict[Path, Path] | None = None,
    ) -> Step | None:
        """
        A tool wrote these fonts over themselves: ``before`` has the bytes each file had, and
        ``renamed`` the new file of the fonts that got one. The fonts whose file is as it was
        (nothing was saved after all) are left out; with none left there is no step. A new step
        ends Redo. ``title`` can be made from how many fonts the step has.
        """
        fonts = []
        for path, old in before.items():
            target = (renamed or {}).get(path)
            try:
                new = (target or path).read_bytes()
            except OSError:
                continue
            if new != old or target is not None:
                fonts.append(Written(path, old, new, target))
        if not fonts:
            return None
        step = Step(title if isinstance(title, str) else title(len(fonts)), tuple(fonts), extra)
        self.undo.append(step)
        self.redo = []
        del self.undo[:-STEPS]
        while len(self.undo) > 1 and sum(s.size for s in self.undo) > BYTES:
            del self.undo[0]
        return step

    def travel(self, back: bool) -> Step | None:
        """
        Undo (``back``) or redo the last step: its fonts get the bytes and the names they had
        before, or after. Nothing is written when one of them is no longer as the step left it, or
        when another file has the name one of them would get.
        """
        source, target = (self.undo, self.redo) if back else (self.redo, self.undo)
        if not source:
            return None
        step = source[-1]
        places = [
            (font.path_after, font.path) if back else (font.path, font.path_after)
            for font in step.fonts
        ]
        for font, (here, _) in zip(step.fonts, places, strict=True):
            now = font.after if back else font.before
            if not here.is_file() or here.read_bytes() != now:
                raise RuntimeError(
                    f"{here.name} changed after this step ({step.title}): it can't be put back."
                )
        for _, there in places:
            if there.exists() and not any(same_file(there, here) for here, _ in places):
                raise RuntimeError(
                    f"Another file is now named {there.name}: "
                    f"the fonts of this step ({step.title}) can't get their names."
                )
        moves = {here: there for here, there in places if str(here) != str(there)}
        failed = move_all(moves)
        if failed:
            move_all({there: here for here, there in moves.items() if here not in failed})
            file, reason = next(iter(failed.items()))
            raise RuntimeError(f"{file.name} can't be renamed: {reason}.")
        for font, (_, there) in zip(step.fonts, places, strict=True):
            if font.before != font.after:
                there.write_bytes(font.before if back else font.after)
        source.pop()
        target.append(step)
        return step

    @property
    def undo_title(self) -> str | None:
        return self.undo[-1].title if self.undo else None

    @property
    def redo_title(self) -> str | None:
        return self.redo[-1].title if self.redo else None
