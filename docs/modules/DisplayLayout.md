# Display Layout

## Role
- Repairs external display ordering and primary display selection using `displayplacer`.
- Toggles the supported second external display:
  - Home (`soft_disable`): disables/re-enables Monitor 2 at the session level via [scripts/display_power.py](../../scripts/display_power.py) (`SLSConfigureDisplayEnabled` + `kCGConfigureForSession`), cutting the Mac HDMI video signal so Monitor 2 auto-switches to `HDMI 1` and removing Monitor 2 from macOS desktop topology.
  - Office (`mirror`): mirrors/unmirrors via `displayplacer` and runs best-effort `m1ddc` input commands.
- Intended for setups where macOS occasionally flips left/right screens after wake or shares Monitor 2 with another computer.

## Capabilities
- Hotkey to re-apply the configured layout profile (`⌃⌘⌥L`; also restores the second external if soft-disabled or mirrored away).
- Hotkey (`⌃⌘⌥D`) to toggle the supported second external display:
  - `soft_disable` mode (home): saves off state and numeric `display_id`, calls `scripts/display_power.py disable --uuid <UUID> --mode session` to drop Mac video output; restoring calls `scripts/display_power.py enable --id <display_id> --mode session`, re-applies the live matching `displayplacer` extended profile (with delayed fallback repair while WindowServer settles), and runs best-effort `m1ddc`.
  - `mirror` mode (office): saves non-Mac-input state, sets mirror mode via `displayplacer`, then runs best-effort `m1ddc` alternate-input (keeping mirror mode if DDC fails); switching back detects the live matching profile (falling back to stored `profile_key`), restores extended layout first, then runs best-effort Mac-input without blocking state recovery on DDC failure.
- Optional auto-repair on wake/unlock and screen topology changes (disabled by default in [config/display_layout.lua](../../config/display_layout.lua)).

## Configuration
- `config/display_layout.lua` controls:
  - `profiles.home`: home (lid closed) dual-external layout.
  - `profiles.home_open`: home (lid open) internal + 2 externals layout (middle external is primary).
  - `display_power`: `python3` candidate paths, `scripts/display_power.py`, and SkyLight `configure_mode` (`session` by default).
  - `auto_repair`: delay/retry policy (disabled by default).
  - `m1ddc.home_second_external_input_toggle`: home second external toggle (`mode = "soft_disable"`, Mac `HDMI 2` -> `18`, alternate `HDMI 1` -> `17`, reconnect delay).
  - `m1ddc.office_second_external_input_toggle`: office second external toggle (`mode = "mirror"`, best-effort DDC values, reconnect delay).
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
- `display_layout.auto_repair.enabled` is `false` by default in [config/display_layout.lua](../../config/display_layout.lua), so startup, wake/unlock, and screen-change watchers stay off and layout changes happen on manual hotkeys (`⌃⌘⌥L` / `⌃⌘⌥D`).
- When re-enabled (`auto_repair.enabled = true`), automatic repair runs at startup and after supported wake/unlock or screen-change events with two-second delay/retry intervals and up to three attempts per cycle, skipping non-hotkey repair while the second external is away from the Mac input.
- Each new event cancels pending repair timers and resets the attempt count. A successful apply stops that cycle; the attempt limit does not bound subsequent events.
- Repair applies the matching profile through `displayplacer` without first checking whether the current layout already matches. If an apply generates another screen-change event, it can schedule another repair; this is a possible feedback path, not proof that repeated repair is occurring.

## Intermittent Black-Screen Diagnosis
- Distinguish physical signal loss from macOS topology or mode changes. Repeated read-only `displayplacer list` snapshots show screen IDs, refresh rates, and origins, but stable snapshots cannot exclude brief link loss or physical blanking behind a dock/KVM that preserves display identification.
- In the Hammerspoon console, correlate `Event: screen topology changed` with `Applied display profile 'home' (reason=screen_changed)`. Both are info-level messages. [config/logging.lua](../../config/logging.lua) defaults to `warning`, so missing messages do not rule out automatic repair. For a bounded diagnostic session, set the `display_layout` module log level to `info` or `debug`, reload Hammerspoon, and restore the prior logging setting afterward.
- `display_layout.auto_repair.enabled` is already `false` by default (disabling automatic watchers and startup repair while keeping manual hotkeys active). If you previously enabled automatic repair and want to isolate blanking, set `display_layout.auto_repair.enabled = false`, reload Hammerspoon, and observe without invoking layout hotkeys.
- If blanking continues with automatic repair disabled, isolate the physical path next: bypass the KVM with a direct dock-to-second-monitor connection, then compare cables and dock outputs one variable at a time. Do not treat a successful DDC command as proof of signal stability or a physical input switch.
- A symptom that stops without a controlled comparison remains unresolved; do not record spontaneous recovery as a confirmed software or hardware fix.

## Input Switching Boundaries
- On the home path, Monitor 1 (`F612...`) uses Mac DP (`ioreg` confirms `Downstream=DP`), while Monitor 2 (`D062...`) connects **two HDMI cables only (no DP cable connected)**: `KVM OUT HDMI1` -> Monitor 2 `HDMI 2` (`18`, expected MacBook input, `ioreg` confirms `Downstream=HDMI`) and `pc-z490m` (Windows) direct -> Monitor 2 `HDMI 1` (`17`).
- Live verification through the Dell Thunderbolt dock and hardware KVM confirmed two hardware boundaries: `m1ddc get` returns `no valid reply`, and `m1ddc set input 18` prints `Writing 18` (`rc=0`) without physically switching Monitor 2 away from an active `HDMI 1`; mirroring also leaves a live HDMI signal on `HDMI 2` so Monitor 2 does not auto-switch to `HDMI 1`.
- Home `⌃⌘⌥D` therefore uses `mode = "soft_disable"` via [scripts/display_power.py](../../scripts/display_power.py) (`SLSConfigureDisplayEnabled` with `kCGConfigureForSession`), which removes Monitor 2 from macOS topology and drops its HDMI signal so Windows on `HDMI 1` claims the screen automatically; restoring re-enables the saved numeric `display_id` and re-applies the `displayplacer` extended profile. Because `DQ27F165L` does not steal back from an active `HDMI 1` when `HDMI 2` resumes, returning physically to `HDMI 2` happens once `HDMI 1` powers off/sleeps or via monitor OSD.
- Settled intent and deferred options: BetterDisplay and other paid/resident display managers are intentionally excluded; adding a Windows-side display-release helper on `pc-z490m` or an extra hardware KVM switching layer remains an open future enhancement (OQ).
- Tool boundary: `displayplacer` manages topology, origin, mirror/extend state, and main-display assignment; `scripts/display_power.py` handles session-scoped SkyLight soft-disable/enable; `m1ddc` only controls DDC features such as monitor input source.
