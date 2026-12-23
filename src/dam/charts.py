"""Charts for the README."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, SOFT, AMBER, TEAL, GREY = "#12343b", "#55707a", "#c96f00", "#00798c", "#a9b8bd"


def _axes(title: str, note: str, tall: float = 4.2, left: float = 0.09):
    fig, ax = plt.subplots(figsize=(9, tall), dpi=150)
    fig.subplots_adjust(top=1 - 0.9 / tall, bottom=0.65 / tall, left=left, right=0.96)
    fig.text(0.02, 1 - 0.31 / tall, title, fontsize=14, fontweight="bold", color=INK)
    fig.text(0.02, 1 - 0.6 / tall, note, fontsize=10, color=SOFT)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#cbd6d9")
    ax.tick_params(colors=SOFT, length=0)
    return fig, ax


def _save(fig, out: Path) -> None:
    fig.savefig(out, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def draw(found: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    fig, ax = _axes("Raising minimum prices barely helps, and can cost a lot", "Change in income on 22 to 30 June, after choosing the best minimums on 1 to 21 June", 6.0, 0.24)
    at, ticks = 0.0, []
    for name, plans in found["plans"].items():
        ax.text(-0.01, at, f"One for each {name}", transform=ax.get_yaxis_transform(), ha="right", va="center", color=INK, fontweight="bold")
        for x in plans:
            at += 1
            ticks.append((at, f"Buyers would pay {100 * x['headroom']:.0f}% more"))
            for dy, v, color in ((-0.19, x["later"], TEAL), (0.19, x["later_if_nobody_pays"], GREY)):
                ax.barh(at + dy, v, 0.36, color=color)
                ax.text(min(v, 0) - 0.08, at + dy, f"{v:+.2f}%".replace("+0.00", "0.00").replace("-0.00", "0.00"), ha="right", va="center", fontsize=9, color=INK)
        at += 1.2
    ax.axvline(0, color="#8fa3a9", linewidth=1)
    ax.set_yticks([y for y, _ in ticks], [t for _, t in ticks], color=INK)
    ax.set_xticks([])
    values = [v for plans in found["plans"].values() for x in plans for v in (x["later"], x["later_if_nobody_pays"])]
    ax.set_xlim(min(values) * 1.15 - 0.1, max(max(values), 0) + 0.2)
    ax.set_ylim(at - 0.4, -0.5)
    boxes = [plt.Rectangle((0, 0), 1, 1, color=x) for x in (TEAL, GREY)]
    ax.legend(handles=boxes, labels=["If buyers really would pay that much more", "If they would not"], frameon=False, loc="upper left", labelcolor=INK)
    _save(fig, out / "minimums.png")
    b = found["buyers"][:8]
    fig, ax = _axes("One buyer brings in most of the money", "Share of June income by ad buyer", 4.0, 0.14)
    ax.barh(range(len(b)), [x["share"] for x in b], color=[AMBER] + [GREY] * (len(b) - 1), height=0.68)
    for i, x in enumerate(b):
        ax.text(x["share"] + 0.8, i, f"{x['share']:.1f}%", va="center", color=INK, fontweight="bold" if not i else "normal")
    ax.set_yticks(range(len(b)), [f"Buyer {x['buyer']}" for x in b], color=INK)
    ax.set_xticks([])
    ax.invert_yaxis()
    _save(fig, out / "buyers.png")

    m = [x for x in found["attention_by_site"] if x["match"] is not None]
    fig, ax = _axes("Do ads that people see earn more? Not reliably", "How closely price follows visibility inside each website. 1 is a perfect match, 0 is none, below 0 is the reverse")
    ax.bar(range(len(m)), [x["match"] for x in m], color=[TEAL if x["match"] > 0 else AMBER for x in m], width=0.66)
    for i, x in enumerate(m):
        ax.text(i, x["match"] + (0.03 if x["match"] > 0 else -0.03), f"{x['match']:.2f}", ha="center", va="bottom" if x["match"] > 0 else "top", color=INK)
    ax.axhline(0, color="#cbd6d9", linewidth=1)
    ax.set_xticks(range(len(m)), [f"Site {x['site']}" for x in m], color=INK)
    ax.set_yticks([])
    ax.set_ylim(-1, 1.05)
    _save(fig, out / "visibility.png")
