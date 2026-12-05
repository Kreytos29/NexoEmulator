import zipfile
from pathlib import Path

from nexoemulator.install_apk import adb_commands, bundle_contents, classify, failure_reason


def test_classify_by_extension():
    assert classify(Path("juego.apk")) == "apk"
    assert classify(Path("Juego.XAPK")) == "bundle"
    assert classify(Path("a.apks")) == "bundle"
    assert classify(Path("a.apkm")) == "bundle"
    assert classify(Path("foto.png")) is None


def test_bundle_contents_finds_apks_and_obb(tmp_path):
    (tmp_path / "base.apk").write_bytes(b"x")
    (tmp_path / "config.arm64_v8a.apk").write_bytes(b"x")
    obb = tmp_path / "Android/obb/com.juego.genial"
    obb.mkdir(parents=True)
    (obb / "main.1.com.juego.genial.obb").write_bytes(b"x")
    (tmp_path / "icon.png").write_bytes(b"x")
    apks, obbs = bundle_contents(tmp_path)
    assert [p.name for p in apks] == ["base.apk", "config.arm64_v8a.apk"]
    assert [(pkg, p.name) for pkg, p in obbs] == [("com.juego.genial", "main.1.com.juego.genial.obb")]


def test_commands_for_a_single_apk():
    assert adb_commands([Path("/d/juego.apk")], []) == [["install", "-r", "-g", "/d/juego.apk"]]


def test_commands_for_a_split_bundle_with_obb():
    commands = adb_commands([Path("/t/base.apk"), Path("/t/split.apk")],
                            [("com.juego", Path("/t/Android/obb/com.juego/main.obb"))])
    assert commands[0] == ["shell", "mkdir", "-p", "/sdcard/Android/obb/com.juego"]
    assert commands[1] == ["push", "/t/Android/obb/com.juego/main.obb", "/sdcard/Android/obb/com.juego/main.obb"]
    assert commands[2] == ["install-multiple", "-r", "-g", "/t/base.apk", "/t/split.apk"]


def test_failure_reason_is_readable():
    out = "Performing Streamed Install\nadb: failed to install x.apk: Failure [INSTALL_FAILED_NO_MATCHING_ABIS: ...]"
    assert "procesador" in failure_reason(out)
    assert "INSTALL_FAILED_OLDER_SDK" in failure_reason("Failure [INSTALL_FAILED_OLDER_SDK]") or \
        "Android" in failure_reason("Failure [INSTALL_FAILED_OLDER_SDK]")
