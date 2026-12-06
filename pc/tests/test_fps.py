from nexoemulator.fps import FpsMeter, game_layer, parse_latency

LIST = """Display 0 name="Pantalla integrada"#3
37068f3 ActivityRecordInputSink com.dbl/x.Main#157
e89ce04 com.dbl/x.Main#158
TID:9#com.dbl/x.Main#163
TID:9#com.dbl/x.Main(BLAST)#164
TID:3#com.nexoemulator.launcher/.HomeActivity(BLAST)#90
"""

LATENCY = """5000000
100	1000	90
0	0	0
200	2000	190
300	9223372036854775807	290
"""


def test_picks_the_drawing_layer_of_the_game():
    assert game_layer(LIST, "com.dbl") == "TID:9#com.dbl/x.Main(BLAST)#164"
    assert game_layer(LIST, "com.otro") is None


def test_parses_present_times_skipping_pending_frames():
    assert parse_latency(LATENCY) == [1000, 2000]


MS = 1_000_000  # nanosegundos


def frames(start_ms, count, every_ms):
    return [int((start_ms + i * every_ms) * MS) for i in range(count)]


def test_fps_from_the_time_between_new_frames():
    meter = FpsMeter()
    meter.update(frames(0, 3, 5), now=10.0)  # primera mirada: solo marca el punto de partida
    assert meter.update(frames(0, 3, 5) + frames(15, 100, 5), now=11.0) == 200


def test_200_fps_even_if_the_128_frame_buffer_overflowed_between_looks():
    # A 200 FPS los 128 fotogramas que guarda SurfaceFlinger son solo 0,64 s: mirar cada ~1,6 s
    # pierde fotogramas, así que se mide por el tiempo entre ellos, no contándolos.
    meter = FpsMeter()
    meter.update(frames(0, 128, 5), now=10.0)
    assert meter.update(frames(1600, 128, 5), now=11.6) == 200


def test_60_fps_game():
    meter = FpsMeter()
    meter.update(frames(0, 10, 1000 / 60), now=10.0)
    assert meter.update(frames(1000, 60, 1000 / 60), now=11.0) == 60


def test_a_frozen_game_shows_zero_fps():
    meter = FpsMeter()
    meter.update(frames(0, 3, 5), now=10.0)
    assert meter.update(frames(0, 3, 5), now=11.0) == 0
