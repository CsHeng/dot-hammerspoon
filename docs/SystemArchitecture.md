# System Architecture

## High-Level View
- Bootstrap: `init.lua` configures lazy bindings, initialises the config loader, and delegates to `core.init_system`.
- Core Services: `core/config_loader.lua`, `core/init_system.lua`, and `core/logger.lua` provide configuration, lifecycle, and logging foundations.
- Utilities: `utils/` houses reusable helpers (hotkeys, apps, displays, notifications, window math).
- Feature Modules: `modules/` implements user-facing automation (window management, app launcher, media controls, mouse automation, etc.).
- Local CLI Helpers: `scripts/` holds standalone zero-dependency local helpers invoked by feature modules (such as `scripts/display_power.py` for SkyLight display soft-disable/enable).
- Tests: `tests/` holds standalone Lua specs (`display_layout_state_machine_spec.lua`, `mouse_scroll_spec.lua`) for state-machine and input logic.
- Documentation & Diagrams: stable notes live in `docs/*.md` and `docs/modules/*.md`; system and hardware PlantUML diagrams live in `docs/diagrams/`, while module-specific PlantUML diagrams live in `docs/modules/diagrams/`.

## Execution Flow
1. Configuration defaults load and merge with user overrides.
2. Core utilities initialise; modules register themselves with the init system.
3. Feature modules run `init`, setting up hotkeys, event taps, or watchers.
4. Lazy modules wait for user-triggered hotkeys before performing heavy initialisation.
5. Debug helpers (e.g., `hs.debugHammerspoon.status()`) summarise active modules and services.

## Design Principles
- Modularity: Each feature encapsulates its responsibilities and interacts with shared utilities through well-defined interfaces.
- Fail-Fast: Modules log and exit early on invalid configuration or unavailable APIs to avoid silent failures.
- Single Source of Truth: Behavioural details live in code and inline comments; documentation focuses on capabilities and integration points.
- Observability: Consistent logging via `core.logger` and deliberate alerts keep automation transparent.

## Extending the System
- Add new modules under `modules/` and register them with `core.init_system`.
- Extend configuration through `config/*.lua` and document new keys alongside module summaries.
- User-editable key combinations are only edited in `config/hotkeys.lua`; keep fallback defaults in the owning module.
- Use `utils/hotkey_utils.lua` for all hotkey bindings to maintain announcement policy cohesion.
- Update system and hardware diagrams in `docs/diagrams/`, and module-specific diagrams in `docs/modules/diagrams/`; validate using `plantuml --check-syntax`.
