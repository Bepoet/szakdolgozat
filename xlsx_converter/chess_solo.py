#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import sys
from pathlib import Path
from typing import List, Tuple, Optional

from openpyxl import load_workbook


INVALID_PLAYER_VALUES = {
    "BYE",
    "TOTAL",
    "SUM",
    "ROUND",
    "PAIRINGS/RESULTS",
}


def is_blank(value) -> bool:
    return value is None or str(value).strip() == ""


def normalize_text(value) -> str:
    if value is None:
        return ""
    return " ".join(str(value).strip().split())


def normalize_header_text(value) -> str:
    s = normalize_text(value).lower()
    s = s.replace(".", "")
    s = s.replace(":", "")
    return s


def is_invalid_player_value(name: str) -> bool:
    return name.strip().upper() in INVALID_PLAYER_VALUES


def is_plausible_player_name(name: str) -> bool:
    s = name.strip()
    if len(s) < 2:
        return False
    if s.isdigit():
        return False
    if is_invalid_player_value(s):
        return False
    return True


def row_values(ws, row_idx: int) -> List:
    return [ws.cell(row=row_idx, column=col_idx).value for col_idx in range(1, ws.max_column + 1)]


def normalize_player_id(raw) -> Optional[str]:
    """
    A játékosnévből biztonságos azonosítót csinál.
    Fontos, mert a Chess-Results nevek gyakran vesszőt tartalmaznak:
      'Xiong, Jeffery' -> 'Xiong_Jeffery'
    """
    if raw is None:
        return None

    name = normalize_text(raw)
    if name == "":
        return None
    if not is_plausible_player_name(name):
        return None

    # sakkeredményeknél gyakori jelölések tisztítása
    name = name.replace("*)", "").strip()

    # vesszők és egyéb zavaró jelek helyett _
    name = name.replace(",", " ")
    name = re.sub(r"[^\w\s\-'.]", " ", name, flags=re.UNICODE)
    name = re.sub(r"\s+", "_", name.strip())

    if name == "":
        return None

    return name


def find_table_layout(ws) -> Tuple[int, int, int, int]:
    """
    Az egyéni Chess-Results táblában ezt keressük:

        White | ... | Result | ... | Black

    Visszaadja:
        header_row, white_col, result_col, black_col
    """
    for r in range(1, min(ws.max_row, 80) + 1):
        vals = [normalize_header_text(v) for v in row_values(ws, r)]

        white_cols = [i for i, v in enumerate(vals, start=1) if v == "white"]
        result_cols = [i for i, v in enumerate(vals, start=1) if v == "result"]
        black_cols = [i for i, v in enumerate(vals, start=1) if v == "black"]

        if white_cols and result_cols and black_cols:
            white_col = white_cols[0]
            result_col = result_cols[0]
            black_col = black_cols[0]

            if white_col < result_col < black_col:
                return r, white_col, result_col, black_col

    raise ValueError(
        "Nem található egyértelmű fejlécsor White / Result / Black mintával."
    )


def parse_result(raw) -> Tuple[float, float]:
    """
    A Chess-Results eredménymezőből számpárt csinál.

    Támogatott példák:
    - '1 - 0'
    - '0 - 1'
    - '½ - ½'
    - '1/2 - 1/2'
    """
    if raw is None:
        raise ValueError("Hiányzó eredmény.")

    s = normalize_text(raw)
    if s == "":
        raise ValueError("Üres eredmény.")

    s = s.replace(",", ".")
    s = s.replace("½", "0.5")

    # normálizáljuk a kötőjelet
    s = s.replace("–", "-").replace("—", "-")

    m = re.fullmatch(r"([0-9./]+)\s*-\s*([0-9./]+)", s)
    if not m:
        raise ValueError(f"Nem értelmezhető eredmény: {raw!r}")

    left = parse_numeric_token(m.group(1))
    right = parse_numeric_token(m.group(2))
    return left, right


def parse_numeric_token(token: str) -> float:
    t = token.strip()

    if "/" in t:
        parts = t.split("/")
        if len(parts) != 2:
            raise ValueError(f"Hibás tört: {token!r}")
        num = float(parts[0].strip())
        den = float(parts[1].strip())
        if den == 0:
            raise ValueError(f"Nullával osztás: {token!r}")
        return num / den

    return float(t)


def looks_like_match_row(white_raw, result_raw, black_raw) -> bool:
    white = normalize_player_id(white_raw)
    black = normalize_player_id(black_raw)

    if white is None or black is None:
        return False

    try:
        parse_result(result_raw)
    except ValueError:
        return False

    return True


def extract_matches_from_sheet(xlsx_path: str) -> List[Tuple[str, str, float, float]]:
    wb = load_workbook(xlsx_path, data_only=True)
    ws = wb.active

    header_row, white_col, result_col, black_col = find_table_layout(ws)

    matches: List[Tuple[str, str, float, float]] = []

    for r in range(header_row + 1, ws.max_row + 1):
        white_raw = ws.cell(row=r, column=white_col).value
        result_raw = ws.cell(row=r, column=result_col).value
        black_raw = ws.cell(row=r, column=black_col).value

        if not looks_like_match_row(white_raw, result_raw, black_raw):
            continue

        white = normalize_player_id(white_raw)
        black = normalize_player_id(black_raw)
        score1, score2 = parse_result(result_raw)

        if white is None or black is None:
            continue

        matches.append((white, black, score1, score2))

    if not matches:
        raise ValueError("Nem sikerült egyetlen játszmát sem kinyerni az Excel-fájlból.")

    return matches


def convert_xlsx_to_txt(xlsx_path: str, txt_path: str) -> int:
    matches = extract_matches_from_sheet(xlsx_path)

    out_path = Path(txt_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", encoding="utf-8") as f:
        for p1, p2, s1, s2 in matches:
            f.write(f"{p1},{p2},{s1:g},{s2:g}\n")

    return len(matches)


def main():
    if len(sys.argv) != 3:
        print("Használat: python chess_individual.py input.xlsx output.txt")
        sys.exit(1)

    xlsx_path = sys.argv[1]
    txt_path = sys.argv[2]

    try:
        count = convert_xlsx_to_txt(xlsx_path, txt_path)
        print(f"Kész: {count} játszma kiírva ide: {txt_path}")
    except Exception as e:
        print(f"Hiba: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()