#!/usr/bin/env python3
"""Zero-dependency procedural generator for a watertight axis-aligned box OBJ mesh."""

from __future__ import annotations

import argparse
from pathlib import Path


def write_watertight_box_obj(
    out_path: Path,
    size_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0),
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    sx, sy, sz = size_xyz
    ox, oy, oz = origin
    verts = [
        (ox, oy, oz),
        (ox + sx, oy, oz),
        (ox + sx, oy + sy, oz),
        (ox, oy + sy, oz),
        (ox, oy, oz + sz),
        (ox + sx, oy, oz + sz),
        (ox + sx, oy + sy, oz + sz),
        (ox, oy + sy, oz + sz),
    ]
    # 1-based triangular faces with consistent outward right-hand winding.
    faces = [
        (1, 3, 2), (1, 4, 3),  # bottom (z = oz)
        (5, 6, 7), (5, 7, 8),  # top (z = oz + sz)
        (1, 2, 6), (1, 6, 5),  # front (y = oy)
        (2, 3, 7), (2, 7, 6),  # right (x = ox + sx)
        (3, 4, 8), (3, 8, 7),  # back (y = oy + sy)
        (4, 1, 5), (4, 5, 8),  # left (x = ox)
    ]
    lines = ["# Procedural watertight box OBJ"]
    lines.extend(f"v {x:.6g} {y:.6g} {z:.6g}" for x, y, z in verts)
    lines.extend(f"f {a} {b} {c}" for a, b, c in faces)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a watertight box OBJ mesh.")
    parser.add_argument("--out", default="beacon.obj", help="Output .obj path")
    parser.add_argument("--size", type=float, nargs=3, default=(1.0, 1.0, 1.0), metavar=("SX", "SY", "SZ"))
    parser.add_argument("--origin", type=float, nargs=3, default=(0.0, 0.0, 0.0), metavar=("OX", "OY", "OZ"))
    args = parser.parse_args()
    write_watertight_box_obj(Path(args.out), tuple(args.size), tuple(args.origin))


if __name__ == "__main__":
    main()
