# Changelog

## 1.0.1 - 2026-12-31

### Fixed
- Dimensions no longer depend on persisting DIMLFAC: every dimension gets `TextOverride = drawing length x scale`; `dim_scale_effective` reports whether the style itself measures correctly.
- PDF export sets the plot device before reading `GetCanonicalMediaNames()`, so A3 output is 420x297 mm instead of Letter; the chosen media name is returned.
- `cad_doctor` now reports the running server path, SHA-256 prefix and version, eliminating confusion between `src` and published copies.
- `env.py` probes `AUTOCADGB_PYLIBS`, `<root>/pylibs`, `../pylibs` and `../../pylibs`, and reports the loaded `pywintypesXXX.dll`.
- `cad_verify` separates real out-of-frame text from margin annotations (zone numbers), avoiding false CHECK results.

### Added
- `cad_dxf`, `cad_png`, `cad_selftest`, `cad_recover` tools.
- `cad_draw` accepts `spec_path`; `cad_verify` accepts `frame` and `page`.
- Configurable title block via `meta.title_fields`, plus `zones`, `centering_marks` and `revision_block` switches (all off by default).
- Hatch validation: loops must be closed, non-zero area and inside the frame; invalid hatches are skipped with a warning.
- Error-code hints (`0x80080005`, `0x800401E3`, `-2146959355`, `-2147221021`, `未找到主键`, media errors, command-line hangs) in `cad_doctor`.

## 1.0.0 - 2026-12-29

- First public release: `cad_draw`, `cad_verify`, `cad_pdf`, `cad_doctor`, `cad_parts` plus the `cad-drafting` skill.
- GB frame, 180x56 title block, long-Fangsong text style, GB layers and dimension style.
