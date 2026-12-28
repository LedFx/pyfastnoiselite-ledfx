# Maintaining pyfastnoiselite-ledfx

This is a fork of [tizilogic/PyFastNoiseLite](https://github.com/tizilogic/PyFastNoiseLite)
with a stable-ABI build, free-threaded and armv7l wheels and CI on top. It wraps
[FastNoise Lite](https://github.com/Auburn/FastNoiseLite), vendored as the git
submodule `ext/FastNoise`.

## What keeps it current

| What | How | Who acts |
| --- | --- | --- |
| GitHub Actions, uv.lock, Python deps, the tools in mise.toml | Renovate, from the org preset `github>LedFx/renovate-config`. Non-majors automerge on green CI after 14 days; majors wait 30 days and need a person. | Renovate; majors reviewed by a maintainer |
| FastNoise Lite | Renovate's git-submodules manager on `ext/FastNoise`. Never automerged: it changes the compiled wheel, and possibly the noise LedFx renders. | Maintainer reviews |
| Upstream fork | Renovate bumps the marker below when `tizilogic/PyFastNoiseLite` moves. The PR is the prompt to review upstream. | Maintainer reviews |
| New Python releases | Nothing to rebuild: the `cp311-abi3` wheels already install on new CPython versions. Add the version to `[tool.cibuildwheel] build` so CI tests it. A new free-threaded version can't use them: add its `cp3XXt-*` entry too and release with a `feat:` title. | Maintainer |
| New NumPy releases | Weekly scheduled CI builds and tests every wheel against the newest NumPy. | Whoever sees the red run |
| Shared checks | Renovate bumps the commit of [LedFx/.github](https://github.com/LedFx/.github) in `hk.pkl` and `autofix.yml`. Never automerged: what is there runs in every LedFx repository. | Maintainer reviews |
| Workflow security and lint | hk (ruff, actionlint, zizmor, ...) on every PR and weekly; autofix.ci pushes what it can fix. | CI and autofix.ci |

## Output must not drift

`tests/test_noise.py` checks the output against values taken from upstream's
0.0.7 wheel, using the settings LedFx's noise effects use. If a FastNoise Lite
bump or a build change moves those values, the LedFx effects change how they
look. Decide that on purpose. Don't just regenerate the numbers.

## Syncing upstream

Last reviewed upstream commit (Renovate updates this line):

upstream: https://github.com/tizilogic/PyFastNoiseLite main@3b6390f486dd837d6f80fe1cd5bc097c752eb6aa

When Renovate opens a PR bumping it:

```sh
git remote add upstream https://github.com/tizilogic/PyFastNoiseLite  # once
git fetch upstream
git log --oneline <old-sha>..upstream/main
```

The packaging here differs from upstream (pyproject metadata, setuptools-scm,
abi3, tests), so port changes to `src/` by hand or `git cherry-pick -x` and
resolve. Skip upstream CI/release changes; ours is different. Merge the marker
bump in the same PR as the ports, or on its own if nothing applies.

If upstream merges and releases
[tizilogic/PyFastNoiseLite#3](https://github.com/tizilogic/PyFastNoiseLite/pull/3),
LedFx can go back to depending on `pyfastnoiselite`, and this fork can be archived.

## Releasing

Squash-merge PRs using Conventional Commit titles. `fix:` and `perf:` trigger
patch releases; `feat:` triggers a minor release. A breaking change (`!`)
before 1.0 bumps the minor version. `chore:`, `ci:` and `docs:` alone do not
trigger a release. For a FastNoise Lite update that needs its own release,
use a `fix(deps):` title after reviewing the header changes and golden tests.

release-please maintains a release PR with `CHANGELOG.md`, `version.txt` and
`.release-please-manifest.json`. It starts from the existing `v0.0.8` tag.
The `simple` strategy manages release bookkeeping; setuptools-scm still derives
the actual package version from Git tags, so no static Python version is added.

With the
[merge queue](https://github.com/LedFx/.github/blob/main/docs/merge-queue.md),
add that PR when the queue is empty: what is queued ahead of it would be in the
release but not in its notes.

Merging that PR creates a `vX.Y.Z` tag and a draft GitHub release using the
LedFx automation app. Its token lets the tag trigger `build.yml` (a tag made
with `GITHUB_TOKEN` would not trigger another workflow). The tag must point to
a commit on `main` and match both version files. CI runs lint, builds and tests
the wheels and sdist, then publishes to PyPI through trusted publishing from
the `pypi` environment, with attestations. Only after PyPI succeeds does CI
attach the distributions to the draft and publish the GitHub release.
Re-run failed jobs to retry a release.
If the lint job names a fault in an action that became known after the tag, running it
again doesn't help: update the action on `main` with a `fix(deps):` title, so that a new
version is released.

All source builds check out the exact `ext/FastNoise` gitlink recorded in the
release commit, never upstream HEAD. `setup.py` and the Cython declarations
compile against `ext/FastNoise/Cpp/FastNoiseLite.h`; `MANIFEST.in` includes that
header and its license in the sdist. CI builds a wheel from the sdist and tests
it using the tests shipped in that sdist. Users installing a wheel need no
submodule; users building the sdist need a C++11 compiler but no Git checkout.

## Local checks

```sh
git submodule update --init
mise install
mise run check
uv build
uv venv --clear
uv pip install dist/*.whl --group test
uv run --no-project pytest tests
```

[mise](https://mise.jdx.dev) provides the tools. `mise run check` runs the hk
checks of CI's lint job, and the shared LedFx autofix workflow runs the same
ones with their fixes. The README says what to do without mise. Upstream
submodule files are excluded from linting. Lint failures prevent expensive
wheel builds; the notification workflow uses trusted default-branch code only.

## Repository settings

These live in GitHub, not in this repo. Renovate's automerge relies on them:

- Ruleset `main`: changes go through PRs (no approval needed), no force pushes
  or deletion. `CI passed` and `Conventional PR title` are required from GitHub
  Actions. Repo admins can bypass it on a PR. Never rename `CI passed`; add new
  gating jobs to its `needs`, each with a plan output of its own name. It is
  green only when every job the plan asked for succeeded.
- [Merge queue](https://github.com/LedFx/.github/blob/main/docs/merge-queue.md):
  with it on `main`, a green PR is added to the queue (**Merge when ready**)
  and merges once both required checks pass there too. A PR's own checks are
  the full test, except for a release (below). The queue runs less: lint, and
  the Linux x86_64 and Windows wheels with their tests, so it doesn't wait for
  macOS runners. The push to `main` of a commit the queue tested runs what it
  left out: the other wheels, the sdist and the oldest NumPy. So a failure there
  shows on `main`, after the merge.
- A release PR that changes only the version and changelog builds no wheels, on
  the PR, in the merge queue or on `main`, and neither does a change to the
  changelog alone. The release's tag builds and tests them all.
- Squash-merge PRs with their title as the commit subject so release-please
  sees the checked Conventional Commit title.
- The LedFx automation app is installed for all org repositories with contents,
  pull requests and issues write permissions. The org secrets
  `AUTOMATION_APP_CLIENT_ID` and `AUTOMATION_APP_PRIVATE_KEY` are available to
  all repositories; the workflows request only the permissions each needs.
- The autofix.ci app is installed for all org repositories to push lint fixes.
- `pypi` environment: deploys from `v*` tags only.
- Actions: workflow token is read-only by default and can't approve PRs.
- Security: Dependabot alerts are on, so Renovate can read them and raise
  `[SECURITY]` PRs straight away. Dependabot security updates are off, so each
  advisory gets only one PR. Secret scanning, push protection and private
  vulnerability reporting are on.
- Renovate skips forks that have no config, so `renovate.json` must stay on
  `main`. Its runs are on the Mend dashboard (developer.mend.io).
- Issues are enabled, for Renovate's Dependency Dashboard and for bug reports.

## Supported versions

CPython 3.11+ and NumPy >= 1.23.2. CI tests the abi3 wheels on CPython
3.11 through 3.15 (including the 3.15 release candidates), and the
free-threaded wheels on 3.14t and 3.15t. When a CPython version reaches end of
life, drop it and its `t` entry from `[tool.cibuildwheel] build`. When 3.11
goes, raise `requires-python`, `Py_LIMITED_API` in `setup.py` and the
`py_limited_api` tag together. Also raise the NumPy floor to the first release
with wheels for the new oldest Python. The `numpy_oldest` CI job reads that floor from
pyproject.toml.
