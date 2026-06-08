"""Built-in contract templates."""

from __future__ import annotations

from scripts.contract_gen.models import ContractTemplate


TEMPLATES = {
    "ghost_cto": ContractTemplate(
        key="ghost_cto",
        title="Ghost CTO Lite Service Agreement",
        price=3000,
        term="1 month",
        scope="Technical leadership, architecture review, and delivery oversight.",
    )
}
