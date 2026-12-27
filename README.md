# pyfastnoiselite-ledfx
> **Note:** This is a fork of the original [PyFastNoiseLite](https://github.com/tizilogic/PyFastNoiseLite) maintained by the [LedFx](https://github.com/LedFx) team.
>
> **Why this fork exists:**
> - The original project is sporadically active, and its 0.0.7 release has no Python 3.14 wheels and no sdist on PyPI
> - We build against the CPython stable ABI, so one wheel per platform covers standard (GIL-enabled) Python 3.11 and every later release
> - We publish wheels for free-threaded Python 3.14 and 3.15
> - We ship armv7l wheels for 32-bit Raspberry Pi OS
> - LedFx depends on pyfastnoiselite and needs a reliable, up-to-date release
>
> All credit for pyfastnoiselite goes to Tiziano Bettio, and for FastNoise Lite to Jordan Peck (Auburn). This fork exists solely to provide maintained releases for projects that depend on it. The build changes are offered upstream in [tizilogic/PyFastNoiseLite#3](https://github.com/tizilogic/PyFastNoiseLite/pull/3).
>
> **Original project:** https://github.com/tizilogic/PyFastNoiseLite\
> **This fork:** https://github.com/LedFx/pyfastnoiselite-ledfx

[![image](https://img.shields.io/pypi/v/pyfastnoiselite-ledfx.svg)](https://pypi.org/p/pyfastnoiselite-ledfx)[![image](https://img.shields.io/pypi/l/pyfastnoiselite-ledfx.svg)](https://pypi.org/p/pyfastnoiselite-ledfx)[![image](https://img.shields.io/pypi/wheel/pyfastnoiselite-ledfx.svg)](https://pypi.org/p/pyfastnoiselite-ledfx)[![image](https://img.shields.io/pypi/pyversions/pyfastnoiselite-ledfx.svg)](https://pypi.org/p/pyfastnoiselite-ledfx)

A Cython wrapper for Auburn's [FastNoise Lite](https://github.com/Auburn/FastNoiseLite) noise generation library.

## Installation

```bash
pip install pyfastnoiselite-ledfx
```

Binary wheels are published for CPython 3.11+ and free-threaded CPython 3.14 and 3.15 on Windows (x86_64), macOS (x86_64, arm64) and Linux glibc/musl (x86_64, aarch64, armv7l). Building from the sdist needs a C++11 compiler.

The abi3 wheels target standard (GIL-enabled) CPython. Free-threaded Python
3.14 and 3.15 can't load them, so each version has its own wheels, and importing
them leaves the GIL off. There are no wheels for free-threaded 3.13. On 32-bit
Raspberry Pi OS, NumPy may need a distribution-provided package or a source
build because PyPI does not provide NumPy ARMv7 wheels.

The distribution is renamed but the import name is unchanged, so it is a drop-in replacement for `pyfastnoiselite`. Don't install both: they provide the same module.

> **Note:** This wrapper lacks the domain warping functionality.

## Usage

```py
from pyfastnoiselite.pyfastnoiselite import FastNoiseLite, NoiseType

# Initializing with seed
noise = FastNoiseLite(seed=1337)
# Set noise type (optional, defaults to OpenSimplex2)
noise.noise_type = NoiseType.NoiseType_OpenSimplex2S

# Get 2D noise
print(noise.get_noise(34, 22))  # 0.7130074501037598
print(noise.get_noise(100, 110))  # -0.3495847284793854

# Get 3D noise
print(noise.get_noise(95, 100, 30))  # -0.4522402286529541


import numpy as np

Xs = [3, 57, 95]
Ys = [4, 13, 100]
Zs = [0, -4, 30]
coords = np.array([Xs, Ys, Zs], dtype=np.float32)
# Generate noise for each coordinate
print(noise.gen_from_coords(coords))
```

For many points, `gen_from_coords` is much faster than calling `get_noise` in a Python loop. It takes a `float32` array of shape `(2, N)` or `(3, N)` (read-only arrays and views are fine) and returns a `float32` array of shape `(N,)`.

For batches of 1024 points or more, `gen_from_coords` releases the GIL, so separate `FastNoiseLite` instances can generate in parallel threads. Sharing one instance between threads is safe, but settings changed by several threads mix. A batch uses the settings it started with. Don't write to its `coords` array from another thread while it is generating.

## Development

Building needs a C++11 compiler and the FastNoise Lite submodule:

```sh
git submodule update --init
```

With [uv](https://docs.astral.sh/uv/) alone:

```sh
uv sync --group test --group dev         # builds the extension
uv run pytest tests                      # the tests
uv run ruff check --fix                  # lint
```

CI runs the other checks (actionlint, zizmor, ...), and autofix.ci commits what
it can repair to your pull request.

To run all of them yourself, install [mise](https://mise.jdx.dev). It provides
uv and the other tools, in the versions that CI uses:

```sh
mise install
mise run setup                           # the same uv sync as above
mise run check                           # ruff, actionlint, zizmor, ...
mise run fix                             # repairs what can be repaired
mise run test                            # the same pytest as above
mise exec -- hk install --mise           # optional: git checks each commit
```

The checks run in [hk](https://hk.jdx.dev), which has no build for Intel Macs.
There, `check` and `fix` don't work: use the uv commands, and leave the other
checks to CI.

PR titles follow [Conventional Commits](https://www.conventionalcommits.org/);
releases are cut by release-please. See
[MAINTAINING.md](https://github.com/LedFx/pyfastnoiselite-ledfx/blob/main/MAINTAINING.md)
for releases, dependency updates and upstream syncs.

## License

This project is licensed under the [MIT license](LICENSE). FastNoise Lite is also MIT licensed.

## Release publication

The existing `build.yml`/`pypi` Trusted Publisher identity and native/ABI3 build
matrix are retained. After all CI gates pass, one queued job downloads the same
run's `cibw-*` wheels/sdist and calls the SHA-pinned
[shared release transaction](https://github.com/LedFx/release-ci) with
the generated wheel plan and existing `pyproject.toml` metadata. Coverage
includes compressed glibc aliases, musllinux and ARMv7 with ABI3 reuse.

The scoped App token and caller OIDC/attestation steps verify archive metadata,
source/tag identity, SHA-256 and provenance before publishing the existing draft
last. Matching partial uploads can resume from the original run. Missing drafts
or conflicting assets now fail instead of creating fallback releases or using
`--clobber`; release-please must create the draft and preserve its notes. Higher
stable drafts/releases veto latest promotion, so an abandoned newer draft may
delay latest without blocking immutable version publication. Keep the retained
snapshot/bundles and follow the shared recovery guide; do not rebuild the same
version to replace published bytes. PR/manual runs do not publish.

Wheel support is maintained in `[tool.cibuildwheel]`; platform rows live in
`[[tool.release-ci.targets]]` in `pyproject.toml`. Update the single `wheel-build`
cibuildwheel dependency pin and `uv.lock` together. Planning and builds use that
locked tool and configuration; publication rejects missing platform coverage.
