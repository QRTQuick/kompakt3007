"""Matplotlib flight-path, forces, handling and fuel report."""

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D


def load_rows(path):
    with Path(path).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def make_report(path, save_path=None, show=True):
    rows = load_rows(path)
    if not rows:
        raise ValueError("the selected experiment has no telemetry rows yet")

    def values(key):
        return np.array([float(row.get(key, 0) or 0) for row in rows], dtype=float)

    t = values("time_s")
    east, north, altitude = values("east_m"), values("north_m"), values("altitude_m")
    speed_knots = values("tas_knots")
    speed_mps = values("tas_mps")
    fig = plt.figure(figsize=(15, 10), layout="constrained")
    fig.suptitle("UUZZUU Sim AeroEngine · T-01 Experiment Report", fontsize=16, weight="bold")

    path_ax = fig.add_subplot(2, 2, 1, projection="3d")
    path_ax.plot(east, north, altitude, color="#087f91", linewidth=2, label="trajectory")
    path_ax.scatter([east[-1]], [north[-1]], [altitude[-1]], color="#f39b35", s=35, label="latest")
    path_ax.set(xlabel="East (m)", ylabel="North (m)", zlabel="Altitude (m)", title="3D trajectory and force vectors")
    path_ax.legend(loc="upper left")

    # Sample a small set of points so lift, weight, drag and thrust remain legible.
    indexes = np.unique(np.linspace(0, len(rows) - 1, min(12, len(rows)), dtype=int))
    weight = values("weight_n")[indexes]
    lift_ratio = values("lift_n")[indexes] / np.maximum(weight, 1.0)
    drag_ratio = values("drag_n")[indexes] / np.maximum(weight, 1.0)
    thrust_ratio = values("thrust_n")[indexes] / np.maximum(weight, 1.0)
    heading = np.radians(values("heading_deg")[indexes])
    vector_length_m = 35.0
    path_ax.quiver(east[indexes], north[indexes], altitude[indexes],
                   np.zeros(len(indexes)), np.zeros(len(indexes)),
                   lift_ratio * vector_length_m, color="#22a06b", normalize=False,
                   arrow_length_ratio=0.25, linewidth=1.2)
    path_ax.quiver(east[indexes], north[indexes], altitude[indexes],
                   -np.sin(heading) * drag_ratio * vector_length_m,
                   -np.cos(heading) * drag_ratio * vector_length_m,
                   np.zeros(len(indexes)), color="#d35454", normalize=False,
                   arrow_length_ratio=0.25, linewidth=1.2)
    path_ax.quiver(east[indexes], north[indexes], altitude[indexes],
                   np.sin(heading) * thrust_ratio * vector_length_m,
                   np.cos(heading) * thrust_ratio * vector_length_m,
                   np.zeros(len(indexes)), color="#e69f24", normalize=False,
                   arrow_length_ratio=0.25, linewidth=1.2)
    path_ax.legend(handles=[
        Line2D([0], [0], color="#087f91", label="trajectory"),
        Line2D([0], [0], color="#22a06b", label="lift vector"),
        Line2D([0], [0], color="#d35454", label="drag vector"),
        Line2D([0], [0], color="#e69f24", label="thrust vector"),
    ], loc="upper left")

    speed_ax = fig.add_subplot(2, 2, 2)
    speed_ax.plot(t, speed_knots, color="#087f91", label="TAS (knots)")
    speed_ax.set(xlabel="Time (s)", ylabel="Speed (knots)", title="Speed and altitude")
    altitude_ax = speed_ax.twinx()
    altitude_ax.plot(t, altitude, color="#8c68b4", label="Altitude (m)")
    altitude_ax.set_ylabel("Altitude (m)")
    speed_ax.legend(loc="upper left")
    altitude_ax.legend(loc="upper right")

    force_ax = fig.add_subplot(2, 2, 3)
    for key, label, color in (("lift_n", "Lift", "#22a06b"), ("drag_n", "Drag", "#d35454"),
                              ("thrust_n", "Thrust", "#e69f24"), ("weight_n", "Weight", "#576574")):
        force_ax.plot(t, values(key) / 1000, label=label, color=color)
    force_ax.set(xlabel="Time (s)", ylabel="Force (kN)", title="Aerodynamic and engine forces")
    force_ax.legend(ncol=2)

    other_ax = fig.add_subplot(2, 2, 4)
    other_ax.plot(t, values("roll_deg"), label="Roll (deg)", color="#2878b5")
    other_ax.plot(t, values("pitch_deg"), label="Pitch (deg)", color="#c87529")
    other_ax.plot(t, values("fuel_fraction") * 100, label="Fuel (%)", color="#228b66")
    other_ax.plot(t, values("load_factor_g"), label="Load factor (g)", color="#ab4e86")
    other_ax.set(xlabel="Time (s)", title="Attitude, load and fuel")
    other_ax.legend(ncol=2)
    fig.text(0.5, 0.005, "Research approximation. Force arrows are scaled relative to weight for display.",
             ha="center", color="#666666")
    if save_path:
        fig.savefig(save_path, dpi=160, bbox_inches="tight")
    if show:
        plt.show()
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="experiment CSV file")
    parser.add_argument("--save", type=Path, help="save report image instead of opening a window")
    args = parser.parse_args()
    make_report(args.csv, save_path=args.save, show=args.save is None)


if __name__ == "__main__":
    main()
