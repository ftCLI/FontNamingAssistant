"""
The names that the app doesn't build from the family and the style: copyright, license, designer
and the like. What the user changes waits here, per font, until the fonts are written.

The edits of a font are values by key. ``"13"`` is the text typed for a name: it goes to the English
Windows record, and to the English Macintosh one only if the font has it, as the names that
``commit`` writes; ``None`` deletes the name in every language. ``"13/3/1/1031"`` is a record alone
(ID, platform, encoding, language), changed by a command in the languages the page doesn't show:
it comes after the typed text. ``"CFF/Notice"`` is a name of the CFF table.
"""

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path

from fontTools.ttLib.tables._n_a_m_e import (
    _MAC_LANGUAGES,
    _WINDOWS_LANGUAGES,
    makeName,
)
from foundrytools_cli.lib.core.font import Font
from foundrytools_cli.lib.utils.ps_names import cff_string_error

from font_naming_assistant.project.values import (
    MAC_ENGLISH,
    OTHER_CFF_NAMES,
    OTHER_NAME_IDS,
    WINDOWS_ENGLISH,
    FontValues,
    RecordKey,
    best_name,
)

#: The changes that wait for a font, by key.
Edits = dict[str, str | None]

FILE_NAME = "other_names.json"
FILE_VERSION = 1

#: What stands for a character that could not be read: such a record is never rewritten.
_UNREADABLE = "\ufffd"


@dataclass(frozen=True)
class OtherName:
    """A name of the page: its key, how it is called, and the field of the font it is in."""

    key: str
    label: str
    field: str
    group: str
    #: The lines of its field: more than one for a long text.
    lines: int = 1
    url: bool = False

    @property
    def cff(self) -> bool:
        return self.key.startswith("CFF/")


def _name(name_id: int, group: str, lines: int = 1, url: bool = False) -> OtherName:
    return OtherName(str(name_id), OTHER_NAME_IDS[name_id], f"name ID {name_id}", group, lines, url)


NAMES = (
    _name(0, "Rights", lines=2),
    _name(7, "Rights", lines=2),
    _name(13, "Rights", lines=3),
    _name(14, "Rights", url=True),
    _name(8, "Authors"),
    _name(9, "Authors"),
    _name(11, "Authors", url=True),
    _name(12, "Authors", url=True),
    _name(10, "Description", lines=2),
    _name(19, "Description"),
    *(
        OtherName(f"CFF/{attr}", label, f"CFF.{attr}", "CFF names", lines=2)
        for attr, label in OTHER_CFF_NAMES.items()
    ),
)
BY_KEY = {name.key: name for name in NAMES}


# The values of a font ------------------------------------------------------------------------


def can_have(values: FontValues, name: OtherName) -> bool:
    """Whether a font can have a name: the CFF ones need a CFF table, all a font that was read."""
    return bool(values.cff) if name.cff else values.readable


def records_of(values: FontValues, name: OtherName) -> dict[RecordKey, str]:
    """The records of a name of the ``name`` table, in every language."""
    return {k: v for k, v in values.others.items() if str(k[0]) == name.key}


def shown(values: FontValues, name: OtherName) -> str | None:
    """The value of a name that the page shows; ``None`` when the font doesn't have it."""
    if name.cff:
        return values.cff_others.get(name.key.removeprefix("CFF/"))
    return best_name({k[1:]: v for k, v in records_of(values, name).items()})


def _state(values: FontValues, name: OtherName) -> object:
    return shown(values, name) if name.cff else records_of(values, name)


def changes(before: FontValues, after: FontValues, name: OtherName) -> bool:
    return _state(before, name) != _state(after, name)


def values_with(values: FontValues, edits: Edits) -> FontValues:
    """The values of a font once its edits are written."""
    if not edits or not values.readable:
        return values
    records = dict(values.others)
    cff = dict(values.cff_others)
    # The typed texts first, then the records changed alone.
    for key, value in sorted(edits.items(), key=lambda item: item[0].count("/")):
        if key.startswith("CFF/"):
            if values.cff:
                cff[key.removeprefix("CFF/")] = value
        elif "/" in key:
            record = _record_key(key)
            if value is None:
                records.pop(record, None)
            elif record in records:
                records[record] = value
        elif value is None:
            for record in [k for k in records if k[0] == int(key)]:
                del records[record]
        else:
            _write_english(records, int(key), value)
    return replace(values, others=records, cff_others=cff)


def _write_english(records: dict[RecordKey, str], name_id: int, value: str) -> None:
    for platform in (WINDOWS_ENGLISH, MAC_ENGLISH):
        target = (name_id, *platform)
        # The English record of the platform, also in another encoding.
        found = [k for k in records if k[:2] == target[:2] and k[3] == target[3]]
        if platform == MAC_ENGLISH and not found:
            continue
        for key in found:
            if key != target:
                del records[key]
        if can_encode(target, value):
            records[target] = value
        else:
            # An old Macintosh record can't have every character: better none than another text.
            records.pop(target, None)


def loses_mac(before: FontValues, after: FontValues, name: OtherName) -> bool:
    """The English Macintosh record goes, because it can't have the characters typed."""
    if name.cff or shown(after, name) is None:
        return False
    return (int(name.key), *MAC_ENGLISH) in before.others.keys() - after.others.keys()


def manufacturer(values: FontValues) -> str:
    """The name that the alternative Unique ID takes, as ``assistant_commit.get_font_info``."""
    for name_id in (8, 9):
        records = [(k, v) for k, v in values.others.items() if k[0] == name_id and v]
        english = [v for k, v in records if (k[1], k[3]) in ((1, 0), (3, 0x409))]
        if records:
            return english[0] if english else records[-1][1]
    return ""


def languages(values: FontValues, name: OtherName) -> set[str]:
    """The languages of a name other than English, by code."""
    found = set()
    for _, platform_id, _, language_id in records_of(values, name):
        table = {1: _MAC_LANGUAGES, 3: _WINDOWS_LANGUAGES}.get(platform_id, {})
        code = table.get(language_id)
        if code is not None and code != "en":
            found.add(code)
    return found


def can_encode(record: RecordKey, value: str) -> bool:
    try:
        makeName(value, *record).toBytes()
    except UnicodeEncodeError:
        return False
    return True


# The edits -----------------------------------------------------------------------------------


def _record_key(key: str) -> RecordKey:
    name_id, platform_id, encoding_id, language_id = (int(part) for part in key.split("/"))
    return name_id, platform_id, encoding_id, language_id


def _keys_of(edits: Edits, name: OtherName) -> list[str]:
    return [k for k in edits if k == name.key or k.startswith(f"{name.key}/")]


def take_back(edits: Edits, name: OtherName) -> None:
    """The name stays as it is in the font."""
    for key in _keys_of(edits, name):
        del edits[key]


def _lines(text: str | None) -> str | None:
    """A text as a field shows it: the browser has one kind of line end."""
    return None if text is None else text.replace("\r\n", "\n").replace("\r", "\n")


def set_value(values: FontValues, edits: Edits, name: OtherName, value: str | None) -> None:
    """
    Give a font a text for a name, or delete the name (``None``). A text the font has already is no
    edit.

    :raises ValueError: If the text can't be a name of the CFF table.
    """
    if name.cff and value is not None and (problem := cff_problem(value)):
        raise ValueError(f"{name.label}: {problem}")
    if not can_have(values, name):
        return
    if _lines(shown(values_with(values, edits), name)) == _lines(value):
        return
    if value is None:
        take_back(edits, name)
        edits[name.key] = None
    else:
        # The text takes the place of what the English records had; the other languages stay.
        for key in _keys_of(edits, name):
            if key == name.key or _is_english(_record_key(key)):
                del edits[key]
        if _lines(shown(values, name)) != _lines(value):
            edits[name.key] = value
    _drop_idle(values, edits, name)


def _is_english(record: RecordKey) -> bool:
    return (record[1], record[3]) in ((3, 0x409), (1, 0))


def _drop_idle(values: FontValues, edits: Edits, name: OtherName) -> None:
    """Edits that leave the name as it is in the font are none."""
    if not changes(values, values_with(values, edits), name):
        take_back(edits, name)


@dataclass(frozen=True)
class TextChange:
    """What a command does to a text of a font: ``problem`` says why the text stays as it is."""

    name: OtherName
    old: str
    new: str
    problem: str = ""


def change_texts(
    values: FontValues, edits: Edits, names: Iterable[OtherName], change: Callable[[str], str]
) -> list[TextChange]:
    """
    Change the texts of the names in every language, each record by itself; a text left empty is
    deleted. The edits are updated; what changed is returned.
    """
    now = values_with(values, edits)
    found: list[TextChange] = []
    for name in names:
        if not can_have(values, name):
            continue
        texts: dict[str, str] = {}
        if name.cff:
            text = shown(now, name)
            if text is not None:
                texts[name.key] = text
        else:
            texts = {"/".join(map(str, k)): v for k, v in records_of(now, name).items()}
        for key, old in texts.items():
            new = change(old)
            if new == old or _UNREADABLE in old:
                continue
            problem = ""
            if not new.strip():
                new = ""
            elif name.cff:
                problem = cff_problem(new)
            elif not can_encode(_record_key(key), new):
                problem = "This old record can't have these characters."
            found.append(TextChange(name, old, new, problem))
            if not problem:
                edits[key] = new or None
        _drop_idle(values, edits, name)
    return found


def cff_problem(value: str) -> str:
    """Why a text can't be a name of the CFF table, or ""."""
    if cff_string_error(value) is None:
        return ""
    if "©" in value:
        return "CFF names are only plain ASCII: write “(c)” in the place of “©”."
    return "CFF names are only plain ASCII: no accents, typographic quotes or new lines."


def apply_edits(font: Font, edits: Edits, values: FontValues) -> bool:
    """Write the edits to a font, whose values are ``values``; whether they changed it."""
    after = values_with(values, edits)
    table = font.t_name.table
    for key in values.others.keys() - after.others.keys():
        table.removeNames(*key)
    for key, text in after.others.items():
        if values.others.get(key) != text:
            table.setName(text, *key)
    changed = values.others != after.others
    for attr, value in after.cff_others.items():
        if values.cff_others.get(attr) == value:
            continue
        if value is None:
            font.t_cff_.del_names(**{attr: True})
        else:
            font.t_cff_.set_names(**{attr: value})
        changed = True
    return changed


# The file ------------------------------------------------------------------------------------


@dataclass
class OtherNamesFile:
    """``ftCLI_files/other_names.json``: the edits by font, named as in the fonts data."""

    path: Path
    fonts: dict[str, Edits] = field(default_factory=dict)

    def load(self) -> dict[str, Edits]:
        """
        The edits saved, none when there is no file.

        :raises ValueError: If the file can't be read.
        """
        if not self.path.exists():
            return {}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data["version"] != FILE_VERSION:
                raise ValueError(f"unknown version {data['version']}")
            return {str(file): _checked(edits) for file, edits in data["fonts"].items()}
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            raise ValueError(f"Cannot read {self.path}: {e}") from e

    def save(self, fonts: dict[str, Edits]) -> None:
        """Write the edits; with none there is no file."""
        fonts = {file: edits for file, edits in fonts.items() if edits}
        if not fonts:
            self.path.unlink(missing_ok=True)
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {"version": FILE_VERSION, "fonts": fonts}
        self.path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )


def _checked(edits: dict[str, object]) -> Edits:
    checked: Edits = {}
    for key, value in edits.items():
        name = key if key in BY_KEY else str(_record_key(key)[0])
        if name not in BY_KEY or not (value is None or isinstance(value, str)):
            raise ValueError(f"unknown name {key}")
        checked[key] = value
    return checked
