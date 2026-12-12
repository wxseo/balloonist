from decimal import Decimal
import re

from app.gdt_symbols import find_gdt_symbol, gdt_keywords, gdt_symbol_tokens
from app.models import DimensionHit, GdtCandidate, GdtDimensionHit, SegmentationRegion, TextBox, ToleranceHit


NUMBER = r"(?:\d+(?:\.\d+)?|\.\d+)"
UNIT = r"(?:mm|MM|cm|CM|m|M)?"
GD_T_SYMBOL_HINTS = gdt_symbol_tokens()
GD_T_SYMBOL_PATTERN = "|".join(re.escape(symbol) for symbol in sorted(GD_T_SYMBOL_HINTS, key=len, reverse=True))
GD_T_KEYWORDS_PATTERN = "|".join(re.escape(keyword) for keyword in sorted(gdt_keywords(), key=len, reverse=True))
DIAMETER_SYMBOL_PATTERN = r"[ΦφØ⌀]"

DIAMETER_RE = re.compile(rf"(?P<text>[ΦφØ⌀]\s*(?P<value>{NUMBER})\s*(?P<unit>{UNIT}))")
RADIUS_RE = re.compile(rf"(?P<text>\bR\s*(?P<value>{NUMBER})\s*(?P<unit>{UNIT}))", re.IGNORECASE)
ANGLE_RE = re.compile(rf"(?P<text>(?P<value>{NUMBER})\s*°)")
ANGLE_WITH_TOLERANCE_RE = re.compile(
    rf"(?P<text>(?P<nominal>{NUMBER})\s*°\s*±\s*(?P<upper>{NUMBER})\s*°?)"
)
COUNTED_ANGLE_RE = re.compile(
    rf"(?P<text>(?P<count>\d+)\s*[xX×]\s*(?P<nominal>{NUMBER})\s*°(?:\s*±\s*(?P<upper>{NUMBER})\s*°?)?)"
)
STANDARD_COUNTED_ANGLE_VALUES = {"30", "45", "60", "90", "120"}
LINEAR_RE = re.compile(
    rf"(?<![A-Za-z0-9.])(?P<text>(?P<value>{NUMBER})\s*(?P<unit>mm|MM|cm|CM|m|M))(?![A-Za-z0-9])"
)

PLUS_MINUS_RE = re.compile(
    rf"(?P<text>(?P<nominal>{NUMBER})?\s*[±+-]\s*(?P<upper>{NUMBER})(?:\s*/\s*(?P<lower>{NUMBER}))?)"
)
STACKED_RE = re.compile(
    rf"(?P<text>(?P<nominal>{NUMBER})\s*\+(?P<upper>{NUMBER})\s*[-−](?P<lower>{NUMBER}))"
)
FIT_RE = re.compile(r"(?P<text>\b(?:H|h|G|g|JS|Js|js|K|k|M|m|N|n|P|p|F|f|E|e|D|d)\s*\d{1,2}\b)")
FIT_DIMENSION_RE = re.compile(
    r"(?<![A-Za-z0-9\.,-])(?P<text>(?:(?P<count>\d{1,2})\s*[xX×]\s*)?(?P<diameter>[ΦφØ⌀]\s*)?"
    r"(?P<nominal>\d{1,4}(?:[\.,]\d{1,3})?)\s*"
    r"\(?(?P<fit>(?:H|h|G|g|JS|Js|js|K|k|M|m|N|n|P|p|F|f|E|e|D|d)\s*\d{1,2})\)?"
    r"(?P<paren_tol>\s*[\(（]\s*[+-−]?\d+(?:[\.,]\d+)?(?:\s*/\s*[+-−]?\d+(?:[\.,]\d+)?)?\s*[\)）])?)(?![A-Za-z0-9])"
)
SURFACE_ROUGHNESS_RE = re.compile(
    r"(?P<text>[/／]?\s*(?P<param>Ra|Rz)\s*(?P<value>\d{1,3}(?:[\.,]\d{1,2})?))",
    re.IGNORECASE,
)
COUNTED_METRIC_THREAD_RE = re.compile(
    r"(?P<text>(?P<count>\d{1,2})\s*[xX×]\s*M\s*(?P<nominal>\d{1,3}(?:[\.,]\d+)?)"
    r"\s*-\s*(?P<tolerance>[1-9][A-Za-z])(?P<depth>\d{1,3}(?:[\.,]\d+)?)?)",
    re.IGNORECASE,
)
SIMPLE_METRIC_THREAD_RE = re.compile(
    r"^\s*(?P<text>M\s*(?P<nominal>\d{1,3}(?:[\.,]\d+)?)(?:\s*[xX×]\s*(?P<pitch>\d(?:[\.,]\d{1,2})?))?"
    r"(?:\s*-\s*(?P<tolerance>[1-9][A-Za-z]{1,2}))?)\s*$"
)
GEOMETRIC_RE = re.compile(rf"(?P<text>(?:{GD_T_KEYWORDS_PATTERN})\s*[:：]?\s*\d+(?:\.\d+)?)")
COORDINATE_RE = re.compile(r"\b[XYZ]\s*[-=：:]\s*-?\d+(?:\.\d+)?", re.IGNORECASE)
COUNTED_SIZE_RE = re.compile(
    rf"(?P<text>(?P<count>\d+)\s*[xX×]\s*(?P<prefix>[ΦφØ⌀Rr]?)\s*(?P<nominal>{NUMBER})(?:\s*(?P<unit>mm|MM))?\s*(?P<tolerance>[±]\s*{NUMBER})?)"
)
COUNTED_OMITTED_TOLERANCE_RE = re.compile(
    rf"^(?P<text>(?P<count>\d+)\s*[xX×]\s*(?P<nominal>[1-9]\d*?)(?P<upper>0\.\d+))$"
)
DETACHED_DIAMETER_PREFIX_RE = re.compile(r"(?P<text>(?P<count>\d+)?\s*[xX×]?\s*[ΦφØ⌀])\s*$")
PLAIN_NUMBER_RE = re.compile(rf"^\s*(?P<value>{NUMBER}|(?:\d+,\d+))\s*(?P<unit>mm|MM)?\s*$")
PLAIN_BODY_DIMENSION_RE = re.compile(
    r"^\s*\(?(?P<value>[+-]?(?:\d{1,4}(?:[\.,]\d{1,3})?|[\.,]\d{1,3}))\)?\s*$"
)
PLAIN_PRECISION_DIM_RE = re.compile(r"(?P<text>\d{1,4}[\.,]\d{3})(?:-)?")
COUNTED_HOLE_PREFIX_RE = re.compile(
    r"^(?P<count>\d+)\s*[xX×]\s*(?P<diameter>[ΦφØ⌀])?$",
    re.IGNORECASE,
)
DETACHED_DIAMETER_ALIAS_RE = re.compile(r"^[0OQΦφØ⌀]$", re.IGNORECASE)
INLINE_THRU_HOLE_RE = re.compile(
    rf"^(?:(?P<count>\d+)\s*[xX×]\s*)?(?P<diameter>[ΦφØ⌀])?\s*(?P<nominal>{NUMBER})\s*(?P<note>THRU(?:\s+[A-Z]+)*)$",
    re.IGNORECASE,
)
CHAMFER_CALLOUT_RE = re.compile(
    r"^\s*(?P<text>(?:(?P<count>\d{1,2})\s*[xX×]\s*)?C\s*(?P<value>\d{1,3}(?:[\.,]\d{1,3})?))(?:\s*(?:mm|MM))?\s*$"
)
HEIGHT_CALLOUT_RE = re.compile(
    r"^\s*H(?:\s+(?P<spaced>\d{1,4}(?:[\.,]\d{1,3})?)|"
    r"(?P<tight>\d{1,4}[\.,]\d{1,3}|(?:[1-6]|1[3-9]|[2-9]\d|\d{3,4})))\s*$"
)
HOLE_PATTERN_CALLOUT_RE = re.compile(
    r"^\s*(?:(?P<count>\d{1,2})\s*[xX×]\s*)?(?P<diameter>[ΦφØ⌀Qq])?\s*"
    r"(?P<nominal>\d{1,4}(?:[\.,]\d{1,3})?)\s*"
    r"(?P<rest>.*(?:THRU|EQ\s*SP|EQUALLY\s*SPACED|PCD|B\.C\.?|DEEP|CBORE|CSINK|SF\s*[⊥▼⧵↧]?\s*\d|⌴|⌵|↧).*)$",
    re.IGNORECASE,
)
COMPOUND_COUNTERBORE_RE = re.compile(
    r"^\s*(?:(?P<count>\d{1,2})\s*[xX×]\s*)?[ΦφØ⌀Qq]\s*(?P<nominal>\d{1,4}(?:[\.,]\d{1,3})?)\s+"
    r"(?:±\s*\d+(?:[\.,]\d+)?\s+)?"
    r"[ΦφØ⌀Qq]\s*\d{1,4}(?:[\.,]\d{1,3})?.*$"
)
REFERENCE_ASTERISK_RE = re.compile(r"^\s*(?P<diameter>[ΦφØ⌀Rr])?\s*(?P<value>\d{1,4}(?:[\.,]\d{1,3})?)\s*[*＊]\s*$")
SHEET_THICKNESS_RE = re.compile(r"^\s*s\s*(?P<value>\d{1,2}(?:[\.,]\d{1,2})?)\s*$")
HOLE_PATTERN_SKIP_HINTS = (
    "MATERIAL",
    "UNLESS",
    "TOLERANCE",
    "APPROVED",
    "DRAWN",
    "CHECKED",
    "SCALE",
    "SECTION",
    "DIMENSION",
)
SIZE_WITH_TOLERANCE_RE = re.compile(
    rf"(?<![A-Za-z0-9.×xX])(?P<text>(?P<prefix>[ΦφØ⌀Rr]?)\s*(?P<nominal>{NUMBER})(?:\s*(?P<unit>mm|MM))?\s*[±]\s*(?P<upper>{NUMBER}))"
)
SIZE_WITH_STACKED_ZERO_TOLERANCE_RE = re.compile(
    rf"(?P<text>(?P<prefix>[ΦφØ⌀Rr])\s*(?P<nominal>{NUMBER})\s+(?P<upper>0(?:\.0+)?)\s*[-−]\s*(?P<lower>{NUMBER}))"
)
SIZE_WITH_LIMIT_RE = re.compile(
    rf"(?P<text>(?P<prefix>[ΦφØ⌀Rr]?)\s*(?P<nominal>{NUMBER})(?:\s*(?P<unit>mm|MM))?\s*\+(?P<upper>{NUMBER})\s*[/\\]\s*(?P<lower>[+-]?{NUMBER}))"
)
VERTICAL_STACKED_DIAMETER_LOWER_RE = re.compile(
    rf"^[0OQ](?P<nominal>\d{{1,4}}\.\d{{1,4}})\+(?P<lower>0?\.\d{{1,4}})$",
    re.IGNORECASE,
)
VERTICAL_STACKED_LINEAR_LOWER_RE = re.compile(
    rf"^(?P<nominal>\d{{1,4}})\+(?P<lower>0?\.\d{{1,4}}|0\d{{1,3}})$"
)
VERTICAL_POSITIVE_DEVIATION_RE = re.compile(rf"^\+(?P<upper>0?\.\d{{1,4}}|0\d{{1,3}})$")
GEOMETRIC_DATUM_RE = re.compile(
    rf"(?P<text>(?P<nominal>{NUMBER})\s+(?P<datums>[A-Z](?:\s+[A-Z]){{0,3}})\b)"
)
GD_T_FRAME_COMPACT_RE = re.compile(
    rf"(?P<text>(?P<symbol>{GD_T_SYMBOL_PATTERN})?\s*(?P<diameter_zone>{DIAMETER_SYMBOL_PATTERN}?)\s*(?P<nominal>{NUMBER})\s*(?P<separator>{GD_T_SYMBOL_PATTERN})?\s*(?P<modifier>[MmLlPpTt]?)\s*(?P<datums>(?:[A-Z8](?:-[A-Z8]){{1,3}}|[A-Z8]{{0,4}}))\b)"
)
GD_T_DATUM_B_CONFUSION_RE = re.compile(
    rf"(?P<text>(?P<symbol>{GD_T_SYMBOL_PATTERN})?\s*(?P<diameter_zone>{DIAMETER_SYMBOL_PATTERN}?)\s*(?P<nominal>\.\d{{3}}|\d{{3}})\s*(?P<separator>{GD_T_SYMBOL_PATTERN})?\s*(?P<modifier>[MmLlPpTt]?)8\b)"
)
DATUM_CHAIN_RE = re.compile(r"(?P<text>\b(?P<modifier>[MmLlPpTt]?)(?P<datums>[A-Z]{2,4})\b)")
NON_GDT_TEXT_HINTS = (
    "MATERIAL",
    "SECTION",
    "SCALE",
    "AREA",
    "CHECKED",
    "APPROVED",
    "DRAWN",
    "CRAWN",
    "UNLESS",
    "TOLERANCE",
    "DIMENSION",
    "GD&T-ENDPLATE",
    "ENDPLATE",
    "PLACES",
    "MARKED",
    "F/A",
    "THRU",
    "AUSTENITIC",
    "LUDLUM",
    "ALLEGHENY",
)
NON_DATUM_WORDS = {"HRU", "THRU", "TRUE", "AND", "ARE", "ALL", "THE", "END", "S"}
CIRCLED_BUBBLE_PREFIX_RE = re.compile(r"^[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳]")
ENGINEERING_NOTE_HEADER_RE = re.compile(
    r"^(?:GENERAL\s+)?NOTES?\s*[:：]?$|^(?:技术要求|技术说明|工程说明|说明|注)\s*[:：]?$",
    re.IGNORECASE,
)
NUMBERED_ENGINEERING_NOTE_RE = re.compile(r"^\s*(?P<number>\d{1,2})\s*[.)、．]\s*(?P<body>\S.*)$")


def extract_dimensions(items: list[TextBox]) -> list[DimensionHit]:
    hits: list[DimensionHit] = []
    for item in items:
        for pattern in (DIAMETER_RE, RADIUS_RE, ANGLE_RE, LINEAR_RE):
            for match in pattern.finditer(item.text):
                unit = match.groupdict().get("unit") or ("deg" if pattern is ANGLE_RE else None)
                hits.append(
                    DimensionHit(
                        page=item.page,
                        text=match.group("text").strip(),
                        value=match.group("value"),
                        unit=unit or None,
                        bbox=item.bbox,
                        source_text=item.text,
                    )
                )
    return dedupe_dimensions(hits)


def extract_tolerances(items: list[TextBox]) -> list[ToleranceHit]:
    hits: list[ToleranceHit] = []
    for item in items:
        for match in STACKED_RE.finditer(item.text):
            hits.append(
                ToleranceHit(
                    page=item.page,
                    text=match.group("text").strip(),
                    kind="stacked",
                    nominal=match.group("nominal"),
                    upper=match.group("upper"),
                    lower=f"-{match.group('lower')}",
                    bbox=item.bbox,
                    source_text=item.text,
                )
            )
        for match in PLUS_MINUS_RE.finditer(item.text):
            symbol = "±" if "±" in match.group("text") else "limit"
            lower = match.group("lower")
            hits.append(
                ToleranceHit(
                    page=item.page,
                    text=match.group("text").strip(),
                    kind=symbol,
                    nominal=match.group("nominal"),
                    upper=match.group("upper"),
                    lower=lower if lower is None else f"-{lower}",
                    bbox=item.bbox,
                    source_text=item.text,
                )
            )
        for match in FIT_DIMENSION_RE.finditer(item.text):
            if not is_horizontal_text_bbox(item.bbox):
                continue
            hits.append(
                ToleranceHit(
                    page=item.page,
                    text=match.group("fit").strip("() "),
                    kind="fit",
                    nominal=normalize_numeric_value(match.group("nominal")),
                    bbox=item.bbox,
                    source_text=item.text,
                )
            )
        for pattern, kind in ((FIT_RE, "fit"), (GEOMETRIC_RE, "geometric")):
            for match in pattern.finditer(item.text):
                hits.append(
                    ToleranceHit(
                        page=item.page,
                        text=match.group("text").strip(),
                        kind=kind,
                        bbox=item.bbox,
                        source_text=item.text,
                    )
                )
    return dedupe_tolerances(hits)


def extract_gdt_dimensions(
    items: list[TextBox],
    segmentation_regions_by_page: dict[int, list[SegmentationRegion]] | None = None,
) -> list[GdtDimensionHit]:
    selected = [
        candidate_to_hit(candidate)
        for candidate in extract_gdt_candidates(items, segmentation_regions_by_page) if candidate.status == "selected"
    ]
    return number_gdt_hits(dedupe_gdt_dimensions(selected))


def supplement_engineering_note_hits(
    items: list[TextBox],
    hits: list[GdtDimensionHit],
) -> list[GdtDimensionHit]:
    note_candidates, _ = extract_engineering_note_candidates(items)
    combined = [hit.model_copy(deep=True) for hit in hits]
    combined.extend(candidate_to_hit(candidate) for candidate in note_candidates)
    return number_gdt_hits(dedupe_gdt_dimensions(combined))


def extract_gdt_candidates(
    items: list[TextBox],
    segmentation_regions_by_page: dict[int, list[SegmentationRegion]] | None = None,
) -> list[GdtCandidate]:
    candidates: list[GdtCandidate] = []
    items = [
        item if (fixed := normalize_ocr_symbol_aliases(item.text)) == item.text else item.model_copy(update={"text": fixed})
        for item in items
    ]
    engineering_notes, consumed_items = extract_engineering_note_candidates(items)
    candidates.extend(engineering_notes)
    candidates.extend(extract_fit_dimension_candidates(items))
    candidates.extend(extract_surface_roughness_candidates(items))
    candidates.extend(extract_metric_thread_candidates(items))
    # A bare thread callout ("M8", "M8x1.25-6H") is fully explained; keep "8x1.25" out of the linear rules.
    consumed_items.update(
        id(item) for item in items if SIMPLE_METRIC_THREAD_RE.fullmatch(normalize_ocr_text(item.text))
    )
    # A callout that is exactly one size + fit ("⌀38H12", "2x⌀8,80 H8", "45H7(+0,025)") is fully explained by the fit candidate.
    consumed_items.update(
        id(item)
        for item in items
        if (fit_match := FIT_DIMENSION_RE.fullmatch(normalize_ocr_text(item.text))) is not None
        and item.block != "title_block"
        and len(item.bbox) == 4
        and (item.confidence is None or item.confidence >= 0.65)
    )
    # Surface roughness tokens (Ra / Rz) are fully explained by extract_surface_roughness_candidates.
    consumed_items.update(
        id(item)
        for item in items
        if item.block != "title_block"
        and len(item.bbox) == 4
        and (item.confidence is None or item.confidence >= 0.65)
        and SURFACE_ROUGHNESS_RE.search(normalize_ocr_text(item.text)) is not None
        and len(normalize_ocr_text(item.text)) <= 20
    )
    inline_stacked, consumed_inline_stacked = extract_inline_stacked_tolerance_candidates(items, consumed_items)
    consumed_items.update(consumed_inline_stacked)
    candidates.extend(inline_stacked)
    inline_holes, consumed_inline_items = extract_inline_thru_hole_candidates(items)
    consumed_items.update(consumed_inline_items)
    candidates.extend(inline_holes)
    chamfers, consumed_chamfers = extract_chamfer_callout_candidates(items, consumed_items)
    consumed_items.update(consumed_chamfers)
    candidates.extend(chamfers)
    heights, consumed_heights = extract_height_callout_candidates(items, consumed_items)
    consumed_items.update(consumed_heights)
    candidates.extend(heights)
    hole_patterns, consumed_hole_patterns = extract_hole_pattern_callout_candidates(items, consumed_items)
    consumed_items.update(consumed_hole_patterns)
    candidates.extend(hole_patterns)
    special_dims, consumed_special_dims = extract_eskd_reference_and_thickness_candidates(items, consumed_items)
    consumed_items.update(consumed_special_dims)
    candidates.extend(special_dims)
    stacked_holes, consumed_stacked_hole_items = extract_stacked_limit_hole_candidates(items)
    consumed_items.update(consumed_stacked_hole_items)
    candidates.extend(stacked_holes)
    stacked_vertical_dimensions, consumed_stacked_vertical_items = extract_vertical_stacked_diameter_candidates(items)
    consumed_items.update(consumed_stacked_vertical_items)
    candidates.extend(stacked_vertical_dimensions)
    stacked_vertical_linear, consumed_stacked_vertical_linear = extract_vertical_stacked_linear_candidates(items)
    consumed_items.update(consumed_stacked_vertical_linear)
    candidates.extend(stacked_vertical_linear)
    stacked_generic, consumed_stacked_generic = extract_geometric_stacked_tolerance_candidates(items, consumed_items)
    consumed_items.update(consumed_stacked_generic)
    candidates.extend(stacked_generic)
    candidates.extend(extract_detached_diameter_candidates(items, consumed_items))
    candidates.extend(extract_plain_precision_candidates(items, consumed_items))
    plain_dimensions, consumed_plain_dimensions = extract_plain_body_dimension_candidates(items, consumed_items)
    consumed_items.update(consumed_plain_dimensions)
    candidates.extend(plain_dimensions)
    for item in items:
        if id(item) in consumed_items:
            continue
        text = recover_stacked_parallelism_ocr(
            normalize_leading_diameter_alias(
                normalize_parallelism_ocr_alias(normalize_decimal_comma(normalize_ocr_text(item.text)))
            ),
            item,
            items,
        )
        if not text:
            continue
        if should_skip_gdt_text(text):
            candidates.append(rejected_candidate(item, text, "skipped_text", ["标题栏/说明文字过滤"]))
            continue

        counted_angle_spans: list[tuple[int, int]] = []
        fit_dimension_spans = [match.span("text") for match in FIT_DIMENSION_RE.finditer(text)]
        for match in COUNTED_ANGLE_RE.finditer(text):
            counted_angle_spans.append(match.span("text"))
            candidates.append(build_counted_angle_candidate(item, match.groupdict()))

        angle_tolerance_spans: list[tuple[int, int]] = []
        prefixed_dimension_spans: list[tuple[int, int]] = []
        for match in ANGLE_WITH_TOLERANCE_RE.finditer(text):
            if any(spans_overlap(match.span("text"), span) for span in counted_angle_spans):
                continue
            angle_tolerance_spans.append(match.span("text"))
            candidates.append(
                build_gdt_candidate(
                    item,
                    f"{match.group('nominal')}°±{match.group('upper')}°",
                    "angle_tolerance",
                    95,
                    ["匹配带 ± 公差角度尺寸"],
                    match.group("nominal"),
                    match.group("upper"),
                    f"-{match.group('upper')}",
                    "deg",
                )
            )

        recovered_counted_tolerance_spans: list[tuple[int, int]] = []
        for match in COUNTED_OMITTED_TOLERANCE_RE.finditer(text):
            recovered_counted_tolerance_spans.append(match.span("text"))
            candidates.append(
                build_gdt_candidate(
                    item,
                    f"{match.group('count')}×{match.group('nominal')}±{match.group('upper')}",
                    "linear_tolerance",
                    92,
                    ["数量尺寸疑似漏识别 ±，已恢复公差"],
                    match.group("nominal"),
                    match.group("upper"),
                    f"-{match.group('upper')}",
                    None,
                    int(match.group("count")),
                )
            )

        for match in SIZE_WITH_STACKED_ZERO_TOLERANCE_RE.finditer(text):
            prefix = match.group("prefix")
            prefixed_dimension_spans.append(match.span("text"))
            candidates.append(
                build_gdt_candidate(
                    item,
                    f"{prefix}{match.group('nominal')} +{match.group('upper')}/-{match.group('lower')}",
                    dimension_category(prefix, with_tolerance=True),
                    96,
                    ["匹配主尺寸右侧堆叠的零/负偏差"],
                    match.group("nominal"),
                    match.group("upper"),
                    f"-{match.group('lower')}",
                    None,
                )
            )

        for match in SIZE_WITH_LIMIT_RE.finditer(text):
            if match.groupdict().get("prefix"):
                prefixed_dimension_spans.append(match.span("text"))
            candidates.append(
                build_gdt_candidate(
                    item,
                    match.group("text"),
                    "limit_dimension",
                    92,
                    ["匹配极限尺寸"],
                    match.group("nominal"),
                    match.group("upper"),
                    match.group("lower"),
                    match.groupdict().get("unit"),
                )
            )

        for match in SIZE_WITH_TOLERANCE_RE.finditer(text):
            if re.search(r"\d+\s*[xX×]\s*$", text[: match.start("text")]):
                continue
            prefix = match.groupdict().get("prefix", "")
            matched_text = match.group("text")
            recovered_diameter = not prefix and has_likely_omitted_diameter_prefix(item, text, matched_text)
            if recovered_diameter:
                prefix = "Φ"
                matched_text = f"Φ{matched_text.lstrip()}"
            if prefix:
                prefixed_dimension_spans.append(match.span("text"))
            candidates.append(
                build_gdt_candidate(
                    item,
                    matched_text,
                    dimension_category(prefix, with_tolerance=True),
                    95,
                    ["OCR 文本框包含漏识别的直径符号，已恢复 Φ" if recovered_diameter else "匹配带 ± 公差尺寸"],
                    match.group("nominal"),
                    match.group("upper"),
                    f"-{match.group('upper')}",
                    match.groupdict().get("unit"),
                )
            )

        for match in COUNTED_SIZE_RE.finditer(text):
            if any(
                spans_overlap(match.span("text"), span)
                for span in counted_angle_spans + recovered_counted_tolerance_spans + fit_dimension_spans
            ):
                continue
            matched_text = match.group("text")
            if is_coordinate_noise(matched_text):
                candidates.append(rejected_candidate(item, matched_text, "coordinate_noise", ["坐标文本过滤"]))
                continue
            prefix = match.groupdict().get("prefix", "")
            upper = parse_plus_minus(match.groupdict().get("tolerance"))
            if is_likely_counted_angle(match.groupdict()):
                counted_angle_spans.append(match.span("text"))
                candidates.append(build_counted_angle_candidate(item, {**match.groupdict(), "upper": upper}))
                continue
            if prefix:
                prefixed_dimension_spans.append(match.span("text"))
            candidates.append(
                build_gdt_candidate(
                    item,
                    matched_text,
                    dimension_category(prefix, with_tolerance=bool(upper)),
                    90 if upper else 84,
                    ["匹配数量尺寸" + ("，包含公差" if upper else "")],
                    match.group("nominal"),
                    upper,
                    f"-{upper}" if upper else None,
                    match.groupdict().get("unit"),
                    int(match.group("count")),
                )
            )

        for pattern, category in ((DIAMETER_RE, "diameter"), (RADIUS_RE, "radius"), (ANGLE_RE, "angle")):
            for match in pattern.finditer(text):
                if category == "diameter" and re.match(rf"^(?:{GD_T_SYMBOL_PATTERN})", text):
                    continue
                if category in {"diameter", "radius"} and any(
                    spans_overlap(match.span("text"), span) for span in prefixed_dimension_spans
                ):
                    continue
                if category == "angle" and any(
                    spans_overlap(match.span("text"), span) for span in angle_tolerance_spans + counted_angle_spans
                ):
                    continue
                matched_text = match.group("text").strip()
                if is_coordinate_noise(matched_text):
                    candidates.append(rejected_candidate(item, matched_text, "coordinate_noise", ["坐标文本过滤"]))
                    continue
                candidates.append(
                    build_gdt_candidate(
                        item,
                        matched_text,
                        category,
                        82,
                        [f"匹配{dimension_reason_label(category)}"],
                        match.group("value"),
                        None,
                        None,
                        match.groupdict().get("unit") or ("deg" if category == "angle" else None),
                    )
                )

        if not COORDINATE_RE.search(text) and not CIRCLED_BUBBLE_PREFIX_RE.match(text):
            compact_frame_found = False
            compact_frame_text = normalize_compact_position_ocr(
                text,
                item,
                (segmentation_regions_by_page or {}).get(item.page, []),
            )
            for match in GD_T_FRAME_COMPACT_RE.finditer(compact_frame_text):
                matched_text = match.group("text").strip()
                if not is_geometric_frame_candidate(compact_frame_text, matched_text, match.groupdict()):
                    candidates.append(rejected_candidate(item, matched_text, "weak_geometric_frame", ["疑似形位框，但缺少有效符号/基准上下文"]))
                    continue
                compact_frame_found = True
                candidates.append(
                    build_compact_geometric_candidate(
                        item,
                        matched_text,
                        match.groupdict(),
                        segmentation_regions_by_page,
                    )
                )
            for match in GD_T_DATUM_B_CONFUSION_RE.finditer(text):
                matched_text = match.group("text").strip()
                if compact_frame_found or matched_text != text:
                    continue
                compact_frame_found = True
                candidates.append(
                    build_gdt_candidate(
                        item,
                        matched_text,
                        "geometric_tolerance",
                        94,
                        ["匹配紧凑形位公差框，基准 B 疑似识别为 8"],
                        normalize_geometric_nominal(match.group("nominal")),
                        None,
                        None,
                        None,
                    )
                )

            if not compact_frame_found:
                for match in DATUM_CHAIN_RE.finditer(text):
                    matched_text = match.group("text").strip()
                    if not has_nearby_gdt_number(text, matched_text):
                        candidates.append(rejected_candidate(item, matched_text, "weak_datum_chain", ["疑似基准链，但附近缺少形位数值/符号"]))
                        continue
                    candidates.append(
                        rejected_candidate(
                            item,
                            matched_text,
                            "geometric_datum_chain",
                            ["形位基准链需与公差值及控制符号合并，不单独生成标注"],
                        )
                    )

            for match in GEOMETRIC_DATUM_RE.finditer(text):
                matched_text = match.group("text").strip()
                if is_coordinate_noise(matched_text) or looks_like_view_marker(matched_text):
                    candidates.append(rejected_candidate(item, matched_text, "view_or_coordinate_noise", ["视图标记/坐标文本过滤"]))
                    continue
                candidates.append(
                    build_gdt_candidate(
                        item,
                        matched_text,
                        "geometric_tolerance",
                        88,
                        ["匹配数值 + 基准组合"],
                        match.group("nominal"),
                        None,
                        None,
                        None,
                    )
                )

        for match in GEOMETRIC_RE.finditer(text):
            candidates.append(
                build_gdt_candidate(
                    item,
                    match.group("text"),
                    "geometric_tolerance",
                    90,
                    ["匹配中文形位公差关键词"],
                    None,
                    None,
                    None,
                    None,
                )
            )

    return dedupe_gdt_candidates(candidates)


def extract_plain_body_dimension_candidates(
    items: list[TextBox],
    skipped_item_ids: set[int] | None = None,
) -> tuple[list[GdtCandidate], set[int]]:
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()
    skipped = skipped_item_ids or set()
    for item in items:
        if id(item) in skipped or not is_plain_dimension_area(item, items) or len(item.bbox) != 4:
            continue
        if item.confidence is not None and item.confidence < 0.6:
            continue
        match = PLAIN_BODY_DIMENSION_RE.fullmatch(normalize_ocr_text(item.text))
        if match is None or has_left_detached_diameter_prefix(item, items):
            continue
        nominal = normalize_numeric_value(match.group("value"))
        candidates.append(
            GdtCandidate(
                page=item.page,
                text=nominal,
                category="linear",
                annotation_type="linear",
                score=72,
                status="selected",
                reasons=["正文区域中的高置信度独立数值尺寸候选"],
                nominal=nominal,
                bbox=item.bbox,
                source_text=item.text,
            )
        )
        consumed.add(id(item))
    return candidates, consumed



def extract_fit_dimension_candidates(items: list[TextBox]) -> list[GdtCandidate]:
    candidates: list[GdtCandidate] = []
    for item in items:
        if item.block == "title_block" or len(item.bbox) != 4:
            continue
        if item.confidence is not None and item.confidence < 0.65:
            continue
        normalized_text = normalize_ocr_text(item.text)
        horizontal = is_horizontal_text_bbox(item.bbox)
        for match in FIT_DIMENSION_RE.finditer(normalized_text):
            raw_nominal = match.group("nominal")
            count = int(match.group("count")) if match.group("count") else None
            inferred_diameter = (
                bool(match.group("diameter")) or bool(count) or bool(re.fullmatch(r"0[1-9]\d{0,3}", raw_nominal))
            )
            nominal_text = raw_nominal[1:] if inferred_diameter and raw_nominal.startswith("0") else raw_nominal
            fit = match.group("fit").replace(" ", "")
            paren_tol = re.sub(r"\s+", "", (match.group("paren_tol") or "").replace("（", "(").replace("）", ")"))
            prefix = f"{count}×" if count else ""
            diameter = "Φ" if inferred_diameter else ""
            bbox = (
                horizontal_bbox_for_span(item.bbox, match.span("text"), len(normalized_text))
                if horizontal
                else item.bbox
            )
            candidates.append(
                GdtCandidate(
                    page=item.page,
                    text=f"{prefix}{diameter}{nominal_text}{fit}{paren_tol}",
                    category="diameter" if inferred_diameter else "linear",
                    annotation_type="diameter" if inferred_diameter else "linear",
                    quantity=count,
                    score=88,
                    status="selected",
                    reasons=["匹配名义尺寸与配合公差组合"],
                    nominal=normalize_numeric_value(nominal_text),
                    properties={"fit_type": fit},
                    bbox=bbox,
                    source_text=item.text,
                )
            )
    return candidates


def is_horizontal_text_bbox(bbox: list[float]) -> bool:
    if len(bbox) != 4:
        return False
    width = max(0.0, bbox[2] - bbox[0])
    height = max(1.0, bbox[3] - bbox[1])
    return width >= height * 1.25


def horizontal_bbox_for_span(bbox: list[float], span: tuple[int, int], text_length: int) -> list[float]:
    left, top, right, bottom = bbox
    character_width = (right - left) / max(1, text_length)
    return [left + span[0] * character_width, top, left + span[1] * character_width, bottom]


def extract_surface_roughness_candidates(items: list[TextBox]) -> list[GdtCandidate]:
    candidates: list[GdtCandidate] = []
    for item in items:
        if item.block == "title_block" or len(item.bbox) != 4:
            continue
        if item.confidence is not None and item.confidence < 0.65:
            continue
        for match in SURFACE_ROUGHNESS_RE.finditer(normalize_ocr_text(item.text)):
            param = "Rz" if match.group("param").lower() == "rz" else "Ra"
            value = normalize_numeric_value(match.group("value"))
            candidates.append(
                GdtCandidate(
                    page=item.page,
                    text=f"{param} {value}",
                    category="surface_roughness",
                    annotation_type="surface_roughness",
                    score=88,
                    status="selected",
                    reasons=[f"匹配表面粗糙度 {param} 标注"],
                    nominal=value,
                    properties={"roughness_parameter": param, "roughness_unit": "µm"},
                    bbox=surface_roughness_bbox(item.bbox),
                    source_text=item.text,
                )
            )
    return candidates


def extract_metric_thread_candidates(items: list[TextBox]) -> list[GdtCandidate]:
    candidates: list[GdtCandidate] = []
    for item in items:
        if item.block == "title_block" or len(item.bbox) != 4:
            continue
        if item.confidence is not None and item.confidence < 0.7:
            continue
        for match in COUNTED_METRIC_THREAD_RE.finditer(normalize_ocr_text(item.text)):
            count = int(match.group("count"))
            nominal = normalize_numeric_value(match.group("nominal"))
            tolerance = match.group("tolerance")
            depth = normalize_numeric_value(match.group("depth")) if match.group("depth") else None
            properties = {"thread_type": "M", "thread_tolerance": tolerance}
            if depth:
                properties["hole_depth"] = depth
            candidates.append(
                GdtCandidate(
                    page=item.page,
                    text=match.group("text").strip(),
                    category="thread",
                    annotation_type="thread",
                    quantity=count,
                    score=94,
                    status="selected",
                    reasons=["匹配带数量和公差带的公制螺纹标注"],
                    nominal=nominal,
                    properties=properties,
                    bbox=item.bbox,
                    source_text=item.text,
                )
            )
        simple = SIMPLE_METRIC_THREAD_RE.fullmatch(normalize_ocr_text(item.text))
        if simple is not None:
            properties = {"thread_type": "M"}
            if simple.group("pitch"):
                properties["thread_pitch"] = normalize_numeric_value(simple.group("pitch"))
            if simple.group("tolerance"):
                properties["thread_tolerance"] = simple.group("tolerance")
            candidates.append(
                GdtCandidate(
                    page=item.page,
                    text=re.sub(r"\s+", "", simple.group("text")),
                    category="thread",
                    annotation_type="thread",
                    score=90,
                    status="selected",
                    reasons=["匹配独立的公制螺纹标注"],
                    nominal=normalize_numeric_value(simple.group("nominal")),
                    properties=properties,
                    bbox=item.bbox,
                    source_text=item.text,
                )
            )
    return candidates


def surface_roughness_bbox(bbox: list[float]) -> list[float]:
    left, top, right, bottom = bbox
    padding = min(right - left, bottom - top) * 0.8
    return [left - padding, top - padding * 0.5, right + padding * 0.25, bottom + padding * 0.5]


def is_plain_dimension_area(item: TextBox, items: list[TextBox]) -> bool:
    if item.block == "body":
        return True
    if item.block != "title_block" or len(item.bbox) != 4:
        return False
    page_bottom = max(
        (candidate.bbox[3] for candidate in items if candidate.page == item.page and len(candidate.bbox) == 4),
        default=0.0,
    )
    return page_bottom > 0 and bbox_center_y(item.bbox) <= page_bottom * 0.84


def extract_engineering_note_candidates(items: list[TextBox]) -> tuple[list[GdtCandidate], set[int]]:
    headers = [
        item
        for item in items
        if item.block == "body"
        and len(item.bbox) == 4
        and ENGINEERING_NOTE_HEADER_RE.fullmatch(clean_gdt_text(item.text))
    ]
    candidates: list[GdtCandidate] = []
    consumed = {id(header) for header in headers}
    for item in items:
        if item.block != "body" or len(item.bbox) != 4 or (item.confidence is not None and item.confidence < 0.7):
            continue
        text = clean_gdt_text(item.text)
        match = NUMBERED_ENGINEERING_NOTE_RE.fullmatch(text)
        if (
            match is None
            or len(match.group("body")) < 2
            or re.search(r"[A-Za-z\u4e00-\u9fff]", match.group("body")) is None
        ):
            continue
        header = next((candidate for candidate in headers if is_engineering_note_neighbor(item, candidate)), None)
        if header is None:
            continue
        category = engineering_note_category(match.group("body"))
        candidates.append(
            GdtCandidate(
                page=item.page,
                text=text,
                category=category,
                annotation_type="note",
                score=92,
                status="selected",
                reasons=["位于 NOTES/技术要求区域内的编号工程说明"],
                nominal=text,
                bbox=item.bbox,
                source_text=item.text,
            )
        )
        consumed.add(id(item))
    return candidates, consumed



def is_engineering_note_neighbor(item: TextBox, header: TextBox) -> bool:
    if item.page != header.page:
        return False
    header_height = max(1.0, header.bbox[3] - header.bbox[1])
    horizontal_delta = abs(item.bbox[0] - header.bbox[0])
    vertical_delta = abs(bbox_center_y(item.bbox) - bbox_center_y(header.bbox))
    return horizontal_delta <= max(40.0, header_height * 6) and vertical_delta <= max(140.0, header_height * 14)


def engineering_note_category(text: str) -> str:
    upper = text.upper()
    if any(token in upper for token in ("INSPECT", "VERIFY", "CHECK ", "检验", "检查", "测量")):
        return "inspection_note"
    if any(token in upper for token in ("DATUM", "基准")):
        return "datum_note"
    return "process_note"


def extract_vertical_stacked_diameter_candidates(items: list[TextBox]) -> tuple[list[GdtCandidate], set[int]]:
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()
    for main_item in items:
        if len(main_item.bbox) != 4 or not is_vertical_bbox(main_item.bbox):
            continue
        main_match = VERTICAL_STACKED_DIAMETER_LOWER_RE.fullmatch(normalize_ocr_text(main_item.text))
        if main_match is None:
            continue
        upper_options: list[tuple[float, TextBox, re.Match[str]]] = []
        for upper_item in items:
            if upper_item is main_item or upper_item.page != main_item.page or len(upper_item.bbox) != 4:
                continue
            upper_match = VERTICAL_POSITIVE_DEVIATION_RE.fullmatch(normalize_ocr_text(upper_item.text))
            if upper_match is None or not is_vertical_stacked_neighbor(main_item.bbox, upper_item.bbox):
                continue
            distance = abs(bbox_center_x(main_item.bbox) - bbox_center_x(upper_item.bbox))
            upper_options.append((distance, upper_item, upper_match))
        if not upper_options:
            continue
        _, upper_item, upper_match = min(upper_options, key=lambda entry: entry[0])
        nominal = normalize_numeric_value(main_match.group("nominal"))
        upper = normalize_numeric_value(upper_match.group("upper"))
        lower = normalize_numeric_value(main_match.group("lower"))
        candidates.append(
            GdtCandidate(
                page=main_item.page,
                text=f"⌀{nominal} +{upper}/+{lower}",
                category="diameter_tolerance",
                score=98,
                status="selected",
                reasons=["合并竖排直径尺寸及右侧上下堆叠正偏差"],
                nominal=nominal,
                upper=upper,
                lower=lower,
                bbox=merge_bbox(main_item.bbox, upper_item.bbox),
                source_text=f"{main_item.text} {upper_item.text}",
            )
        )
        consumed.update((id(main_item), id(upper_item)))
    return candidates, consumed


def extract_vertical_stacked_linear_candidates(items: list[TextBox]) -> tuple[list[GdtCandidate], set[int]]:
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()
    for main_item in items:
        if len(main_item.bbox) != 4 or not is_vertical_bbox(main_item.bbox):
            continue
        main_match = VERTICAL_STACKED_LINEAR_LOWER_RE.fullmatch(normalize_ocr_text(main_item.text))
        if main_match is None:
            continue
        upper_options: list[tuple[float, TextBox, re.Match[str]]] = []
        for upper_item in items:
            if upper_item is main_item or upper_item.page != main_item.page or len(upper_item.bbox) != 4:
                continue
            upper_match = VERTICAL_POSITIVE_DEVIATION_RE.fullmatch(normalize_ocr_text(upper_item.text))
            if upper_match is None or not is_vertical_same_sign_stacked_neighbor(main_item.bbox, upper_item.bbox):
                continue
            distance = abs(bbox_center_x(main_item.bbox) - bbox_center_x(upper_item.bbox))
            upper_options.append((distance, upper_item, upper_match))
        if not upper_options:
            continue
        _, upper_item, upper_match = min(upper_options, key=lambda entry: entry[0])
        nominal = normalize_numeric_value(main_match.group("nominal"))
        upper = normalize_positive_deviation_ocr(upper_match.group("upper"))
        lower = normalize_positive_deviation_ocr(main_match.group("lower"))
        candidates.append(
            GdtCandidate(
                page=main_item.page,
                text=f"{nominal} +{upper}/+{lower}",
                category="limit_dimension",
                score=98,
                status="selected",
                reasons=["合并竖排线性尺寸及上下堆叠的同号正偏差"],
                nominal=nominal,
                upper=f"+{upper}",
                lower=f"+{lower}",
                bbox=merge_bbox(main_item.bbox, upper_item.bbox),
                source_text=f"{main_item.text} {upper_item.text}",
            )
        )
        consumed.update((id(main_item), id(upper_item)))
    return candidates, consumed


STACK_MAIN_RE = re.compile(
    rf"^(?P<count>\d{{1,2}}\s*[xX×]\s*)?(?P<prefix>[ΦφØ⌀R]?)\s*(?P<nominal>{NUMBER})$"
)
STACK_DEVIATION_RE = re.compile(rf"^(?P<sign>[+\-±]?)\s*(?P<value>{NUMBER})$")
STACK_LIMIT_RE = re.compile(r"^(?P<value>\d{1,4}\.\d{1,4})$")


def _reading_frame(bbox: list[float], vertical: bool) -> tuple[float, float, float, float]:
    """(along_start, along_end, across_start, across_end) in the text's own reading frame.

    Horizontal text reads +x with "up" = -y. Vertical dimension text (aligned system, rotated 90° CCW)
    reads bottom-to-top with "up" = -x, so the upper deviation sits to the left of the lower one.
    """
    x1, y1, x2, y2 = bbox
    if vertical:
        return -y2, -y1, x1, x2
    return x1, x2, y1, y2


def _is_stacked_limit_fragment(bbox: list[float], stack_bbox: list[float], vertical: bool) -> bool:
    along0, along1, across0, across1 = _reading_frame(bbox, vertical)
    stack_along0, stack_along1, stack_across0, stack_across1 = _reading_frame(stack_bbox, vertical)
    # A perpendicular OCR pass can read the leading column of digits as one number.
    across_span = across1 - across0
    stack_span = stack_across1 - stack_across0
    return (
        across_span >= (along1 - along0) * 1.25
        and 0.8 * stack_span <= across_span <= 1.1 * stack_span
        and along0 + along1 <= stack_along0 + stack_along1
        and _bbox_containment(bbox, stack_bbox) >= 0.9
    )


def _signed_deviation(match: re.Match[str]) -> tuple[str, Decimal] | None:
    value = normalize_numeric_value(match.group("value"))
    sign = match.group("sign")
    try:
        number = Decimal(value)
    except ArithmeticError:
        return None
    if sign == "-":
        return f"-{value}", -number
    if number == 0:
        return "0", number
    if sign in {"+", "±"}:
        return f"+{value}", number
    return None  # an unsigned non-zero number is a size, not a deviation


def extract_geometric_stacked_tolerance_candidates(
    items: list[TextBox],
    consumed_items: set[int],
) -> tuple[list[GdtCandidate], set[int]]:
    """Merge a main size with deviations stacked after it, and two stacked limit sizes, by geometry.

    OCR returns each line of a stacked tolerance as its own box ("35.36" / "+0.03" / "-0.03"); without
    merging they become three wrong characteristics instead of one "35.36 +0.03/-0.03".
    """
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()

    def available(item: TextBox) -> bool:
        return (
            id(item) not in consumed_items
            and id(item) not in consumed
            and len(item.bbox) == 4
            and item.block != "title_block"
        )

    for main_item in items:
        if not available(main_item):
            continue
        main_match = STACK_MAIN_RE.fullmatch(normalize_decimal_comma(normalize_ocr_text(main_item.text)))
        if main_match is None:
            continue
        vertical = is_vertical_bbox(main_item.bbox)
        m_along0, m_along1, m_across0, m_across1 = _reading_frame(main_item.bbox, vertical)
        text_height = max(1.0, m_across1 - m_across0)
        main_center = (m_across0 + m_across1) / 2
        uppers: list[tuple[float, TextBox, str, Decimal]] = []
        lowers: list[tuple[float, TextBox, str, Decimal]] = []
        for other in items:
            if other is main_item or other.page != main_item.page or not available(other):
                continue
            dev_match = STACK_DEVIATION_RE.fullmatch(normalize_decimal_comma(normalize_ocr_text(other.text)))
            if dev_match is None:
                continue
            signed = _signed_deviation(dev_match)
            if signed is None:
                continue
            o_along0, _, o_across0, o_across1 = _reading_frame(other.bbox, vertical)
            gap = o_along0 - m_along1
            if not -0.3 * text_height <= gap <= 1.2 * text_height:
                continue
            if o_across1 - o_across0 > text_height * 1.05:
                continue
            if o_across0 < m_across0 - 1.0 * text_height or o_across1 > m_across1 + 1.0 * text_height:
                continue
            center = (o_across0 + o_across1) / 2
            entry = (abs(gap), other, signed[0], signed[1])
            (uppers if center < main_center else lowers).append(entry)
        upper = min(uppers, key=lambda entry: entry[0]) if uppers else None
        lower = min(lowers, key=lambda entry: entry[0]) if lowers else None
        if upper is None and lower is None:
            continue
        if upper is not None and lower is not None and upper[3] < lower[3]:
            continue
        prefix = main_match.group("prefix").replace("φ", "Φ").replace("Ø", "Φ").replace("⌀", "Φ")
        nominal = normalize_numeric_value(main_match.group("nominal"))
        count_text = main_match.group("count") or ""
        quantity = int(re.match(r"\d+", count_text).group()) if count_text else None
        upper_text = upper[2] if upper else None
        lower_text = lower[2] if lower else None
        reasons = ["按几何位置合并主尺寸与堆叠偏差"]
        score = 96
        if upper is None or lower is None:
            reasons.append("只识别到一个堆叠偏差，另一个需人工复核")
            score = 74
        bbox = main_item.bbox
        merged_items = [main_item] + [entry[1] for entry in (upper, lower) if entry is not None]
        for merged in merged_items[1:]:
            bbox = merge_bbox(bbox, merged.bbox)
        quantity_prefix = f"{quantity}×" if quantity else ""
        candidates.append(
            GdtCandidate(
                page=main_item.page,
                text=f"{quantity_prefix}{prefix}{nominal} {upper_text or '?'}/{lower_text or '?'}",
                category=dimension_category(prefix, with_tolerance=True),
                score=score,
                status="selected",
                reasons=reasons,
                quantity=quantity,
                nominal=nominal,
                upper=upper_text,
                lower=lower_text,
                bbox=bbox,
                source_text=" ".join(item.text for item in merged_items),
            )
        )
        consumed.update(id(item) for item in merged_items)

    for first in items:
        if not available(first):
            continue
        first_match = STACK_LIMIT_RE.fullmatch(normalize_decimal_comma(normalize_ocr_text(first.text)))
        if first_match is None:
            continue
        vertical = is_vertical_bbox(first.bbox)
        f_along0, f_along1, f_across0, f_across1 = _reading_frame(first.bbox, vertical)
        text_height = max(1.0, f_across1 - f_across0)
        for second in items:
            if second is first or second.page != first.page or not available(second):
                continue
            second_match = STACK_LIMIT_RE.fullmatch(normalize_decimal_comma(normalize_ocr_text(second.text)))
            if second_match is None or is_vertical_bbox(second.bbox) != vertical:
                continue
            s_along0, s_along1, s_across0, s_across1 = _reading_frame(second.bbox, vertical)
            if s_across0 < f_across1 - 0.2 * text_height or s_across0 - f_across1 > 0.6 * text_height:
                continue  # second must sit directly "below" first in the reading frame
            overlap = min(f_along1, s_along1) - max(f_along0, s_along0)
            if overlap < 0.5 * min(f_along1 - f_along0, s_along1 - s_along0):
                continue
            a, b = first_match.group("value"), second_match.group("value")
            if decimal_places(a) != decimal_places(b):
                continue
            high, low = Decimal(a), Decimal(b)
            # A limit pair spans one tolerance band (≈ IT16 at most); dimension chains differ far more.
            if not low < high or (high - low) > max(Decimal("1"), high * Decimal("0.02")):
                continue
            stack_bbox = merge_bbox(first.bbox, second.bbox)
            candidates.append(
                GdtCandidate(
                    page=first.page,
                    text=f"{a}/{b}",
                    category="limit_dimension",
                    score=92,
                    status="selected",
                    reasons=["按几何位置合并上下堆叠的极限尺寸"],
                    nominal=a,
                    upper=a,
                    lower=b,
                    bbox=stack_bbox,
                    source_text=f"{first.text} {second.text}",
                )
            )
            consumed.update((id(first), id(second)))
            leading_digits = {a[0] + b[0], b[0] + a[0]}
            for fragment in items:
                if fragment.page != first.page or not available(fragment):
                    continue
                text = normalize_ocr_text(fragment.text)
                if text in leading_digits and _is_stacked_limit_fragment(fragment.bbox, stack_bbox, vertical):
                    candidates.append(
                        rejected_candidate(fragment, text, "stacked_limit_fragment", ["跨行误读堆叠极限尺寸的首位数字"])
                    )
                    consumed.add(id(fragment))
            break
    return candidates, consumed


INLINE_STACK_RE = re.compile(
    rf"^(?P<count>\d{{1,2}}\s*[xX×]\s*)?(?P<prefix>[ΦφØ⌀R]?)\s*(?P<nominal>{NUMBER})"
    rf"\s+(?P<first>[+\-]?\s*{NUMBER})(?:\s+|\s*/\s*)(?P<second>[+\-]?\s*{NUMBER})$"
)
INLINE_LIMIT_RE = re.compile(r"^(?P<first>\d{1,4}\.\d{1,4})\s*(?:/|\s)\s*(?P<second>\d{1,4}\.\d{1,4})$")
# Main size + one explicitly signed deviation ("35.00 -0.20"): the other deviation was lost or is implicit.
INLINE_SINGLE_DEVIATION_RE = re.compile(
    rf"^(?P<count>\d{{1,2}}\s*[xX×]\s*)?(?P<prefix>[ΦφØ⌀R]?)\s*(?P<nominal>{NUMBER})\s+(?P<sign>[+\-])\s*(?P<value>{NUMBER})$"
)


def extract_inline_stacked_tolerance_candidates(
    items: list[TextBox],
    consumed_items: set[int],
) -> tuple[list[GdtCandidate], set[int]]:
    """Parse a stacked tolerance already flattened into one line: "35.36 +0.03 -0.03", "⌀16,5 +0,1 0", "16.00 15.50".

    Annotation-level readers (crop VLM re-read) return the whole stack as one text instead of one box per line,
    so the geometric stack merge never sees separate boxes.
    """
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()
    for item in items:
        if id(item) in consumed_items or item.block == "title_block":
            continue
        text = re.sub(r"\s+", " ", normalize_decimal_comma(normalize_ocr_text(item.text)))
        match = INLINE_STACK_RE.fullmatch(text)
        if match is not None:
            deviations = []
            for group in ("first", "second"):
                dev_match = STACK_DEVIATION_RE.fullmatch(match.group(group).replace(" ", ""))
                signed = _signed_deviation(dev_match) if dev_match else None
                if signed is None:
                    break
                deviations.append(signed)
            if len(deviations) == 2 and deviations[0][1] != deviations[1][1]:
                (upper_text, _), (lower_text, _) = sorted(deviations, key=lambda d: d[1], reverse=True)
                prefix = match.group("prefix").replace("φ", "Φ").replace("Ø", "Φ").replace("⌀", "Φ")
                nominal = normalize_numeric_value(match.group("nominal"))
                count_text = match.group("count") or ""
                quantity = int(re.match(r"\d+", count_text).group()) if count_text else None
                quantity_prefix = f"{quantity}×" if quantity else ""
                candidates.append(
                    GdtCandidate(
                        page=item.page,
                        text=f"{quantity_prefix}{prefix}{nominal} {upper_text}/{lower_text}",
                        category=dimension_category(prefix, with_tolerance=True),
                        score=96,
                        status="selected",
                        reasons=["单行堆叠公差（主尺寸 上偏差 下偏差）"],
                        quantity=quantity,
                        nominal=nominal,
                        upper=upper_text,
                        lower=lower_text,
                        bbox=item.bbox,
                        source_text=item.text,
                    )
                )
                consumed.add(id(item))
                continue
        single = INLINE_SINGLE_DEVIATION_RE.fullmatch(text)
        if single is not None and (
            0
            < Decimal(normalize_numeric_value(single.group("value")))
            <= max(Decimal("1"), Decimal(normalize_numeric_value(single.group("nominal"))) * Decimal("0.1"))
        ):
            prefix = single.group("prefix").replace("φ", "Φ").replace("Ø", "Φ").replace("⌀", "Φ")
            nominal = normalize_numeric_value(single.group("nominal"))
            deviation = f"{single.group('sign')}{normalize_numeric_value(single.group('value'))}"
            upper_text, lower_text = (deviation, None) if single.group("sign") == "+" else (None, deviation)
            count_text = single.group("count") or ""
            quantity = int(re.match(r"\d+", count_text).group()) if count_text else None
            quantity_prefix = f"{quantity}×" if quantity else ""
            candidates.append(
                GdtCandidate(
                    page=item.page,
                    text=f"{quantity_prefix}{prefix}{nominal} {upper_text or '?'}/{lower_text or '?'}",
                    category=dimension_category(prefix, with_tolerance=True),
                    score=74,
                    status="selected",
                    reasons=["单行公差只识别到一个偏差，另一个需人工复核"],
                    quantity=quantity,
                    nominal=nominal,
                    upper=upper_text,
                    lower=lower_text,
                    bbox=item.bbox,
                    source_text=item.text,
                )
            )
            consumed.add(id(item))
            continue
        limit = INLINE_LIMIT_RE.fullmatch(text)
        if limit is None:
            continue
        a, b = limit.group("first"), limit.group("second")
        if decimal_places(a) != decimal_places(b):
            continue
        high, low = sorted((a, b), key=Decimal, reverse=True)
        if Decimal(high) == Decimal(low) or Decimal(high) - Decimal(low) > max(Decimal("1"), Decimal(high) * Decimal("0.02")):
            continue
        candidates.append(
            GdtCandidate(
                page=item.page,
                text=f"{high}/{low}",
                category="limit_dimension",
                score=92,
                status="selected",
                reasons=["单行极限尺寸（上极限 下极限）"],
                nominal=high,
                upper=high,
                lower=low,
                bbox=item.bbox,
                source_text=item.text,
            )
        )
        consumed.add(id(item))
    return candidates, consumed



def normalize_positive_deviation_ocr(value: str) -> str:
    normalized = value.replace(",", ".")
    if "." not in normalized and normalized.startswith("0"):
        normalized = f"0.{normalized[1:]}"
    return normalize_numeric_value(normalized)


def is_vertical_same_sign_stacked_neighbor(main_bbox: list[float], deviation_bbox: list[float]) -> bool:
    main_width = max(1.0, main_bbox[2] - main_bbox[0])
    deviation_height = max(1.0, deviation_bbox[3] - deviation_bbox[1])
    horizontal_gap = max(0.0, max(main_bbox[0], deviation_bbox[0]) - min(main_bbox[2], deviation_bbox[2]))
    vertical_overlap = max(0.0, min(main_bbox[3], deviation_bbox[3]) - max(main_bbox[1], deviation_bbox[1]))
    top_delta = abs(main_bbox[1] - deviation_bbox[1])
    return (
        horizontal_gap <= max(12.0, main_width * 0.4)
        and vertical_overlap >= deviation_height * 0.7
        and top_delta <= max(16.0, deviation_height * 0.35)
    )


def is_vertical_bbox(bbox: list[float]) -> bool:
    width = max(1.0, bbox[2] - bbox[0])
    height = max(1.0, bbox[3] - bbox[1])
    return height >= width * 1.25


def is_vertical_stacked_neighbor(main_bbox: list[float], deviation_bbox: list[float]) -> bool:
    main_width = max(1.0, main_bbox[2] - main_bbox[0])
    deviation_height = max(1.0, deviation_bbox[3] - deviation_bbox[1])
    horizontal_gap = max(0.0, max(main_bbox[0], deviation_bbox[0]) - min(main_bbox[2], deviation_bbox[2]))
    vertical_overlap = max(0.0, min(main_bbox[3], deviation_bbox[3]) - max(main_bbox[1], deviation_bbox[1]))
    top_delta = abs(main_bbox[1] - deviation_bbox[1])
    return (
        horizontal_gap <= max(12.0, main_width * 0.4)
        and vertical_overlap >= deviation_height * 0.7
        and top_delta <= max(12.0, deviation_height * 0.2)
    )


def extract_plain_precision_candidates(
    items: list[TextBox],
    skipped_item_ids: set[int] | None = None,
) -> list[GdtCandidate]:
    candidates: list[GdtCandidate] = []
    for item in items:
        if id(item) in (skipped_item_ids or set()):
            continue
        text = normalize_ocr_text(item.text)
        if not text or not item.bbox:
            continue
        if item.block == "title_block" or should_skip_gdt_text(text) or is_coordinate_noise(text):
            if PLAIN_PRECISION_DIM_RE.search(text):
                candidates.append(rejected_candidate(item, text, "plain_precision_context_rejected", ["标题栏/坐标/说明区域过滤"]))
            continue
        if item.confidence is not None and item.confidence < 0.7:
            if PLAIN_PRECISION_DIM_RE.search(text):
                candidates.append(rejected_candidate(item, text, "low_confidence", ["OCR 置信度低于 0.70"]))
            continue
        if has_left_detached_diameter_prefix(item, items):
            continue

        matches = list(PLAIN_PRECISION_DIM_RE.finditer(text))
        if not matches:
            continue
        if not is_plain_precision_dimension_context(text, matches):
            candidates.append(rejected_candidate(item, text, "plain_precision_context_rejected", ["普通三位小数，但上下文不像尺寸"]))
            continue

        for match in matches:
            value = normalize_numeric_value(match.group("text"))
            category = infer_plain_precision_category(item, items)
            candidates.append(
                GdtCandidate(
                    page=item.page,
                    text=value,
                    category=category,
                    score=78 if category == "linear" else 84,
                    status="selected",
                    reasons=["匹配三位小数尺寸" + ("，下方邻近形位框，归类为直径尺寸" if category == "diameter" else "")],
                    nominal=value,
                    bbox=display_bbox_for_candidate(value, category, item.bbox),
                    source_text=item.text,
                )
            )
    return candidates


def extract_inline_thru_hole_candidates(items: list[TextBox]) -> tuple[list[GdtCandidate], set[int]]:
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()
    for item in items:
        text = clean_gdt_text(item.text)
        match = INLINE_THRU_HOLE_RE.fullmatch(text)
        if match is None or len(item.bbox) != 4:
            continue
        count = int(match.group("count")) if match.group("count") else None
        nominal = normalize_numeric_value(match.group("nominal"))
        note = clean_gdt_text(match.group("note")).upper()
        quantity = f"{count}×" if count is not None else ""
        candidates.append(
            GdtCandidate(
                page=item.page,
                text=f"{quantity}⌀{nominal} {note}",
                category="hole",
                annotation_type="hole",
                quantity=count,
                score=97,
                status="selected",
                reasons=["根据数值后的 THRU 说明恢复漏识别的直径符号并归类为通孔特征"],
                nominal=nominal,
                unit="mm",
                properties={
                    "hole_type": "plain",
                    "hole_depth_type": "thru",
                    "hole_note": note,
                },
                bbox=item.bbox,
                source_text=item.text,
            )
        )
        consumed.add(id(item))
    return candidates, consumed


def extract_chamfer_callout_candidates(
    items: list[TextBox],
    skipped_item_ids: set[int] | None = None,
) -> tuple[list[GdtCandidate], set[int]]:
    """Extract chamfer callouts such as 'C0.8', '4X C0.8', '10×C0,5', '4× C 1'."""
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()
    skipped = skipped_item_ids or set()
    for item in items:
        if id(item) in skipped or item.block == "title_block" or len(item.bbox) != 4:
            continue
        if item.confidence is not None and item.confidence < 0.6:
            continue
        text = normalize_ocr_text(item.text)
        match = CHAMFER_CALLOUT_RE.fullmatch(text)
        if match is None:
            continue
        count = int(match.group("count")) if match.group("count") else None
        value = normalize_numeric_value(match.group("value"))
        prefix = f"{count}×" if count is not None else ""
        candidates.append(
            GdtCandidate(
                page=item.page,
                text=f"{prefix}C{value}",
                category="chamfer",
                annotation_type="chamfer",
                quantity=count,
                score=88,
                status="selected",
                reasons=["匹配倒角尺寸标注"],
                nominal=value,
                bbox=item.bbox,
                source_text=item.text,
            )
        )
        consumed.add(id(item))
    return candidates, consumed


def extract_height_callout_candidates(
    items: list[TextBox],
    skipped_item_ids: set[int] | None = None,
) -> tuple[list[GdtCandidate], set[int]]:
    """Extract standalone height/depth callouts like 'H 5', 'H 6.03', 'H6', 'H30' without hijacking ISO fit grades (H7-H12)."""
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()
    skipped = skipped_item_ids or set()
    for item in items:
        if id(item) in skipped or item.block == "title_block" or len(item.bbox) != 4:
            continue
        if item.confidence is not None and item.confidence < 0.6:
            continue
        text = normalize_ocr_text(item.text)
        match = HEIGHT_CALLOUT_RE.fullmatch(text)
        if match is None:
            continue
        raw_val = match.group("spaced") or match.group("tight")
        value = normalize_numeric_value(raw_val)
        candidates.append(
            GdtCandidate(
                page=item.page,
                text=f"H {value}",
                category="linear",
                annotation_type="linear",
                score=86,
                status="selected",
                reasons=["匹配高度/槽深尺寸标注"],
                nominal=value,
                bbox=item.bbox,
                source_text=item.text,
            )
        )
        consumed.add(id(item))
    return candidates, consumed


def extract_hole_pattern_callout_candidates(
    items: list[TextBox],
    skipped_item_ids: set[int] | None = None,
) -> tuple[list[GdtCandidate], set[int]]:
    """Extract multi-token hole/bolt-circle/depth callouts such as '4X ⌀5 THRU EQ SP ON ⌀60 B.C.'."""
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()
    skipped = skipped_item_ids or set()
    for item in items:
        if id(item) in skipped or item.block == "title_block" or len(item.bbox) != 4:
            continue
        if item.confidence is not None and item.confidence < 0.55:
            continue
        text = clean_gdt_text(normalize_ocr_text(item.text))
        if not text or len(text) > 80:
            continue
        upper = text.upper()
        if any(hint in upper for hint in HOLE_PATTERN_SKIP_HINTS):
            continue
        match = HOLE_PATTERN_CALLOUT_RE.fullmatch(text) or COMPOUND_COUNTERBORE_RE.fullmatch(text)
        if match is None:
            continue
        count = int(match.group("count")) if match.group("count") else None
        nominal = normalize_numeric_value(match.group("nominal"))
        display_text = re.sub(
            r"^((?:\d{1,2}\s*[xX×]\s*)?)[Qq]\s*(?=\d)",
            r"\1⌀",
            text,
            count=1,
        )
        candidates.append(
            GdtCandidate(
                page=item.page,
                text=display_text,
                category="hole",
                annotation_type="hole",
                quantity=count,
                score=92,
                status="selected",
                reasons=["匹配多孔/节圆/孔深工程标注"],
                nominal=nominal,
                bbox=item.bbox,
                source_text=item.text,
            )
        )
        consumed.add(id(item))
    return candidates, consumed


def extract_eskd_reference_and_thickness_candidates(
    items: list[TextBox],
    skipped_item_ids: set[int] | None = None,
) -> tuple[list[GdtCandidate], set[int]]:
    """Extract reference-asterisk dimensions ('71*', '54*') and sheet-thickness callouts ('s3', 's4')."""
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()
    skipped = skipped_item_ids or set()
    for item in items:
        if id(item) in skipped or item.block == "title_block" or len(item.bbox) != 4:
            continue
        if item.confidence is not None and item.confidence < 0.65:
            continue
        text = normalize_ocr_text(item.text)
        ref_match = REFERENCE_ASTERISK_RE.fullmatch(text)
        if ref_match is not None:
            val = normalize_numeric_value(ref_match.group("value"))
            diam = ref_match.group("diameter") or ""
            cat = "diameter" if diam in {"Φ", "φ", "Ø", "⌀"} else ("radius" if diam.upper() == "R" else "linear")
            prefix = "⌀" if cat == "diameter" else ("R" if cat == "radius" else "")
            candidates.append(
                GdtCandidate(
                    page=item.page,
                    text=f"{prefix}{val}*",
                    category=cat,
                    annotation_type=cat,
                    score=86,
                    status="selected",
                    reasons=["匹配星号参考尺寸标注"],
                    nominal=val,
                    bbox=item.bbox,
                    source_text=item.text,
                )
            )
            consumed.add(id(item))
            continue
        thick_match = SHEET_THICKNESS_RE.fullmatch(text)
        if thick_match is not None:
            val = normalize_numeric_value(thick_match.group("value"))
            try:
                fval = float(val)
            except ValueError:
                continue
            if 0.1 <= fval <= 50.0:
                candidates.append(
                    GdtCandidate(
                        page=item.page,
                        text=f"s{val}",
                        category="linear",
                        annotation_type="linear",
                        score=84,
                        status="selected",
                        reasons=["匹配板厚 s 尺寸标注"],
                        nominal=val,
                        bbox=item.bbox,
                        source_text=item.text,
                    )
                )
                consumed.add(id(item))
    return candidates, consumed



def extract_stacked_limit_hole_candidates(items: list[TextBox]) -> tuple[list[GdtCandidate], set[int]]:
    candidates: list[GdtCandidate] = []
    consumed: set[int] = set()
    for note in items:
        note_text = clean_gdt_text(note.text).upper()
        if "THRU" not in note_text or len(note.bbox) != 4 or id(note) in consumed:
            continue
        values = [
            item
            for item in items
            if item.page == note.page
            and len(item.bbox) == 4
            and PLAIN_PRECISION_DIM_RE.fullmatch(normalize_ocr_text(item.text)) is not None
            and item.bbox[2] <= note.bbox[0] + 5
            and 0 <= note.bbox[0] - item.bbox[2] <= 90
        ]
        for upper_item in sorted(values, key=lambda item: item.bbox[1]):
            lower_options = [
                item
                for item in values
                if item is not upper_item
                and -2 <= item.bbox[1] - upper_item.bbox[3] <= 12
                and abs(bbox_center_x(item.bbox) - bbox_center_x(upper_item.bbox)) <= 10
            ]
            if not lower_options:
                continue
            lower_item = min(lower_options, key=lambda item: item.bbox[1])
            if not vertically_overlaps_group(note.bbox, upper_item.bbox, lower_item.bbox):
                continue
            upper_value = Decimal(normalize_numeric_value(upper_item.text))
            lower_value = Decimal(normalize_numeric_value(lower_item.text))
            if upper_value <= lower_value:
                continue
            value_left = min(upper_item.bbox[0], lower_item.bbox[0])
            prefixes: list[tuple[float, TextBox, re.Match[str]]] = []
            for prefix_item in items:
                if prefix_item.page != note.page or len(prefix_item.bbox) != 4 or id(prefix_item) in consumed:
                    continue
                prefix_match = COUNTED_HOLE_PREFIX_RE.fullmatch(clean_gdt_text(prefix_item.text))
                if prefix_match is None or prefix_item.bbox[2] > value_left + 2:
                    continue
                distance = value_left - prefix_item.bbox[2]
                if distance > 45 or not vertically_overlaps_group(prefix_item.bbox, upper_item.bbox, lower_item.bbox):
                    continue
                prefixes.append((distance, prefix_item, prefix_match))
            if not prefixes:
                continue
            _, prefix_item, prefix_match = min(prefixes, key=lambda entry: entry[0])
            diameter_item: TextBox | None = None
            if not prefix_match.group("diameter"):
                diameter_options = [
                    item
                    for item in items
                    if item.page == note.page
                    and len(item.bbox) == 4
                    and DETACHED_DIAMETER_ALIAS_RE.fullmatch(clean_gdt_text(item.text)) is not None
                    and prefix_item.bbox[2] - 2 <= item.bbox[0]
                    and item.bbox[2] <= value_left + 2
                    and is_same_text_line(prefix_item.bbox, item.bbox)
                ]
                if not diameter_options:
                    continue
                diameter_item = min(diameter_options, key=lambda item: value_left - item.bbox[2])

            decimals = max(decimal_places(upper_item.text), decimal_places(lower_item.text))
            midpoint = (upper_value + lower_value) / Decimal(2)
            midpoint_places = decimals if decimal_places(str(midpoint)) <= decimals else decimals + 1
            upper_deviation = upper_value - midpoint
            lower_deviation = lower_value - midpoint
            source_items = [prefix_item, upper_item, lower_item, note]
            if diameter_item is not None:
                source_items.append(diameter_item)
            bbox = source_items[0].bbox
            for source_item in source_items[1:]:
                bbox = merge_bbox(bbox, source_item.bbox)
            count = int(prefix_match.group("count"))
            display_text = f"{count}×⌀{normalize_numeric_value(upper_item.text)}/{normalize_numeric_value(lower_item.text)} {note_text}"
            candidates.append(
                GdtCandidate(
                    page=note.page,
                    text=display_text,
                    category="hole",
                    annotation_type="hole",
                    quantity=count,
                    score=98,
                    status="selected",
                    reasons=["合并数量、直径符号、上下极限尺寸及 THRU 说明为通孔特征"],
                    nominal=fixed_decimal(midpoint, midpoint_places),
                    upper=fixed_decimal(upper_deviation, midpoint_places),
                    lower=fixed_decimal(lower_deviation, midpoint_places),
                    unit="mm",
                    properties={
                        "hole_type": "plain",
                        "hole_depth_type": "thru",
                        "limit_upper": normalize_numeric_value(upper_item.text),
                        "limit_lower": normalize_numeric_value(lower_item.text),
                        "hole_note": note_text,
                    },
                    bbox=bbox,
                    source_text=" ".join(item.text for item in source_items),
                )
            )
            consumed.update(id(item) for item in source_items)
            break
    return candidates, consumed


def vertically_overlaps_group(prefix_bbox: list[float], upper_bbox: list[float], lower_bbox: list[float]) -> bool:
    group_top = min(upper_bbox[1], lower_bbox[1])
    group_bottom = max(upper_bbox[3], lower_bbox[3])
    return prefix_bbox[3] >= group_top - 4 and prefix_bbox[1] <= group_bottom + 4


def decimal_places(value: str) -> int:
    normalized = normalize_numeric_value(value)
    return len(normalized.split(".", 1)[1]) if "." in normalized else 0


def fixed_decimal(value: Decimal, places: int) -> str:
    return f"{value:.{places}f}"


def extract_detached_diameter_candidates(
    items: list[TextBox],
    skipped_item_ids: set[int] | None = None,
) -> list[GdtCandidate]:
    candidates: list[GdtCandidate] = []
    for item in items:
        if id(item) in (skipped_item_ids or set()):
            continue
        prefix_text = normalize_ocr_text(item.text)
        prefix_match = DETACHED_DIAMETER_PREFIX_RE.fullmatch(prefix_text)
        if not prefix_match or not item.bbox:
            continue

        value_item = find_nearest_numeric_item(item, items)
        if value_item is None:
            candidates.append(rejected_candidate(item, prefix_text, "missing_detached_diameter_value", ["找到直径前缀，但右侧没有相邻数值"]))
            continue

        value_match = PLAIN_NUMBER_RE.fullmatch(normalize_ocr_text(value_item.text))
        if value_match is None:
            continue

        nominal = normalize_numeric_value(value_match.group("value"))
        text = f"{clean_gdt_text(prefix_match.group('text'))}{nominal}"
        candidates.append(
            GdtCandidate(
                page=item.page,
                text=text,
                category="diameter",
                score=93,
                status="selected",
                reasons=["直径符号与右侧数值分离，已合并"],
                nominal=nominal,
                quantity=int(prefix_match.group("count")) if prefix_match.groupdict().get("count") else None,
                unit=value_match.groupdict().get("unit") or None,
                bbox=display_bbox_for_candidate(text, "diameter", merge_bbox(item.bbox, value_item.bbox)),
                source_text=f"{item.text} {value_item.text}",
            )
        )
    return candidates


def find_nearest_numeric_item(prefix_item: TextBox, items: list[TextBox]) -> TextBox | None:
    candidates: list[tuple[float, TextBox]] = []
    for item in items:
        if item is prefix_item or item.page != prefix_item.page or not item.bbox:
            continue
        if PLAIN_NUMBER_RE.fullmatch(normalize_ocr_text(item.text)) is None:
            continue
        if item.bbox[0] < prefix_item.bbox[2] - 2:
            continue
        if not is_same_text_line(prefix_item.bbox, item.bbox):
            continue
        distance = item.bbox[0] - prefix_item.bbox[2]
        if distance <= 80:
            candidates.append((distance, item))
    if not candidates:
        return None
    return sorted(candidates, key=lambda candidate: candidate[0])[0][1]


def has_left_detached_diameter_prefix(number_item: TextBox, items: list[TextBox]) -> bool:
    for item in items:
        if item is number_item or item.page != number_item.page or not item.bbox:
            continue
        if DETACHED_DIAMETER_PREFIX_RE.fullmatch(normalize_ocr_text(item.text)) is None:
            continue
        if item.bbox[2] > number_item.bbox[0] + 2:
            continue
        if is_same_text_line(item.bbox, number_item.bbox) and number_item.bbox[0] - item.bbox[2] <= 80:
            return True
    return False


def is_plain_precision_dimension_context(text: str, matches: list[re.Match[str]]) -> bool:
    upper = text.upper()
    if any(token in upper for token in ("AREA", "VOLUME", "DENSITY", "MATERIAL", "SCALE", "SHEET", "REV", "DWG")):
        return False
    if re.search(r"[A-Za-z]{3,}", text):
        return False
    if len(matches) >= 2:
        return True
    stripped = text.strip()
    match_text = matches[0].group("text")
    return stripped in {match_text, f"{match_text}-"} or stripped.replace(",", ".") == match_text.replace(",", ".")


def infer_plain_precision_category(item: TextBox, items: list[TextBox]) -> str:
    if has_nearby_geometric_frame(item, items):
        return "diameter"
    return "linear"


def has_nearby_geometric_frame(number_item: TextBox, items: list[TextBox]) -> bool:
    number_center_x = bbox_center_x(number_item.bbox)
    for item in items:
        if item is number_item or item.page != number_item.page or not item.bbox:
            continue
        text = normalize_ocr_text(item.text)
        if should_skip_gdt_text(text) or is_coordinate_noise(text):
            continue
        if item.bbox[1] < number_item.bbox[3] - 4:
            continue
        if item.bbox[1] - number_item.bbox[3] > 45:
            continue
        if abs(bbox_center_x(item.bbox) - number_center_x) > 45:
            continue
        if GD_T_FRAME_COMPACT_RE.search(text) or GEOMETRIC_DATUM_RE.search(text):
            return True
    return False


def is_same_text_line(left_bbox: list[float], right_bbox: list[float]) -> bool:
    left_center = (left_bbox[1] + left_bbox[3]) / 2
    right_center = (right_bbox[1] + right_bbox[3]) / 2
    return abs(left_center - right_center) <= max(8, (left_bbox[3] - left_bbox[1]) * 1.2)


def merge_bbox(first: list[float], second: list[float]) -> list[float]:
    return [
        min(first[0], second[0]),
        min(first[1], second[1]),
        max(first[2], second[2]),
        max(first[3], second[3]),
    ]


def build_compact_geometric_candidate(
    item: TextBox,
    matched_text: str,
    groups: dict[str, str],
    segmentation_regions_by_page: dict[int, list[SegmentationRegion]] | None,
) -> GdtCandidate:
    nominal = normalize_geometric_nominal(groups.get("nominal", ""))
    datums = normalize_datum_letters(groups.get("datums", ""))
    datum_tokens = normalize_datum_tokens(groups.get("datums", ""))
    modifier = normalize_gdt_modifier(groups)
    diameter_zone = bool(groups.get("diameter_zone"))
    symbol_token = groups.get("symbol", "") or groups.get("separator", "")
    symbol_definition = find_gdt_symbol(symbol_token)
    control_cell = find_adjacent_gdt_control_cell(
        item,
        (segmentation_regions_by_page or {}).get(item.page, []),
    )
    mmc_confusion = (
        symbol_definition is None
        and not modifier
        and nominal in {"1", "10"}
        and datums == "ABC"
        and control_cell is not None
    )
    if mmc_confusion:
        nominal = "1"
        modifier = "Ⓜ"
    wide_single_datum_position = has_wide_single_datum_position_frame(
        item,
        matched_text,
        nominal,
        datums,
        modifier,
        control_cell,
    )
    if wide_single_datum_position:
        modifier = "Ⓜ"
    inferred_position = (
        symbol_definition is None
        and modifier == "Ⓜ"
        and (len(datums) >= 2 or wide_single_datum_position)
        and control_cell is not None
    )
    diamond_position_alias = symbol_token == "◆" and symbol_definition is not None and symbol_definition.key == "position"

    if inferred_position or diamond_position_alias:
        bbox = merge_bbox(item.bbox, control_cell.bbox) if inferred_position and control_cell is not None else item.bbox
        datum_cells = "|".join(datum_tokens)
        diameter_zone_text = "⌀" if wide_single_datum_position else ""
        return GdtCandidate(
            page=item.page,
            text=f"⌖|{diameter_zone_text}{nominal}{modifier}|{datum_cells}|",
            category="position",
            annotation_type="geometric_tolerance",
            score=97,
            status="selected",
            reasons=[
                "根据左侧位置度符号格、单基准控制框宽度恢复漏识别的直径公差带和最大实体符号"
                if wide_single_datum_position
                else "根据左侧形位公差符号格及 A/B/C 基准链恢复漏识别的最大实体位置度"
                if mmc_confusion
                else "根据左侧形位公差符号格及最大实体基准链补全位置度"
                if inferred_position
                else "位置度菱形 OCR 别名已标准化"
            ],
            nominal=nominal,
            gdt_symbol="⌖",
            datums=" ".join(datum_tokens),
            modifier=modifier or None,
            properties={"gdt_diameter_zone": True} if diameter_zone_text else {},
            bbox=display_bbox_for_candidate(matched_text, "position", bbox),
            source_text=item.text,
        )

    category = symbol_definition.key if symbol_definition is not None and symbol_definition.kind == "control" else "geometric_tolerance"
    candidate = build_gdt_candidate(
        item,
        matched_text,
        category,
        96,
        ["匹配紧凑形位公差框"],
        nominal,
        None,
        None,
        None,
    )
    if symbol_definition is not None and symbol_definition.kind == "control":
        candidate.annotation_type = "geometric_tolerance"
        candidate.gdt_symbol = symbol_definition.symbols[0] if symbol_definition.symbols else symbol_token
        candidate.datums = " ".join(datum_tokens) or None
        candidate.modifier = modifier or None
        if diameter_zone:
            candidate.properties["gdt_diameter_zone"] = True
    return candidate


def has_wide_single_datum_position_frame(
    item: TextBox,
    matched_text: str,
    nominal: str,
    datums: str,
    modifier: str,
    control_cell: SegmentationRegion | None,
) -> bool:
    if control_cell is None or modifier or len(datums) != 1 or len(item.bbox) != 4:
        return False
    if clean_gdt_text(matched_text).upper() != f"{nominal}{datums}".upper():
        return False
    width = max(0.0, item.bbox[2] - item.bbox[0])
    height = max(1.0, item.bbox[3] - item.bbox[1])
    compact_length = max(1, len(clean_gdt_text(matched_text)))
    return width / height >= 5.0 and width / compact_length >= height * 1.25


def normalize_gdt_modifier(groups: dict[str, str]) -> str:
    modifier = groups.get("modifier", "").upper()
    modifier_symbols = {"M": "Ⓜ", "L": "Ⓛ", "P": "Ⓟ", "T": "Ⓣ"}
    if modifier in modifier_symbols:
        return modifier_symbols[modifier]
    for token in (groups.get("symbol", ""), groups.get("separator", "")):
        definition = find_gdt_symbol(token)
        if definition is not None and definition.kind == "modifier" and definition.symbols:
            return definition.symbols[0]
    return ""


def find_adjacent_gdt_control_cell(
    item: TextBox,
    regions: list[SegmentationRegion],
) -> SegmentationRegion | None:
    if len(item.bbox) != 4:
        return None
    item_height = max(1.0, item.bbox[3] - item.bbox[1])
    item_center_x = bbox_center_x(item.bbox)
    candidates: list[tuple[float, SegmentationRegion]] = []
    for region in regions:
        if region.kind != "dimension_box" or len(region.bbox) != 4:
            continue
        region_width = max(1.0, region.bbox[2] - region.bbox[0])
        region_height = max(1.0, region.bbox[3] - region.bbox[1])
        if not 0.45 <= region_width / region_height <= 2.0:
            continue
        vertical_overlap = max(0.0, min(item.bbox[3], region.bbox[3]) - max(item.bbox[1], region.bbox[1]))
        if vertical_overlap / min(item_height, region_height) < 0.55:
            continue
        if bbox_center_x(region.bbox) >= item_center_x:
            continue
        horizontal_gap = max(0.0, item.bbox[0] - region.bbox[2])
        if horizontal_gap > max(8.0, item_height * 0.6):
            continue
        if region.bbox[0] > item.bbox[0] + item_height * 0.25:
            continue
        candidates.append((abs(region.bbox[2] - item.bbox[0]), region))
    return min(candidates, key=lambda entry: entry[0])[1] if candidates else None


def build_gdt_hit(
    item: TextBox,
    text: str,
    category: str,
    nominal: str | None,
    upper: str | None,
    lower: str | None,
    unit: str | None,
) -> GdtDimensionHit:
    return GdtDimensionHit(
        bubble_number=0,
        page=item.page,
        text=clean_gdt_text(text),
        category=category,
        nominal=nominal,
        upper=upper,
        lower=lower,
        unit=unit or None,
        bbox=display_bbox_for_candidate(text, category, item.bbox),
        source_text=item.text,
    )


def build_gdt_candidate(
    item: TextBox,
    text: str,
    category: str,
    score: int,
    reasons: list[str],
    nominal: str | None,
    upper: str | None,
    lower: str | None,
    unit: str | None,
    quantity: int | None = None,
) -> GdtCandidate:
    return GdtCandidate(
        page=item.page,
        text=clean_gdt_text(text),
        category=category,
        score=score,
        status="selected" if score >= 70 else "rejected",
        reasons=reasons,
        quantity=quantity,
        nominal=nominal,
        upper=upper,
        lower=lower,
        unit=unit or None,
        bbox=display_bbox_for_candidate(text, category, item.bbox),
        source_text=item.text,
    )


def rejected_candidate(item: TextBox, text: str, category: str, reasons: list[str]) -> GdtCandidate:
    return GdtCandidate(
        page=item.page,
        text=clean_gdt_text(text),
        category=category,
        score=0,
        status="rejected",
        reasons=reasons,
        bbox=item.bbox,
        source_text=item.text,
    )


def display_bbox_for_candidate(text: str, category: str, bbox: list[float]) -> list[float]:
    return bbox


def candidate_to_hit(candidate: GdtCandidate) -> GdtDimensionHit:
    return GdtDimensionHit(
        bubble_number=0,
        page=candidate.page,
        text=candidate.text,
        category=candidate.category,
        annotation_type=candidate.annotation_type,
        quantity=candidate.quantity,
        nominal=candidate.nominal,
        upper=candidate.upper,
        lower=candidate.lower,
        unit=candidate.unit,
        gdt_symbol=candidate.gdt_symbol,
        datums=candidate.datums,
        modifier=candidate.modifier,
        angle=candidate.angle,
        properties=candidate.properties,
        bbox=candidate.bbox,
        source_text=candidate.source_text,
    )


def dimension_reason_label(category: str) -> str:
    labels = {
        "diameter": "直径尺寸",
        "radius": "半径尺寸",
        "angle": "角度尺寸",
    }
    return labels.get(category, category)


DECIMAL_COMMA_RE = re.compile(r"(?<=\d),(?=\d)")


def normalize_ocr_text(text: str) -> str:
    # "∅" (U+2205 empty set) is what VLMs and some CAD fonts emit for the diameter sign.
    return text.replace("＋", "+").replace("－", "-").replace("−", "-").replace("±", "±").replace("∅", "⌀").strip()


REF_SUFFIX_ALIAS_RE = re.compile(r"^\s*(?P<lead>[Il|])?(?P<value>\d+(?:[.,]\d+)?)\s*\(?REF\)?\.?\s*$", re.IGNORECASE)
PERCENT_AS_DEGREE_RE = re.compile(r"^\s*(?P<value>\d{1,3}(?:[.,]\d+)?)\s*%\s*$")
# OCR reads a leading ⌀ as 0 / O / Q: "042", "021,5±0,1", "2x04.80", "Q15". A real number never
# starts with "0" followed by a non-zero digit, so the 0 can only be a misread diameter symbol.
# Only plain sizes (optionally with ±) are repaired: "050A" is a compact GD&T frame (0.050, datum A),
# "038H12" / "018.31+0.035" already have dedicated fit / stacked-deviation handlers.
LEADING_DIAMETER_MISREAD_RE = re.compile(
    r"^(?P<count>\d{1,2}\s*[xX×]\s*)?(?:0(?=[1-9])|[Oo](?=\d)|Q\s*(?=\d))(?=\d+(?:[.,]\d+)?\s*(?:$|±))"
)
OCR_ARROW_EDGE_RE = re.compile(r"^[←→↑↓↔↕⇐⇒⇑⇓\s]+|[←→↑↓↔↕⇐⇒⇑⇓\s]+$")
TRAILING_DIM_LINE_DASH_RE = re.compile(r"(?<=\d)\s*[-—–一]+$")
LEADING_DIM_LINE_DASH_RE = re.compile(
    r"^(?:[—–一]+\s*(?=\d|(?:\d{1,2}\s*[xX×]\s*)?[ΦφØ⌀QqRrCc]\s*\d)|"
    r"[-—–一]+\s*(?=(?:\d{1,2}\s*[xX×]\s*)?[ΦφØ⌀QqRr]\s*\d|"
    r"\d{1,2}\s*[xX×]\s*(?:[Cc]\s*)?\d|"
    r"\d{1,4}(?:[.,]\d+)?\s*THRU))",
    re.IGNORECASE,
)


def normalize_ocr_symbol_aliases(text: str) -> str:
    """Repair common single-token OCR misreads of engineering symbols before rule extraction."""
    cleaned = OCR_ARROW_EDGE_RE.sub("", text)
    cleaned = TRAILING_DIM_LINE_DASH_RE.sub("", cleaned)
    cleaned = LEADING_DIM_LINE_DASH_RE.sub("", cleaned)
    ref_match = REF_SUFFIX_ALIAS_RE.fullmatch(cleaned)
    if ref_match is not None:
        value = ("1" if ref_match.group("lead") else "") + ref_match.group("value")
        return f"({value})"
    percent_match = PERCENT_AS_DEGREE_RE.fullmatch(cleaned)
    if percent_match is not None:
        return f"{percent_match.group('value')}°"
    return LEADING_DIAMETER_MISREAD_RE.sub(lambda m: f"{m.group('count') or ''}Φ", cleaned, count=1)


def normalize_decimal_comma(text: str) -> str:
    """European drawings use a decimal comma (R10,00 / 45,0° / ⌀21,5±0,1); the regexes expect a dot."""
    return DECIMAL_COMMA_RE.sub(".", text)


def normalize_parallelism_ocr_alias(text: str) -> str:
    if re.fullmatch(rf"[/／]\s*{NUMBER}\s*[A-E]{{1,3}}", text, re.IGNORECASE):
        return f"∥{text.lstrip('/／').lstrip()}"
    return text


def normalize_leading_diameter_alias(text: str) -> str:
    return re.sub(
        rf"^[OQ]\s+(?={NUMBER}(?:\s*[±]|\s+0(?:\.0+)?\s*[-−]))",
        "Φ",
        text,
        count=1,
        flags=re.IGNORECASE,
    )


def recover_stacked_parallelism_ocr(text: str, item: TextBox, items: list[TextBox]) -> str:
    compact = re.sub(r"\s+", "", text)
    lower_match = re.fullmatch(rf"(?P<nominal>{NUMBER})(?P<datums>[A-E]{{1,3}})", compact, re.IGNORECASE)
    if lower_match is None or not is_subunit_geometric_value(lower_match.group("nominal")) or len(item.bbox) != 4:
        return text

    lower_center_x = bbox_center_x(item.bbox)
    for upper_item in items:
        if upper_item is item or upper_item.page != item.page or len(upper_item.bbox) != 4:
            continue
        upper_text = normalize_ocr_text(upper_item.text).lstrip("⏥")
        upper_match = PLAIN_NUMBER_RE.fullmatch(upper_text)
        if upper_match is None or not is_subunit_geometric_value(upper_match.group("value")):
            continue
        vertical_gap = item.bbox[1] - upper_item.bbox[3]
        if not 0 <= vertical_gap <= 8:
            continue
        if abs(bbox_center_x(upper_item.bbox) - lower_center_x) > 8:
            continue
        return f"∥{text}"
    return text


def is_subunit_geometric_value(text: str) -> bool:
    try:
        return 0 < float(normalize_geometric_nominal(text)) < 1
    except ValueError:
        return False


def clean_gdt_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_leading_decimal(text: str) -> str:
    return f"0{text}" if text.startswith(".") else text


def normalize_numeric_value(text: str) -> str:
    return normalize_leading_decimal(text.replace(",", "."))


def normalize_geometric_nominal(text: str) -> str:
    normalized = normalize_numeric_value(text)
    if "." not in normalized and normalized.isdigit() and len(normalized) == 3:
        return f"0.{normalized}"
    return normalized


def normalize_compact_position_ocr(
    text: str,
    item: TextBox,
    regions: list[SegmentationRegion],
) -> str:
    if re.fullmatch(r"[1IL][O0]ABC", text.upper()) and find_adjacent_gdt_control_cell(item, regions) is not None:
        return "10ABC"
    return text


def dimension_category(prefix: str, with_tolerance: bool = False) -> str:
    normalized = prefix.upper().replace("φ", "Φ")
    if normalized in {"Φ", "Ø", "⌀"}:
        return "diameter_tolerance" if with_tolerance else "diameter"
    if normalized == "R":
        return "radius_tolerance" if with_tolerance else "radius"
    return "linear_tolerance" if with_tolerance else "linear"


def has_likely_omitted_diameter_prefix(item: TextBox, source_text: str, matched_text: str) -> bool:
    if len(item.bbox) != 4 or clean_gdt_text(source_text) != clean_gdt_text(matched_text):
        return False
    compact = re.sub(r"\s+", "", matched_text)
    if not re.fullmatch(rf"{NUMBER}±{NUMBER}", compact):
        return False
    width = max(0.0, item.bbox[2] - item.bbox[0])
    height = max(1.0, item.bbox[3] - item.bbox[1])
    aspect_ratio = width / height
    average_glyph_width = width / max(1, len(compact))
    return 3.15 <= aspect_ratio <= 4.2 and average_glyph_width >= height * 0.64


def parse_plus_minus(text: str | None) -> str | None:
    if not text:
        return None
    match = re.search(NUMBER, text)
    return match.group(0) if match else None


def is_likely_counted_angle(groups: dict[str, str | None]) -> bool:
    return (
        not groups.get("prefix")
        and not groups.get("unit")
        and normalize_numeric_value(groups.get("nominal") or "") in STANDARD_COUNTED_ANGLE_VALUES
    )


def build_counted_angle_candidate(item: TextBox, groups: dict[str, str | None]) -> GdtCandidate:
    count = int(groups["count"] or 0)
    nominal = groups["nominal"] or ""
    upper = groups.get("upper")
    text = f"{count}×{nominal}°" + (f"±{upper}°" if upper else "")
    return build_gdt_candidate(
        item,
        text,
        "angle_tolerance" if upper else "angle",
        95 if upper else 90,
        ["匹配数量角度尺寸" + ("，包含公差" if upper else "")],
        nominal,
        upper,
        f"-{upper}" if upper else None,
        "deg",
        count,
    )


def spans_overlap(first: tuple[int, int], second: tuple[int, int]) -> bool:
    return first[0] < second[1] and second[0] < first[1]


def should_skip_gdt_text(text: str) -> bool:
    upper = text.upper()
    if any(hint in upper for hint in NON_GDT_TEXT_HINTS):
        return True
    return False


def is_geometric_frame_candidate(full_text: str, matched_text: str, groups: dict[str, str]) -> bool:
    datums = normalize_datum_letters(groups.get("datums", ""))
    nominal = groups.get("nominal", "")
    symbol = groups.get("symbol", "")
    separator = groups.get("separator", "")
    modifier = groups.get("modifier", "")
    upper = full_text.upper()

    if is_coordinate_noise(full_text):
        return False
    if len(datums) > 4:
        return False
    if len(datums) == 0 and not (symbol or separator):
        return False
    if datums.upper() in NON_DATUM_WORDS:
        return False
    if len(datums) == 1 and datums.upper() not in {"A", "B", "C", "D", "E"}:
        return False
    if matched_text.upper().startswith(("R", "MATERIAL", "SCALE")):
        return False
    if symbol or separator or modifier or any(hint in full_text for hint in GD_T_SYMBOL_HINTS):
        return True
    if nominal.startswith(".") and datums.isalpha():
        return True
    if re.fullmatch(rf"{NUMBER}[A-Z]{{1,4}}", matched_text) and not upper.startswith(("A", "B", "C")):
        return True
    return False


def normalize_datum_letters(text: str) -> str:
    return text.upper().replace("8", "B").replace("-", "")


def normalize_datum_tokens(text: str) -> list[str]:
    normalized = text.upper().replace("8", "B")
    if "-" in normalized:
        return [normalized]
    return list(normalized)


def has_nearby_gdt_number(full_text: str, datum_text: str) -> bool:
    if should_skip_gdt_text(full_text) or is_coordinate_noise(full_text):
        return False
    if datum_text in {"THRU", "TRUE", "AREA", "SCALE"}:
        return False
    return bool(re.search(rf"{NUMBER}", full_text)) and any(hint in full_text for hint in GD_T_SYMBOL_HINTS)


def is_coordinate_noise(text: str) -> bool:
    return bool(COORDINATE_RE.search(text))


def looks_like_view_marker(text: str) -> bool:
    return bool(re.fullmatch(r"[A-Z]\s*\d*", text.strip()))


def dedupe_gdt_dimensions(hits: list[GdtDimensionHit]) -> list[GdtDimensionHit]:
    """Drop repeats of the same text at (nearly) the same place, e.g. from overlapping OCR lines or tiles."""
    unique: list[GdtDimensionHit] = []
    for hit in hits:
        duplicate = any(
            kept.page == hit.page
            and kept.text == hit.text
            and kept.category == hit.category
            and (
                kept.bbox == hit.bbox
                or (
                    len(kept.bbox) == 4
                    and len(hit.bbox) == 4
                    and (_bbox_iou(kept.bbox, hit.bbox) >= 0.6 or _bbox_containment(kept.bbox, hit.bbox) >= 0.8)
                )
            )
            for kept in unique
        )
        if not duplicate:
            unique.append(hit)
    return unique


def _bbox_containment(first: list[float], second: list[float]) -> float:
    """Intersection over the smaller box: 1.0 when one box sits inside the other (same label read twice)."""
    x1, y1 = max(first[0], second[0]), max(first[1], second[1])
    x2, y2 = min(first[2], second[2]), min(first[3], second[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    smaller = min((first[2] - first[0]) * (first[3] - first[1]), (second[2] - second[0]) * (second[3] - second[1]))
    return inter / smaller if smaller > 0 else 0.0


def _bbox_iou(first: list[float], second: list[float]) -> float:
    x1, y1 = max(first[0], second[0]), max(first[1], second[1])
    x2, y2 = min(first[2], second[2]), min(first[3], second[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = (first[2] - first[0]) * (first[3] - first[1]) + (second[2] - second[0]) * (second[3] - second[1]) - inter
    return inter / union if union > 0 else 0.0


def dedupe_gdt_candidates(candidates: list[GdtCandidate]) -> list[GdtCandidate]:
    seen: set[tuple[int, str, str, str, str]] = set()
    unique: list[GdtCandidate] = []
    for candidate in candidates:
        key = (
            candidate.page,
            candidate.text,
            candidate.category,
            candidate.status,
            ",".join(f"{value:.1f}" for value in candidate.bbox),
        )
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique


def number_gdt_hits(hits: list[GdtDimensionHit]) -> list[GdtDimensionHit]:
    ordered: list[GdtDimensionHit] = []
    pages = sorted({hit.page for hit in hits})
    for page in pages:
        page_hits = [hit for hit in hits if hit.page == page]
        ordered.extend(order_hits_top_to_bottom_left_to_right(page_hits))
    for index, hit in enumerate(ordered, start=1):
        hit.bubble_number = index
    return ordered


def order_hits_top_to_bottom_left_to_right(hits: list[GdtDimensionHit]) -> list[GdtDimensionHit]:
    rows: list[list[GdtDimensionHit]] = []
    row_threshold = estimate_row_threshold(hits)
    for hit in sorted(hits, key=lambda item: (bbox_center_y(item.bbox), bbox_center_x(item.bbox), item.text)):
        center_y = bbox_center_y(hit.bbox)
        for row in rows:
            row_center = sum(bbox_center_y(row_hit.bbox) for row_hit in row) / len(row)
            comparison_threshold = row_threshold
            if hit.annotation_type == "note" or any(row_hit.annotation_type == "note" for row_hit in row):
                hit_height = max(1.0, hit.bbox[3] - hit.bbox[1])
                comparison_threshold = min(row_threshold, max(4.0, hit_height * 0.6))
            if abs(center_y - row_center) <= comparison_threshold:
                row.append(hit)
                break
        else:
            rows.append([hit])

    ordered: list[GdtDimensionHit] = []
    for row in sorted(rows, key=lambda items: min(bbox_center_y(item.bbox) for item in items)):
        ordered.extend(sorted(row, key=lambda item: (bbox_center_x(item.bbox), bbox_center_y(item.bbox), item.text)))
    return ordered


def estimate_row_threshold(hits: list[GdtDimensionHit]) -> float:
    heights = [max(1.0, hit.bbox[3] - hit.bbox[1]) for hit in hits if len(hit.bbox) == 4]
    if not heights:
        return 28.0
    heights = sorted(heights)
    median = heights[len(heights) // 2]
    return max(24.0, min(48.0, median * 1.8))


def bbox_center_x(bbox: list[float]) -> float:
    return (bbox[0] + bbox[2]) / 2 if len(bbox) == 4 else 0.0


def bbox_center_y(bbox: list[float]) -> float:
    return (bbox[1] + bbox[3]) / 2 if len(bbox) == 4 else 0.0


def dedupe_dimensions(hits: list[DimensionHit]) -> list[DimensionHit]:
    seen: set[tuple[int, str, str]] = set()
    unique: list[DimensionHit] = []
    for hit in hits:
        key = (hit.page, hit.text, hit.source_text)
        if key not in seen:
            seen.add(key)
            unique.append(hit)
    return unique


def dedupe_tolerances(hits: list[ToleranceHit]) -> list[ToleranceHit]:
    seen: set[tuple[int, str, str, str]] = set()
    unique: list[ToleranceHit] = []
    for hit in hits:
        key = (hit.page, hit.text, hit.kind, hit.source_text)
        if key not in seen:
            seen.add(key)
            unique.append(hit)
    return unique
