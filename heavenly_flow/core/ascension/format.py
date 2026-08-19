"""Single place where a number becomes text.

The model keeps floats because a cycle can honestly grant 0.24 Body, but the
player should never read "18.868". One rule, used by the projection, the
condition reports and the blocked-bar hints alike:

* 10 and above  — no fractional part at all;
* 1 to 10       — one decimal, because early growth is otherwise invisible;
* below 1       — two decimals, only ever seen on per-cycle rates;
* large values  — K and M suffixes.

Years are always whole: a cultivator counts his age in years, not in tenths.
"""

from __future__ import annotations


def number(value: float) -> str:
    amount = float(value)
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    if amount >= 1_000_000:
        return f"{sign}{amount / 1_000_000:.2f}M"
    if amount >= 10_000:
        return f"{sign}{amount / 1_000:.1f}K"
    if amount >= 10:
        return f"{sign}{amount:.0f}"
    # Целое остаётся целым и ниже десяти: «2.0 Ци» выглядит как недосчитанная
    # дробь, хотя это ровно два.
    if abs(amount - round(amount)) < 1e-9:
        return f"{sign}{amount:.0f}"
    if amount >= 1:
        return f"{sign}{amount:.1f}"
    if amount == 0:
        return "0"
    return f"{sign}{amount:.2f}"


def plural(count: int, one: str, few: str, many: str) -> str:
    """Russian counts agree with the number; "воспоминание(й)" is not text."""
    amount = abs(int(count))
    if amount % 100 // 10 == 1:
        return many
    last = amount % 10
    if last == 1:
        return one
    if last in (2, 3, 4):
        return few
    return many


def years(value: float) -> str:
    return f"{int(round(float(value)))}"
