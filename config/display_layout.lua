-- Display layout configuration (displayplacer for layout repair, m1ddc for best-effort home/office input commands)
-- Home profiles are configured for dual 2560x1440 external monitors:
-- - Lid closed: 2 screens (external-only)
-- - Lid open: 3 screens (internal + 2 externals), with the middle external as primary

local config = {}

config.display_layout = {
    enabled = true,

    displayplacer = {
        paths = {
            "/opt/homebrew/bin/displayplacer",
            "/usr/local/bin/displayplacer",
        }
    },

    display_power = {
        python_paths = {
            "/usr/bin/python3",
            "/opt/homebrew/bin/python3",
            "/usr/local/bin/python3",
        },
        script = "scripts/display_power.py",
        configure_mode = "session",
    },

    m1ddc = {
        paths = {
            "/opt/homebrew/bin/m1ddc",
            "/usr/local/bin/m1ddc",
        },

        -- Home second external (DQ27F165L, UUID D062...) has two HDMI inputs and no DP cable:
        -- Mac connects via Dell dock -> KVM OUT HDMI1 -> Monitor 2 HDMI 2 (ioreg Downstream=HDMI);
        -- the Windows PC connects directly to Monitor 2 HDMI 1.
        -- Uses SkyLight soft_disable (kCGConfigureForSession) to cut the Mac HDMI signal so the
        -- monitor auto-switches to HDMI 1 while removing the display from macOS desktop topology.
        home_second_external_input_toggle = {
            mode = "soft_disable",
            command = "input",
            mac_input = 18,
            alt_input = 17,
            mac_label = "HDMI 2",
            alt_label = "HDMI 1",
            reconnect_delay_seconds = 1.5,
        },

        -- Office second external (DELL P2422H, UUID E5AD...) uses SkyLight soft_disable
        -- (kCGConfigureForSession) to remove the display from macOS topology and cut signal,
        -- with best-effort DDC values kept for restore.
        office_second_external_input_toggle = {
            mode = "soft_disable",
            command = "input",
            mac_input = 15,
            alt_input = 17,
            mac_label = "DisplayPort 1",
            alt_label = "HDMI 1",
            reconnect_delay_seconds = 1.5,
        }
    },

    -- Automatic repair (wake/unlock/screen topology change).
    -- Keeps left-to-right display ordering and primary display consistent after wake/reconnect.
    auto_repair = {
        enabled = true,
        delay_seconds = 2.0,
        retry_interval_seconds = 2.0,
        max_attempts = 3,
    },

    notifications = {
        show_on_hotkey = true,
        show_on_auto_repair = false,
    },

    -- Deterministic profile priority when multiple profiles match.
    -- office / office_typec are the same physical screen via different input ports
    -- (DP→DP vs USB-C→internal DP); both produce identical layouts.
    -- *_open variants: MacBook lid open (internal display active).
    profile_order = {"home", "home_open", "office", "office_open", "office_typec", "office_typec_open"},

    profiles = {
        home = {
            enabled = true,

            -- Safety: only auto-apply when exactly 2 screens are detected (no internal display).
            -- This matches the "lid closed" setup and avoids re-arranging when the internal
            -- display is open. Adjust later if needed.
            require_total_screens = 2,

            -- Leave refresh rate unspecified unless a display needs a stability cap.
            screens = {
                {
                    id = "F612A96D-269C-436C-92B1-E8C47E6272E6",
                    res = "2560x1440",
                    scaling = "off",
                    origin = {0, 0}, -- main display
                    degree = 0,
                    enabled = true,
                },
                {
                    id = "D0627D9C-EEDB-417D-88ED-C5FE3663710D",
                    res = "2560x1440",
                    hz = 60,
                    scaling = "off",
                    origin = {2560, 0},
                    degree = 0,
                    enabled = true,
                },
            }
        },

        home_open = {
            enabled = true,

            -- Lid open: internal + 2 externals. Make the middle external the primary display.
            require_total_screens = 3,

            screens = {
                {
                    id = "F612A96D-269C-436C-92B1-E8C47E6272E6",
                    res = "2560x1440",
                    scaling = "off",
                    origin = {0, 0}, -- main display (middle)
                    degree = 0,
                    enabled = true,
                },
                {
                    id = "37D8832A-2D66-02CA-B9F7-8F30A301B230",
                    res = "1512x982",
                    scaling = "on",
                    origin = {-1512, 0}, -- left (internal)
                    degree = 0,
                    enabled = true,
                },
                {
                    id = "D0627D9C-EEDB-417D-88ED-C5FE3663710D",
                    res = "2560x1440",
                    scaling = "off",
                    origin = {2560, 0}, -- right
                    degree = 0,
                    enabled = true,
                },
            }
        },

        -- First external via DP→DP connection, lid closed
        office = {
            enabled = true,
            require_total_screens = 2,

            screens = {
                {
                    id = "075DB5BC-C716-43A9-9B8F-74B020DAE11A",
                    res = "2560x1440",
                    scaling = "off",
                    origin = {0, 0}, -- main display (left)
                    degree = 0,
                    enabled = true,
                },
                {
                    id = "E5AD9F0D-0529-4234-ABF2-4053381A7C58",
                    res = "1920x1080",
                    scaling = "off",
                    origin = {2560, 0}, -- right
                    degree = 0,
                    enabled = true,
                },
            }
        },

        -- First external via DP→DP connection, lid open (internal + 2 externals).
        -- Left-to-right: internal -> first external (main) -> second external.
        office_open = {
            enabled = true,
            require_total_screens = 3,

            screens = {
                {
                    id = "37D8832A-2D66-02CA-B9F7-8F30A301B230",
                    res = "1800x1169",
                    scaling = "on",
                    origin = {-1800, 0}, -- left (internal)
                    degree = 0,
                    enabled = true,
                },
                {
                    id = "075DB5BC-C716-43A9-9B8F-74B020DAE11A",
                    res = "2560x1440",
                    scaling = "off",
                    origin = {0, 0}, -- middle (main display)
                    degree = 0,
                    enabled = true,
                },
                {
                    id = "E5AD9F0D-0529-4234-ABF2-4053381A7C58",
                    res = "1920x1080",
                    scaling = "off",
                    origin = {2560, 0}, -- right
                    degree = 0,
                    enabled = true,
                },
            }
        },

        -- First external via USB-C→internal DP connection, lid closed
        office_typec = {
            enabled = true,
            require_total_screens = 2,

            screens = {
                {
                    id = "3C67BC99-4806-4DFE-878D-A6E51B4BE48D",
                    res = "2560x1440",
                    scaling = "off",
                    origin = {0, 0}, -- main display (left)
                    degree = 0,
                    enabled = true,
                },
                {
                    id = "E5AD9F0D-0529-4234-ABF2-4053381A7C58",
                    res = "1920x1080",
                    scaling = "off",
                    origin = {2560, 0}, -- right
                    degree = 0,
                    enabled = true,
                },
            }
        },

        -- First external via USB-C→internal DP connection, lid open (internal + 2 externals).
        -- Left-to-right: internal -> first external (main) -> second external.
        office_typec_open = {
            enabled = true,
            require_total_screens = 3,

            screens = {
                {
                    id = "37D8832A-2D66-02CA-B9F7-8F30A301B230",
                    res = "1800x1169",
                    scaling = "on",
                    origin = {-1800, 0}, -- left (internal)
                    degree = 0,
                    enabled = true,
                },
                {
                    id = "3C67BC99-4806-4DFE-878D-A6E51B4BE48D",
                    res = "2560x1440",
                    scaling = "off",
                    origin = {0, 0}, -- middle (main display)
                    degree = 0,
                    enabled = true,
                },
                {
                    id = "E5AD9F0D-0529-4234-ABF2-4053381A7C58",
                    res = "1920x1080",
                    scaling = "off",
                    origin = {2560, 0}, -- right
                    degree = 0,
                    enabled = true,
                },
            }
        }
    }
}

return config
