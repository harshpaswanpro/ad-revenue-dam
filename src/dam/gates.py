"""Minimum prices. The page repeats these sums in JavaScript, and a test pins the numbers both must give.

The file shows what buyers paid, not what an ad was worth to them. In a first-price auction buyers bid less than that.
"Headroom" is how much more they would have paid. It cannot be measured here, so every result is shown for several values.
An ad below the minimum still sells, at the minimum, if its price plus the headroom reaches it. Otherwise it goes unsold.
"""


def outcome(steps: list, minimum: float, headroom: float) -> dict:
    """steps holds [views, income] for each price step."""
    views = income = kept = raised = lost = now = 0.0
    for v, r in steps:
        if not v:
            continue
        price = 1000 * r / v
        views += v
        now += r
        if price >= minimum - 1e-9:
            kept += v
            income += r
        elif price * (1 + headroom) >= minimum - 1e-9:
            raised += v
            income += v * minimum / 1000
        else:
            lost += v
    return {"views": views, "now": now, "income": income, "untouched": kept, "raised": raised, "lost": lost}


def change(steps: list, minimum: float, headroom: float) -> float:
    o = outcome(steps, minimum, headroom)
    return 100 * (o["income"] / o["now"] - 1) if o["now"] else 0.0


def best(steps: list, choices: list[float], headroom: float, most_lost: float) -> float:
    """The minimum with the most income that leaves no more than most_lost of the ads unsold. The lowest one wins a tie."""
    top, found = 0.0, outcome(steps, 0.0, headroom)["income"]
    for m in choices:
        o = outcome(steps, m, headroom)
        if o["views"] and o["lost"] <= most_lost * o["views"] and o["income"] > found + 1e-9:
            top, found = m, o["income"]
    return top
