#!/usr/bin/env python3
"""Control external display soft-disable/enable via macOS SkyLight private APIs.

Uses SLSConfigureDisplayEnabled with kCGConfigureForSession (default) so changes
never persist to permanent WindowServer preferences and automatically revert on
logout or reboot.
"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.util
import json
import sys
import uuid
from typing import Any

CONFIGURE_FOR_APP_ONLY = 0
CONFIGURE_FOR_SESSION = 1

CONFIGURE_MODES: dict[str, int] = {
    "app": CONFIGURE_FOR_APP_ONLY,
    "session": CONFIGURE_FOR_SESSION,
}

SKYLIGHT_FRAMEWORK_PATH = "/System/Library/PrivateFrameworks/SkyLight.framework/SkyLight"
COLORSYNC_FRAMEWORK_PATH = "/System/Library/Frameworks/ColorSync.framework/ColorSync"


class DisplayPowerError(RuntimeError):
    """Raised when a macOS display query or configuration call fails."""


class CFUUIDBytes(ctypes.Structure):
    """CoreFoundation 16-byte UUID struct."""

    _fields_ = [(f"byte{i}", ctypes.c_uint8) for i in range(16)]


def _load_apis() -> tuple[Any, Any, Any, Any]:
    """Load CoreGraphics, SkyLight, ColorSync, and CoreFoundation ctypes handles.

    Returns:
        Tuple of (CoreGraphics, SkyLight, ColorSync, CoreFoundation) CDLL objects.
        Uses Any because ctypes.CDLL exposes dynamic C symbol attributes.
    """
    cg_path = ctypes.util.find_library("CoreGraphics")
    cf_path = ctypes.util.find_library("CoreFoundation")
    if not cg_path or not cf_path:
        raise DisplayPowerError("Required macOS CoreGraphics/CoreFoundation frameworks not found")

    cg = ctypes.CDLL(cg_path)
    sl = ctypes.CDLL(SKYLIGHT_FRAMEWORK_PATH)
    cs = ctypes.CDLL(COLORSYNC_FRAMEWORK_PATH)
    cf = ctypes.CDLL(cf_path)

    cf.CFUUIDGetUUIDBytes.argtypes = [ctypes.c_void_p]
    cf.CFUUIDGetUUIDBytes.restype = CFUUIDBytes
    cf.CFRelease.argtypes = [ctypes.c_void_p]

    cg.CGGetOnlineDisplayList.argtypes = [
        ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.POINTER(ctypes.c_uint32),
    ]
    cg.CGGetOnlineDisplayList.restype = ctypes.c_int32
    cg.CGDisplayIsMain.argtypes = [ctypes.c_uint32]
    cg.CGDisplayIsMain.restype = ctypes.c_bool
    cg.CGDisplayIsActive.argtypes = [ctypes.c_uint32]
    cg.CGDisplayIsActive.restype = ctypes.c_bool
    cg.CGDisplayIsInMirrorSet.argtypes = [ctypes.c_uint32]
    cg.CGDisplayIsInMirrorSet.restype = ctypes.c_bool

    cs.CGDisplayCreateUUIDFromDisplayID.argtypes = [ctypes.c_uint32]
    cs.CGDisplayCreateUUIDFromDisplayID.restype = ctypes.c_void_p

    sl.SLSBeginDisplayConfiguration.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
    sl.SLSBeginDisplayConfiguration.restype = ctypes.c_int32
    sl.SLSConfigureDisplayEnabled.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_bool]
    sl.SLSConfigureDisplayEnabled.restype = ctypes.c_int32
    sl.SLSCompleteDisplayConfiguration.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    sl.SLSCompleteDisplayConfiguration.restype = ctypes.c_int32
    sl.SLSCancelDisplayConfiguration.argtypes = [ctypes.c_void_p]
    sl.SLSCancelDisplayConfiguration.restype = ctypes.c_int32

    return cg, sl, cs, cf


def list_online_displays(cg: Any, cs: Any, cf: Any) -> list[dict[str, Any]]:
    """Return online display descriptors including numeric ID and persistent UUID."""
    count = ctypes.c_uint32(0)
    err = cg.CGGetOnlineDisplayList(0, None, ctypes.byref(count))
    if err != 0:
        raise DisplayPowerError(f"CGGetOnlineDisplayList(count) failed with code {err}")

    if count.value == 0:
        return []

    displays = (ctypes.c_uint32 * count.value)()
    err = cg.CGGetOnlineDisplayList(count.value, displays, ctypes.byref(count))
    if err != 0:
        raise DisplayPowerError(f"CGGetOnlineDisplayList(list) failed with code {err}")

    result: list[dict[str, Any]] = []
    for display_id in displays:
        uuid_ref = cs.CGDisplayCreateUUIDFromDisplayID(display_id)
        if not uuid_ref:
            uuid_str = ""
        else:
            uuid_bytes = cf.CFUUIDGetUUIDBytes(uuid_ref)
            raw = bytes(getattr(uuid_bytes, f"byte{i}") for i in range(16))
            uuid_str = str(uuid.UUID(bytes=raw)).upper()
            cf.CFRelease(uuid_ref)

        result.append(
            {
                "id": int(display_id),
                "uuid": uuid_str,
                "active": bool(cg.CGDisplayIsActive(display_id)),
                "main": bool(cg.CGDisplayIsMain(display_id)),
                "mirrored": bool(cg.CGDisplayIsInMirrorSet(display_id)),
            }
        )
    return result


def set_display_enabled(sl: Any, display_id: int, enabled: bool, mode_value: int) -> None:
    """Apply SLSConfigureDisplayEnabled inside a SkyLight configuration transaction."""
    config_ref = ctypes.c_void_p()
    err_begin = sl.SLSBeginDisplayConfiguration(ctypes.byref(config_ref))
    if err_begin != 0 or not config_ref:
        raise DisplayPowerError(f"SLSBeginDisplayConfiguration failed with code {err_begin}")

    err_cfg = sl.SLSConfigureDisplayEnabled(config_ref, display_id, enabled)
    if err_cfg != 0:
        sl.SLSCancelDisplayConfiguration(config_ref)
        raise DisplayPowerError(
            f"SLSConfigureDisplayEnabled(id={display_id}, enabled={enabled}) failed with code {err_cfg}"
        )

    err_complete = sl.SLSCompleteDisplayConfiguration(config_ref, mode_value)
    if err_complete != 0:
        raise DisplayPowerError(
            f"SLSCompleteDisplayConfiguration(id={display_id}, mode={mode_value}) failed with code {err_complete}"
        )


def _emit(payload: dict[str, Any], stream: Any = None) -> None:
    target = stream if stream is not None else sys.stdout
    target.write(json.dumps(payload, separators=(",", ":")) + "\n")


def _cmd_list() -> int:
    cg, _, cs, cf = _load_apis()
    displays = list_online_displays(cg, cs, cf)
    _emit({"ok": True, "displays": displays})
    return 0


def _cmd_disable(target_uuid: str, mode_name: str) -> int:
    normalized_uuid = target_uuid.strip().upper()
    if not normalized_uuid:
        raise DisplayPowerError("Target display UUID is required")

    cg, sl, cs, cf = _load_apis()
    displays = list_online_displays(cg, cs, cf)
    if len(displays) < 2:
        raise DisplayPowerError("Refusing to disable when fewer than 2 online displays exist")

    target = next((item for item in displays if item["uuid"] == normalized_uuid), None)
    if target is None:
        raise DisplayPowerError(f"Display UUID not found online: {normalized_uuid}")

    if target["main"]:
        raise DisplayPowerError(f"Refusing to disable main display id={target['id']}")

    mode_value = CONFIGURE_MODES[mode_name]
    set_display_enabled(sl, target["id"], False, mode_value)
    _emit(
        {
            "ok": True,
            "action": "disable",
            "display_id": target["id"],
            "uuid": normalized_uuid,
            "mode": mode_name,
        }
    )
    return 0


def _cmd_enable(display_id: int, mode_name: str) -> int:
    if display_id <= 0:
        raise DisplayPowerError(f"Display ID must be positive, got {display_id}")

    _, sl, _, _ = _load_apis()
    mode_value = CONFIGURE_MODES[mode_name]
    set_display_enabled(sl, display_id, True, mode_value)
    _emit(
        {
            "ok": True,
            "action": "enable",
            "display_id": display_id,
            "mode": mode_name,
        }
    )
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Soft-disable or re-enable an external display via macOS SkyLight APIs."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="List online displays as JSON")

    disable_parser = subparsers.add_parser("disable", help="Soft-disable a non-main display by UUID")
    disable_parser.add_argument("--uuid", required=True, help="Persistent screen UUID")
    disable_parser.add_argument(
        "--mode",
        choices=sorted(CONFIGURE_MODES.keys()),
        default="session",
        help="CoreGraphics configure scope (default: session)",
    )

    enable_parser = subparsers.add_parser("enable", help="Re-enable a display by numeric CGDirectDisplayID")
    enable_parser.add_argument("--id", dest="display_id", type=int, required=True, help="Numeric display ID")
    enable_parser.add_argument(
        "--mode",
        choices=sorted(CONFIGURE_MODES.keys()),
        default="session",
        help="CoreGraphics configure scope (default: session)",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "list":
            return _cmd_list()
        if args.command == "disable":
            return _cmd_disable(args.uuid, args.mode)
        if args.command == "enable":
            return _cmd_enable(args.display_id, args.mode)
        raise DisplayPowerError(f"Unsupported command: {args.command}")
    except (DisplayPowerError, OSError, ValueError) as exc:
        _emit({"ok": False, "error": str(exc)}, stream=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
