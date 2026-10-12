"""Obtainium's compareAlphaNumeric (lib/utils/string_compare.dart): digit runs compare as numbers."""

from __future__ import annotations


def _is_digit(part: str) -> bool:
    return bool(part) and "0" <= part[0] <= "9"


def _split(text: str) -> list[str]:
    if not text:
        return []
    parts, buffer = [], text[0]
    numeric = _is_digit(text[0])
    for char in text[1:]:
        if _is_digit(char) == numeric:
            buffer += char
        else:
            parts.append(buffer)
            buffer, numeric = char, _is_digit(char)
    parts.append(buffer)
    return parts


def _cmp(a, b) -> int:
    return (a > b) - (a < b)


def compare_alphanumeric(a: str, b: str) -> int:
    a_parts, b_parts = _split(a), _split(b)
    for a_part, b_part in zip(a_parts, b_parts):
        a_num, b_num = _is_digit(a_part), _is_digit(b_part)
        if a_num and b_num:
            result = _cmp(int(a_part), int(b_part))
        elif not a_num and not b_num:
            result = _cmp(a_part, b_part)
        else:
            return 1 if a_num else -1
        if result:
            return result
    return _cmp(len(a_parts), len(b_parts))
