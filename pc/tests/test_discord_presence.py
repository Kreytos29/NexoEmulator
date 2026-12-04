import json
import struct

from nexoemulator.discord_presence import (
    LAUNCHER_PACKAGE,
    build_activity,
    decode_frame,
    encode_frame,
    foreground_package,
    parse_app_list,
)

DUMPSYS = """
  ResumedActivity: ActivityRecord{a1 u0 com.bandainamcoent.dblegends_ww/jp.co.dimps.trad.common.TRADMainActivity t43}
    topResumedActivity=ActivityRecord{fd5da82 u0 com.bandainamcoent.dblegends_ww/jp.co.dimps.trad.common.TRADMainActivity} t43}
"""

CONTENT_QUERY = (
    "Row: 0 package=com.bandainamcoent.dblegends_ww, activity=jp.co.dimps.trad.common.TRADMainActivity, label=DB LEGENDS, is_game=1\n"
    "Row: 1 package=com.android.settings, activity=com.android.settings.Settings, label=Settings, is_game=0\n"
)


def test_frame_roundtrip_uses_discord_ipc_layout():
    frame = encode_frame(1, {"cmd": "SET_ACTIVITY"})
    op, length = struct.unpack("<II", frame[:8])
    assert (op, length) == (1, len(frame) - 8)
    assert decode_frame(frame) == (1, {"cmd": "SET_ACTIVITY"})


def test_foreground_package_from_dumpsys():
    assert foreground_package(DUMPSYS) == "com.bandainamcoent.dblegends_ww"


def test_foreground_package_none_when_missing():
    assert foreground_package("nada por aquí") is None


def test_parse_app_list_from_launcher_provider():
    apps = parse_app_list(CONTENT_QUERY)
    assert apps["com.bandainamcoent.dblegends_ww"] == ("DB LEGENDS", True)
    assert apps["com.android.settings"] == ("Settings", False)


def test_activity_for_a_game_shows_its_name_and_start_time():
    activity = build_activity("com.bandainamcoent.dblegends_ww", {"com.bandainamcoent.dblegends_ww": ("DB LEGENDS", True)}, 1700000000)
    assert activity["details"] == "DB LEGENDS"
    assert activity["state"] == "en NexoEmulator"
    assert activity["timestamps"] == {"start": 1700000000}


def test_no_activity_on_home_or_for_non_games():
    apps = {"com.android.settings": ("Settings", False)}
    assert build_activity(LAUNCHER_PACKAGE, apps, 1) is None
    assert build_activity("com.android.settings", apps, 1) is None
    assert build_activity(None, apps, 1) is None
