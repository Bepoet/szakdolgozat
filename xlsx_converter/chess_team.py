#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from openpyxl import load_workbook


INVALID_TEAM_VALUES = {
    "BYE",
    "TOTAL",
    "SUM",
    "ROUND",
}


def is_blank(value) -> bool:
    return value is None or str(value).strip() == ""


def normalize_text(value) -> str:
    if value is None:
        return ""
    return " ".join(str(value).strip().split())


def normalize_header_text(value) -> str:
    s = normalize_text(value).lower()
    for ch in ".:/-_ ":
        s = s.replace(ch, "")
    return s


def row_values(ws, row_idx: int) -> List:
    return [ws.cell(row=row_idx, column=col_idx).value for col_idx in range(1, ws.max_column + 1)]


def is_invalid_team_value(name: str) -> bool:
    return normalize_text(name).upper() in INVALID_TEAM_VALUES


def is_plausible_team_name(name: str) -> bool:
    s = normalize_text(name)
    if len(s) < 2:
        return False
    if s.isdigit():
        return False
    if is_invalid_team_value(s):
        return False
    return True


def parse_score(raw) -> float:
    if raw is None:
        raise ValueError("Hiányzó pontszám.")

    if isinstance(raw, (int, float)):
        return float(raw)

    s = normalize_text(raw)
    if s == "":
        raise ValueError("Üres pontszám.")

    s = s.replace(",", ".")
    if s == "½":
        return 0.5
    if s.endswith("½"):
        whole = s[:-1].strip()
        if whole == "":
            return 0.5
        return float(whole) + 0.5
    if s.startswith("½"):
        rest = s[1:].strip()
        if rest == "":
            return 0.5
        return 0.5 + float(rest)

    try:
        return float(s)
    except ValueError as e:
        raise ValueError(f"Nem értelmezhető pontszám: {raw!r}") from e


def normalize_code(raw) -> Optional[str]:
    if raw is None:
        return None

    code = normalize_text(raw).upper().replace(" ", "")
    if code == "":
        return None

    if re.fullmatch(r"[A-Z]{3,10}\d*", code):
        return code

    return None


def suffix_from_index(n: int) -> str:
    if n <= 1:
        return "A"
    if 2 <= n <= 26:
        return chr(ord("A") + n - 1)
    return f"T{n}"


def extract_team_suffix(team_name: str) -> str:
    name = normalize_text(team_name)

    if name.endswith("*)"):
        return "A"

    m = re.search(r"\b([A-Z])\s*$", name.upper())
    if m and m.group(1) not in {"W"}:
        return m.group(1)

    m = re.search(r"\b(\d+)\s*$", name)
    if m:
        return suffix_from_index(int(m.group(1)))

    return "A"


def make_team_id(team_name_raw, code_raw) -> Optional[str]:
    team_name = normalize_text(team_name_raw)
    code = normalize_code(code_raw)

    if code is None or team_name == "" or not is_plausible_team_name(team_name):
        return None

    m = re.fullmatch(r"([A-Z]{3,10}?)(\d+)", code)
    if m:
        base = m.group(1)
        suffix = suffix_from_index(int(m.group(2)))
        return f"{base}_{suffix}"

    suffix = extract_team_suffix(team_name)
    return f"{code}_{suffix}"


def looks_like_match_row(
    left_code_raw,
    left_team_raw,
    left_score_raw,
    right_score_raw,
    right_team_raw,
    right_code_raw,
) -> bool:
    if is_blank(left_team_raw) and is_blank(right_team_raw):
        return False

    left_team_id = make_team_id(left_team_raw, left_code_raw)
    right_team_id = make_team_id(right_team_raw, right_code_raw)

    if left_team_id is None or right_team_id is None:
        return False

    try:
        parse_score(left_score_raw)
        parse_score(right_score_raw)
    except ValueError:
        return False

    return True


Layout = Dict[str, int]


def find_new_layout(ws) -> Optional[Layout]:
    # Newer format:
    # ... | FED | Team | ... | Res. | : | Res. | ... | Team | FED | ...
    for r in range(1, min(ws.max_row, 80) + 1):
        vals = [normalize_header_text(v) for v in row_values(ws, r)]

        fed_cols = [i for i, v in enumerate(vals, start=1) if v == "fed"]
        team_cols = [i for i, v in enumerate(vals, start=1) if v == "team"]
        res_cols = [i for i, v in enumerate(vals, start=1) if v == "res"]

        if len(fed_cols) >= 2 and len(team_cols) >= 2 and len(res_cols) >= 2:
            left_code_col = fed_cols[0]
            left_team_col = team_cols[0]
            left_score_col = res_cols[0]
            right_score_col = res_cols[1]
            right_team_col = team_cols[-1]
            right_code_col = fed_cols[-1]

            if left_code_col < left_team_col < left_score_col < right_score_col < right_team_col < right_code_col:
                return {
                    "header_row": r,
                    "left_code_col": left_code_col,
                    "left_team_col": left_team_col,
                    "left_score_col": left_score_col,
                    "right_score_col": right_score_col,
                    "right_team_col": right_team_col,
                    "right_code_col": right_code_col,
                }
    return None


def find_old_layout(ws) -> Optional[Layout]:
    # Older chess-results export:
    # No. | SNo | ... | Team | Team | Pts. | MP | Res. | : | Res. | MP | Pts. | Team | Team | ... | SNo
    # where the first "Team" is code (JOR), second is name (Jordan), and similarly on the right.
    for r in range(1, min(ws.max_row, 80) + 1):
        raw = row_values(ws, r)
        vals = [normalize_header_text(v) for v in raw]

        team_cols = [i for i, v in enumerate(vals, start=1) if v == "team"]
        res_cols = [i for i, v in enumerate(vals, start=1) if v == "res"]
        colon_cols = [i for i, v in enumerate(raw, start=1) if normalize_text(v) == ":"]
        pts_cols = [i for i, v in enumerate(vals, start=1) if v == "pts"]
        sno_cols = [i for i, v in enumerate(vals, start=1) if v == "sno"]

        if len(team_cols) < 4 or len(res_cols) < 2:
            continue

        lt_code, lt_name = team_cols[0], team_cols[1]
        rt_name, rt_code = team_cols[-2], team_cols[-1]
        left_score_col, right_score_col = res_cols[0], res_cols[1]

        if not (lt_code < lt_name < left_score_col < right_score_col < rt_name < rt_code):
            continue

        if colon_cols:
            c = colon_cols[0]
            if not (left_score_col < c < right_score_col):
                continue

        if pts_cols and len(pts_cols) >= 2:
            if not (lt_name < pts_cols[0] < left_score_col and right_score_col < pts_cols[-1] < rt_name):
                continue

        if sno_cols and len(sno_cols) >= 2:
            if not (sno_cols[0] < lt_code and rt_code < sno_cols[-1]):
                continue

        return {
            "header_row": r,
            "left_code_col": lt_code,
            "left_team_col": lt_name,
            "left_score_col": left_score_col,
            "right_score_col": right_score_col,
            "right_team_col": rt_name,
            "right_code_col": rt_code,
        }

    return None


def find_table_layout(ws) -> Layout:
    layout = find_new_layout(ws)
    if layout is not None:
        return layout

    layout = find_old_layout(ws)
    if layout is not None:
        return layout

    raise ValueError(
        "Nem található támogatott fejlécsor. "
        "Várt minták: FED|Team|Res|Res|Team|FED vagy régi chess-results 16 oszlopos elrendezés."
    )


def extract_matches_from_worksheet(ws) -> List[Tuple[str, str, float, float]]:
    layout = find_table_layout(ws)

    header_row = layout["header_row"]
    left_code_col = layout["left_code_col"]
    left_team_col = layout["left_team_col"]
    left_score_col = layout["left_score_col"]
    right_score_col = layout["right_score_col"]
    right_team_col = layout["right_team_col"]
    right_code_col = layout["right_code_col"]

    matches: List[Tuple[str, str, float, float]] = []

    for r in range(header_row + 1, ws.max_row + 1):
        left_code_raw = ws.cell(row=r, column=left_code_col).value
        left_team_raw = ws.cell(row=r, column=left_team_col).value
        left_score_raw = ws.cell(row=r, column=left_score_col).value
        right_score_raw = ws.cell(row=r, column=right_score_col).value
        right_team_raw = ws.cell(row=r, column=right_team_col).value
        right_code_raw = ws.cell(row=r, column=right_code_col).value

        if not looks_like_match_row(
            left_code_raw,
            left_team_raw,
            left_score_raw,
            right_score_raw,
            right_team_raw,
            right_code_raw,
        ):
            continue

        left_team = normalize_code(left_code_raw)
        right_team = normalize_code(right_code_raw)
        left_score = parse_score(left_score_raw)
        right_score = parse_score(right_score_raw)

        if left_team is None or right_team is None:
            continue

        matches.append((left_team, right_team, left_score, right_score))

    if not matches:
        raise ValueError("Nem sikerült egyetlen mérkőzést sem kinyerni a munkalapról.")

    return matches


def extract_matches_from_sheet(xlsx_path: str) -> List[Tuple[str, str, float, float]]:
    wb = load_workbook(xlsx_path, data_only=True)

    errors = []
    for ws in wb.worksheets:
        try:
            return extract_matches_from_worksheet(ws)
        except Exception as e:
            errors.append(f"{ws.title}: {e}")

    joined = " | ".join(errors) if errors else "nincs részletes hiba"
    raise ValueError(f"Egyik munkalapon sem sikerült mérkőzéseket találni. Részletek: {joined}")


def convert_xlsx_to_txt(xlsx_path: str, txt_path: str) -> int:
    matches = extract_matches_from_sheet(xlsx_path)

    out_path = Path(txt_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", encoding="utf-8") as f:
        for team1, team2, score1, score2 in matches:
            f.write(f"{team1},{team2},{score1:g},{score2:g}\n")

    return len(matches)


def main():
    if len(sys.argv) != 3:
        print("Használat: python chess_team.py input.xlsx output.txt")
        sys.exit(1)

    xlsx_path = sys.argv[1]
    txt_path = sys.argv[2]

    try:
        count = convert_xlsx_to_txt(xlsx_path, txt_path)
        print(f"Kész: {count} mérkőzés kiírva ide: {txt_path}")
    except Exception as e:
        print(f"Hiba: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()