import sys
if len(sys.argv) > 2 and sys.argv[1] == "--smoke":
    import shutil, tempfile
    from pathlib import Path
    from foundrytools_cli.lib.batch import FontStatus, SaveOptions
    from foundrytools_cli.lib.core.font import Font
    from font_naming_assistant.project.apply import apply_rows
    from font_naming_assistant.project.state import open_project
    from font_naming_assistant.project.details import *  # noqa
    tmp = Path(tempfile.mkdtemp()) / "f"
    shutil.copytree(sys.argv[2], tmp)
    state = open_project(tmp)
    for row in state.rows:
        row.family_name = "Smoke Family"
    report = apply_rows(state, SaveOptions(overwrite=True))
    with Font(tmp / "SourceSans3-Regular.otf") as font:
        assert font.t_name.get_debug_name(1) == "Smoke Family"
    print("SMOKE OK", report.count(FontStatus.SAVED), "saved")
    raise SystemExit(0)
from font_naming_assistant.__main__ import main
raise SystemExit(main())
