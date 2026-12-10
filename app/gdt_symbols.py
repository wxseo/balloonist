from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.config import GDT_SYMBOLS_PATH


@dataclass(frozen=True)
class GdtSymbol:
    key: str
    label: str
    kind: str
    symbols: tuple[str, ...]
    aliases: tuple[str, ...]
    keywords: tuple[str, ...]
    font_glyph: str

    @property
    def tokens(self) -> tuple[str, ...]:
        return (*self.symbols, *self.aliases)


@lru_cache(maxsize=1)
def load_gdt_symbols(path: str | Path | None = None) -> tuple[GdtSymbol, ...]:
    config_path = Path(path) if path else GDT_SYMBOLS_PATH
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    symbols = []
    for item in payload.get("symbols", []):
        symbols.append(
            GdtSymbol(
                key=str(item.get("key", "")).strip(),
                label=str(item.get("label", "")).strip(),
                kind=str(item.get("kind", "control")).strip() or "control",
                symbols=tuple(str(token) for token in item.get("symbols", []) if str(token)),
                aliases=tuple(str(token) for token in item.get("aliases", []) if str(token)),
                keywords=tuple(str(token) for token in item.get("keywords", []) if str(token)),
                font_glyph=str(item.get("font_glyph", "")).strip(),
            )
        )
    return tuple(symbol for symbol in symbols if symbol.key and (symbol.tokens or symbol.keywords))


def gdt_symbol_tokens() -> tuple[str, ...]:
    return unique_tokens(
        token
        for symbol in load_gdt_symbols()
        if symbol.kind in {"control", "modifier"}
        for token in symbol.tokens
    )


def gdt_keywords() -> tuple[str, ...]:
    return unique_tokens(keyword for symbol in load_gdt_symbols() for keyword in symbol.keywords)


def find_gdt_symbol(token: str | None) -> GdtSymbol | None:
    if not token:
        return None
    return next((symbol for symbol in load_gdt_symbols() if token in symbol.tokens), None)


def gdt_symbol_catalog() -> list[dict[str, object]]:
    return [
        {
            "key": symbol.key,
            "label": symbol.label,
            "kind": symbol.kind,
            "symbols": list(symbol.symbols),
            "aliases": list(symbol.aliases),
            "keywords": list(symbol.keywords),
            "font_glyph": symbol.font_glyph,
        }
        for symbol in load_gdt_symbols()
    ]


def unique_tokens(tokens) -> tuple[str, ...]:
    seen = set()
    unique = []
    for token in tokens:
        if token in seen:
            continue
        seen.add(token)
        unique.append(token)
    return tuple(unique)
