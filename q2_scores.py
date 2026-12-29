"""Fetch test scores from an API, work out the averages and draw a bar chart.

    python mock_scores_api.py                (in a second terminal)
    python q2_scores.py --out scores.png
"""

import argparse
import sys
from collections import defaultdict
from statistics import mean

import matplotlib

matplotlib.use("Agg")  # draw to a file, no window needed
import matplotlib.pyplot as plt
import requests

API_URL = "http://127.0.0.1:8765/scores"
BAR, INK, MUTED = "#257de0", "#191919", "#666666"


def fetch_scores(url):
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def averages(rows):
    """Return (average per student, average of all scores). Missing scores are left out."""
    by_student = defaultdict(list)
    for row in rows:
        if row["score"] is not None:
            by_student[row["student"]].append(row["score"])
    if not by_student:
        raise ValueError("the API returned no scores")
    all_scores = [score for scores in by_student.values() for score in scores]
    return {name: mean(scores) for name, scores in by_student.items()}, mean(all_scores)


def draw_chart(per_student, overall, path):
    ranked = sorted(per_student.items(), key=lambda item: item[1], reverse=True)
    names, values = zip(*ranked)

    figure, axes = plt.subplots(figsize=(7.5, 4.2), layout="constrained")
    bars = axes.bar(names, values, width=0.55, color=BAR)
    axes.bar_label(bars, fmt="%.1f", padding=3, color=INK)
    axes.axhline(overall, color=MUTED, linewidth=1.2, linestyle="--")
    axes.annotate(
        f"All scores: {overall:.1f}", xy=(1, overall), xycoords=("axes fraction", "data"),
        xytext=(-4, 4), textcoords="offset points", ha="right", color=MUTED,
    )
    axes.set_ylim(0, 100)
    axes.set_ylabel("Average score (out of 100)", color=MUTED)
    axes.set_title("Average test score per student", loc="left", color=INK)
    axes.spines[["top", "right"]].set_visible(False)
    axes.tick_params(length=0, colors=MUTED)
    figure.savefig(path, dpi=200)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=API_URL)
    parser.add_argument("--out", default="scores.png")
    args = parser.parse_args()

    try:
        per_student, overall = averages(fetch_scores(args.url))
    except (requests.RequestException, ValueError) as error:
        sys.exit(f"Could not get scores: {error}")

    for name, value in per_student.items():
        print(f"{name:<10}{value:6.1f}")
    print(f"{'All scores':<10}{overall:6.1f}")
    draw_chart(per_student, overall, args.out)
    print(f"Chart saved to {args.out}")


if __name__ == "__main__":
    main()
