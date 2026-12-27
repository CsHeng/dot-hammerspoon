# AI Instructions

For project overview, hotkey reference, and setup instructions, see [README.md](./README.md).

## Stable Display Boundaries

- `displayplacer` is the layout tool. Use it for profile detection, screen arrangement, origin placement, resolution, and primary-display repair.
- `m1ddc` is the monitor-control tool. Use it for DDC features such as input source, brightness, contrast, and volume.
- Do not treat `m1ddc` as a replacement for `displayplacer`; it does not manage macOS display topology.
- Do not rely on `displayplacer enabled:false/enabled:true` (`kCGConfigurePermanently`) as a reversible second-monitor toggle. On this setup it is not a stable restore path.
- `⌃⌘⌥D` toggles the second external display for `home`, `home_open`, `office`, `office_open`, `office_typec`, and `office_typec_open`:
  - Home and office default (`mode = "soft_disable"`): runs `scripts/display_power.py` using SkyLight `SLSConfigureDisplayEnabled` with `kCGConfigureForSession` (never persisted permanently), saving the numeric `display_id` in `hs.settings` to cut Mac video output and remove the second external from macOS desktop topology; restoring skips stale `display_id` re-enable if the display is already back online (e.g., after sleep/reboot), otherwise re-enables the saved `display_id` first, then applies the matching `displayplacer` extended layout (with delayed fallback repair if WindowServer is still settling).
  - Fallback opt-in (`mode = "mirror"`): mirrors/unmirrors via `displayplacer` and runs best-effort `m1ddc` input commands without rolling back layout on DDC failure.
- Consistent left-to-right display ordering across all lid-closed and lid-open profiles (`home*`, `office*`, `office_typec*`): internal display on the left (`x < 0` when lid open), first external monitor in the middle as main display (`origin = (0,0)`), second external monitor on the right (`origin = (2560,0)`).
- Home second external `DQ27F165L` (`D0627D9C-EEDB-417D-88ED-C5FE3663710D`) uses two HDMI cables only (no DP cable connected): Mac `HDMI 2` -> `18` (`ioreg` confirms `Downstream=HDMI`, fed by `KVM OUT HDMI1`); Windows PC (`pc-z490m`) direct `HDMI 1` -> `17`. The first home external monitor remains on Mac DP (`Downstream=DP`).
- Verified home DDC/CI boundary: through the Dell Thunderbolt dock and hardware KVM, `m1ddc get` returns `no valid reply`, and `m1ddc set input 18` exits `0` (`Writing 18`) without physically switching Monitor 2 back from active `HDMI 1`. Do not expect Mac-side DDC or SkyLight re-enable to steal Monitor 2 from an active `HDMI 1` input; when `HDMI 1` powers off/sleeps or OSD switches back to `HDMI 2`, Mac output resumes normally.
- User-fixed intent and rejected alternatives: do not introduce BetterDisplay or paid/resident menu-bar display managers for this toggle; keep the lightweight `⌃⌘⌥D` SkyLight soft-disable workflow, leaving Windows-side release on `pc-z490m` or an extra hardware KVM layer as deferred future options.
- Office second external `DELL P2422H` (`E5AD9F0D-0529-4234-ABF2-4053381A7C58`): Mac `DisplayPort 1` -> `15`; alternate `HDMI 1` -> `17`.
- Detailed desk cabling lives in `docs/HardwareCabling.md`; physical screens are monitors, the KVM is the `4 computers share 2 monitors` class, and `pc-z490m` bypasses the KVM with a direct Monitor 2 `HDMI 1` video path.
- `display_layout.auto_repair.enabled` defaults to `true` so wake/unlock/screen-change events repair reversed left-to-right ordering and primary display assignment automatically. While a display stays soft-disabled, 2-external profiles do not match so auto-repair is a no-op; once macOS brings the display back online (e.g., after sleep/reboot), auto-repair fixes layout order and resyncs toggle state. In opt-in `mirror` mode, auto-repair stays suppressed while mirrored away.
- `⌃⌘⌥L` repairs layout and, when the second external is soft-disabled or mirrored away, restores it to Mac extended layout.

## Hotkey Management

- All hotkeys use `utils/hotkey_utils.lua` for standardized binding
- User-editable hotkey combinations live in `config/hotkeys.lua`
- Feature modules keep local fallback defaults for their own bindings
- Configurable toast notifications for hotkey triggers
- Module-specific announcement preferences via `hotkeys_announcements.modules`

## Mouse Button Boundary

- Browser middle-click fallback to Mission Control is an accepted no-fix boundary.
- Preserve native Chrome, Edge, and Safari middle-click behavior for tab close and background-link-open workflows.
- Do not reopen this as a bug or implement page-background fallback unless explicitly requested; `hs.eventtap` cannot reliably detect that a browser did not consume a propagated middle-click.

## Architecture Boundaries

- `init.lua` registers modules and lazy-loads heavy behavior.
- `core/config_loader.lua` owns defaults, config-file merges, validation, and hot reload.
- `core/init_system.lua` owns module registration, dependency resolution, initialization order, and status tracking.
- Feature modules depend on core services and utilities; avoid feature-module dependencies.
- Use `utils/hotkey_utils.lua` for hotkey binding, with binding logs, KeyCastr visibility, and toast or notification announcements treated as independent outputs.
- Utility modules in `utils/` provide reusable helper functions with minimal dependencies and return a module table.
- Detailed runtime checks, module edit patterns, and mined failure boundaries live in the repo-local Hammerspoon Runtime Verify guide.

## Working with This Codebase

- Hotkey combinations: only edit `config/hotkeys.lua`
- Applications: edit `config/applications.lua`
- Defaults and checks: edit `core/config_loader.lua`
- Lua formatting: use `.stylua.toml`; keep repo-wide formatting-only changes separate from behavior changes unless explicitly requested.
- Hotkey bindings: use expanded `hotkey_utils.bind(spec, { ... })` option-table blocks. Do not hide binding metadata behind positional wrapper helpers.
- Module status: use `require("core.init_system").getModuleStatus()`
- Debug console: use `hs.debugHammerspoon.status()`
- For behavior, hotkey, notification, mouse, display, or docs/code-drift changes, use the repo-local Hammerspoon Runtime Verify guide before editing.

## Checks

- Validate Lua syntax: `find . -path ./.git -prune -o -name '*.lua' -type f -print0 | xargs -0 -n 1 luac -p`
- Run Lua specs: `lua tests/display_layout_state_machine_spec.lua && lua tests/mouse_scroll_spec.lua`
- Check Python helper: `PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3 scripts/display_power.py list`
- Check PlantUML diagrams: `plantuml --check-syntax <diagram-path>`
- Test live behavior: Use `hs.reload()` (`⌃⌘⌥R`) after changes and verify console/hotkey behavior

## Documentation

- Keep human-oriented overview and hotkey reference in `README.md`.
- Keep `AGENTS.md` as the sole maintained AI-facing truth root (do not add legacy `CLAUDE.md` files or symlinks).
- Treat root `README.md`, root `AGENTS.md`, `docs/*.md`, and `docs/modules/*.md` as stable truth roots.
- Treat `docs/plans/` as stage artifacts retained for history; it is excluded from default docs search by `docs/.ignore`.
- Update module docs in `docs/modules/`.
- Add/update system and hardware PlantUML diagrams in `docs/diagrams/`; keep module-specific PlantUML diagrams in `docs/modules/diagrams/`.
- Keep `docs/SystemArchitecture.md` in sync with architectural changes
- Check PlantUML syntax before finalizing
