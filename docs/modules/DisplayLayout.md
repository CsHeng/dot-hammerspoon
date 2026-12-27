# Display Layout

## Role
- Repairs external display ordering and primary display selection using `displayplacer` (both automatically on wake/topology change and manually via `⌃⌘⌥L`).
- Soft-disables/re-enables the supported home and office second external display at the session level via [scripts/display_power.py](../../scripts/display_power.py) (`SLSConfigureDisplayEnabled` + `kCGConfigureForSession`), cutting Mac video output and removing the second external from macOS desktop topology (with `mirror` mode retained as an opt-in fallback).
- Keeps consistent left-to-right ordering across all lid-closed and lid-open profiles (`home*`, `office*`, `office_typec*`): internal display on the left (`x < 0` when lid open), first external monitor as main display (`(0,0)`), and second external monitor on the right (`(2560,0)`).

## Capabilities
- Hotkey to re-apply the configured layout profile (`⌃⌘⌥L`; also restores the second external if soft-disabled or mirrored away).
- Hotkey (`⌃⌘⌥D`) to toggle the supported second external display:
  - `soft_disable` mode (home and office default): saves off state and numeric `display_id`, calls `scripts/display_power.py disable --uuid <UUID> --mode session` to drop Mac video output; restoring skips stale `display_id` enable when macOS already brought the display back online (e.g., after sleep/reboot), otherwise calls `scripts/display_power.py enable --id <display_id> --mode session`, re-applies the live matching `displayplacer` extended profile (with delayed fallback repair while WindowServer settles), and runs best-effort `m1ddc`.
  - `mirror` mode (opt-in fallback): saves non-Mac-input state, sets mirror mode via `displayplacer`, then runs best-effort `m1ddc` alternate-input (keeping mirror mode if DDC fails); switching back detects the live matching profile (falling back to stored `profile_key`), restores extended layout first, then runs best-effort Mac-input without blocking state recovery on DDC failure.
- Auto-repair on startup, wake/unlock, and screen topology changes (enabled by default in [config/display_layout.lua](../../config/display_layout.lua)).

## Configuration
- `config/display_layout.lua` controls:
  - `profiles.home` / `profiles.home_open`: home lid-closed and lid-open layouts (`Internal (-1512,0) -> First External (0,0, main) -> Second External (2560,0)`).
  - `profiles.office` / `profiles.office_open` / `profiles.office_typec` / `profiles.office_typec_open`: office lid-closed and lid-open layouts (`Internal (-1800,0) -> First External (0,0, main) -> Second External (2560,0)`).
  - `display_power`: `python3` candidate paths, `scripts/display_power.py`, and SkyLight `configure_mode` (`session` by default).
  - `auto_repair`: delay/retry policy (enabled by default).
  - `m1ddc.home_second_external_input_toggle`: home second external toggle (`mode = "soft_disable"`, Mac `HDMI 2` -> `18`, alternate `HDMI 1` -> `17`, reconnect delay).
  - `m1ddc.office_second_external_input_toggle`: office second external toggle (`mode = "soft_disable"`, Mac `DisplayPort 1` -> `15`, alternate `HDMI 1` -> `17`, reconnect delay).
- `config/hotkeys.lua` controls:
  - `hotkeys.display_layout.repair_display_layout`: layout repair hotkey.
  - `hotkeys.display_layout.toggle_second_external`: second external mirror/input-command hotkey for supported home/office profiles.

## Entry Points
- Implementation: [modules/display_layout.lua](../../modules/display_layout.lua).
- State machine: [display_layout_state_machine.puml](diagrams/display_layout_state_machine.puml).
- Hardware cabling: [HardwareCabling.md](../HardwareCabling.md).

## Home Profiles And Refresh Rates
- Profiles are matched by detected screen count + required screen ids; first match wins (see `display_layout.profile_order`). `home` requires exactly two screens; `home_open` requires three.
- Both home profiles place external `F612A96D-269C-436C-92B1-E8C47E6272E6` at `(0,0)` as primary and external `D0627D9C-EEDB-417D-88ED-C5FE3663710D` at `(2560,0)`, both at `2560x1440`.
- In [config/display_layout.lua](../../config/display_layout.lua), `home` explicitly requests `60Hz` for the second external as a stability constraint. The first external has no explicit refresh rate. `home_open` does not currently specify either external's refresh rate; the closed-lid constraint does not carry over to it.
- `hz` and `color_depth` are optional in `displayplacer`; omitting them allows automatic selection of the highest available mode rather than preserving a fixed stability constraint. A configured `60Hz` mode alone does not establish that the dock/KVM video path is stable.

## Automatic Repair Behavior
- `display_layout.auto_repair.enabled` is `true` by default in [config/display_layout.lua](../../config/display_layout.lua), running at startup and after wake/unlock or screen-change events with two-second delay/retry intervals and up to three attempts per cycle so reversed left/right ordering after wake/reconnect is repaired automatically.
- In `soft_disable` mode, a disabled second external is absent from `displayplacer list`, so 2-external profiles do not match while it stays disabled; if macOS wakes or reconnects the display back online on its own (potentially with swapped numeric IDs or reversed origins), auto-repair fixes the extended layout and resyncs toggle state back to Mac input.
- In opt-in `mirror` mode, auto-repair skips non-hotkey repair while the second external is mirrored away.
- Each new event cancels pending repair timers and resets the attempt count. A successful apply stops that cycle; the attempt limit does not bound subsequent events.
- Repair applies the matching profile through `displayplacer` without first checking whether the current layout already matches. If an apply generates another screen-change event, it can schedule another repair; this is a possible feedback path, not proof that repeated repair is occurring.

## Intermittent Black-Screen Diagnosis
- Distinguish physical signal loss from macOS topology or mode changes. Repeated read-only `displayplacer list` snapshots show screen IDs, refresh rates, and origins, but stable snapshots cannot exclude brief link loss or physical blanking behind a dock/KVM that preserves display identification.
- In the Hammerspoon console, correlate `Event: screen topology changed` with `Applied display profile 'home' (reason=screen_changed)`. Both are info-level messages. [config/logging.lua](../../config/logging.lua) defaults to `warning`, so missing messages do not rule out automatic repair. For a bounded diagnostic session, set the `display_layout` module log level to `info` or `debug`, reload Hammerspoon, and restore the prior logging setting afterward.
- To isolate automatic repair, temporarily set `display_layout.auto_repair.enabled = false` in [config/display_layout.lua](../../config/display_layout.lua) and reload Hammerspoon. This disables the module's automatic watchers and startup repair while keeping manual hotkeys (`⌃⌘⌥L` / `⌃⌘⌥D`) active; restore `true` after the comparison.
- If blanking continues with automatic repair disabled, isolate the physical path next: bypass the KVM with a direct dock-to-second-monitor connection, then compare cables and dock outputs one variable at a time. Do not treat a successful DDC command as proof of signal stability or a physical input switch.
- A symptom that stops without a controlled comparison remains unresolved; do not record spontaneous recovery as a confirmed software or hardware fix.

## Input Switching Boundaries
- On the home path, Monitor 1 (`F612...`) uses Mac DP (`ioreg` confirms `Downstream=DP`), while Monitor 2 (`D062...`) connects **two HDMI cables only (no DP cable connected)**: `KVM OUT HDMI1` -> Monitor 2 `HDMI 2` (`18`, expected MacBook input, `ioreg` confirms `Downstream=HDMI`) and `pc-z490m` (Windows) direct -> Monitor 2 `HDMI 1` (`17`).
- Live verification through the Dell Thunderbolt dock and hardware KVM confirmed two hardware boundaries: `m1ddc get` returns `no valid reply`, and `m1ddc set input 18` prints `Writing 18` (`rc=0`) without physically switching Monitor 2 away from an active `HDMI 1`; mirroring also leaves a live HDMI signal on `HDMI 2` so Monitor 2 does not auto-switch to `HDMI 1`.
- Home `⌃⌘⌥D` therefore uses `mode = "soft_disable"` via [scripts/display_power.py](../../scripts/display_power.py) (`SLSConfigureDisplayEnabled` with `kCGConfigureForSession`), which removes Monitor 2 from macOS topology and drops its HDMI signal so Windows on `HDMI 1` claims the screen automatically; restoring re-enables the saved numeric `display_id` and re-applies the `displayplacer` extended profile. Because `DQ27F165L` does not steal back from an active `HDMI 1` when `HDMI 2` resumes, returning physically to `HDMI 2` happens once `HDMI 1` powers off/sleeps or via monitor OSD.
- Settled intent and deferred options: BetterDisplay and other paid/resident display managers are intentionally excluded; adding a Windows-side display-release helper on `pc-z490m` or an extra hardware KVM switching layer remains an open future enhancement (OQ).
- Tool boundary: `displayplacer` manages topology, origin, mirror/extend state, and main-display assignment; `scripts/display_power.py` handles session-scoped SkyLight soft-disable/enable; `m1ddc` only controls DDC features such as monitor input source.
