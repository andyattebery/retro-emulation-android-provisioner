"""Narrowing candidates to one APK, in Obtainium's order (docs/topics/pack.md#choosing-one-apk)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Sequence

APK_TYPES = (".apk", ".xapk", ".apkm", ".apks")
BUNDLE_TYPES = (".xapk", ".apkm", ".apks")
ABI_ALIASES = {"arm64-v8a": ("aarch64", "arm64"), "armeabi-v7a": ("armv7", "armeabi"), "x86_64": ("x64",)}


@dataclass(frozen=True)
class Candidate:
    name: str
    url: str


def is_apk_type(name: str) -> bool:
    return name.lower().endswith(APK_TYPES)


def filter_apks(cands: Iterable[Candidate], regex: str | None, invert: bool | None) -> list[Candidate]:
    cands = list(cands)
    if not regex:
        return cands
    pattern = re.compile(regex)
    return [x for x in cands if bool(pattern.search(x.name)) != bool(invert)]


def filter_by_arch(cands: Sequence[Candidate], abis: Sequence[str]) -> list[Candidate]:
    cands = list(cands)
    if len(cands) <= 1:
        return cands
    for abi in abis:
        variants = (abi, *ABI_ALIASES.get(abi, ()))
        pattern = re.compile(".*(?:" + "|".join(re.escape(v) for v in variants) + ").*", re.IGNORECASE)
        narrowed = [x for x in cands if pattern.search(x.name)]
        if narrowed and len(narrowed) < len(cands):
            return narrowed
    return cands


def pick(cands: Sequence[Candidate], preferred_index: int) -> Candidate | None:
    if not cands:
        return None
    index = min(preferred_index, len(cands) - 1)
    return cands[max(index, 0)]
