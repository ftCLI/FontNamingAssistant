"""Writing the checked rows to the fonts, as ``ftcli assistant commit`` does (no Qt)."""

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path
from shutil import copyfile

from foundrytools_cli.lib.assistant.session import commit_row
from foundrytools_cli.lib.batch import (
    FontResult,
    FontStatus,
    SaveOptions,
    SavePolicy,
    run_batch,
    save_font,
)
from foundrytools_cli.lib.core.font import Font
from foundrytools_cli.lib.utils.output_files import claim_output

from font_naming_assistant.project.other_names import Edits, apply_edits
from font_naming_assistant.project.state import ProjectState
from font_naming_assistant.project.values import read_values


def find_collisions(state: ProjectState) -> list[str]:
    """The name collisions of the project, one message each, in the words of the UI."""
    return [
        message.replace("Same family/subfamily ", "Same family and style ", 1)
        for message in state.project.find_collisions(state.rows, state.options)
    ]


def find_similar_names(state: ProjectState) -> list[str]:
    """
    The checked fonts that Word on Windows shows with the same name, as it cuts it at 31
    characters: one message per name. They can be written all the same.
    """
    return [
        message.replace(" of nameID 16 and 17 ", " ", 1)
        for message in state.project.find_similar_names(state.rows, state.options)
    ]


class CollisionError(Exception):
    """Two checked rows would get the same names: nothing is written."""

    def __init__(self, collisions: list[str]) -> None:
        super().__init__("\n".join(collisions))
        self.collisions = collisions


@dataclass
class FontReport:
    """What happened to one font."""

    file: Path
    status: FontStatus
    out_file: Path | None = None
    warnings: list[str] = field(default_factory=list)
    error: str = ""


@dataclass
class ApplyReport:
    fonts: list[FontReport] = field(default_factory=list)
    #: Checked rows whose font file does not exist.
    missing: list[str] = field(default_factory=list)

    def count(self, status: FontStatus) -> int:
        return sum(1 for f in self.fonts if f.status is status)


def apply_rows(
    state: ProjectState,
    save_options: SaveOptions,
    on_progress: Callable[[int, int, Path], None] | None = None,
    stamp: bool = False,
    copy_names: dict[Path, str] | None = None,
) -> ApplyReport:
    """
    Write the checked rows to their fonts with the project's options; a font is saved only if
    it changed. With an output folder, the copies keep the subfolder of the font under the
    fonts folder, so that fonts with the same file name in different subfolders do not
    overwrite each other. With ``stamp``, the saved fonts get the current time as
    ``head.modified`` (``ftcli -rts``).

    A font written over itself keeps its file, whatever its extension. ``copy_names`` has the file
    names of the copies that get another one: these are copied also when the font doesn't change.

    :raises CollisionError: If two checked rows would get the same names (nothing is written).
    """
    collisions = find_collisions(state)
    if collisions:
        raise CollisionError(collisions)
    report = ApplyReport()
    rows_by_file = {}
    for row in state.rows:
        if not row.selected:
            continue
        file = state.project.font_file(row).resolve()
        if file.exists():
            rows_by_file[file] = row
        else:
            report.missing.append(row.file_name)
    total = len(rows_by_file)
    warnings: dict[Path, list[str]] = {}
    saved: dict[Path, Path] = {}
    copy_names = copy_names or {}

    done = 0

    def fonts(files: list[Path]) -> Iterator[Font]:
        nonlocal done
        for file in files:
            done += 1
            if on_progress is not None:
                on_progress(done, total, file)
            try:
                font = Font(file, recalc_timestamp=stamp)
            except Exception as e:  # noqa: BLE001 - reported, the other fonts go on
                report.fonts.append(FontReport(file=file, status=FontStatus.FAILED, error=str(e)))
                continue
            yield font

    def save(font: Font, file: Path, options: SaveOptions, modified: bool) -> Path | None:
        if options.output_dir is None:
            if not modified:
                return None
            font.save(file, reorder_tables=options.reorder_tables)
            return file
        name = copy_names.get(file)
        if name is None:
            return save_font(font, options) if modified else None
        out_file = claim_output(options.output_dir / name)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        if modified:
            font.save(out_file, reorder_tables=options.reorder_tables)
        else:
            copyfile(file, out_file)
        return out_file

    def task(font: Font, options: SaveOptions) -> None:
        if font.file is None:
            return
        file = font.file.resolve()
        row = rows_by_file[file]
        # The other names first: the alternative Unique ID takes the manufacturer.
        other = write_other_names(font, file, state.edits_of(row))
        result = commit_row(font, row, state.options)
        warnings[file] = result.warnings
        out_file = save(font, file, options, result.modified or other)
        if out_file is not None:
            saved[file] = out_file

    def on_result(font: Font, result: FontResult) -> None:
        file = Path(result.file or "").resolve()
        # The task saves the font: for run_batch it is unchanged.
        status = FontStatus.SAVED if file in saved else result.status
        report.fonts.append(
            FontReport(
                file=file,
                status=status,
                out_file=saved.get(file),
                warnings=warnings.get(file, []),
                error=str(result.error) if result.error else "",
            )
        )

    for output_dir, files in _output_dirs(
        rows_by_file, state.project.root, save_options.output_dir
    ).items():
        run_batch(
            fonts(files),
            task,
            policy=SavePolicy.NEVER,
            task_options={"options": replace(save_options, output_dir=output_dir)},
            on_result=on_result,
        )
    return report


def write_other_names(font: Font, file: Path, edits: Edits) -> bool:
    """Write the changes to the other names of a font; whether they changed it."""
    return bool(edits) and apply_edits(font, edits, read_values(file))


def copy_folder(file: Path, root: Path, output_dir: Path) -> Path:
    """
    The folder of the copy of a font: the output folder plus the subfolder of the font under
    ``root`` (the output folder itself for a font outside ``root``).
    """
    try:
        return output_dir / file.parent.relative_to(root.resolve())
    except ValueError:
        return output_dir


def _output_dirs(
    files: Iterable[Path], root: Path, output_dir: Path | None
) -> dict[Path | None, list[Path]]:
    """
    The fonts by the folder of their copies (:func:`copy_folder`), or ``None`` for all when the
    fonts are saved in place.
    """
    groups: dict[Path | None, list[Path]] = {}
    for file in files:
        folder = None if output_dir is None else copy_folder(file, root, output_dir)
        groups.setdefault(folder, []).append(file)
    return groups
