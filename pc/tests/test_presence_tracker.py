import subprocess

from nexoemulator.discord_presence import RESEND_SECONDS, UNKNOWN_RETRY_SECONDS, PresenceTracker

DBL = "com.bandainamcoent.dblegends_ww"
DUMPSYS_DBL = f"topResumedActivity=ActivityRecord{{fd5 u0 {DBL}/x.Main}} t43}}"
LIST = f"Row: 0 package={DBL}, activity=x.Main, label=DB LEGENDS, is_game=1\n"


class FakeAdb:
    def __init__(self, dumpsys=DUMPSYS_DBL, content=LIST):
        self.dumpsys, self.content, self.calls = dumpsys, content, []

    def __call__(self, *args):
        self.calls.append(args)
        if args[0] == "connect":
            return ""
        if args[1] == "dumpsys":
            return self.dumpsys
        if isinstance(self.content, Exception):
            raise self.content
        return self.content


class FakeDiscord:
    def __init__(self):
        self.sent, self.fail = [], False

    def set_activity(self, activity):
        if self.fail:
            raise OSError("Discord cerrado")
        self.sent.append(activity)


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def make(adb=None, discord=None):
    clock = Clock()
    adb, discord = adb or FakeAdb(), discord or FakeDiscord()
    return PresenceTracker(adb, discord, clock), adb, discord, clock


def test_shows_game_once():
    tracker, _adb, discord, _ = make()
    tracker.tick()
    tracker.tick()
    assert [a["details"] for a in discord.sent] == ["DB LEGENDS"]


def test_content_query_timeout_does_not_crash():
    tracker, _adb, discord, _ = make(adb=FakeAdb(content=subprocess.TimeoutExpired("adb", 10)))
    tracker.tick()  # no lanza
    assert all(activity is None for activity in discord.sent)  # como mucho, borra la presencia


def test_unknown_package_is_not_requeried_every_tick():
    adb = FakeAdb(dumpsys="topResumedActivity=ActivityRecord{1 u0 com.android.systemui/x.Y} t1}")
    tracker, _, _, clock = make(adb=adb)
    for _ in range(5):
        tracker.tick()
        clock.t += 5
    assert sum(1 for c in adb.calls if "content" in c) == 1
    clock.t += UNKNOWN_RETRY_SECONDS
    tracker.tick()
    assert sum(1 for c in adb.calls if "content" in c) == 2


def test_reconnects_adb_when_waydroid_does_not_answer():
    adb = FakeAdb(dumpsys="")
    tracker, _, _, _ = make(adb=adb)
    tracker.tick()
    assert ("connect",) in adb.calls


def test_resends_presence_periodically_in_case_discord_restarted():
    tracker, _, discord, clock = make()
    tracker.tick()
    clock.t += RESEND_SECONDS
    tracker.tick()
    assert len(discord.sent) == 2


def test_retries_after_discord_failure():
    discord = FakeDiscord()
    discord.fail = True
    tracker, _, _, _ = make(discord=discord)
    tracker.tick()
    discord.fail = False
    tracker.tick()
    assert [a["details"] for a in discord.sent] == ["DB LEGENDS"]
