"""
Pure weighing utilities — no I/O, no DB.  All money math uses integer cents.

Price semantics: for weighable catalog items, price_cents stores the price
per kilogram (per 1000 g).  The AI extracts intent; these functions do
the authoritative math so a hallucinated price can never reach the order.
"""
from __future__ import annotations

import re

UNIT_TO_GRAMS: dict[str, int | None] = {"kg": 1000, "g": 1, "unit": None}


def parse_quantity_pt(text: str) -> dict | None:
    """Parse a weight quantity from free Brazilian-Portuguese text.

    Examples:
        'quero 300g de tomate'      → {'grams': 300}
        'me vê 2,5kg de alcatra'    → {'grams': 2500}
        'quero 1,200 kg de carne'   → {'grams': 1200}

    Returns None when no weight expression is found.
    Accepts pt-BR decimal comma.
    """
    m = re.search(
        r"(\d+(?:[.,]\d+)?)\s*(kg|quilos?|g|gramas?)",
        text.lower(),
    )
    if not m:
        return None
    value = float(m.group(1).replace(",", "."))
    unit_raw = m.group(2)
    grams = value * 1000 if unit_raw.startswith(("kg", "quilo")) else value
    return {"grams": int(round(grams))}


def normalize_to_grams(value: float, unit: str) -> int:
    """Convert a (value, unit) pair to an integer gram count.

    Raises ValueError for non-weighable units ('unit').
    """
    if unit == "g":
        return int(round(value))
    if unit == "kg":
        return int(round(value * 1000))
    raise ValueError(f"Unit '{unit}' is not weighable")


def snap_to_fraction(grams: int, min_fraction_grams: int) -> int:
    """Round DOWN to the nearest sellable multiple.

    Raises ValueError when the requested quantity is below the minimum.
    """
    if grams < min_fraction_grams:
        raise ValueError(
            f"Quantidade mínima é {min_fraction_grams} g "
            f"(solicitado: {grams} g)"
        )
    return (grams // min_fraction_grams) * min_fraction_grams


def weighable_line_cents(grams: int, price_per_kg_cents: int) -> int:
    """Compute a line total in integer cents.

    Strictly: round( (grams / 1000) * price_per_kg_cents )
    No floating-point money stored anywhere.
    """
    return int(round((grams / 1000) * price_per_kg_cents))
