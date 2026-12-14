"""
Style words already in the family name (experimental).

Fonts without a typographic family (nameID 16) give the assistant their nameID 1, where the
style words that do not fit in Regular / Italic / Bold / Bold Italic are part of the family:
"Barlow ExtraBold", "Barlow Condensed". The assistant then adds the weight or width again
("Barlow ExtraBold ExtraBold") and every weight becomes a family of its own.

:func:`analyze` finds these words and suggests a cleaner family; nothing is changed until a
suggestion is applied. Only words at the end of the family name are considered, never the
whole name. A style word is a word of the styles mapping (short or long) or a common
abbreviation of the same style (:data:`ALIASES`: "Cond", "Smbd", "Blk"…); spaces and case are
ignored.

1. A style word of the row's own width, weight, slope or optical size is removed: the assistant
   adds it back where it belongs.
2. A slope or optical size word that the row does not have is removed only when another name of
   the font has the same style (the PostScript name after the dash, the CFF FontName and
   FullName, the full name after the family; in full or abbreviated). The row gets it.
3. A weight or width word on a row whose class has no words in the styles mapping ("Barlow
   Thin" at weight 100) gives a proposal: add the word to the mapping for that class.
4. A word that is not a style word, after a family that other fonts of the folder have
   ("Barlow Hairline" next to "Barlow"), on fonts whose weight or width class differs from all
   of those fonts, gives a proposal too: add the word to the styles mapping for that class (or
   use it instead of the class's words).

Once the mapping has a proposed word, rule 1 removes it. Style words that contradict the row
("Barlow Bold" at weight 400) are left and listed.
"""

import re
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field

from foundrytools_cli.lib.assistant.fonts_data import FontRow
from foundrytools_cli.lib.assistant.styles_mapping import StylesMapping

from font_naming_assistant.project import edits

WEIGHT, WIDTH, SLOPE, OPTICAL = "weight", "width", "slope", "optical"
ITALIC, OBLIQUE = "italic", "oblique"
#: Longest run of words taken as one style word ("Semi Condensed", "Extra Light").
MAX_WORDS = 3
#: Abbreviations shorter than this are only recognized when they are words of the mapping.
MIN_ALIAS_LEN = 3

#: Common abbreviations and other names of the styles, by kind and long English name. They are
#: recognized next to the words of the styles mapping, never instead of them. Words that end
#: real family names ("Roman" in Times New Roman) are left out on purpose.
ALIASES: dict[str, dict[str, tuple[str, ...]]] = {
    WEIGHT: {
        "Thin": (),
        "ExtraLight": ("XLight", "ExLt", "ExtLt", "XLt", "UltraLight", "UltLt"),
        "Light": ("Lgt", "Lght"),
        "Book": (),
        "Regular": ("Reg", "Rgl"),
        "Medium": ("Med", "Medm"),
        "SemiBold": ("Smbd", "SmBd", "SemiBd", "Sbd", "SBold", "DemiBold", "Demi", "DmBd"),
        "Bold": ("Bld",),
        "ExtraBold": ("XBold", "ExBd", "ExtBd", "XBd", "UltraBold", "UltBd"),
        "Heavy": ("Hvy",),
        "Black": ("Blk", "Blck"),
    },
    WIDTH: {
        "UltraCondensed": ("UltCn", "UltCond", "UltraCond"),
        "ExtraCondensed": ("XCn", "XCond", "ExtraCond", "ExCn", "XCondensed"),
        "Condensed": ("Cond", "Cnd"),
        "SemiCondensed": ("SCn", "SemiCond", "SmCn", "SemiCn"),
        "SemiExpanded": ("SExp", "SemiExp", "SemiExt", "SemiExtended"),
        "Expanded": ("Exp", "Ext", "Extended"),
        "ExtraExpanded": ("XExp", "XExt", "ExtraExp", "ExtraExtended"),
        "UltraExpanded": ("UltExp", "UltraExp", "UltraExtended"),
    },
    SLOPE: {
        "Italic": ("Ital", "Itl", "Ita"),
        "Oblique": ("Obl", "Obliq", "Slanted"),
    },
    OPTICAL: {
        "Caption": ("Capt",),
        "Text": ("Txt",),
        "Subhead": ("Subh",),
        "Display": ("Disp", "Dsp"),
        "Headline": ("Hdln",),
        "Poster": ("Pstr",),
    },
}

_SEPARATORS = re.compile(r"[\s\-_.]+")
_CAMEL = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+")


def normalized(text: str) -> str:
    return _SEPARATORS.sub("", text).casefold()


#: A recognized style: its kind and its long name, normalized ("weight", "extrabold").
Style = tuple[str, str]


@dataclass
class Vocabulary:
    """The style words, normalized, with the style each one names."""

    words: dict[str, Style]
    #: The long name of each abbreviation of :data:`ALIASES` (shown in the reasons).
    aliases: dict[str, str]

    def style(self, text: str) -> Style | None:
        return self.words.get(normalized(text))


def vocabulary(mapping: StylesMapping) -> Vocabulary:
    """The words of the styles mapping, then the abbreviations of :data:`ALIASES`."""
    words: dict[str, Style] = {}
    aliases: dict[str, str] = {}

    def add(word: str, style: Style) -> None:
        key = normalized(word)
        if key and not key.isdigit():
            words.setdefault(key, style)

    pairs: list[tuple[str, tuple[str, str]]] = [
        *((WEIGHT, p) for p in mapping.weights.values()),
        *((WIDTH, p) for p in mapping.widths.values()),
        (SLOPE, mapping.italic),
        (SLOPE, mapping.oblique),
        *((OPTICAL, p) for p in mapping.optical_sizes),
    ]
    for kind, (short, long) in pairs:
        add(short, (kind, normalized(long)))
        add(long, (kind, normalized(long)))
    for kind, names in ALIASES.items():
        for long, others in names.items():
            style = (kind, normalized(long))
            add(long, style)
            for other in others:
                key = normalized(other)
                if len(key) >= MIN_ALIAS_LEN and key not in words:
                    words[key] = style
                    aliases[key] = long
    return Vocabulary(words, aliases)


def styles_in(text: str, vocab: Vocabulary) -> set[Style]:
    """
    The styles named in a string such as "XBdIt" or "ExtraBold Cond": words split at spaces,
    dashes and camel case, joined back two or three at a time to find "Semi" + "Bold".
    """
    found: set[Style] = set()
    for chunk in filter(None, _SEPARATORS.split(text)):
        parts = _CAMEL.findall(chunk) or [chunk]
        i = 0
        while i < len(parts):
            for n in range(min(MAX_WORDS, len(parts) - i), 0, -1):
                style = vocab.style("".join(parts[i : i + n]))
                if style:
                    found.add(style)
                    i += n
                    break
            else:
                i += 1
    return found


@dataclass
class FontNames:
    """The names of a font that can confirm a style word, besides the family."""

    postscript: str = ""
    full_name: str = ""
    cff_font_name: str = ""
    cff_full_name: str = ""

    def style_parts(self, family: str) -> list[tuple[str, str]]:
        """(label, text) of the parts that name the style: after the dash or after the family."""
        parts = []
        for label, name in (
            ("PostScript name", self.postscript),
            ("CFF FontName", self.cff_font_name),
        ):
            if "-" in name:
                parts.append((label, name.split("-", 1)[1]))
        for label, name in (("full name", self.full_name), ("CFF FullName", self.cff_full_name)):
            rest = _after(name, family)
            if rest:
                parts.append((label, rest))
        return parts


def _after(name: str, family: str) -> str:
    """What follows the family in a name, comparing without spaces and case ("" if none)."""
    target = normalized(family)
    if not target:
        return ""
    seen = ""
    for i, char in enumerate(name):
        if not _SEPARATORS.match(char):
            seen += char.casefold()
        if seen == target:
            return name[i + 1 :]
        if not target.startswith(seen):
            return ""
    return ""


@dataclass
class RowChange:
    """How one row changes when its suggestion is applied."""

    family: str
    slope: str | None = None
    optical: str | None = None


@dataclass
class Suggestion:
    """A cleaner family for the rows that have the same family now and get the same one."""

    old: str
    new: str
    rows: list[int]
    #: Why, one line per removed word.
    reasons: list[str]

    @property
    def key(self) -> str:
        return f"{self.old}\n{self.new}"


@dataclass
class Proposal:
    """A word to add to the styles mapping (or to use instead of the words of a class)."""

    word: str
    kind: str  # WEIGHT or WIDTH
    value: int
    #: The long word the class has now; empty when the class has no words.
    replaces: str
    families: list[str]
    rows: list[int]

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.value}:{self.word}"


@dataclass
class Analysis:
    suggestions: list[Suggestion] = field(default_factory=list)
    proposals: list[Proposal] = field(default_factory=list)
    #: Words that look like styles but are left in the family, and why.
    kept: list[str] = field(default_factory=list)
    #: The change of each row with a suggestion, by row index.
    changes: dict[int, RowChange] = field(default_factory=dict)


def _own_styles(row: FontRow) -> dict[str, Style]:
    """The styles of the row's own classes, by kind (none for a class without words)."""
    own = {}
    for kind, long in (
        (WEIGHT, row.weight),
        (WIDTH, row.width),
        (SLOPE, row.slope),
        (OPTICAL, row.optical),
    ):
        if long and not long.isdigit():
            own[kind] = (kind, normalized(long))
    return own


def _slope_or_optical(style: Style, mapping: StylesMapping) -> str | None:
    """The slope ("italic", "oblique") or the optical size word of the mapping for a style."""
    kind, name = style
    if kind == SLOPE:
        for slope, pair in ((ITALIC, mapping.italic), (OBLIQUE, mapping.oblique)):
            if name == slope or name in (normalized(w) for w in pair):
                return slope
        return None
    for short, long in mapping.optical_sizes:
        if name in (normalized(short), normalized(long)):
            return long
    return None


def _named(text: str, vocab: Vocabulary) -> str:
    """The word as the reasons show it: “Cond” (Condensed) for an abbreviation."""
    long = vocab.aliases.get(normalized(text))
    return f"“{text}” ({long})" if long else f"“{text}”"


@dataclass
class _Cleaned:
    change: RowChange
    reasons: list[str]
    #: Rule 3: (word to propose, kind, class).
    proposals: list[tuple[str, str, int]]


def _clean(
    row: FontRow, names: FontNames, mapping: StylesMapping, vocab: Vocabulary, kept: list[str]
) -> _Cleaned:
    """Rules 1 to 3 for one row: the words removed from the end of its family, and why."""
    result = _Cleaned(RowChange(family=row.family_name), [], [])
    change = result.change
    own = _own_styles(row)
    evidence: dict[Style, str] = {}
    for label, text in names.style_parts(row.family_name):
        for found in styles_in(text, vocab):
            evidence.setdefault(found, label)
    tokens = row.family_name.split()
    done: set[str] = set()
    while len(tokens) > 1:
        for n in range(min(MAX_WORDS, len(tokens) - 1), 0, -1):
            text = " ".join(tokens[-n:])
            style = vocab.style(text)
            if style is None or style[0] in done:
                continue
            kind = style[0]
            if own.get(kind) == style:
                done.add(kind)
                result.reasons.append(f"{_named(text, vocab)} is the {kind} of the font")
                tokens = tokens[:-n]
                break
            if kind in (WEIGHT, WIDTH):
                value = row.us_weight_class if kind == WEIGHT else row.us_width_class
                table = mapping.weights if kind == WEIGHT else mapping.widths
                if value not in table:
                    word = vocab.aliases.get(normalized(text), text.replace(" ", ""))
                    result.proposals.append((word, kind, value))
                else:
                    kept.append(
                        f"{row.family_name}: {_named(text, vocab)} is a {kind}, "
                        f"but the font's {kind} is {table[value][1]}"
                    )
                done.add(kind)
                continue
            value_word = _slope_or_optical(style, mapping)
            taken = (row.is_italic or row.is_oblique) if kind == SLOPE else bool(row.optical)
            if style in evidence and value_word and not taken:
                done.add(kind)
                setattr(change, kind, value_word)
                result.reasons.append(
                    f"{_named(text, vocab)} is in the {evidence[style]}: {kind} set"
                )
                tokens = tokens[:-n]
                break
            if taken:
                kept.append(
                    f"{row.family_name}: {_named(text, vocab)} is a {kind}, "
                    f"but the font has another {kind}"
                )
                done.add(kind)
        else:
            break
    change.family = " ".join(tokens)
    return result


def _propose(
    proposals: dict[tuple[str, int, str], Proposal],
    word: str,
    kind: str,
    value: int,
    family: str,
    row: int,
    mapping: StylesMapping,
) -> None:
    table = mapping.weights if kind == WEIGHT else mapping.widths
    key = (kind, value, normalized(word))
    if key not in proposals:
        replaces = table[value][1] if value in table else ""
        proposals[key] = Proposal(word, kind, value, replaces, [], [])
    proposal = proposals[key]
    if row not in proposal.rows:
        proposal.rows.append(row)
    if family not in proposal.families:
        proposal.families.append(family)


def analyze(
    rows: Sequence[FontRow], font_names: Sequence[FontNames], mapping: StylesMapping
) -> Analysis:
    """
    The suggestions for the rows (see the module), without changing them.

    :param font_names: The current names of each row's font.
    """
    analysis = Analysis()
    vocab = vocabulary(mapping)
    cleaned = [
        _clean(row, names, mapping, vocab, analysis.kept)
        for row, names in zip(rows, font_names, strict=True)
    ]
    proposals: dict[tuple[str, int, str], Proposal] = {}

    groups: dict[tuple[str, str], Suggestion] = {}
    for i, (row, result) in enumerate(zip(rows, cleaned, strict=True)):
        for word, kind, value in result.proposals:
            _propose(proposals, word, kind, value, row.family_name, i, mapping)
        if result.change.family == row.family_name:
            continue
        analysis.changes[i] = result.change
        key = (row.family_name, result.change.family)
        if key not in groups:
            groups[key] = Suggestion(row.family_name, result.change.family, [], [])
        group = groups[key]
        group.rows.append(i)
        group.reasons.extend(r for r in result.reasons if r not in group.reasons)
    analysis.suggestions = list(groups.values())

    # Rule 4: unknown words after a family that other fonts have.
    by_family: dict[str, list[int]] = defaultdict(list)
    for i, result in enumerate(cleaned):
        by_family[normalized(result.change.family)].append(i)
    for i, (row, result) in enumerate(zip(rows, cleaned, strict=True)):
        tokens = result.change.family.split()
        if len(tokens) < 2 or result.proposals:
            continue
        word, stem = tokens[-1], " ".join(tokens[:-1])
        if vocab.style(word):
            continue
        mates = [j for j in by_family.get(normalized(stem), []) if j != i]
        if not mates:
            continue
        differs = []
        if all(rows[j].us_weight_class != row.us_weight_class for j in mates):
            differs.append(WEIGHT)
        if all(rows[j].us_width_class != row.us_width_class for j in mates):
            differs.append(WIDTH)
        if len(differs) == 1:
            kind = differs[0]
            value = row.us_weight_class if kind == WEIGHT else row.us_width_class
            _propose(proposals, word, kind, value, result.change.family, i, mapping)
            continue
        parts = font_names[i].style_parts(stem)
        if any(normalized(word) in normalized(text) for _, text in parts):
            note = (
                f"{result.change.family}: “{word}” is in another name of the font, but no "
                f"weight or width tells what it is"
            )
            if note not in analysis.kept:
                analysis.kept.append(note)
    analysis.proposals = list(proposals.values())
    return analysis


def apply_change(row: FontRow, change: RowChange, mapping: StylesMapping) -> None:
    """Give a row its cleaner family and the slope or optical size its removed words gave."""
    edits.set_family(row, change.family)
    if change.slope is not None:
        edits.set_slope(row, change.slope, mapping)
    if change.optical is not None:
        edits.set_optical(row, change.optical, mapping)


def accept_proposal(proposal: Proposal, rows: Sequence[FontRow], mapping: StylesMapping) -> None:
    """
    Put the word in the styles mapping for its class (as both the short and the long word), and
    give the new words to every row of that class.
    """
    table = mapping.weights if proposal.kind == WEIGHT else mapping.widths
    table[proposal.value] = (proposal.word, proposal.word)
    for row in rows:
        if proposal.kind == WEIGHT and row.us_weight_class == proposal.value:
            edits.set_weight(row, proposal.value, mapping)
        elif proposal.kind == WIDTH and row.us_width_class == proposal.value:
            edits.set_width(row, proposal.value, mapping)
