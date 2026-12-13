"""Colors and Qt style sheet of the app ("Morbido" light, "Ardesia" dark)."""

import logging
import os
import tempfile
from dataclasses import dataclass, fields
from functools import cache
from pathlib import Path
from string import Template

from PySide6.QtCore import QStandardPaths
from PySide6.QtGui import QFont

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Palette:
    page: str
    surface: str
    field: str
    field_hover: str
    list_bg: str
    list_alt: str
    button: str
    button_hover: str
    button_pressed: str
    disabled_bg: str
    border: str
    border_strong: str
    border_hover: str
    indicator_border: str
    accent: str
    accent_tint: str
    accent_tint_hover: str
    accent_hover: str
    control_border_off: str
    control_border_hover: str
    text: str
    text_title: str
    text_secondary: str
    text_muted: str
    text_disabled: str
    primary: str
    primary_hover: str
    on_primary: str
    primary_disabled: str
    primary_disabled_text: str
    footer_disabled_bg: str
    accent_text: str
    selection_bg: str
    selection_text: str
    text_selection_bg: str
    tree_selection_bg: str
    progress_track: str
    danger: str
    success: str
    primary_tint_bg: str
    primary_tint_fg: str
    running_track: str
    example_selection: str
    success_bg: str
    success_fg: str
    success_border: str
    success_btn_border: str
    success_icon: str
    step_check: str
    warn_bg: str
    warn_fill: str
    warn_border: str
    warn_fg: str
    warn_accent: str
    badge_bg: str
    badge_muted: str
    table_header: str
    danger_bg: str
    danger_border: str
    zebra: str
    row_hover: str
    row_selected_a: str
    row_separator: str
    row_selection: str
    row_selection_inactive: str
    accent_border_soft: str
    control_border_strong: str
    accent_pressed: str
    import_disabled_bg: str
    import_disabled_border: str
    import_disabled_text: str
    import_disabled_icon: str
    placeholder: str
    text_dim: str
    fill_dim: str
    border_dim: str
    checkbox_disabled_border: str
    border_faint: str
    badge_idle_border: str
    convert_disabled_text: str
    warn_panel_bg: str
    warn_panel_border: str
    popup_border: str
    header_group: str
    slate: str
    ghost_hover: str
    ghost_pressed: str
    icon_disabled: str
    path_text: str
    scroll_handle: str
    scroll_handle_hover: str
    scroll_handle_pressed: str
    tooltip_bg: str
    tooltip_text: str
    dropzone_bg: str
    dropzone_bg_active: str
    dropzone_glyph: str
    dropzone_glyph_active: str
    # Fills of the outcome chip, under white text.
    chip_running_bg: str
    chip_success_bg: str
    chip_error_bg: str
    chip_neutral_bg: str


# "Sobrio": white everywhere, zones split by hairlines and space, not by grey bands;
# warm neutral greys, one deep blue accent, small radii. Plain enough for Qt style sheets:
# no rounded containers around item views, no rounded popups.
LIGHT = Palette(
    page="#ffffff",
    surface="#ffffff",
    field="#ffffff",
    field_hover="#ffffff",
    list_bg="#ffffff",
    list_alt="#ffffff",
    button="#f5f5f3",
    button_hover="#ecebe7",
    button_pressed="#e6e3d8",
    disabled_bg="#f3f1ea",
    border="#ebeae6",
    border_strong="#d9d7d0",
    border_hover="#bdb8aa",
    indicator_border="#8f8b80",
    accent="#1f56b3",
    accent_tint="#eaf0fa",
    accent_tint_hover="#dde7f6",
    accent_hover="#1a4a9c",
    control_border_off="#8f8b80",
    control_border_hover="#6b6a64",
    text="#1f1e1d",
    text_title="#141413",
    text_secondary="#1f1e1d",
    text_muted="#6b6a64",
    text_disabled="#b2afa6",
    primary="#1f56b3",
    primary_hover="#1a4a9c",
    on_primary="#ffffff",
    primary_disabled="#b8cbec",
    primary_disabled_text="#ffffff",
    footer_disabled_bg="#efece4",
    accent_text="#1f56b3",
    selection_bg="#eaf0fa",
    selection_text="#1f1e1d",
    text_selection_bg="#cddbf2",
    tree_selection_bg="#eaf0fa",
    progress_track="#e6e3da",
    danger="#8f1d24",
    success="#14633a",
    primary_tint_bg="#eaf0fa",
    primary_tint_fg="#1f56b3",
    running_track="#cddbf2",
    example_selection="#cddbf2",
    success_bg="#e3f4ea",
    success_fg="#14633a",
    success_border="#bfe3ce",
    success_btn_border="#8cc9a6",
    success_icon="#1f7a4d",
    step_check="#1f7a4d",
    warn_bg="#fff3dc",
    warn_fill="#fbe3b5",
    warn_border="#d9962e",
    warn_fg="#7a4b00",
    warn_accent="#9a6200",
    badge_bg="#ebe9e0",
    badge_muted="#f3f1ea",
    table_header="#ffffff",
    danger_bg="#fce8e6",
    danger_border="#d7827e",
    zebra="#ffffff",
    row_hover="#f7f6f1",
    row_selected_a="#eaf0fa",
    row_separator="#ebeae6",
    row_selection="#eaf0fa",
    row_selection_inactive="#eaf0fa",
    accent_border_soft="#b8cbec",
    control_border_strong="#b2afa6",
    accent_pressed="#163f86",
    import_disabled_bg="#f3f1ea",
    import_disabled_border="#f3f1ea",
    import_disabled_text="#b2afa6",
    import_disabled_icon="#b2afa6",
    placeholder="#6b6a64",
    text_dim="#6b6a64",
    fill_dim="#e6e3da",
    border_dim="#bdb8aa",
    checkbox_disabled_border="#d3cfc3",
    border_faint="#e6e3da",
    badge_idle_border="#e6e3da",
    convert_disabled_text="#7090cc",
    warn_panel_bg="#fff7e6",
    warn_panel_border="#ebcb8b",
    popup_border="#d9d5c9",
    header_group="#6b6a64",
    slate="#1f1e1d",
    ghost_hover="#f5f5f3",
    ghost_pressed="#ebe9e0",
    icon_disabled="#b2afa6",
    path_text="#1f1e1d",
    scroll_handle="#d3cfc3",
    scroll_handle_hover="#b8b3a5",
    scroll_handle_pressed="#9d9789",
    tooltip_bg="#1f1e1d",
    tooltip_text="#ffffff",
    dropzone_bg="#faf9f5",
    dropzone_bg_active="#eaf0fa",
    dropzone_glyph="#e0ddd2",
    dropzone_glyph_active="#b8cbec",
    chip_running_bg="#1f56b3",
    chip_success_bg="#1f7a4d",
    chip_error_bg="#8f1d24",
    chip_neutral_bg="#1f1e1d",
)

# The dark "Sobrio": one uniform warm charcoal for page, cards and lists; a brighter blue.
DARK = Palette(
    page="#262624",
    surface="#262624",
    field="#262624",
    field_hover="#3a3a37",
    list_bg="#262624",
    list_alt="#262624",
    button="#3a3a37",
    button_hover="#42423e",
    button_pressed="#4a4a46",
    disabled_bg="#20232d",
    border="#3f3f3b",
    border_strong="#4d4c47",
    border_hover="#62615b",
    indicator_border="#6b7187",
    accent="#4f8ce6",
    accent_tint="#22324d",
    accent_tint_hover="#2a3d5e",
    accent_hover="#6a9ff0",
    control_border_off="#8f8b80",
    control_border_hover="#8a90a6",
    text="#f0eee6",
    text_title="#faf9f5",
    text_secondary="#f0eee6",
    text_muted="#a6a39a",
    text_disabled="#6b6a64",
    primary="#2f6fd6",
    primary_hover="#2563c9",
    on_primary="#ffffff",
    primary_disabled="#2e3b56",
    primary_disabled_text="#9ba2b6",
    footer_disabled_bg="#232a3a",
    accent_text="#8ab6f5",
    selection_bg="#22314f",
    selection_text="#e4e7ef",
    text_selection_bg="#2f4570",
    tree_selection_bg="#22314f",
    progress_track="#2a2e3b",
    danger="#f2c47c",
    success="#86d9a8",
    primary_tint_bg="#22304b",
    primary_tint_fg="#a3bff2",
    running_track="#283654",
    example_selection="#2f4570",
    success_bg="#263a2d",
    success_fg="#9fd3b0",
    success_border="#3c5a45",
    success_btn_border="#2f6e4e",
    success_icon="#7dd3a0",
    step_check="#7dd3a0",
    warn_bg="#2a2213",
    warn_fill="#3a2e16",
    warn_border="#7a5d27",
    warn_fg="#f2c47c",
    warn_accent="#946618",
    badge_bg="#2c3140",
    badge_muted="#252935",
    table_header="#262624",
    danger_bg="#2a2213",
    danger_border="#7a5d27",
    zebra="#20232d",
    row_hover="#222530",
    row_selected_a="#22314f",
    row_separator="#252935",
    row_selection="#22324d",
    row_selection_inactive="#22324d",
    accent_border_soft="#34497a",
    control_border_strong="#5f6579",
    accent_pressed="#345ca6",
    import_disabled_bg="#20232d",
    import_disabled_border="#20232d",
    import_disabled_text="#5f6579",
    import_disabled_icon="#5f6579",
    placeholder="#8f8b80",
    text_dim="#9ba2b6",
    fill_dim="#2a2e3b",
    border_dim="#4a5063",
    checkbox_disabled_border="#3e4352",
    border_faint="#2a2e3b",
    badge_idle_border="#2a2e3b",
    convert_disabled_text="#5e6d92",
    warn_panel_bg="#2a2213",
    warn_panel_border="#7a5d27",
    popup_border="#4d4c47",
    header_group="#9ba2b6",
    slate="#e4e7ef",
    ghost_hover="#3a3a37",
    ghost_pressed="#2f3442",
    icon_disabled="#5f6579",
    path_text="#e4e7ef",
    scroll_handle="#3a3f4f",
    scroll_handle_hover="#4a5063",
    scroll_handle_pressed="#5a6175",
    tooltip_bg="#3a3f4f",
    tooltip_text="#e4e7ef",
    dropzone_bg="#181b23",
    dropzone_bg_active="#22304b",
    dropzone_glyph="#2b2f3c",
    dropzone_glyph_active="#33466c",
    chip_running_bg="#3e6cc0",
    chip_success_bg="#27784f",
    chip_error_bg="#946618",
    chip_neutral_bg="#4a5063",
)

_active = LIGHT


def colors() -> Palette:
    """The palette of the current theme: read it when painting, never keep its values."""
    return _active


# A color given by name: a field of Palette, read from the current palette when used, so
# what holds it (an icon, a progress bar) follows a theme switch by itself.
type ColorToken = str
_TOKENS = frozenset(field.name for field in fields(Palette))


def is_color_token(color: str) -> bool:
    return color in _TOKENS


def resolve_color(color: ColorToken | str) -> str:
    """Hex value of ``color``: a palette token, resolved in the current palette, or a hex."""
    if color in _TOKENS:
        return getattr(_active, color)
    if not color.startswith("#"):
        raise ValueError(f"Not a palette token or a hex color: {color!r}")
    return color


def set_palette(palette: Palette) -> bool:
    """Make ``palette`` the current one; return whether it changed."""
    global _active
    if palette == _active:
        return False
    _active = palette
    return True


# Corner radius scale: small and flat. Every radius stays under half the height of what it
# rounds, since Qt ignores a larger radius instead of clamping it.
RADIUS_SM = "2px"  # checkboxes, table badges, row actions, small indicators
RADIUS_MD = "3px"  # buttons, fields, closed combos, popup items, tooltips
RADIUS_LG = "3px"  # inner containers: Overwrite box, dashed boxes
RADIUS_XL = "4px"  # cards, dialog cards
RADIUS_FOOTER = "0px"  # footer card
RADIUS_FULL_RADIO = "8px"  # 16px indicator: radio buttons stay round
RADIUS_FULL_BADGE = "3px"  # 24px step badge
RADIUS_FULL_CHIP = "3px"
RADIUS_FULL_BAR = "2px"  # 6px scan progress bar
RADIUS_PILL = "3px"  # 44px Convert button
RADIUS_ROUND = "3px"  # 38px Pause / Cancel and round icon buttons
RADIUS_STATUS_CHIP = "3px"  # 24px outcome chip
SCAN_LABEL_PIXEL_SIZE = 12
# The focus ring is the element radius + 2px.
RADIUS_SM_FOCUS = "3px"
ITEM_PADDING_LEFT = 16  # left padding of table / tree cells
# Qt insets cell text by a further text margin (focus-frame margin + 1) that header
# labels do not get: a header aligned with cell text adds it to its padding.
ITEM_TEXT_MARGIN = 3

# Fixed control heights (pixels, border included).
FIELD_HEIGHT = 36  # line edits, spin boxes, combos, path field, stepper buttons
BUTTON_HEIGHT = 32  # secondary buttons
FOOTER_HEIGHT = 44  # footer blocks: status pill and Convert pill
CONVERT_HEIGHT = FOOTER_HEIGHT
FIELD_BORDER = 1  # a hairline; the accent on focus
FOOTER_GAP = 20  # window background beside and below the footer card
FOOTER_CARD_HEIGHT = 68  # footer card, border included
FOOTER_CARD_BORDER = 1
FOOTER_PAD_LEFT = 20  # inner padding of the footer card (border included)
FOOTER_PAD_RIGHT = 12  # same as top and bottom: the pill is evenly inset
FOOTER_PAD_V = 12  # (68 - 44) / 2: Convert is vertically centered
CONVERT_PADDING_H = 24  # Convert's horizontal padding around icon + label
CONVERT_WEIGHT = 600  # Convert's label (independent of the footer status text)
FOOTER_STATUS_WEIGHT = 500  # footer status text on the left
FOOTER_STATUS_SIZE = "10.125pt"  # 13.5px: Qt keeps pixel sizes whole
INDICATOR_SIZE = 16  # checkbox / radio indicator, border included
INDICATOR_BORDER = 1.5

_ASSETS = Path(__file__).parent.parent / "assets"
_INDICATOR_DIR = _ASSETS / "indicators"  # white marks drawn on accent fills
_MATERIAL_DIR = _ASSETS / "icons"


def radius_px(value: str) -> int:
    """Radius token as an int, for painter code."""
    return int(value.removesuffix("px"))


# Inter is the UI font; JetBrains Mono for paths, the conversion log, counters, step
# badges and chips.
UI_FONT_FAMILY = "Inter"
MONO_FONT_FAMILY = "JetBrains Mono"
_mono_family = MONO_FONT_FAMILY
MONO_POINT_SIZE = 9.0
CHIP_PIXEL_SIZE = 11


def set_mono_family(family: str) -> None:
    """Override the monospaced family (system fallback when the bundled one fails to load)."""
    global _mono_family
    _mono_family = family
    clear_stylesheet_cache()


def mono_family() -> str:
    return _mono_family


def mono_font() -> QFont:
    font = QFont(_mono_family)
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setPointSizeF(MONO_POINT_SIZE)
    return font


def chip_font() -> QFont:
    """Monospaced font of counters, step badges and chips."""
    font = mono_font()
    font.setPixelSize(CHIP_PIXEL_SIZE)
    font.setWeight(QFont.Weight.Medium)
    return font


# OpenType features of every UI font: ss02 is Inter's disambiguation set (slashed zero,
# distinct I / l); tnum (tabular figures) is added where digits must line up.
UI_FONT_FEATURES = {"ss02": 1}
TABULAR_FONT_FEATURES = {"tnum": 1}


def ui_font(base: QFont | None = None, *, tabular: bool = False) -> QFont:
    """The UI font: a copy of ``base`` (default: the application font) in the UI family,
    with the UI features, plus tabular figures when ``tabular``.

    The single place UI fonts get their features: copies made in delegates or resolved
    from the stylesheet keep them only if they start from here.
    """
    font = QFont(base) if base is not None else QFont()
    font.setFamily(UI_FONT_FAMILY)
    features = {**UI_FONT_FEATURES, **(TABULAR_FONT_FEATURES if tabular else {})}
    for tag, value in features.items():
        font.setFeature(QFont.Tag.fromString(tag), value)
    return font


def tabular_font(base: QFont | None = None) -> QFont:
    """UI font with tabular figures (numbers, counts, axis values)."""
    return ui_font(base, tabular=True)


_TEMPLATE = Template("""
QMainWindow, QWidget#page, QScrollArea, QScrollArea > QWidget > QWidget, QDialog {
    background: $page;
    color: $text;
    font-family: "$ui_font_family";
    font-size: 10pt;
}
QDialog, QMessageBox {
    background: $surface;
}
QMessageBox QLabel {
    color: $text;
    background: transparent;
}
QLabel, QRadioButton, QCheckBox {
    color: $text_secondary;
}
QLabel#hint {
    color: $text_muted;
}
QLabel#dropZoneTitle {
    color: $text;
    font-size: 22px;
    font-weight: 600;
}
QLabel#dropZoneGlyph {
    color: $dropzone_glyph;
}
QFrame#dropZone[dragOver="true"] QLabel#dropZoneGlyph {
    color: $dropzone_glyph_active;
}
QFrame#dropZone QLabel#formatChip {
    font-size: 10px;
    padding: 3px 8px;  /* 19px tall: the 9px pill radius still fits (half height) */
}
QLabel#formatChip {
    color: $accent_text;
    background: $accent_tint;
    border: none;
    border-radius: $radius_full_chip;
    padding: 2px 8px;
    font-family: "$mono_family", monospace;
    font-size: ${chip_px}px;
    font-weight: 500;
}
QLabel#conversionGroupHeading {
    color: $accent_text;
    font-size: 9pt;
    font-weight: 400;
}
QPushButton#iconButton {
    background: transparent;
    border: 1px solid transparent;
    border-radius: $radius_md;
}
QLabel#warningHint {
    color: $warn_fg;
}
QLabel#stepLabel {
    color: $text_secondary;
    font-weight: 600;
}
QLabel#stepHint, QLabel#statusLabel {
    color: $text_muted;
}
QLabel#statusLabel {
    font-weight: 600;
}
QLabel#stepHint[mono="true"] {
    color: $text_muted;
    font-family: "$mono_family", monospace;
    font-size: ${scan_label_px}px;
    font-weight: 500;
}
QLabel#statusLabel[state="warning"] {
    color: $warn_fg;
}
QLabel#statusLabel[state="success"] {
    color: $success;
}
QLabel#statusLabel[state="error"] {
    color: $danger;
}
QLabel#statusLabel[footerStatus="true"] {
    background: transparent;
    border: none;
    padding: 0;
    font-size: $footer_status_size;
    font-weight: $footer_status_weight;
}
QLabel#statusLabel[footerStatus="true"][state="success"] {
    color: $success_icon;
}
QLabel#statusLabel[footerStatus="true"][state="warning"] {
    color: $warn_fg;
}
QLabel#statusLabel[footerStatus="true"][state="error"] {
    color: $danger;
}
QLabel#statusLabel[footerStatus="true"][state="running"] {
    color: $primary_tint_fg;
}
QLabel#runTitle {
    color: $text;
    font-size: $footer_status_size;
    font-weight: 600;
}
QLabel#runTitle[state="warning"] {
    color: $warn_fg;
}
QLabel#runCounter {
    color: $text;
    font-family: "$mono_family", monospace;
    font-size: 13px;
    font-weight: 500;
}
QLabel#runFile {
    color: $text_muted;
    font-family: "$mono_family", monospace;
    font-size: 12px;
}
QWidget#resultCounts {
    color: $text;
    font-size: $footer_status_size;
    font-weight: $footer_status_weight;
}
QFrame#statusChip {
    background: $chip_neutral_bg;
    border: none;
    border-radius: $radius_status_chip;
}
QFrame#statusChip[tone="success"] { background: $chip_success_bg; }
QFrame#statusChip[tone="error"] { background: $chip_error_bg; }
QFrame#statusChip[tone="warning"] { background: $warn_accent; }
QFrame#statusChip[tone="running"] { background: $chip_running_bg; }
QLabel#statusChipText {
    color: $on_primary;
    background: transparent;
    font-size: 12px;
    font-weight: 600;
}
QLabel#logWindowTitle {
    color: $text_title;
    font-size: 15px;
    font-weight: 600;
}
QWidget#logWindowSummary {
    color: $text_muted;
    font-size: 13px;
}
QPushButton[runAction="true"] {
    background: $surface;
    border: 1px solid $border_strong;
    border-radius: $radius_round;
    color: $text;
    min-height: 36px;
    max-height: 36px;
    padding: 0 14px;
    font-size: 13px;
    font-weight: 600;
}
QPushButton[runAction="true"]:hover:enabled {
    background: $button_hover;
}
QPushButton[runAction="true"]:pressed:enabled {
    background: $button_pressed;
}
QPushButton[runAction="true"]:focus {
    border-color: $accent;
}
QPushButton[runAction="true"]:disabled {
    background: $disabled_bg;
    border-color: $border;
    color: $text_disabled;
}
QPushButton[runAction="true"][runPrimary="true"] {
    background: $primary;
    border-color: $primary;
    color: $on_primary;
}
QPushButton[runAction="true"][runPrimary="true"]:hover:enabled {
    background: $primary_hover;
    border-color: $primary_hover;
}
QPushButton[runAction="true"][runPrimary="true"]:pressed:enabled {
    background: $accent_pressed;
    border-color: $accent_pressed;
}
QPushButton[runAction="true"][runPrimary="true"]:focus {
    border-color: $accent_pressed;
}
QPushButton[conversionButton="true"] {
    min-height: ${button_content}px;
    padding: 0 11px;
    font-size: 13px;
    font-weight: 500;
    border-radius: $radius_md;
}
QPushButton[conversionButton="true"]:focus,
QPushButton[conversionButton="true"]:focus:hover {
    border-color: transparent;
}
QPushButton[conversionButton="true"][keyboardFocus="true"]:focus,
QPushButton[conversionButton="true"][keyboardFocus="true"]:focus:hover {
    border-color: $accent;
}
QPushButton[conversionButton="true"]:disabled {
    background: $zebra;
    border-color: transparent;
    color: $text_disabled;
}
QLabel#statusLabel[footerStatus="true"][state="neutral"] {
    color: $slate;
}
QWidget#resultPanel QPushButton[resultAction="true"] {
    background: $surface;
    border: 1px solid $success_btn_border;
    border-radius: $radius_md;
    color: $success_icon;
    min-height: 30px;
    max-height: 30px;
    padding: 0 12px;
    font-size: 13px;
    font-weight: 600;
}
QWidget#resultPanel QPushButton[resultAction="true"]:hover:enabled {
    background: $success_bg;
}
QWidget#resultPanel QPushButton[resultAction="true"]:pressed:enabled {
    background: $badge_bg;
}
QWidget#resultPanel[state="warning"] QPushButton[resultAction="true"] {
    border-color: $warn_border;
    color: $warn_fg;
}
QWidget#resultPanel[state="warning"] QPushButton[resultAction="true"]:hover:enabled {
    background: $warn_bg;
}
QWidget#resultPanel[state="error"] QPushButton[resultAction="true"],
QWidget#resultPanel[state="running"] QPushButton[resultAction="true"],
QWidget#resultPanel[state="neutral"] QPushButton[resultAction="true"] {
    border-color: $control_border_strong;
    color: $slate;
}
QWidget#resultPanel[state="error"] QPushButton[resultAction="true"]:hover:enabled,
QWidget#resultPanel[state="running"] QPushButton[resultAction="true"]:hover:enabled,
QWidget#resultPanel[state="neutral"] QPushButton[resultAction="true"]:hover:enabled {
    background: $button_hover;
}
QWidget#resultPanel QPushButton[resultAction="true"][danger="true"] {
    border-color: $danger;
    color: $danger;
}
QWidget#resultPanel QPushButton[resultAction="true"][danger="true"]:hover:enabled {
    background: $danger_bg;
}
QWidget#resultPanel QPushButton[resultAction="true"][iconOnly="true"] {
    min-width: 36px;
    max-width: 36px;
    min-height: 36px;
    max-height: 36px;
    padding: 0;
    border-radius: $radius_round;
}
QWidget#resultPanel QPushButton[resultAction="true"]:disabled {
    border-color: $border;
    color: $text_disabled;
}
QWidget#resultPanel QPushButton[pillClose="true"] {
    background: transparent;
    border: none;
    padding: 0;
}
QFrame#footerCard {
    background: $surface;
    border: ${footer_border}px solid $border;
    border-radius: $radius_footer;
}
QFrame#footerCard[tone="running"] {
    background: $accent_tint;
    border-color: $running_track;
}
QFrame#footerCard[tone="success"] {
    background: $success_bg;
    border-color: $success_border;
}
QFrame#footerCard[tone="warning"] {
    background: $warn_bg;
    border-color: $warn_border;
}
QFrame#footerCard[tone="error"] {
    background: $danger_bg;
    border-color: $danger_border;
}
QFrame#footerCard[tone="neutral"] {
    background: $ghost_hover;
}
QLabel#footerSummary {
    color: $text_muted;
    font-size: $footer_status_size;
    font-weight: $footer_status_weight;
}
QPushButton#footerHistory {
    color: $accent_text;
    background: transparent;
    border: none;
    padding: 0;
    font-size: 13px;
    font-weight: 500;
}
QPushButton#footerHistory:hover {
    text-decoration: underline;
}
QLabel#pathLabel {
    color: $text;
    background: $field;
    border: none;
    border-radius: $radius_md;
    padding: 0 12px;
    min-height: ${field_height}px;
    max-height: ${field_height}px;
    font-family: "$mono_family", monospace;
    font-size: 9pt;
    font-weight: 400;
}
QLabel#filenamePreview {
    color: $text_muted;
    font-family: "$mono_family", monospace;
    font-size: 9pt;
}
QLineEdit#destinationEdit {
    font-family: "$mono_family", monospace;
    font-size: 9pt;
}
/* The fonts table is flat: hairlines above and below, no rounded card (the square header
   would cover its corners). */
QTreeView#rowsTable {
    background: $surface;
    color: $text;
    border: none;
    border-top: 1px solid $border;
    border-bottom: 1px solid $border;
    border-radius: 0;
    selection-background-color: $row_selection;
    selection-color: $text;
    outline: none;
}
QTreeView#rowsTable::item {
    border: none;
    border-bottom: 1px solid $border;
    padding: 0 8px;
    height: 34px;
}
QTreeView#rowsTable::item:hover {
    background: $ghost_hover;
}
QTreeView#rowsTable::item:selected:active {
    background: $row_selection;
    color: $text;
}
QTreeView#rowsTable::item:selected:!active {
    background: $row_selection;
    color: $text;
}
QTreeView#rowsTable QHeaderView::section {
    background: $surface;
    color: $text_muted;
    border: none;
    border-bottom: 1px solid $border;
    font-weight: 500;
}
QTreeView#rowsTable::branch {
    image: none;
    border: none;
}
QFrame#selectionBar {
    background: $accent_tint;
    border: none;
    border-radius: 0;
}
QFrame#selectionBar QLabel#selectionCount {
    color: $accent_text;
    font-weight: 600;
}
QFrame#selectionBar QPushButton, QFrame#selectionBar QToolButton {
    background: transparent;
    color: $text;
    border: none;
    border-radius: $radius_md;
    padding: 5px 10px;
    min-height: 0;
}
QFrame#selectionBar QPushButton:hover, QFrame#selectionBar QToolButton:hover {
    background: $accent_tint_hover;
}
QFrame#selectionBar QPushButton:disabled {
    color: $text_disabled;
}
QFrame#selectionBar QPushButton[mixed="true"] {
    color: $text_muted;
}
QFrame#selectionBar QPushButton::menu-indicator {
    width: 0;
}
QFrame#selectionBar QToolButton#selectionClose {
    color: $text_muted;
}
QLineEdit#filterEdit {
    background: $surface;
    border: 1px solid $border_strong;
    border-radius: $radius_md;
    padding: 0 10px;
    min-height: 30px;
    max-height: 30px;
}
QLineEdit#filterEdit:focus {
    border-color: $accent;
}
QPushButton#chip {
    background: $surface;
    border: 1px solid $border;
    border-radius: $radius_full_chip;
    padding: 0 12px;
    min-height: 30px;
    max-height: 30px;
}
QPushButton#chip:checked {
    background: $text_title;
    color: $surface;
    border-color: $text_title;
}
QWidget#topBar {
    background: $page;
    border-bottom: 1px solid $border;
}
/* The page switcher: tabs underlined in the accent. */
QWidget#segments {
    background: transparent;
}
QWidget#actionBar {
    background: $page;
    border: none;
    border-radius: 0;
}
QWidget#panelCard, QWidget#inspector {
    background: $surface;
    border: 1px solid $border;
    border-radius: $radius_xl;
}
QLabel#optionDescription {
    color: $text_muted;
    padding: 0 0 4px 26px;
}
QScrollArea#pageScroll {
    background: transparent;
    border: none;
}
QLabel#appTitle {
    color: $text_title;
    font-size: 15px;
    font-weight: 700;
}
QLabel#pageTitle, QLabel#inspectorTitle {
    color: $text_title;
    font-size: 15px;
    font-weight: 600;
}
QPushButton#navButton {
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
}
QPushButton#navButton:hover:enabled {
    background: transparent;
    border-bottom-color: $border_strong;
}
QPushButton#navButton:checked {
    background: transparent;
    border-bottom-color: $accent;
}
QLabel#navText, QLabel#navCount {
    color: $text_muted;
    font-weight: 500;
}
QLabel#navText[active="true"], QLabel#navCount[active="true"] {
    color: $text;
    font-weight: 600;
}
QLabel#navText:disabled, QLabel#navCount:disabled {
    color: $text_disabled;
}
/* Plain coloured text: no box. */
QLabel#collisionStatus {
    background: transparent;
    border: none;
    padding: 0;
}
QLabel#collisionStatus[state="ok"] {
    color: $text_muted;
}
QLabel#collisionStatus[state="bad"] {
    color: $danger;
}
QWidget#folderBar {
    background: $surface;
    border-bottom: 1px solid $border;
}
QLabel#folderLabel {
    color: $text_secondary;
    font-family: "$mono_family", monospace;
    font-size: 9pt;
}
QLabel#projectStatus {
    color: $text_muted;
}
QWidget#collisionsBanner QLabel#collisionsText {
    color: $danger;
    background: transparent;
}
QWidget#collisionsBanner QListWidget#collisionsList {
    background: $surface;
    border: 1px solid $danger_border;
    border-radius: $radius_sm;
    color: $text;
}
QWidget#collisionsBanner QPushButton#collisionsToggle {
    background: transparent;
    border: none;
    color: $danger;
    font-weight: 600;
    padding: 2px 8px;
}
QWidget#collisionsBanner {
    background: $danger_bg;
    border: 1px solid $danger_border;
    border-radius: $radius_md;
}
QLabel#collisionsBanner {
    background: $danger_bg;
    border: 1px solid $danger_border;
    border-radius: $radius_md;
    color: $danger;
    padding: 8px 12px;
    margin-bottom: 8px;
}
QLabel#previewTitle {
    color: $text_title;
    font-weight: 600;
    padding: 0 0 6px 2px;
}
QLabel#previewWarnings {
    background: $warn_bg;
    border: 1px solid $warn_border;
    border-radius: $radius_md;
    color: $warn_fg;
    padding: 8px 12px;
}
QLabel#placeholder {
    color: $text_muted;
    qproperty-alignment: AlignCenter;
}
QLabel#toolTitle {
    color: $text_title;
    font-size: 18pt;
    font-weight: 600;
}
QListWidget#conversionLog {
    background: $surface;
    border: 1px solid $border;
    border-radius: 0;
    padding: 0;
    font-family: "$mono_family", monospace;
    font-size: 12px;
}
QListWidget#conversionLog::item {
    padding: 0;
    border: none;
    border-radius: 0;
}
QWidget#conversionLogCorner {
    background: $surface;
}
QLabel#organizationIntro {
    color: $text_secondary;
    font-size: 10.5pt;
}
QLabel#organizationSection {
    color: $header_group;
    font-size: 11px;
    font-weight: 600;
}
QLabel#exampleHint {
    color: $header_group;
    font-size: 12.5px;
}
QLabel#examplePath {
    color: $text;
    background: $primary_tint_bg;
    border: none;
    border-radius: $radius_lg;
    padding: 9px 12px;
    selection-background-color: $example_selection;
    selection-color: $text;
}
QLabel#examplePath[previewContext="dialog"] {
    background: $field;
    selection-background-color: $text_selection_bg;
}
QLabel#organizationLevelNumber,
QLabel#cardNumber {
    color: $accent_text;
    background: $accent_tint;
    border: none;
    border-radius: $radius_full_badge;
    min-width: 24px;
    max-width: 24px;
    min-height: 24px;
    max-height: 24px;
    padding: 0;
    qproperty-alignment: AlignCenter;
    font-family: "$mono_family", monospace;
    font-size: ${chip_px}px;
    font-weight: 500;
}
QLabel#cardNumber[state="invalid"] {
    color: $warn_fg;
    background: $warn_bg;
    font-weight: 700;
}
QLabel#cardNumber[state="valid"] {
    color: $success_icon;
    background: $success_bg;
    font-weight: 700;
}
QLabel#cardNumber[state="muted"] {
    color: $text_muted;
    background: $badge_muted;
}
QLabel#modifiedChip {
    color: $accent_text;
    background: $accent_tint;
    border: none;
    border-radius: $radius_full_chip;
    padding: 2px 8px;
    font-family: "$mono_family", monospace;
    font-size: ${chip_px}px;
    font-weight: 500;
}
QWidget#overwritePanel {
    background: $surface;
    border: 1px solid $border_faint;
    border-radius: $radius_lg;
    padding: 7px 9px;
}
QWidget#overwritePanel[active="true"] {
    background: $warn_panel_bg;
    border-color: $warn_panel_border;
}
QWidget#overwritePanel QCheckBox {
    color: $text;
}
QWidget#overwritePanel[active="true"] QCheckBox {
    color: $warn_fg;
}
QLabel#overwriteHint {
    color: $text_muted;
    font-size: 9pt;
}
QWidget#overwritePanel[active="true"] QLabel#overwriteHint {
    color: $warn_fg;
}
QLabel#optionsEmptyTitle {
    color: $text;
    font-size: 10.125pt;  /* 13.5px: Qt keeps pixel sizes whole */
    font-weight: 600;
}
QLabel#optionsEmptyBody {
    color: $text_muted;
    font-size: 12px;
}
QGroupBox#card[optionsState="empty"] {
    border-color: $border;
}
QGroupBox#card[optionsState="empty"] QLabel#cardHeading {
    color: $text_dim;
}
QGroupBox#card[optionsState="empty"] QLabel#cardNumber {
    color: $text_muted;
    background: $badge_muted;
}
QLabel#upmWarning {
    color: $warn_fg;
    font-size: 12px;
    font-weight: 500;
}
QLabel#statusLabel[reason="true"] {
    color: $text_muted;
    font-size: 14px;
    font-weight: 500;
}
QFrame#organizationLevel {
    background: $surface;
    border: 1px solid $border;
    border-radius: $radius_xl;
}
QPushButton#organizationIconButton,
QPushButton#organizationRemoveCriterionButton,
QPushButton#organizationRemoveButton,
QPushButton#organizationAddCriterionButton {
    color: $slate;
    background: transparent;
    border: none;
    border-radius: $radius_md;
    padding: 0;
    font-weight: 500;
}
QPushButton#organizationRemoveButton,
QPushButton#organizationAddCriterionButton {
    min-height: 30px;
    max-height: 30px;
    padding: 0 8px;
}
QPushButton#organizationIconButton:hover:enabled,
QPushButton#organizationRemoveCriterionButton:hover:enabled,
QPushButton#organizationRemoveButton:hover:enabled,
QPushButton#organizationAddCriterionButton:hover:enabled {
    background: $ghost_hover;
}
QPushButton#organizationIconButton:pressed:enabled,
QPushButton#organizationRemoveCriterionButton:pressed:enabled,
QPushButton#organizationRemoveButton:pressed:enabled,
QPushButton#organizationAddCriterionButton:pressed:enabled {
    background: $ghost_pressed;
}
QPushButton#organizationIconButton:disabled,
QPushButton#organizationRemoveCriterionButton:disabled,
QPushButton#organizationRemoveButton:disabled,
QPushButton#organizationAddCriterionButton:disabled {
    color: $icon_disabled;
    background: transparent;
}
QPushButton#organizationAddButton,
QDialogButtonBox#organizationButtons QPushButton {
    color: $text;
    background: $button;
    border: 2px solid transparent;
    border-radius: $radius_md;
    min-height: ${button_content}px;
    max-height: ${button_content}px;
    padding: 0 13px;
    font-weight: 500;
}
QPushButton#organizationAddButton:hover:enabled,
QDialogButtonBox#organizationButtons QPushButton:hover:enabled {
    background: $button_hover;
}
QPushButton#organizationAddButton:pressed:enabled,
QDialogButtonBox#organizationButtons QPushButton:pressed:enabled {
    background: $button_pressed;
}
QPushButton#organizationAddButton:focus,
QDialogButtonBox#organizationButtons QPushButton:focus {
    border-color: $accent;
}
QPushButton#organizationAddButton:disabled,
QDialogButtonBox#organizationButtons QPushButton:disabled {
    color: $import_disabled_text;
    background: $import_disabled_bg;
    border-color: transparent;
}
QDialogButtonBox#organizationButtons QPushButton#primaryButton {
    color: $on_primary;
    background: $primary;
    font-weight: 600;
}
QDialogButtonBox#organizationButtons QPushButton#primaryButton:hover:enabled {
    background: $primary_hover;
}
QDialogButtonBox#organizationButtons QPushButton#primaryButton:pressed:enabled {
    background: $accent_pressed;
}
QDialogButtonBox#organizationButtons QPushButton#primaryButton:focus {
    border-color: $accent_pressed;
}
QPushButton#ghostButton {
    color: $text;
    background: transparent;
    padding: 0 9px;
}
QPushButton#ghostButton:hover:enabled, QPushButton#quietIconButton:hover:enabled {
    background: $ghost_hover;
}
QPushButton#ghostButton:pressed:enabled, QPushButton#quietIconButton:pressed:enabled {
    background: $ghost_pressed;
}
QPushButton#ghostButton:disabled, QPushButton#quietIconButton:disabled {
    color: $text_disabled;
    background: transparent;
}
QPushButton#quietIconButton {
    background: transparent;
    border: 2px solid transparent;
    border-radius: $radius_md;
    padding: 0;
}
QPushButton#quietIconButton:focus, QPushButton#quietIconButton:focus:hover {
    border-color: $accent;
}
QGroupBox#card {
    background: $surface;
    border: 1px solid $border;
    border-radius: $radius_xl;
    color: $text;
}
QLabel#cardHeading {
    color: $text;
    font-size: 15px;
    font-weight: 600;
}
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {
    background: $field;
    color: $text;
    border: ${field_border}px solid $border_strong;
    border-radius: $radius_md;
    padding: 0 10px;
    min-height: ${field_content}px;
    max-height: ${field_content}px;
    selection-background-color: $text_selection_bg;
    selection-color: $selection_text;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: center right;
    border: none;
    width: 30px;
}
QComboBox::down-arrow {
    image: $combo_down_icon;
    width: 17px;
    height: 17px;
}
QComboBox {
    combobox-popup: 0;
    combobox-maxVisibleItems: 12;
    font-weight: 500;
}
QComboBox:hover:enabled, QSpinBox:hover:enabled, QDoubleSpinBox:hover:enabled,
QLineEdit:hover:enabled {
    background: $field_hover;
}
QComboBox:on {
    border-color: $accent;
}
QComboBox::down-arrow:on {
    image: $combo_up_icon;
}
QComboBox:disabled {
    background: $import_disabled_bg;
    color: $import_disabled_text;
}
QComboBoxPrivateContainer {
    background: transparent;
    border: none;
}
QComboBox#cellCombo {
    border-radius: $radius_sm;
    min-height: 0px;
    max-height: 1000px;
    padding: 0 6px;
}
QComboBox QAbstractItemView {
    background: $surface;
    color: $text;
    border: 1px solid $popup_border;
    border-radius: $radius_xl;
    padding: 4px;
    outline: 0;
    selection-background-color: $accent_tint;
    selection-color: $text;
}
QMenu {
    background: $surface;
    color: $text;
    border: 1px solid $popup_border;
    padding: 4px;
}
QMenu::item {
    padding: 5px 24px 5px 28px;
}
QMenu::item:selected {
    background: $selection_bg;
    color: $selection_text;
}
QMenu::item:disabled {
    color: $text_disabled;
}
QMenu::separator {
    height: 1px;
    background: $border;
    margin: 4px 8px;
}
QMenu#choicesMenu {
    border: 1px solid $popup_border;
    border-radius: 0;
    padding: 4px 0;
}
QMenu#choicesMenu::item {
    padding: 6px 28px 6px 28px;
    border-radius: 0;
}
QMenu#choicesMenu::item:selected {
    background: $accent_tint;
    color: $text;
}
QMenu::indicator {
    width: 14px;
    height: 14px;
}
QComboBox QAbstractItemView::item:disabled {
    color: $text_disabled;
    background: $disabled_bg;
}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    width: 0px;
    border: none;
}
QLineEdit:disabled,
QSpinBox:disabled,
QDoubleSpinBox:disabled {
    background: $disabled_bg;
    color: $text_disabled;
}
QPushButton {
    background: $button;
    color: $text;
    border: 2px solid transparent;
    border-radius: $radius_md;
    padding: 0 12px;
    min-height: ${button_content}px;
    font-weight: 500;
}
QPushButton:hover {
    background: $button_hover;
}
QPushButton:pressed {
    background: $button_pressed;
}
QPushButton:disabled {
    color: $text_disabled;
    background: $disabled_bg;
}
QPushButton:focus, QPushButton:focus:hover {
    border-color: $accent;
}
QPushButton#importButton {
    background: $button;
    color: $text;
    border: 2px solid transparent;
    border-radius: $radius_md;
    padding: 0 9px;
    font-weight: 500;
}
QPushButton#importButton::menu-indicator {
    width: 0;
    height: 0;
}
QPushButton#importButton:hover:enabled {
    background: $button_hover;
}
QPushButton#importButton:pressed:enabled, QPushButton#importButton:open {
    background: $button_pressed;
}
QPushButton#importButton[emphasis="true"] {
    background: $accent_tint;
    color: $accent_text;
    font-weight: 600;
}
QPushButton#importButton[emphasis="true"]:hover:enabled {
    background: $accent_tint_hover;
}
QPushButton#importButton[emphasis="true"]:pressed:enabled {
    background: $text_selection_bg;
}
QPushButton#importButton:focus, QPushButton#importButton:focus:hover {
    border-color: $accent;
}
QFrame#cardHeaderLine {
    background: $border;
    border: none;
}
QPushButton#importButton:disabled {
    background: $import_disabled_bg;
    color: $import_disabled_text;
}
QFrame#folderSplitButton {
    background: $surface;
    border: 1px solid $border_strong;
    border-radius: $radius_md;
}
QFrame#folderSplitButton[focusWithin="true"] {
    border-color: $accent;
}
QFrame#folderSplitButton:disabled {
    background: $import_disabled_bg;
}
QFrame#folderSplitDivider {
    background: $border_strong;
    border: none;
}
QFrame#folderSplitDivider:disabled {
    background: $border;
}
QFrame#folderSplitButton QPushButton#importButton {
    background: transparent;
    border: none;
}
QFrame#folderSplitButton QPushButton#importButton[split="main"] {
    border-radius: 0;
    border-top-left-radius: $radius_sm;
    border-bottom-left-radius: $radius_sm;
    padding: 0 9px;
}
QFrame#folderSplitButton QPushButton#importButton[split="arrow"] {
    border-radius: 0;
    border-top-right-radius: $radius_sm;
    border-bottom-right-radius: $radius_sm;
    padding: 0;
}
QFrame#folderSplitButton QPushButton#importButton:disabled {
    background: transparent;
}
QFrame#folderSplitButton QPushButton#importButton:hover:enabled {
    background: $button_hover;
}
QFrame#folderSplitButton QPushButton#importButton:pressed:enabled,
QFrame#folderSplitButton QPushButton#importButton[split="arrow"][menuOpen="true"] {
    background: $button_pressed;
}
QPushButton#primaryButton {
    background: $button;
    color: $text;
}
QPushButton#primaryButton[footerPrimary="true"] {
    background: $primary;
    color: $on_primary;
    border: 2px solid $primary;
    min-height: ${convert_content}px;
    max-height: ${convert_content}px;
    padding: 0 ${convert_padding}px;
    border-radius: $radius_pill;
    font-size: 16px;
    font-weight: $convert_weight;
}
QPushButton#primaryButton[footerPrimary="true"]:hover {
    background: $primary_hover;
    border-color: $primary_hover;
}
QPushButton#primaryButton[footerPrimary="true"]:pressed {
    background: $accent_pressed;
    border-color: $accent_pressed;
}
QPushButton#primaryButton[footerPrimary="true"]:focus {
    border-color: $accent_pressed;
}
QPushButton#primaryButton[footerPrimary="true"]:disabled {
    background: $footer_disabled_bg;
    border-color: $footer_disabled_bg;
    color: $convert_disabled_text;
}
QPushButton#stepperButton {
    min-width: 16px;
    max-width: 16px;
    min-height: ${field_content}px;
    max-height: ${field_content}px;
    padding: 0 8px;
    font-size: 12pt;
}
QCheckBox, QRadioButton {
    spacing: 8px;
    border: 2px solid transparent;
    border-radius: $radius_sm_focus;
    padding: 2px;
}
QCheckBox:focus, QRadioButton:focus {
    border-color: $accent;
}
QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QLineEdit:focus {
    background: $field;
    border-color: $accent;
}
QCheckBox::indicator, QTableView::indicator, QTreeView#rowsTable::indicator,
QTreeWidget#instanceTree::indicator {
    width: ${indicator_content}px;
    height: ${indicator_content}px;
    border: ${indicator_border}px solid $control_border_off;
    border-radius: $radius_sm;
    background: $surface;
}
QCheckBox::indicator:unchecked:hover, QTableView::indicator:unchecked:hover,
QTreeView#rowsTable::indicator:unchecked:hover,
QTreeWidget#instanceTree::indicator:unchecked:hover, QRadioButton::indicator:unchecked:hover {
    border-color: $control_border_hover;
}
QCheckBox::indicator:checked, QTableView::indicator:checked, QTreeView#rowsTable::indicator:checked,
QTreeWidget#instanceTree::indicator:checked {
    background: $accent;
    border-color: $accent;
    image: $check_icon;
}
QCheckBox::indicator:indeterminate, QTableView::indicator:indeterminate,
QTreeView#rowsTable::indicator:indeterminate,
QTreeWidget#instanceTree::indicator:indeterminate {
    background: $accent;
    border-color: $accent;
    image: $dash_icon;
}
QCheckBox#warnCheckbox::indicator:checked {
    background: $warn_accent;
    border-color: $warn_accent;
    image: $check_icon;
}
QTableView::indicator:disabled, QTreeView#rowsTable::indicator:disabled {
    background: $disabled_bg;
    border-color: $checkbox_disabled_border;
}
QTableView::indicator:checked:disabled, QTreeView#rowsTable::indicator:checked:disabled {
    background: $primary_disabled;
    border-color: $primary_disabled;
}
QCheckBox:disabled {
    color: $import_disabled_text;
}
QCheckBox::indicator:disabled {
    background: $import_disabled_bg;
    border-color: $checkbox_disabled_border;
}
QCheckBox::indicator:checked:disabled {
    background: $primary_disabled;
    border-color: $primary_disabled;
    image: $check_icon;
}
QCheckBox::indicator:indeterminate:disabled {
    background: $primary_disabled;
    border-color: $primary_disabled;
    image: $dash_icon;
}
QRadioButton::indicator {
    width: ${indicator_content}px;
    height: ${indicator_content}px;
    border: ${indicator_border}px solid $control_border_off;
    border-radius: $radius_full_radio;
    background: $surface;
}
QRadioButton::indicator:checked {
    border-color: $accent;
    background: $accent;
    image: $radio_dot_icon;
}
QRadioButton::indicator:disabled {
    background: $import_disabled_bg;
    border-color: $checkbox_disabled_border;
}
QListWidget {
    background: $list_bg;
    color: $text;
    border: 1px solid $border;
    border-radius: $radius_lg;
    padding: 6px;
    outline: none;
}
QListWidget::item {
    padding: 8px;
    border-radius: $radius_sm;
}
QTableView, QTreeWidget#instanceTree {
    font-weight: 400;
    background: $list_bg;
    alternate-background-color: $surface;
    color: $text;
    border: none;
    border-top: 1px solid $border;
    border-bottom: 1px solid $border;
    border-radius: 0;
    selection-background-color: $row_selection;
    selection-color: $selection_text;
    outline: none;
}
QTableView:focus, QTreeWidget#instanceTree:focus {
    border-top-color: $border_hover;
    border-bottom-color: $border_hover;
}
QTableView::item, QTreeWidget#instanceTree::item {
    border: none;
    padding: 0 12px 0 $item_padding_left;
}
QTableView::item:selected:active, QTreeWidget#instanceTree::item:selected:active {
    background: $row_selection;
    color: $text;
}
QTableView::item:selected:!active, QTreeWidget#instanceTree::item:selected:!active {
    background: $row_selection_inactive;
    color: $text;
}
QTreeWidget#instanceTree::branch:closed:has-children {
    image: none;
}
QTreeWidget#instanceTree::branch:open:has-children {
    image: none;
}
QTableView#fontFileTable {
    font-weight: 400;
    alternate-background-color: $surface;
}
QTableView#fontFileTable QHeaderView, QTreeWidget#instanceTree QHeaderView {
    font-weight: 600;
}
QTableView[dragOver="true"], QTreeWidget#instanceTree[dragOver="true"] {
    background: $row_selected_a;
    border-top-color: $accent;
    border-bottom-color: $accent;
}
QListWidget::item:selected {
    background: $selection_bg;
    color: $selection_text;
}
QHeaderView {
    background: $table_header;
    border: none;
}
QHeaderView::section, QTableCornerButton::section {
    background: $table_header;
    color: $text_muted;
    border: none;
    border-bottom: 1px solid $border;
    padding: 3px;
}
QTableView#fontFileTable QHeaderView::section, QTreeWidget#instanceTree QHeaderView::section {
    border-bottom-color: $border;
    /* Column separator: the 1px border takes the place of 1px of right padding, so the
       label rect (and the size from contents) is the same as without it. */
    border-right: 1px solid $border_strong;
    padding-right: 2px;
}
QTableView#fontFileTable QHeaderView::section:last,
QTableView#fontFileTable QHeaderView::section:only-one,
QTreeWidget#instanceTree QHeaderView::section:last,
QTreeWidget#instanceTree QHeaderView::section:only-one {
    border-right: none;
    padding-right: 3px;
}
QHeaderView::section:first {
    padding-left: 16px;
}
QTreeWidget#instanceTree QHeaderView::section:last {
    padding-left: $header_text_inset;
}
QWidget#tableScrollbarHeader {
    background: $table_header;
    border-bottom: 1px solid $border;
}
/* Column menu button of the font list: the top-right corner of the header band (same
   background and bottom line, no separator before it). Ghost hover, tinted while its
   menu is open, focus ring for keyboard focus only. */
QPushButton#columnMenuButton {
    background: $table_header;
    border: 1px solid transparent;
    border-bottom-color: $border;
    border-radius: 0;
    padding: 0;
    /* Content box of the 32x30 corner (1px border all round). */
    min-width: 30px;
    max-width: 30px;
    min-height: 28px;
    max-height: 28px;
}
QPushButton#columnMenuButton:hover:enabled, QPushButton#columnMenuButton:pressed:enabled {
    background: $ghost_hover;
}
QPushButton#columnMenuButton[menuOpen="true"] {
    background: $accent_tint;
}
QPushButton#columnMenuButton:focus, QPushButton#columnMenuButton:focus:hover {
    border-color: transparent;
    border-bottom-color: $border;
}
QPushButton#columnMenuButton[keyboardFocus="true"]:focus,
QPushButton#columnMenuButton[keyboardFocus="true"]:focus:hover {
    border-color: $accent;
}
QPushButton#columnMenuButton::menu-indicator {
    image: none;
    width: 0;
    height: 0;
}
QHeaderView::up-arrow {
    image: $sort_up_icon;
    width: 17px;
    height: 17px;
}
QHeaderView::down-arrow {
    image: $sort_down_icon;
    width: 17px;
    height: 17px;
}
QScrollBar:vertical {
    background: transparent;
    border: none;
    width: 12px;
    margin: 2px 0;
}
QScrollBar:horizontal {
    background: transparent;
    border: none;
    height: 12px;
    margin: 0 2px;
}
QScrollBar::handle:vertical {
    background: $scroll_handle;
    border-radius: $radius_full_bar;
    min-height: 32px;
    margin: 0 3px;
}
QScrollBar::handle:horizontal {
    background: $scroll_handle;
    border-radius: $radius_full_bar;
    min-width: 32px;
    margin: 3px 0;
}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {
    background: $scroll_handle_hover;
}
QScrollBar::handle:vertical:pressed, QScrollBar::handle:horizontal:pressed {
    background: $scroll_handle_pressed;
}
QScrollBar::handle:vertical:disabled, QScrollBar::handle:horizontal:disabled {
    background: transparent;
}
QScrollBar::add-line, QScrollBar::sub-line {
    width: 0px;
    height: 0px;
    border: none;
    background: none;
}
QScrollBar::add-page, QScrollBar::sub-page {
    background: none;
}
QAbstractScrollArea::corner {
    background: $list_bg;
    border: none;
}
QProgressBar {
    background: $progress_track;
    border: none;
    border-radius: $radius_full_bar;
    min-height: 6px;
    max-height: 6px;
}
QProgressBar::chunk {
    background: $accent;
    border-radius: $radius_full_bar;
}
QProgressBar[stopped="true"]::chunk {
    background: $control_border_strong;
}
QProgressBar#conversionProgress {
    min-height: 6px;
    max-height: 6px;
    background: transparent;
    border: none;
}
QToolTip {
    background: $tooltip_bg;
    color: $tooltip_text;
    border: 1px solid $tooltip_bg;
    border-radius: 0;
    padding: 6px 10px;
    font-family: "$ui_font_family";
    font-size: 12px;
    font-weight: 500;
}
""")


def _icon_directory() -> Path:
    location = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation)
    base = Path(location) if location else Path(tempfile.gettempdir()) / "font_naming_assistant"
    return base / "icons"


def _tinted_svg(name: str, color: str) -> str:
    """Stylesheet image value for Material Symbol ``name`` in ``color``.

    QSS cannot recolor an image, so a tinted copy of the bundled SVG is written to the
    cache directory (the glyph stays vector: Qt renders it at the screen's scale).
    Returns 'none' if it cannot be written.
    """
    source = _MATERIAL_DIR / f"{name}.svg"
    try:
        svg = source.read_text(encoding="utf-8")
        tinted = svg.replace("<svg ", f'<svg fill="{color}" ', 1)
        directory = _icon_directory()
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{name}_{color[1:]}.svg"
        if not path.is_file() or path.read_text(encoding="utf-8") != tinted:
            # Write to a sibling file first so concurrent instances never read a partial file.
            partial = path.with_name(f"{os.getpid()}_{path.name}")
            partial.write_text(tinted, encoding="utf-8")
            os.replace(partial, path)
    except OSError as error:
        logger.warning("Could not create the %s stylesheet icon: %s", name, error)
        return "none"
    return f"url({path.as_posix()})"


def _indicator_svg(name: str) -> str:
    """Bundled white indicator mark (check, dash, dot) as a stylesheet image value."""
    path = _INDICATOR_DIR / f"{name}.svg"
    if not path.is_file():
        logger.warning("Indicator mark not found: %s", path)
        return "none"
    return f"url({path.as_posix()})"


def build_stylesheet(palette: Palette) -> str:
    return _TEMPLATE.substitute(
        vars(palette),
        radius_sm=RADIUS_SM,
        radius_md=RADIUS_MD,
        radius_lg=RADIUS_LG,
        radius_xl=RADIUS_XL,
        radius_full_radio=RADIUS_FULL_RADIO,
        radius_full_badge=RADIUS_FULL_BADGE,
        radius_full_chip=RADIUS_FULL_CHIP,
        radius_full_bar=RADIUS_FULL_BAR,
        radius_pill=RADIUS_PILL,
        radius_round=RADIUS_ROUND,
        radius_status_chip=RADIUS_STATUS_CHIP,
        item_padding_left=f"{ITEM_PADDING_LEFT}px",
        header_text_inset=f"{ITEM_PADDING_LEFT + ITEM_TEXT_MARGIN}px",
        radius_footer=RADIUS_FOOTER,
        footer_border=FOOTER_CARD_BORDER,
        convert_padding=CONVERT_PADDING_H,
        convert_weight=CONVERT_WEIGHT,
        footer_status_weight=FOOTER_STATUS_WEIGHT,
        footer_status_size=FOOTER_STATUS_SIZE,
        scan_label_px=SCAN_LABEL_PIXEL_SIZE,
        chip_px=CHIP_PIXEL_SIZE,
        radius_sm_focus=RADIUS_SM_FOCUS,
        field_height=FIELD_HEIGHT,
        field_border=FIELD_BORDER,
        field_content=FIELD_HEIGHT - 2 * FIELD_BORDER,
        button_content=BUTTON_HEIGHT - 2 * FIELD_BORDER,
        convert_content=CONVERT_HEIGHT - 2 * FIELD_BORDER,
        indicator_content=f"{INDICATOR_SIZE - 2 * INDICATOR_BORDER:g}",
        indicator_border=f"{INDICATOR_BORDER:g}",
        ui_font_family=UI_FONT_FAMILY,
        mono_family=_mono_family,
        check_icon=_indicator_svg("check"),
        radio_dot_icon=_indicator_svg("dot"),
        dash_icon=_indicator_svg("dash"),
        combo_down_icon=_tinted_svg("expand_more", palette.text_muted),
        combo_up_icon=_tinted_svg("expand_less", palette.text_muted),
        sort_up_icon=_tinted_svg("arrow_upward", palette.text_muted),
        sort_down_icon=_tinted_svg("arrow_downward", palette.text_muted),
    )


@cache
def _cached_stylesheet(palette: Palette, mono: str) -> str:
    del mono  # Part of the cache key: build_stylesheet reads the current family.
    return build_stylesheet(palette)


def stylesheet() -> str:
    """Return the style sheet of the current palette, building it on first use."""
    return _cached_stylesheet(_active, _mono_family)


def clear_stylesheet_cache() -> None:
    _cached_stylesheet.cache_clear()
