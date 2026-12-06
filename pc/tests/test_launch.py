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


from nexoemulator.launch import internal_problem_button

DIALOG = """<hierarchy><node text="" bounds="[0,0][1920,1080]">
<node text="Sistema Android" bounds="[572,470][800,500]"/>
<node text="Existe un problema interno con el dispositivo. Comunícate con el fabricante para obtener más información." bounds="[572,510][1340,560]"/>
<node text="Aceptar" resource-id="android:id/button1" bounds="[1270,575][1360,620]"/>
</node></hierarchy>"""


def test_finds_the_accept_button_of_the_internal_problem_dialog():
    assert internal_problem_button(DIALOG) == (1315, 597)


def test_english_android_too():
    english = DIALOG.replace("Existe un problema interno con el dispositivo", "There's an internal problem with your device").replace("Aceptar", "OK")
    assert internal_problem_button(english) == (1315, 597)


def test_does_nothing_on_other_screens():
    assert internal_problem_button('<hierarchy><node text="Aceptar" bounds="[0,0][10,10]"/></hierarchy>') is None
    assert internal_problem_button("") is None


from nexoemulator.launch import WindowWatch


def test_closing_the_window_closes_the_emulator():
    watch = WindowWatch(missing_needed=3)
    assert not watch.closed(present=True)
    assert not watch.closed(present=False)
    assert not watch.closed(present=False)
    assert watch.closed(present=False)


def test_not_closed_before_the_window_ever_appeared():
    watch = WindowWatch(missing_needed=3)
    assert not any(watch.closed(present=False) for _ in range(10))


def test_a_brief_flicker_does_not_close_it():
    watch = WindowWatch(missing_needed=3)
    watch.closed(present=True)
    watch.closed(present=False)
    assert not watch.closed(present=True)
    assert not watch.closed(present=False)
