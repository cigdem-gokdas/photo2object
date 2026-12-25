from photo2object import doctor
from photo2object.cli import main


def test_build_says_it_is_not_ready(capsys):
    assert main(["build"]) == 2
    assert "not implemented" in capsys.readouterr().err


def test_blender():
    assert doctor.check_blender("Blender 4.5.18 LTS").status == doctor.OK
    assert doctor.check_blender("Blender 3.6.0").status == doctor.FAIL
    assert doctor.check_blender(None).status == doctor.FAIL


def test_gpu_and_disk():
    assert doctor.check_gpu("8188\n").status == doctor.OK
    assert doctor.check_gpu("4096").status == doctor.WARN
    assert doctor.check_gpu(None).status == doctor.WARN
    assert doctor.check_disk(5).status == doctor.WARN


def test_report_fails_only_on_fail(capsys):
    assert doctor.report([doctor.Check("a", doctor.WARN, "x", "y")]) == 0
    assert doctor.report([doctor.Check("a", doctor.FAIL, "x", "y")]) == 1
