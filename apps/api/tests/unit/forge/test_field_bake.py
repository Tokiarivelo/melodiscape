"""18-music-forge task 1.2: the baked field matches the mesh (requirement 2.5)."""

import numpy as np
import pytest

from music_world.forge.domain.field_bake import bake_field

RADIUS = 0.5
CENTRE = np.array([0.0, 0.6, 0.0])


def sphere(rings: int = 24, segments: int = 32) -> np.ndarray:
    theta = np.linspace(0, np.pi, rings + 1)
    phi = np.linspace(0, 2 * np.pi, segments + 1)
    pts = np.array([[np.sin(t) * np.cos(p), np.cos(t), np.sin(t) * np.sin(p)] for t in theta for p in phi])
    pts = pts * RADIUS + CENTRE
    tris = []
    for i in range(rings):
        for j in range(segments):
            a, b = i * (segments + 1) + j, i * (segments + 1) + j + 1
            c, d = a + segments + 1, b + segments + 1
            tris += [[pts[a], pts[c], pts[b]], [pts[b], pts[c], pts[d]]]
    return np.array(tris)


@pytest.fixture(scope="module")
def baked():
    return bake_field(sphere(), size=40, regions=24, samples=40_000)


def decode(baked, channel: int) -> np.ndarray:
    return (baked.volume[..., channel].astype(float) / 255 - 0.5) * 2 * baked.meta["dMax"]


def centres(baked) -> np.ndarray:
    nx, ny, nz = baked.meta["size"]
    lo = np.array(baked.meta["bounds"]["min"])
    voxel = (np.array(baked.meta["bounds"]["max"]) - lo) / [nx, ny, nz]
    gz, gy, gx = np.meshgrid(np.arange(nz), np.arange(ny), np.arange(nx), indexing="ij")
    return np.stack([gx, gy, gz], axis=-1) * voxel + lo + voxel / 2


def test_distance_matches_the_sphere(baked):
    nx, ny, nz = baked.meta["size"]
    voxel = (baked.meta["bounds"]["max"][0] - baked.meta["bounds"]["min"][0]) / nx
    exact = np.linalg.norm(centres(baked) - CENTRE, axis=-1) - RADIUS
    d = decode(baked, 0)
    near = np.abs(exact) < 3 * voxel
    assert np.abs(d[near] - exact[near]).max() < voxel  # requirement 2.5: within one voxel
    assert (np.sign(d[np.abs(exact) > voxel]) == np.sign(exact[np.abs(exact) > voxel])).mean() > 0.999


def test_rough_never_cuts_into_the_final_surface(baked):
    assert (baked.volume[..., 1].astype(int) <= baked.volume[..., 0].astype(int)).all()


def test_block_and_regions(baked):
    meta = baked.meta
    assert meta["block"]["min"][1] == pytest.approx(CENTRE[1] - RADIUS, abs=1e-3)  # stands on the block's base
    assert all(lo < bmin for lo, bmin in zip(meta["bounds"]["min"], meta["block"]["min"], strict=True))
    taus = [r["tau"] for r in meta["regions"]]
    assert taus == sorted(taus) and taus[0] == 0 and taus[-1] == 1
    top = max(meta["regions"], key=lambda r: r["c"][1])
    assert top["tau"] < 0.5  # carved from the top down
    assert baked.volume.shape == (*meta["size"][::-1], 4)


def test_deterministic():
    a = bake_field(sphere(8, 12), size=16, regions=8, samples=4_000)
    b = bake_field(sphere(8, 12), size=16, regions=8, samples=4_000)
    assert np.array_equal(a.volume, b.volume) and a.meta == b.meta
