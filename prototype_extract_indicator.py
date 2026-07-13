"""
Prototype: normalize the same efficacy indicator across heterogeneous reports.

This is intentionally small and dependency-free. In a production pipeline, the
`RAW_EXTRACTED_ROWS` list would be produced by PDF/OCR/table extraction modules.
The core value here is the canonicalization layer: different agencies use
different names, units, time labels, and effect directions for the same concept.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from typing import Any, Iterable


INDICATOR_ONTOLOGY: dict[str, dict[str, Any]] = {
    "skin_moisture_content": {
        "canonical_name": "皮肤角质层水分含量",
        "aliases": [
            "皮肤角质层水分含量",
            "皮肤水分含量",
            "水分含量",
            "皮肤含水量",
            "Corneometer Unit",
            "moisture content",
        ],
        "unit": "instrument_index",
        "effect_direction": "higher_is_better",
    },
    "tewl": {
        "canonical_name": "经表皮水分流失 TEWL",
        "aliases": [
            "皮肤经表皮水分流失TEWL值",
            "皮肤经表皮水分流失 TEWL 值",
            "经皮失水率TEWL",
            "经皮失水率 TEWL",
            "TEWL",
            "transepidermal water loss",
        ],
        "unit": "g/(h·m²) or instrument_index",
        "effect_direction": "lower_is_better",
    },
    "skin_firmness_r0": {
        "canonical_name": "面部紧致度 R0",
        "aliases": ["面部紧致度R0", "面部紧致度 R0", "紧致度", "R0"],
        "unit": "instrument_index",
        "effect_direction": "lower_is_better",
    },
    "skin_elasticity_r2": {
        "canonical_name": "面部皮肤弹性 R2",
        "aliases": ["面部皮肤弹性R2", "面部皮肤弹性 R2", "皮肤弹性", "R2"],
        "unit": "instrument_index",
        "effect_direction": "higher_is_better",
    },
    "skin_color_ita": {
        "canonical_name": "皮肤颜色 ITA°",
        "aliases": ["皮肤颜色ITA", "皮肤颜色 ITA°", "ITA", "ITA°"],
        "unit": "degree",
        "effect_direction": "higher_is_better",
    },
}


RAW_EXTRACTED_ROWS: list[dict[str, Any]] = [
    # SGS public report: GZCPCH25001949-01_CN
    {
        "report_id": "SGS_GZCPCH25001949-01_CN",
        "agency": "SGS",
        "sample_name": "皙之密 焕活安瓶液",
        "raw_indicator": "皮肤角质层水分含量",
        "timepoint": "D14",
        "group": "测试样品",
        "n": 32,
        "value_cell": None,
        "change_rate_pct": "30.37%",
        "p_value": None,
        "significance": "有显著性差异",
        "method": "仪器探头测量",
        "source_page": 4,
    },
    {
        "report_id": "SGS_GZCPCH25001949-01_CN",
        "agency": "SGS",
        "sample_name": "皙之密 焕活安瓶液",
        "raw_indicator": "皮肤角质层水分含量",
        "timepoint": "D28",
        "group": "测试样品",
        "n": 32,
        "value_cell": None,
        "change_rate_pct": "42.59%",
        "p_value": None,
        "significance": "有显著性差异",
        "method": "仪器探头测量",
        "source_page": 4,
    },
    {
        "report_id": "SGS_GZCPCH25001949-01_CN",
        "agency": "SGS",
        "sample_name": "皙之密 焕活安瓶液",
        "raw_indicator": "皮肤经表皮水分流失TEWL值",
        "timepoint": "D14",
        "group": "测试样品",
        "n": 29,
        "value_cell": None,
        "change_rate_pct": "-5.62%",
        "p_value": None,
        "significance": "有显著性差异",
        "method": "仪器探头测量",
        "source_page": 4,
    },
    {
        "report_id": "SGS_GZCPCH25001949-01_CN",
        "agency": "SGS",
        "sample_name": "皙之密 焕活安瓶液",
        "raw_indicator": "皮肤经表皮水分流失TEWL值",
        "timepoint": "D28",
        "group": "测试样品",
        "n": 30,
        "value_cell": None,
        "change_rate_pct": "-10.44%",
        "p_value": None,
        "significance": "有显著性差异",
        "method": "仪器探头测量",
        "source_page": 4,
    },
    # CTI public report: A2190104206101001C
    {
        "report_id": "CTI_A2190104206101001C",
        "agency": "CTI 华测",
        "sample_name": "Beauté の Hee 面膜仪",
        "raw_indicator": "皮肤水分含量",
        "timepoint": "0h",
        "group": "面膜+面膜仪测试区",
        "n": 33,
        "value_cell": "24.94±4.62",
        "change_rate_pct": None,
        "p_value": None,
        "significance": None,
        "method": "Corneometer 皮肤水分测试",
        "source_page": 10,
    },
    {
        "report_id": "CTI_A2190104206101001C",
        "agency": "CTI 华测",
        "sample_name": "Beauté の Hee 面膜仪",
        "raw_indicator": "皮肤水分含量",
        "timepoint": "0.5h",
        "group": "面膜+面膜仪测试区",
        "n": 33,
        "value_cell": "35.55±8.33",
        "change_rate_pct": "42.51%",
        "p_value": "0.014",
        "significance": "相对面膜测试区有显著性差异",
        "method": "Corneometer 皮肤水分测试",
        "source_page": 10,
    },
    {
        "report_id": "CTI_A2190104206101001C",
        "agency": "CTI 华测",
        "sample_name": "Beauté の Hee 面膜仪",
        "raw_indicator": "皮肤水分含量",
        "timepoint": "1h",
        "group": "面膜+面膜仪测试区",
        "n": 33,
        "value_cell": "33.28±8.00",
        "change_rate_pct": "33.42%",
        "p_value": "0.000",
        "significance": "相对面膜测试区有显著性差异",
        "method": "Corneometer 皮肤水分测试",
        "source_page": 10,
    },
    {
        "report_id": "CTI_A2190104206101001C",
        "agency": "CTI 华测",
        "sample_name": "Beauté の Hee 面膜仪",
        "raw_indicator": "皮肤水分含量",
        "timepoint": "2h",
        "group": "面膜+面膜仪测试区",
        "n": 33,
        "value_cell": "31.52±6.85",
        "change_rate_pct": "26.38%",
        "p_value": "0.000",
        "significance": "相对面膜测试区有显著性差异",
        "method": "Corneometer 皮肤水分测试",
        "source_page": 10,
    },
    # PONY public scanned report: MSEPCHUG6541947R7
    {
        "report_id": "PONY_MSEPCHUG6541947R7",
        "agency": "PONY 谱尼",
        "sample_name": "高透活肌技术热水器",
        "raw_indicator": "经皮失水率TEWL",
        "timepoint": "D0",
        "group": "测试样品",
        "n": 30,
        "value_cell": "16.73±4.87",
        "change_rate_pct": None,
        "p_value": None,
        "significance": None,
        "method": "仪器测试",
        "source_page": 21,
    },
    {
        "report_id": "PONY_MSEPCHUG6541947R7",
        "agency": "PONY 谱尼",
        "sample_name": "高透活肌技术热水器",
        "raw_indicator": "经皮失水率TEWL",
        "timepoint": "D14",
        "group": "测试样品",
        "n": 30,
        "value_cell": "13.20±3.20",
        "change_rate_pct": "-21.10%",
        "p_value": "0.000",
        "significance": "***",
        "method": "仪器测试",
        "source_page": 21,
    },
    {
        "report_id": "PONY_MSEPCHUG6541947R7",
        "agency": "PONY 谱尼",
        "sample_name": "高透活肌技术热水器",
        "raw_indicator": "经皮失水率TEWL",
        "timepoint": "D28",
        "group": "测试样品",
        "n": 30,
        "value_cell": "11.21±2.98",
        "change_rate_pct": "-32.99%",
        "p_value": "0.000",
        "significance": "***",
        "method": "仪器测试",
        "source_page": 21,
    },
]


@dataclass
class NormalizedObservation:
    report_id: str
    agency: str
    sample_name: str
    canonical_indicator_code: str
    canonical_indicator_name: str
    raw_indicator: str
    timepoint: str
    timepoint_order: float
    group: str
    n: int | None
    value: float | None
    sd: float | None
    change_rate_pct: float | None
    effect_direction: str
    improvement: bool | None
    p_value: float | None
    significance: str | None
    method: str | None
    source_page: int | None


def compact_text(text: str) -> str:
    return re.sub(r"[\s_\-：:，,。()（）°值含量]", "", text).lower()


def canonicalize_indicator(raw_name: str, threshold: float = 0.58) -> tuple[str, float]:
    """Map a raw metric name to a canonical ontology code."""
    if raw_name in INDICATOR_ONTOLOGY:
        return raw_name, 1.0

    raw_compact = compact_text(raw_name)

    # Strong tokens win before fuzzy matching. This prevents a phrase such as
    # "皮肤经表皮水分流失TEWL值" from being swallowed by a generic alias like "水分".
    if "tewl" in raw_compact or "经皮失水" in raw_compact or "经表皮水分流失" in raw_compact:
        return "tewl", 1.0
    if "ita" in raw_compact:
        return "skin_color_ita", 1.0
    if re.search(r"(^|[^a-z0-9])r0($|[^a-z0-9])", raw_compact) or "紧致度r0" in raw_compact:
        return "skin_firmness_r0", 1.0
    if re.search(r"(^|[^a-z0-9])r2($|[^a-z0-9])", raw_compact) or "弹性r2" in raw_compact:
        return "skin_elasticity_r2", 1.0

    best_code, best_score = "", 0.0

    for code, meta in INDICATOR_ONTOLOGY.items():
        candidates = [meta["canonical_name"], *meta["aliases"]]
        for alias in candidates:
            alias_compact = compact_text(alias)
            if not alias_compact:
                continue
            contains_match = alias_compact in raw_compact or raw_compact in alias_compact
            if contains_match and len(alias_compact) >= 4:
                score = 1.0
            else:
                score = SequenceMatcher(None, raw_compact, alias_compact).ratio()
            if score > best_score:
                best_code, best_score = code, score

    if best_score < threshold:
        raise ValueError(f"Cannot map indicator: {raw_name!r}, best_score={best_score:.2f}")
    return best_code, best_score


def parse_mean_sd(value_cell: str | None) -> tuple[float | None, float | None]:
    if not value_cell:
        return None, None
    match = re.search(r"(-?\d+(?:\.\d+)?)\s*[±+]\s*(-?\d+(?:\.\d+)?)", value_cell)
    if match:
        return float(match.group(1)), float(match.group(2))
    match = re.search(r"-?\d+(?:\.\d+)?", value_cell)
    return (float(match.group(0)), None) if match else (None, None)


def parse_percent(value: str | float | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"-?\d+(?:\.\d+)?", value)
    return float(match.group(0)) if match else None


def parse_p_value(value: str | float | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if value.strip().startswith("<"):
        return float(value.strip()[1:])
    match = re.search(r"\d+(?:\.\d+)?", value)
    return float(match.group(0)) if match else None


def timepoint_order(timepoint: str) -> float:
    lower = timepoint.lower().replace(" ", "")
    if lower.endswith("h"):
        return float(lower[:-1]) / 24
    if lower.startswith("d"):
        return float(lower[1:])
    return 9999.0


def infer_improvement(effect_direction: str, change_rate_pct: float | None) -> bool | None:
    if change_rate_pct is None:
        return None
    if effect_direction == "higher_is_better":
        return change_rate_pct > 0
    if effect_direction == "lower_is_better":
        return change_rate_pct < 0
    return None


def normalize_rows(rows: Iterable[dict[str, Any]]) -> list[NormalizedObservation]:
    observations: list[NormalizedObservation] = []
    for row in rows:
        code, _score = canonicalize_indicator(row["raw_indicator"])
        meta = INDICATOR_ONTOLOGY[code]
        mean, sd = parse_mean_sd(row.get("value_cell"))
        change_rate = parse_percent(row.get("change_rate_pct"))
        effect_direction = meta["effect_direction"]
        observations.append(
            NormalizedObservation(
                report_id=row["report_id"],
                agency=row["agency"],
                sample_name=row["sample_name"],
                canonical_indicator_code=code,
                canonical_indicator_name=meta["canonical_name"],
                raw_indicator=row["raw_indicator"],
                timepoint=row["timepoint"],
                timepoint_order=timepoint_order(row["timepoint"]),
                group=row["group"],
                n=row.get("n"),
                value=mean,
                sd=sd,
                change_rate_pct=change_rate,
                effect_direction=effect_direction,
                improvement=infer_improvement(effect_direction, change_rate),
                p_value=parse_p_value(row.get("p_value")),
                significance=row.get("significance"),
                method=row.get("method"),
                source_page=row.get("source_page"),
            )
        )
    return observations


def extract_same_indicator(
    rows: Iterable[dict[str, Any]], target_indicator: str
) -> list[NormalizedObservation]:
    """Return one canonical long table for all rows matching `target_indicator`."""
    target_code, _score = canonicalize_indicator(target_indicator)
    normalized = normalize_rows(rows)
    matched = [row for row in normalized if row.canonical_indicator_code == target_code]
    return sorted(matched, key=lambda r: (r.report_id, r.group, r.timepoint_order))


def to_markdown(rows: list[NormalizedObservation]) -> str:
    headers = [
        "agency",
        "sample",
        "indicator",
        "raw_name",
        "time",
        "group",
        "n",
        "value±sd",
        "change%",
        "improved",
        "p",
        "page",
    ]
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        value_sd = ""
        if r.value is not None:
            value_sd = f"{r.value:g}" + (f"±{r.sd:g}" if r.sd is not None else "")
        lines.append(
            "| "
            + " | ".join(
                [
                    r.agency,
                    r.sample_name,
                    r.canonical_indicator_name,
                    r.raw_indicator,
                    r.timepoint,
                    r.group,
                    "" if r.n is None else str(r.n),
                    value_sd,
                    "" if r.change_rate_pct is None else f"{r.change_rate_pct:g}",
                    "" if r.improvement is None else str(r.improvement),
                    "" if r.p_value is None else f"{r.p_value:g}",
                    "" if r.source_page is None else str(r.source_page),
                ]
            )
            + " |"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--indicator", default="TEWL", help="Raw or canonical indicator name")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown")
    args = parser.parse_args()

    rows = extract_same_indicator(RAW_EXTRACTED_ROWS, args.indicator)
    if args.format == "json":
        print(json.dumps([asdict(row) for row in rows], ensure_ascii=False, indent=2))
    else:
        print(to_markdown(rows))


if __name__ == "__main__":
    main()
