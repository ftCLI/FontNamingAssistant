from foundrytools_cli.lib.assistant.fonts_data import FontRow
from foundrytools_cli.lib.assistant.styles_mapping import StylesMapping

from font_naming_assistant.project.family_names import (
    FontNames,
    accept_proposal,
    analyze,
    apply_change,
    styles_in,
    vocabulary,
)

MAPPING = StylesMapping()


def row(
    family: str, weight: int = 400, width: int = 5, italic: bool = False, optical: str = ""
) -> FontRow:
    r = FontRow(
        file_name=f"{family}-{weight}-{width}-{italic}.ttf",
        family_name=family,
        is_bold=False,
        is_italic=italic,
        is_oblique=False,
        us_width_class=width,
        wdt="",
        width="",
        us_weight_class=weight,
        wgt="",
        weight="",
        slp="",
        slope="",
    )
    r.wgt, r.weight = MAPPING.weight_words(weight)
    r.wdt, r.width = MAPPING.width_words(width)
    r.set_italic(italic, MAPPING)
    r.set_optical(optical, MAPPING)
    return r


def names(ps: list[str]) -> list[FontNames]:
    return [FontNames(postscript=p) for p in ps]


def families(rows: list[FontRow], ps: list[str], mapping: StylesMapping = MAPPING) -> list[str]:
    analysis = analyze(rows, names(ps), mapping)
    for i, change in analysis.changes.items():
        apply_change(rows[i], change, mapping)
    return [r.family_name for r in rows]


def test_weight_and_width_of_the_row_are_removed() -> None:
    rows = [
        row("Barlow"),
        row("Barlow ExtraBold", 800),
        row("Barlow ExtraBold", 800, italic=True),
        row("Barlow Condensed", 700, 3),
        row("Barlow Semi Condensed ExtraBold", 800, 4, italic=True),
    ]
    ps = [
        "Barlow-Regular",
        "Barlow-ExtraBold",
        "Barlow-ExtraBoldItalic",
        "BarlowCondensed-Bold",
        "",
    ]
    analysis = analyze(rows, names(ps), MAPPING)
    assert [(s.old, s.new, len(s.rows)) for s in analysis.suggestions] == [
        ("Barlow ExtraBold", "Barlow", 2),
        ("Barlow Condensed", "Barlow", 1),
        ("Barlow Semi Condensed ExtraBold", "Barlow", 1),
    ]
    assert rows[1].family_name == "Barlow ExtraBold"  # nothing changes before applying
    assert families(rows, ps) == ["Barlow"] * 5


def test_real_family_names_are_kept() -> None:
    rows = [
        row("Bold Sans", 700),
        row("Roboto Mono", 700),
        row("Big Shoulders Display", 700),
        row("Ultra", 400),
        row("Black", 900),
        row("Black Ops One"),
    ]
    ps = [
        "BoldSans-Bold",
        "RobotoMono-Bold",
        "BigShouldersDisplay-Bold",
        "Ultra-Regular",
        "Black-Regular",
        "",
    ]
    assert analyze(rows, names(ps), MAPPING).suggestions == []


def test_mapping_word_in_the_postscript_name_is_given_to_the_row() -> None:
    rows = [row("Barlow"), row("Barlow Poster")]
    assert families(rows, ["Barlow-Regular", "Barlow-Poster"]) == ["Barlow", "Barlow"]
    assert rows[1].optical == "Poster"


def test_mapping_word_against_the_class_is_kept() -> None:
    rows = [row("Barlow"), row("Barlow Bold", 400)]
    analysis = analyze(rows, names(["Barlow-Regular", "Barlow-Bold"]), MAPPING)
    assert analysis.suggestions == []
    assert analysis.kept and "Bold" in analysis.kept[0]


def test_unknown_words_become_mapping_proposals() -> None:
    mapping = StylesMapping()
    rows = [
        row("Barlow"),
        row("Barlow", 700),
        row("Barlow Hairline", 100),
        row("Barlow Hairline", 100, italic=True),
        row("Barlow Compressed", 400, 2),
        row("Barlow Backslant"),
        row("Brand Hairline", 100),
    ]
    ps = [
        "Barlow-Regular",
        "Barlow-Bold",
        "Barlow-Hairline",
        "Barlow-HairlineItalic",
        "BarlowCompressed-Regular",
        "Barlow-Backslant",
        "Brand-Regular",
    ]
    analysis = analyze(rows, names(ps), mapping)
    assert analysis.suggestions == []
    assert [(p.word, p.kind, p.value, p.replaces, len(p.rows)) for p in analysis.proposals] == [
        ("Hairline", "weight", 100, "", 2),
        ("Compressed", "width", 2, "ExtraCondensed", 1),
    ]
    assert any("Backslant" in k for k in analysis.kept)
    for proposal in analysis.proposals:
        accept_proposal(proposal, rows, mapping)
    assert rows[2].weight == "Hairline" and rows[4].width == "Compressed"
    # Once Hairline is the word of weight 100, it is the row's own weight in "Brand" too.
    assert families(rows, ps, mapping) == [
        "Barlow",
        "Barlow",
        "Barlow",
        "Barlow",
        "Barlow",
        "Barlow Backslant",
        "Brand",
    ]


def test_abbreviations_of_the_row_style_are_removed() -> None:
    rows = [
        row("Barlow"),
        row("Barlow Cond", 400, 3),
        row("Barlow Smbd", 600),
        row("Barlow XBd", 800),
        row("Barlow Cn", 700, 3),
        row("Barlow Blk", 900),
        row("Barlow SemiCond Med", 500, 4),
    ]
    assert families(rows, [""] * len(rows)) == ["Barlow"] * len(rows)


def test_words_ending_real_family_names_are_kept() -> None:
    rows = [row("Times New Roman"), row("Gill Sans Book", 400), row("Foo Ext", 400)]
    assert (
        analyze(
            rows, names(["TimesNewRomanPSMT", "GillSans-Book", "FooExt-Regular"]), MAPPING
        ).suggestions
        == []
    )


def test_styles_in_abbreviated_names() -> None:
    vocab = vocabulary(MAPPING)
    assert styles_in("XBdIt", vocab) == {("weight", "extrabold"), ("slope", "italic")}
    assert styles_in("SemiBoldCondItalic", vocab) == {
        ("weight", "semibold"),
        ("width", "condensed"),
        ("slope", "italic"),
    }
    assert styles_in("DispBold", vocab) == {("optical", "display"), ("weight", "bold")}


def test_cff_names_confirm_an_optical_size() -> None:
    rows = [row("Source Sans"), row("Source Sans Disp", 700)]
    font_names = [
        FontNames(postscript="SourceSans-Regular"),
        # nameID 6 says nothing; the CFF FontName has the abbreviated optical size.
        FontNames(postscript="SourceSans-Bold", cff_font_name="SourceSans-DispBold"),
    ]
    analysis = analyze(rows, font_names, MAPPING)
    assert [(s.old, s.new) for s in analysis.suggestions] == [("Source Sans Disp", "Source Sans")]
    assert "CFF FontName" in analysis.suggestions[0].reasons[0]
    apply_change(rows[1], analysis.changes[1], MAPPING)
    assert rows[1].optical == "Display"


def test_weight_word_on_a_class_without_words_is_proposed() -> None:
    mapping = StylesMapping()
    rows = [row("Barlow"), row("Barlow Thin", 100)]
    analysis = analyze(rows, names(["Barlow-Regular", "Barlow-Thin"]), mapping)
    assert analysis.suggestions == []
    assert [(p.word, p.kind, p.value) for p in analysis.proposals] == [("Thin", "weight", 100)]
    accept_proposal(analysis.proposals[0], rows, mapping)
    assert families(rows, ["Barlow-Regular", "Barlow-Thin"], mapping) == ["Barlow", "Barlow"]
