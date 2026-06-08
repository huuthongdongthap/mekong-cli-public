"""Contract generator data models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ContractTemplate:
    key: str
    title: str
    price: int
    term: str
    scope: str

    @property
    def formatted_price(self) -> str:
        return f"${self.price:,.0f}"
