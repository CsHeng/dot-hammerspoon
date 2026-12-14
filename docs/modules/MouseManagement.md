# Mouse Management

## Role
- Customises external mouse behaviour while leaving the trackpad untouched.
- Ships two variants: a default keystroke-driven version and a Mission Control-aware spaces version.

## Capabilities
- Reverse discrete vertical wheel events only when macOS Natural Scrolling is on. Both variants check the setting on each wheel event, so changing it needs no reload. With Natural Scrolling off, even wheels forwarded by RustDesk pass through unchanged. Continuous trackpad events and horizontal scrolling keep their original direction.
- Map side buttons to shortcuts (Mission Control, application windows, navigation) with configurable modifier fallbacks.
- Provide utility hotkeys for placeholder features (speed/acceleration) and expose a paste-defeat binding for stubborn inputs.
- Offer programmatic helpers for centring the cursor, querying current position, and simulating mouse actions.

## Configuration
- `config/hotkeys.mouse.modifier` controls the modifier chord sent for side-button actions.
- `config/hotkeys.mouse.speed_up`, `speed_down`, and `toggle_acceleration` define placeholder utility hotkeys.
- `config/hotkeys.protection.paste_defeat` defines the paste-defeat shortcut.
- `config/mouse.management_module` selects between `modules.mouse_management` and `modules.mouse_management_spaces`.
- Toast visibility follows the shared `hotkeys_announcements` settings via `hotkey_utils`.

### Button Mapping (Default Module)
- `Button2` (typically middle click): triggers Mission Control by sending `modifier+up`.
  This mapping is bypassed inside browsers to preserve native middle click behaviour.
- `Button3`: switches Space forward by sending `modifier+right`.
- `Button4`: switches Space backward by sending `modifier+left`.

### Browser Middle Click Boundary
Chrome, Edge, and Safari keep native middle-click behaviour. This preserves
tab close and background-link-open workflows, which are more important than
Mission Control from middle-click in browser content.

Do not treat the missing browser fallback as drift. `hs.eventtap` can either
delete an input event or let it propagate; it does not provide a reliable
"browser did not consume this middle-click" callback that would let the module
fall back to `modifier+up` only on page background clicks.

The default implementation consumes both `otherMouseDown` and the corresponding
`otherMouseUp` event for buttons it handles to avoid repeated/queued behaviour
with some mouse drivers.

In addition, it suppresses duplicate keystroke injections for the same button
within ~50ms. This reduces accidental double space-switches caused by press/hold
repeat behaviour or driver jitter.

### Why The Default Modifier Uses Fn
This configuration defaults `hotkeys.mouse.modifier` to `Fn+Ctrl` because on this
machine, synthesised `Ctrl+Arrow` events sent via `hs.eventtap` do not reliably
trigger macOS Mission Control / Space switching shortcuts, even when the System
Settings shortcut UI shows `Ctrl+Left/Right/Up`.

## Entry Points
- Default implementation: `modules/mouse_management.lua`.
- Spaces-aware implementation: `modules/mouse_management_spaces.lua`.
- Shared utilities: `utils/mouse_scroll.lua` (wheel direction), `utils/app_utils.lua` (browser detection), `utils/hotkey_utils.lua` (binding).

## Observability
- Logs describe button mappings during initialisation and record every tap-consumed event when running in debug mode.
- Deprecated API usage has been removed (`hs.mouse.absolutePosition` replaces `setAbsolutePosition`).
- Centering helpers remain callable (`mouse_management.centerMouseOnWindow()`) without a default hotkey and log their outcomes.

## Maintenance Notes
- Extend button assignments inside the setup functions; keep behaviour symmetric between default and spaces variants when possible.
- When implementing real mouse speed or acceleration changes, replace the placeholder handlers but preserve logging and alert structure.
