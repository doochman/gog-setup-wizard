# Changelog

All notable changes to this project. Versions follow [Semantic Versioning](https://semver.org/).

## Unreleased

### Docs
- A retro CRT / arcade theme: a live terminal replay of `patch` on the home
  page, hi-score stats, pixel status chips, and a GAME OVER 404 page.
- New **Bestiary**: all nineteen field notes as RPG monsters, with an
  interactive map of the Wine stack showing where each one lives.
- Achievements, and a certain cheat code. Everything honors `prefers-reduced-motion`.

## 1.0.0

The bash script becomes a Python package: `pipx install gog-companion`.

### Added
- `gog-companion` and `gogc` commands, installable from PyPI, with no runtime
  dependencies (`jq` is no longer needed).
- `list --json` for scripting.
- `restore`: undoes per-game fixes (manifest retarget, cnc-ddraw, moved FMVs).
  Removes cnc-ddraw only if it's byte-identical to the downloaded copy.
- `logs -n N`, `--version`, `--no-color`, and `NO_COLOR`/`FORCE_COLOR` support.
- `GOG_COMPANION_CONFIG_DIR` and `GOG_CNC_DDRAW_DIR` environment variables.
- Every command except `setup` now works on any Linux distro.
- A test suite (no Wine needed) and full documentation site.

### Fixed
- `diagnose` exited silently with status 1, and skipped every remaining game,
  when a launch log had an "Unhandled exception" but no backtrace (field note #19).
- `diagnose` reported Proton's Xalia accessibility helper exceptions as game crashes.
- `diagnose` reported DXVK/VKD3D crashes as generic Direct3D ones.
- `scan` never removed uninstalled games from the registry.
- Registry writes are atomic (temp file in the same directory, then rename).
- Timeouts now kill an external command's whole process tree, not just its
  first process, so hung Wine helpers can't pile up.
- The instance lock can no longer be inherited by child processes at all (field note #15).
- `setup` no longer clears the terminal, and its "next steps" no longer tell you
  to do by hand what `patch` does automatically.
- `list` sorts games by name.

### Changed
- The original `gog-setup.sh` moved to `legacy/`. Registry, log and lock files
  keep the same location and format, so existing state carries over.
