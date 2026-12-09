"""Bakes a sculpt object into a carved field volume (spec 18 task 1.2, decision 008).

The volume covers the raw block with a small padding. Each texel holds, in 8 bits:

- R: `d`, signed distance to the authored surface (negative inside), clipped to `±d_max`;
- G: `c`, signed distance to the rough shape (blurred `d`, never inside the final surface: `c ≤ d`);
- B: `τ`, carve order of the nearest surface region, 0 cut first, 1 cut last.

Distances come from area-weighted surface samples (nearest sample, sign by the vote of the nearest normals), which
is accurate to about half a voxel for closed meshes. Pure: numpy and scipy, no file access.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.cluster.vq import kmeans2
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from music_world.models.domain.glb import ParsedModel

SCHEMA_ID = "music-world.forge-field.v1"
DEFAULT_SIZE = 96
BLOCK_MARGIN = 0.08  # share of the largest extent added round the object to make the block
PAD_VOXELS = 2  # empty voxels round the block, so its faces are inside the volume
D_MAX_SHARE = 0.3  # distances are clipped to this share of the largest volume extent
ROUGH_SIGMA_VOXELS = 3.0
TAU_SIGMA_VOXELS = 1.5
SIGN_NEIGHBOURS = 8
HEIGHT_BANDS = 4


@dataclass(frozen=True)
class BakedField:
    volume: np.ndarray  # (nz, ny, nx, 4) uint8, x fastest: the layout of a WebGL Data3DTexture
    meta: dict[str, Any]


def _quat_matrix(q: tuple[float, float, float, float]) -> np.ndarray:
    x, y, z, w = q
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def world_triangles(model: ParsedModel) -> np.ndarray:
    """Every triangle of the model in model space, shape (m, 3, 3), node transforms applied."""
    out: list[np.ndarray] = []

    def visit(index: int, parent: np.ndarray) -> None:
        node = model.nodes[index]
        local = np.eye(4)
        local[:3, :3] = _quat_matrix(node.rotation) * np.asarray(node.scale)
        local[:3, 3] = node.translation
        world = parent @ local
        if node.mesh is not None:
            mesh = model.meshes[node.mesh]
            pos = mesh.positions.astype(np.float64) @ world[:3, :3].T + world[:3, 3]
            out.append(pos[mesh.indices.astype(np.int64)])
        for child in node.children:
            visit(child, world)

    for root in model.roots:
        visit(root, np.eye(4))
    if not out:  # meshes not referenced by a node: take them as they are
        out = [m.positions.astype(np.float64)[m.indices.astype(np.int64)] for m in model.meshes]
    return np.concatenate(out)


def surface_samples(tris: np.ndarray, count: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Area-weighted points on the triangles and the unit normal of their triangle."""
    e1 = tris[:, 1] - tris[:, 0]
    e2 = tris[:, 2] - tris[:, 0]
    cross = np.cross(e1, e2)
    area = np.linalg.norm(cross, axis=1)
    keep = area > 1e-12
    tris, cross, area = tris[keep], cross[keep], area[keep]
    pick = rng.choice(len(tris), size=count, p=area / area.sum())
    u = rng.random(count)
    v = rng.random(count)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    t = tris[pick]
    points = t[:, 0] + u[:, None] * (t[:, 1] - t[:, 0]) + v[:, None] * (t[:, 2] - t[:, 0])
    normals = cross[pick] / area[pick, None]
    # A mesh wound inwards (negative enclosed volume) gets its normals flipped, so "outside" stays outside.
    if np.einsum("ij,ij->i", tris[:, 0], cross).sum() < 0:
        normals = -normals
    return points, normals


def _signed_distance(grid: np.ndarray, points: np.ndarray, normals: np.ndarray) -> np.ndarray:
    tree = cKDTree(points)
    dist, idx = tree.query(grid, k=SIGN_NEIGHBOURS, workers=-1)
    offsets = grid[:, None, :] - points[idx]
    votes = np.einsum("pkc,pkc->pk", offsets, normals[idx])
    outside = (np.sign(votes).sum(axis=1)) >= 0
    signed: np.ndarray = np.where(outside, dist[:, 0], -dist[:, 0])
    return signed


def _region_order(centroids: np.ndarray, low: float, high: float) -> np.ndarray:
    """Carve order: top band first, then down; inside a band, round the figure (azimuth)."""
    height = (centroids[:, 1] - low) / max(high - low, 1e-9)
    band = np.minimum((1 - height) * HEIGHT_BANDS, HEIGHT_BANDS - 1).astype(int)
    azimuth = np.arctan2(centroids[:, 2], centroids[:, 0])
    order = np.lexsort((azimuth, band))
    tau = np.empty(len(centroids))
    tau[order] = np.arange(len(centroids)) / max(len(centroids) - 1, 1)
    return tau


def _quantise(values: np.ndarray, limit: float) -> np.ndarray:
    return np.clip(np.rint((values / limit * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)


def bake_field(
    tris: np.ndarray, *, size: int = DEFAULT_SIZE, regions: int = 96, samples: int = 200_000, seed: int = 7
) -> BakedField:
    rng = np.random.default_rng(seed)
    lo = tris.reshape(-1, 3).min(axis=0)
    hi = tris.reshape(-1, 3).max(axis=0)
    margin = BLOCK_MARGIN * float((hi - lo).max())
    block_lo = np.array([lo[0] - margin, lo[1], lo[2] - margin])  # the object stands on the block's base
    block_hi = hi + margin
    voxel = float((block_hi - block_lo).max()) / (size - 2 * PAD_VOXELS)
    dims = np.maximum(np.ceil((block_hi - block_lo) / voxel).astype(int) + 2 * PAD_VOXELS, 4)
    vol_lo = (block_lo + block_hi) / 2 - dims * voxel / 2
    vol_hi = vol_lo + dims * voxel
    nx, ny, nz = (int(v) for v in dims)

    xs = vol_lo[0] + (np.arange(nx) + 0.5) * voxel
    ys = vol_lo[1] + (np.arange(ny) + 0.5) * voxel
    zs = vol_lo[2] + (np.arange(nz) + 0.5) * voxel
    gz, gy, gx = np.meshgrid(zs, ys, xs, indexing="ij")
    grid = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], axis=1)

    points, normals = surface_samples(tris, samples, rng)
    d_max = D_MAX_SHARE * float((vol_hi - vol_lo).max())
    d = np.clip(_signed_distance(grid, points, normals), -d_max, d_max).reshape(nz, ny, nx)
    c = np.minimum(gaussian_filter(d, ROUGH_SIGMA_VOXELS, mode="nearest"), d)

    k = min(regions, len(points))
    sub = points[rng.choice(len(points), size=min(len(points), 20_000), replace=False)]
    centroids, labels = kmeans2(sub, k, seed=int(seed), minit="++")
    used = np.unique(labels)
    centroids = centroids[used]
    tau_region = _region_order(centroids, float(lo[1]), float(hi[1]))
    _, nearest = cKDTree(centroids).query(grid, workers=-1)
    tau = gaussian_filter(tau_region[nearest].reshape(nz, ny, nx), TAU_SIGMA_VOXELS, mode="nearest")

    _, near_sample = cKDTree(points).query(centroids, k=32)
    region_normals = normals[near_sample].mean(axis=1)
    region_normals /= np.maximum(np.linalg.norm(region_normals, axis=1, keepdims=True), 1e-9)

    volume = np.empty((nz, ny, nx, 4), dtype=np.uint8)
    volume[..., 0] = _quantise(d, d_max)
    volume[..., 1] = _quantise(c, d_max)
    volume[..., 2] = np.clip(np.rint(tau * 255), 0, 255).astype(np.uint8)
    volume[..., 3] = 255
    half_min = float((block_hi - block_lo).min()) / 2
    meta: dict[str, Any] = {
        "schema": SCHEMA_ID,
        "size": [nx, ny, nz],
        "bounds": {"min": _r(vol_lo), "max": _r(vol_hi)},
        "block": {"min": _r(block_lo), "max": _r(block_hi)},
        "dMax": round(d_max, 6),
        "carveRadius": round(d_max + half_min, 6),
        "triangles": len(tris),
        "regions": [
            {"c": _r(cen), "n": _r(nor), "tau": round(float(t), 4)}
            for cen, nor, t in sorted(zip(centroids, region_normals, tau_region, strict=True), key=lambda r: r[2])
        ],
    }
    return BakedField(volume=volume, meta=meta)


def _r(v: np.ndarray) -> list[float]:
    return [round(float(x), 5) for x in v]
