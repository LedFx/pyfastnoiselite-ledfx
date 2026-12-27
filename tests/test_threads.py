"""One instance shared between threads keeps its settings and its batches consistent."""

import os
import subprocess
import sys
import sysconfig
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from pyfastnoiselite.pyfastnoiselite import (
    CellularDistanceFunction,
    CellularReturnType,
    DomainWarpType,
    FastNoiseLite,
    FractalType,
    NoiseType,
    RotationType3D,
)

# The tests with a sleep aim one thread at the middle of another one's call. On a
# slow machine they can miss it and pass, but they never fail because of timing.

FREE_THREADED = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))

# Valid values for each of the settings
SETTINGS = {
    "seed": [1, 2, 3],
    "frequency": [0.1, 0.2],
    "noise_type": list(NoiseType),
    "rotation_type_3d": list(RotationType3D),
    "fractal_type": list(FractalType),
    "fractal_octaves": [1, 3, 5],
    "fractal_lacunarity": [1.5, 2.0],
    "fractal_gain": [0.25, 0.5],
    "fractal_weighted_strength": [0.0, 1.0],
    "fractal_ping_pong_strength": [1.0, 2.0],
    "cellular_distance_function": list(CellularDistanceFunction),
    "cellular_return_type": list(CellularReturnType),
    "cellular_jitter": [0.5, 1.0],
    "domain_warp_type": list(DomainWarpType),
    "domain_warp_amp": [1.0, 2.0],
}


def random_coords(dimensions, count):
    rng = np.random.default_rng(0)
    return rng.random((dimensions, count), dtype=np.float32) * 100


def test_import_leaves_the_gil_as_it_was():
    # A free-threaded build whose import turns the GIL back on fails here;
    # it is never skipped. PYTHON_GIL would override what the module declares.
    code = (
        "import sys\n"
        "import pyfastnoiselite.pyfastnoiselite\n"
        "print(getattr(sys, '_is_gil_enabled', lambda: True)())\n"
    )
    env = {k: v for k, v in os.environ.items() if k != "PYTHON_GIL"}
    result = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == str(not FREE_THREADED)


def test_racing_setters_leave_matching_noise():
    for _ in range(3):
        shared = FastNoiseLite()
        shared.fractal_type = FractalType.FractalType_FBm
        shared.fractal_lacunarity = 1.0
        # Makes the setters below slow: each one sums a series over the octaves
        shared.fractal_octaves = 50_000_000
        started = threading.Event()

        def set_gain():
            started.set()
            shared.fractal_gain = 0.25

        thread = threading.Thread(target=set_gain)
        thread.start()
        started.wait()
        time.sleep(0.005)
        shared.fractal_octaves = 1
        thread.join()

        fresh = FastNoiseLite()
        for name in ("fractal_type", "fractal_lacunarity", "fractal_octaves", "fractal_gain"):
            setattr(fresh, name, getattr(shared, name))
        assert shared.get_noise(12.3, 45.6) == fresh.get_noise(12.3, 45.6)


def test_batch_uses_the_settings_it_started_with():
    coords = random_coords(2, 400_000)

    def noise_at(frequency):
        noise = FastNoiseLite()
        noise.frequency = frequency
        return noise

    before = noise_at(0.01).gen_from_coords(coords)
    after = noise_at(0.5).gen_from_coords(coords)
    for _ in range(3):
        shared = noise_at(0.01)
        started = threading.Event()
        results = []

        def generate():
            started.set()
            results.append(shared.gen_from_coords(coords))

        thread = threading.Thread(target=generate)
        thread.start()
        started.wait()
        time.sleep(0.002)
        shared.frequency = 0.5
        thread.join()
        assert np.array_equal(results[0], before) or np.array_equal(results[0], after)


def test_shared_instance_under_mixed_use():
    # Looks for crashes and exceptions; a missing lock seldom shows here.
    rounds = 200
    shared = FastNoiseLite()
    points = random_coords(2, 300)
    batch_3d = random_coords(3, 1100)
    names = list(SETTINGS)
    barrier = threading.Barrier(8)

    def change_settings(order):
        def step(i):
            name = order[i % len(order)]
            setattr(shared, name, SETTINGS[name][i % len(SETTINGS[name])])

        return step

    def read_settings(i):
        for name in names:
            assert getattr(shared, name) is not None

    def single_points(i):
        shared.get_noise(1.0, 2.0)
        shared.get_noise(1.0, 2.0, 3.0)

    def own_instances(i):
        FastNoiseLite(i).gen_from_coords(points)

    def work(step):
        barrier.wait()
        for i in range(rounds):
            step(i)

    steps = [
        change_settings(names),
        change_settings(names[::-1]),
        change_settings(names[7:] + names[:7]),
        read_settings,
        single_points,
        lambda i: shared.gen_from_coords(points),
        lambda i: shared.gen_from_coords(batch_3d),
        own_instances,
    ]
    with ThreadPoolExecutor(len(steps)) as pool:
        for future in [pool.submit(work, step) for step in steps]:
            future.result()

    fresh = FastNoiseLite()
    for name in names:
        setattr(fresh, name, getattr(shared, name))
    np.testing.assert_array_equal(
        shared.gen_from_coords(batch_3d), fresh.gen_from_coords(batch_3d)
    )
