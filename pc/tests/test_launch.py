from nexoemulator.launch import IdleInhibit


class FakeRunner:
    def __init__(self, enabled):
        self.enabled, self.calls = enabled, []

    def __call__(self, *args):
        self.calls.append(args)
        if args[-1] == "isEnabled":
            return "true" if self.enabled else "false"
        self.enabled = args[-1] == "enable"
        return ""


def test_inhibits_idle_while_playing_and_restores_afterwards():
    run = FakeRunner(enabled=False)
    inhibit = IdleInhibit(run)
    inhibit.start()
    assert run.enabled
    inhibit.stop()
    assert not run.enabled


def test_leaves_it_on_if_the_user_already_had_it_on():
    run = FakeRunner(enabled=True)
    inhibit = IdleInhibit(run)
    inhibit.start()
    inhibit.stop()
    assert run.enabled
