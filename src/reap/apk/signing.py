"""Signer certificates from the APK Signing Block, v3 then v2 (docs/topics/install.md#signer-check)."""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path

from reap.errors import ApkError

_MAGIC = b"APK Sig Block 42"
_V2, _V3 = 0x7109871A, 0xF05368C0
_EOCD = b"PK\x05\x06"


def _signing_block(path: Path) -> bytes | None:
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        tail_len = min(size, 65535 + 22)
        f.seek(size - tail_len)
        tail = f.read(tail_len)
        eocd = tail.rfind(_EOCD)
        if eocd < 0 or eocd + 20 > len(tail):
            raise ApkError(f"{path.name}: not a zip file")
        cd_offset = struct.unpack_from("<I", tail, eocd + 16)[0]
        if cd_offset < 32:
            return None
        f.seek(cd_offset - 24)
        footer = f.read(24)
        if footer[8:] != _MAGIC:
            return None
        block_size = struct.unpack_from("<Q", footer, 0)[0]
        start = cd_offset - block_size - 8
        if block_size < 24 or start < 0:
            raise ApkError(f"{path.name}: corrupt signing block")
        f.seek(start)
        block = f.read(block_size + 8)
        if struct.unpack_from("<Q", block, 0)[0] != block_size:
            raise ApkError(f"{path.name}: corrupt signing block: its two sizes differ")
        return block


def _pairs(block: bytes) -> dict[int, bytes]:
    pairs, pos, end = {}, 8, len(block) - 24
    while pos + 12 <= end:
        length = struct.unpack_from("<Q", block, pos)[0]
        ident = struct.unpack_from("<I", block, pos + 8)[0]
        pairs[ident] = block[pos + 12 : pos + 8 + length]
        pos += 8 + length
    return pairs


def _prefixed(buf: bytes, pos: int) -> tuple[bytes, int]:
    n = struct.unpack_from("<I", buf, pos)[0]
    end = pos + 4 + n
    if end > len(buf):
        raise ValueError(f"a length of {n} at offset {pos} runs past the end ({len(buf)} bytes)")
    return buf[pos + 4 : end], end


def _sequence(buf: bytes) -> list[bytes]:
    items, pos = [], 0
    while pos < len(buf):
        item, pos = _prefixed(buf, pos)
        items.append(item)
    return items


def _certificates(value: bytes) -> list[bytes]:
    """Every certificate of every signer in a v2 or v3 block value."""
    signers, _ = _prefixed(value, 0)
    certs = []
    for signer in _sequence(signers):
        signed_data, _ = _prefixed(signer, 0)
        _digests, pos = _prefixed(signed_data, 0)
        certificates, _ = _prefixed(signed_data, pos)
        certs += _sequence(certificates)
    return certs


def signer_digests(path: Path) -> tuple[str, ...]:
    block = _signing_block(Path(path))
    if block is None:
        return ()
    pairs = _pairs(block)
    digests: list[str] = []
    try:
        for scheme in (_V3, _V2):
            if scheme in pairs:
                for cert in _certificates(pairs[scheme]):
                    digest = hashlib.sha256(cert).hexdigest()
                    if digest not in digests:
                        digests.append(digest)
    except (struct.error, ValueError) as exc:
        raise ApkError(f"{Path(path).name}: corrupt signing block: {exc}") from exc
    return tuple(digests)


def signers_match(a: tuple[str, ...], b: tuple[str, ...]) -> bool | None:
    if not a or not b:
        return None
    return bool(set(a) & set(b))
