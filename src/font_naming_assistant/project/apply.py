"""Writing the checked rows to the fonts, as ``ftcli assistant commit`` does (no Qt)."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from foundrytools_cli.lib.assistant.session import commit_row
from foundrytools_cli.lib.batch import FontResult, FontStatus, SaveOptions, run_batch
from foundrytools_cli.lib.core.font import Font

from font_naming_assistant.project.state import ProjectState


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
) -> ApplyReport:
    """
    Write the checked rows to their fonts with the project's options; a font is saved only if
    it changed.

    :raises CollisionError: If two checked rows would get the same names (nothing is written).
    """
    collisions = state.project.find_collisions(state.rows, state.options)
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

    def fonts() -> Iterator[Font]:
        for index, file in enumerate(rows_by_file, start=1):
            if on_progress is not None:
                on_progress(index, total, file)
            try:
                font = Font(file)
            except Exception as e:  # noqa: BLE001 - reported, the other fonts go on
                report.fonts.append(FontReport(file=file, status=FontStatus.FAILED, error=str(e)))
                continue
            yield font

    def task(font: Font) -> bool:
        if font.file is None:
            return False
        file = font.file.resolve()
        result = commit_row(font, rows_by_file[file], state.options)
        warnings[file] = result.warnings
        return result.modified

    def on_result(font: Font, result: FontResult) -> None:
        file = Path(result.file or "").resolve()
        report.fonts.append(
            FontReport(
                file=file,
                status=result.status,
                out_file=result.out_file,
                warnings=warnings.get(file, []),
                error=str(result.error) if result.error else "",
            )
        )

    run_batch(fonts(), task, save_options, on_result=on_result)
    return report
