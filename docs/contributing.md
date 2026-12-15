# Contributing

Bug reports, per-game fixes, crash signatures, and "I found the next
undocumented Wine/Proton gotcha" write-ups are all welcome.

## Reporting a broken game

Open an [issue](https://github.com/doochman/gog-setup-wizard/issues) with:

- the game's name and GOG id (`gog-companion list --json --only "<game>"`);
- your Proton build and how Heroic is installed (native, Flatpak, Snap);
- the output of `gog-companion diagnose --only "<game>"`;
- relevant lines from `gog-companion logs`.

## Development setup

```bash
git clone https://github.com/doochman/gog-setup-wizard
cd gog-setup-wizard
python3 -m venv .venv
.venv/bin/pip install -e '.[dev,docs]'

.venv/bin/pytest            # the test suite
.venv/bin/ruff check .      # lint
.venv/bin/ruff format .     # format
.venv/bin/mkdocs serve      # docs at http://127.0.0.1:8000
```

### Trying it without touching your real state

Point the registry somewhere else, and nothing in `~/.config/gog-companion` is
touched:

```bash
GOG_COMPANION_CONFIG_DIR=/tmp/gogc-test .venv/bin/gog-companion doctor
```

### How the tests work

The tests never need Wine, Proton or a GOG account. `tests/conftest.py` builds
a fake world in a temp folder: a home directory with a Flatpak-style Heroic
config, a games folder, and stand-in `winetricks`, `wineserver` and `proton`
scripts that behave like the real ones (a fake winetricks remembers installed
verbs per prefix, and can be told to fail a verb N times to exercise the retry
ladder).

```python
def test_patch_installs_verbs_with_retry_and_force(world, monkeypatch):
    world.install_proton()
    world.add_game("1", "Bare", prefix=True)
    monkeypatch.setenv("FAIL_vcrun2019", "2")   # fails twice, works with --force
    ...
```

**Every bug fix gets a regression test.** Most field notes have one.

## Code map

| Module | Responsibility |
|---|---|
| `cli.py` | Argument parsing and command dispatch |
| `paths.py` | Heroic detection (native/Flatpak/Snap) and every path we use |
| `heroic.py` | Reading Heroic's `installed.json` and `GamesConfig` |
| `scanner.py` | `scan`: manifests, engines, the registry entries |
| `verify.py` | `verify` / `patch`: checks, status precedence, repairs |
| `wine.py` | Proton prefix creation, winetricks, safe subprocesses |
| `fixes.py` | The confirmed per-game fix tables, apply and restore |
| `diagnose.py` | Launch-log parsing and crash signatures |
| `report.py` | `list` table, progress bar, JSON |
| `system.py` | `setup`: apt, Flathub, launchers, cnc-ddraw |
| `registry.py` | The registry file (atomic writes) |
| `lock.py` | The single-instance lock |

## Adding a per-game fix

See [Per-game fixes → Adding a game](per-game-fixes.md#adding-a-game).

## Adding a crash signature

Signatures live in `SIGNATURES` in `src/gog_companion/diagnose.py`. Each is a
regex matched against the lowercased module name from a backtrace frame, and a
plain-language cause. Order matters: the first match wins, so specific
patterns go before generic ones (`dxvk` before `d3d11`).

```python
Signature(
    r"openal",
    "OpenAL audio. Try installing the 'openal' winetricks verb, ...",
),
```

Add a test in `tests/test_diagnose.py` with a trimmed real backtrace.

## Writing a field note

Found a new failure mode? Add it to `docs/field-notes.md` as the next number:
the **symptom** as you first saw it, **how you found** the actual cause, the
**cause**, and the **fix**. Put the note number in a comment next to the code
that fixes it.

## Releasing

1. Bump `__version__` in `src/gog_companion/__init__.py` and add a section to
   `CHANGELOG.md`.
2. Commit, then tag and push: `git tag v1.2.3 && git push --tags`.
3. The `release` workflow builds the package, checks it, and publishes it to
   PyPI through [trusted publishing](https://docs.pypi.org/trusted-publishers/).
   No API token is stored anywhere.

One-time PyPI setup: on pypi.org add a *pending publisher* for project
`gog-companion`, owner `doochman`, repository `gog-setup-wizard`, workflow
`release.yml`, environment `pypi`.
