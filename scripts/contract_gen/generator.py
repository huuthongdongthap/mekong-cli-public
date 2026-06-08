"""Markdown contract generator."""

from __future__ import annotations

from scripts.contract_gen.models import ContractTemplate


def generate_markdown_content(
    template: ContractTemplate,
    lead: dict[str, str],
    yyyymmdd: str,
) -> str:
    client_name = lead.get("name", "")
    company = lead.get("company", "")
    email = lead.get("email", "")
    return "\n".join(
        [
            f"# {template.title}",
            "",
            f"Date: {yyyymmdd}",
            f"Client: {client_name}",
            f"Company: {company}",
            f"Email: {email}",
            "",
            f"Fee: {template.formatted_price}",
            f"Term: {template.term}",
            "",
            "## Scope",
            template.scope,
            "",
        ]
    )
