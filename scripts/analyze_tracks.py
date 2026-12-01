"""Compare RTKLIB GPST solutions in WGS84 latitude, longitude and height."""

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
import json
from math import cos, isfinite, radians, sin, sqrt
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

WGS84_A = 6_378_137.0
WGS84_E2 = 6.694379990141316e-3
QUALITY = {
    1: ("Fixed RTK", "#288461"),
    2: ("Float RTK", "#c56b00"),
    3: ("SBAS", "#78569d"),
    4: ("DGPS", "#2769a6"),
    5: ("Standalone", "#6c5bb5"),
    6: ("PPP", "#733246"),
}


@dataclass(frozen=True)
class Position:
    time: datetime
    latitude: float
    longitude: float
    height: float
    quality: int
    satellites: int


def load_solution(path: Path) -> list[Position]:
    positions = []
    with path.open(encoding="ascii") as source:
        for line_number, line in enumerate(source, 1):
            line = line.strip()
            if not line or line.startswith("%"):
                continue
            fields = line.split()
            try:
                date, time, lat, lon, height, quality, satellites = fields[:7]
                time_format = "%Y/%m/%d %H:%M:%S" + (".%f" if "." in time else "")
                time = datetime.strptime(f"{date} {time}", time_format)
                lat, lon, height = map(float, (lat, lon, height))
                if not (
                    -90 <= lat <= 90
                    and -180 <= lon <= 180
                    and isfinite(height)
                ):
                    raise ValueError("invalid WGS84 coordinate")
                point = Position(time, lat, lon, height, int(quality), int(satellites))
            except ValueError as error:
                raise ValueError(f"{path}:{line_number}: expected a GPST LLH row ({error})") from error
            if positions and point.time <= positions[-1].time:
                raise ValueError(f"{path}:{line_number}: epochs must be strictly increasing")
            positions.append(point)
    if not positions:
        raise ValueError(f"{path}: no solution rows")
    return positions


def earth_centered(point: Position) -> tuple[float, float, float]:
    latitude, longitude = radians(point.latitude), radians(point.longitude)
    radius = WGS84_A / sqrt(1 - WGS84_E2 * sin(latitude) ** 2)
    return (
        (radius + point.height) * cos(latitude) * cos(longitude),
        (radius + point.height) * cos(latitude) * sin(longitude),
        (radius * (1 - WGS84_E2) + point.height) * sin(latitude),
    )


def east_north(track: list[Position], origin: Position) -> list[tuple[float, float]]:
    latitude, longitude = radians(origin.latitude), radians(origin.longitude)
    x0, y0, z0 = earth_centered(origin)
    offsets = []
    for point in track:
        x, y, z = earth_centered(point)
        dx, dy, dz = x - x0, y - y0, z - z0
        east = -sin(longitude) * dx + cos(longitude) * dy
        north = (
            -sin(latitude) * (cos(longitude) * dx + sin(longitude) * dy)
            + cos(latitude) * dz
        )
        offsets.append((east, north))
    return offsets


def summarize(track: list[Position], offsets: list[tuple[float, float]]) -> dict:
    start, end = track[0].time, track[-1].time
    east, north = zip(*offsets)
    counts = Counter(point.quality for point in track)
    return {
        "epochs": len(track),
        "start_gpst": start.isoformat(sep=" ", timespec="milliseconds"),
        "end_gpst": end.isoformat(sep=" ", timespec="milliseconds"),
        "duration_seconds": (end - start).total_seconds(),
        "quality_counts_by_code": dict(sorted(counts.items())),
        "median_satellites": median(point.satellites for point in track),
        "east_span_m": round(max(east) - min(east), 3),
        "north_span_m": round(max(north) - min(north), 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--track", metavar=("LABEL", "POS_FILE"), nargs=2, action="append", required=True,
        help="Repeat for each solution. The first solution's first epoch defines the origin.",
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    tracks = {}
    for label, filename in args.track:
        if label in tracks:
            parser.error(f"duplicate track label {label}")
        try:
            tracks[label] = load_solution(Path(filename))
        except (OSError, ValueError) as error:
            parser.error(str(error))

    origin = next(iter(tracks.values()))[0]
    fig, axes = plt.subplots(
        1, len(tracks), figsize=(4.1 * len(tracks), 4.7),
        sharex=True, sharey=True, squeeze=False, layout="constrained",
    )
    summaries = {}
    used_qualities = set()
    for axis, (index, (label, track)) in zip(axes[0], enumerate(tracks.items())):
        offsets = east_north(track, origin)
        summaries[label] = summarize(track, offsets)
        axis.plot(*zip(*offsets), color="#9ea7b3", linewidth=0.65, zorder=1)
        for code in sorted({point.quality for point in track}):
            used_qualities.add(code)
            colored = [offset for point, offset in zip(track, offsets) if point.quality == code]
            _, color = QUALITY.get(code, (f"Q={code}", "#343434"))
            axis.scatter(*zip(*colored), color=color, s=3.5, linewidths=0, zorder=2)
        axis.scatter(*offsets[0], s=55, marker="x", color="#232932", zorder=3)
        axis.set_title(label)
        axis.set_xlabel("East (m)")
        if index == 0:
            axis.set_ylabel("North (m)")
        axis.set_aspect("equal", adjustable="box")
        axis.grid(color="#dde2e7", linewidth=0.7)
        axis.set_axisbelow(True)

    handles = [
        Line2D([], [], marker="o", linestyle="none", color=color, label=f"{name} (Q={code})")
        for code in sorted(used_qualities)
        for name, color in [QUALITY.get(code, ("Unknown", "#343434"))]
    ]
    handles.append(Line2D([], [], marker="x", linestyle="none", color="#232932", label="Start"))
    fig.suptitle("AAE4203 GNSS ground tracks", fontsize=15, fontweight="bold")
    fig.legend(handles=handles, loc="outside lower center", ncols=min(4, len(handles)), frameon=False)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output_dir / "ground-tracks.png", dpi=170)
    plt.close(fig)
    summary = {"origin": "First epoch of the first track", "tracks": summaries}
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
