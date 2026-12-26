import json

import numpy as np
import pytest
from PIL import Image

from photo2object import cli, cutout, preview, shape
from photo2object.camera import Camera
from photo2object.size import Source, parse_evidence, parse_reference


def test_sizes_on_the_command_line():
    e = parse_evidence("height=70cm..80cm", Source.TYPICAL)
    assert e.axis == "height" and (e.low, e.high) == pytest.approx((0.7, 0.8)) and 0.7 < e.metres < 0.8
    assert parse_evidence("Width=12 in", Source.MEASURED).metres == pytest.approx(0.3048)
    for bad in ("75cm", "height", "size=3cm", "height=3"):
        with pytest.raises(ValueError):
            parse_evidence(bad, Source.MEASURED)
    with pytest.raises(ValueError, match="range"):
        parse_evidence("height=75cm", Source.TYPICAL)


def test_a_card_beside_a_mug():
    mug = Camera(15, 20, 6.0, (0.0, 0.0, 0.0), 1.2, 300, 400, 300)        # 2 units high, a unit is 5 cm
    ends = mug.px(np.array([[-3.0, -1, 0.4], [-3 + 0.0856 / 0.05, -1, 0.4]]))[:, :2]
    card = parse_reference("card=" + ",".join(map(str, ends.ravel())))
    e = card.evidence(2.0, mug, -1.0)                         # lying on the table, further off and at an angle
    assert e.metres == pytest.approx(0.1) and e.low < 0.1 < e.high and e.source is Source.REFERENCE
    card = parse_reference("upright card=100,100,185.6,100")
    e = card.evidence(2.0, mug, -1.0)
    assert e.metres == pytest.approx(2.0 / (85.6 * 1.2 / 300) * 0.0856)
    assert parse_reference("30cm=0,0,0,300").metres == pytest.approx(0.3)
    for bad in ("card", "card=1,2,3", "card=5,5,6,6", "spoon=0,0,0,99"):
        with pytest.raises(ValueError):
            parse_reference(bad)


def test_one_object_of_several():
    a = np.zeros((100, 200))
    a[20:80, 10:60] = 1
    a[40:60, 120:150] = 1
    assert cutout.one_object(a)[:, 100:].sum() == 0
    assert cutout.one_object(a, (110, 30, 160, 70))[:, :100].sum() == 0
    with pytest.raises(cutout.CutoutError):
        cutout.one_object(a, (70, 0, 100, 100))
    with pytest.raises(cutout.CutoutError):
        cutout.one_object(0 * a)
    assert not cutout.touches_edge(a)
    a[90:, :50] = 1
    assert cutout.touches_edge(a)


def test_a_tight_box_does_not_trim_the_object():
    a = np.zeros((200, 200))
    a[20:180, 20:180] = 1
    assert cutout.one_object(a, (30, 30, 170, 170)).sum() == a.sum()
    small = (60, 60, 140, 140)
    assert cutout.cut_by(cutout.one_object(a, small), small)
    assert not cutout.cut_by(a, (20, 20, 180, 180))


def test_the_condition_image_is_the_object_on_white():
    rgb, alpha = np.zeros((100, 100, 3)), np.zeros((100, 100))
    alpha[30:50, 10:90] = 1
    img = np.asarray(shape.condition(rgb, alpha))
    assert img.shape == (96, 96, 3) and img[0].min() == 255 and img[48, 48].max() == 0


def test_no_size_is_refused_before_any_work(tmp_path, capsys):
    Image.new("RGB", (50, 50)).save(tmp_path / "a.png")
    assert cli.main(["build", str(tmp_path / "a.png"), "-o", str(tmp_path / "o")]) == 1
    assert "how big" in capsys.readouterr().err and not (tmp_path / "o").exists()


def test_the_preview_is_complete(tmp_path):
    (tmp_path / "m.glb").write_bytes(b"glTF")
    report = {"name": "<mug>", "metres": {"width": 0.1, "height": 0.09, "depth": 0.08}, "size_from": "typical",
              "size_axis": "height"}
    page = preview.write(tmp_path / "p.html", tmp_path / "m.glb", report).read_text(encoding="utf-8")
    assert "@" not in page.replace("three@", "") and "&lt;mug&gt;" in page and json.dumps(report["metres"]) in page
