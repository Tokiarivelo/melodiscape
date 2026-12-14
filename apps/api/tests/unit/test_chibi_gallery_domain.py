"""Chibi gallery file names: one safe segment of a served type, never a path."""

from hypothesis import given
from hypothesis import strategies as st

from music_world.chibi_gallery.domain.model import is_safe_segment, media_type


def test_known_names() -> None:
    assert is_safe_segment("boy_120mm.glb") and is_safe_segment("gen8-boy")
    for bad in ("", ".", "..", ".hidden", "a/b", "a\\b", "a..b", "x" * 101, "é.png", "a b.png"):
        assert not is_safe_segment(bad), bad
    assert media_type("boy.GLB") == "model/gltf-binary"
    assert media_type("notes.md") is None and media_type("glb") is None and media_type("boy.stl") is None


@given(st.text(max_size=120))
def test_a_safe_segment_never_leaves_its_folder(name: str) -> None:
    if is_safe_segment(name):
        assert "/" not in name and "\\" not in name and ".." not in name and not name.startswith(".")
