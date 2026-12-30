"""
Connection CLI commands — device adb/win32/all, connect adb, connect win32.

Thin shells over ``services.connection``.
"""
from __future__ import annotations

import click

from maafw_cli.cli import pass_ctx, CliContext
from maafw_cli.core.errors import MaafwError
from maafw_cli.services.connection import (
    do_connect_adb, do_connect_win32, do_device_list,
    do_connect_playcover, do_connect_wlroots, do_connect_gamescope,
)


# ── device ───────────────────────────────────────────────────────

@click.group()
def device():
    """Discover available devices."""
    pass


def _device_list(
    ctx: CliContext, *, adb_flag: bool, win32_flag: bool,
    gamescope_flag: bool = False, filter: str | None = None,
) -> None:
    """Shared implementation for device adb / win32 / gamescope / all."""
    fmt = ctx.fmt

    try:
        result = ctx.run_raw(
            do_device_list, adb=adb_flag, win32=win32_flag,
            gamescope=gamescope_flag, filter=filter,
        )
    except MaafwError as e:
        fmt.error(str(e), exit_code=e.exit_code)
        return

    if fmt.json_mode:
        fmt.success(result)
        return

    all_mode = adb_flag and win32_flag and gamescope_flag

    adb_devices = result.get("adb", []) if adb_flag else []
    win32_windows = result.get("win32", []) if win32_flag else []
    gamescope_instances = result.get("gamescope", []) if gamescope_flag else []

    # In "all" mode, only fail when every source is empty
    if all_mode and not adb_devices and not win32_windows and not gamescope_instances:
        fmt.error("No devices found.", exit_code=3)
        return

    # In single-source mode, fail when that source is empty
    if not all_mode:
        if adb_flag and not adb_devices:
            fmt.error("No ADB devices found.", exit_code=3)
            return
        if win32_flag and not win32_windows:
            fmt.error("No Win32 windows found.", exit_code=3)
            return
        if gamescope_flag and not gamescope_instances:
            fmt.error("No gamescope instances found.", exit_code=3)
            return

    if adb_devices:
        lines = [f"  {d['name']:<30s} {d['address']}" for d in adb_devices]
        fmt.success(adb_devices, human=f"ADB devices ({len(adb_devices)}):\n" + "\n".join(lines))

    if win32_windows:
        lines = [f"  {w['hwnd']:<14s} {w['window_name']:<25s} {w['class_name']}" for w in win32_windows]
        fmt.success(win32_windows, human=f"Win32 windows ({len(win32_windows)}):\n" + "\n".join(lines))

    if gamescope_instances:
        lines = [
            f"  {g['display_no']:<6d} node={g['pipewire_node_id']:<6d} {g['eis_socket_path']}"
            for g in gamescope_instances
        ]
        fmt.success(
            gamescope_instances,
            human=f"Gamescope instances ({len(gamescope_instances)}):\n" + "\n".join(lines),
        )


@device.command("adb")
@click.argument("filter", required=False, default=None)
@pass_ctx
def device_adb(ctx: CliContext, filter: str | None) -> None:
    """List ADB devices. Optionally filter by name or address substring."""
    _device_list(ctx, adb_flag=True, win32_flag=False, filter=filter)


@device.command("win32")
@click.argument("filter", required=False, default=None)
@pass_ctx
def device_win32(ctx: CliContext, filter: str | None) -> None:
    """List Win32 windows. Optionally filter by window name or class name substring."""
    _device_list(ctx, adb_flag=False, win32_flag=True, filter=filter)


@device.command("gamescope")
@click.argument("filter", required=False, default=None)
@pass_ctx
def device_gamescope(ctx: CliContext, filter: str | None) -> None:
    """List running gamescope instances (Linux). Optionally filter by display number substring."""
    _device_list(ctx, adb_flag=False, win32_flag=False, gamescope_flag=True, filter=filter)


@device.command("all")
@click.argument("filter", required=False, default=None)
@pass_ctx
def device_all(ctx: CliContext, filter: str | None) -> None:
    """List ADB devices, Win32 windows and gamescope instances. Optionally filter by name substring."""
    _device_list(ctx, adb_flag=True, win32_flag=True, gamescope_flag=True, filter=filter)


# ── connect ──────────────────────────────────────────────────────

@click.group()
def connect():
    """Connect to a device."""
    pass


@connect.command("adb")
@click.argument("device")
@click.option("--size", type=str, default="short:720", show_default=True,
              help="Screenshot resolution: 'short:<px>' (short-side), 'long:<px>' (long-side), or 'raw' (no scaling).")
@click.option("--screencap-method", type=str, default=None,
              help="ADB screenshot method (comma-separated for fallback, e.g. Default). "
                   "Uses device-reported default when omitted.")
@click.option("--input-method", type=str, default=None,
              help="ADB input method (comma-separated for fallback, e.g. Default). "
                   "Uses device-reported default when omitted.")
@pass_ctx
def connect_adb(ctx: CliContext, device: str, size: str,
                screencap_method: str | None, input_method: str | None) -> None:
    """Connect to an ADB device by name or address.

    DEVICE is the device name as shown by ``device adb``.
    Use global ``--on NAME`` to assign a session name (default: 'default').
    """
    name = ctx.on or "default"
    ctx.run(
        do_connect_adb,
        device=device,
        size=size,
        screencap_method=screencap_method,
        input_method=input_method,
        session_name=name,
    )


@connect.command("win32")
@click.argument("window")
@click.option("--size", type=str, default="short:720", show_default=True,
              help="Screenshot resolution: 'raw' (no scaling), 'short:<px>' (short-side), or 'long:<px>' (long-side).")
@click.option("--screencap-method", type=str,
              default="FramePool", show_default=True,
              help="Win32 screenshot method (comma-separated for fallback, e.g. FramePool,PrintWindow).")
@click.option("--input-method", type=str,
              default="PostMessage", show_default=True,
              help="Win32 input method (comma-separated for fallback, e.g. PostMessage,Seize).")
@pass_ctx
def connect_win32_cmd(ctx: CliContext, window: str, size: str,
                      screencap_method: str, input_method: str) -> None:
    """Connect to a Win32 window by title or hwnd (0x...).

    WINDOW is a window title substring (case-insensitive) or a hex hwnd
    like ``0x000A0B2C``.
    Use global ``--on NAME`` to assign a session name (default: 'default').
    """
    name = ctx.on or "default"
    ctx.run(
        do_connect_win32,
        window=window,
        screencap_method=screencap_method,
        input_method=input_method,
        size=size,
        session_name=name,
    )


@connect.command("playcover")
@click.argument("address")
@click.option("--uuid", required=True,
              help="UUID of the PlayCover application instance.")
@pass_ctx
def connect_playcover_cmd(ctx: CliContext, address: str, uuid: str) -> None:
    """Connect to a PlayCover iOS application (macOS).

    ADDRESS is the PlayCover relay address.
    Use global ``--on NAME`` to assign a session name (default: 'default').
    """
    name = ctx.on or "default"
    ctx.run(
        do_connect_playcover,
        address=address,
        uuid=uuid,
        session_name=name,
    )


@connect.command("wlroots")
@click.argument("wlr_socket_path")
@pass_ctx
def connect_wlroots_cmd(ctx: CliContext, wlr_socket_path: str) -> None:
    """Connect to a wlroots Wayland compositor (Linux).

    WLR_SOCKET_PATH is the path to the wlroots Wayland socket.
    Use global ``--on NAME`` to assign a session name (default: 'default').
    """
    name = ctx.on or "default"
    ctx.run(
        do_connect_wlroots,
        wlr_socket_path=wlr_socket_path,
        session_name=name,
    )


@connect.command("gamescope")
@click.argument("display_no", type=int)
@click.option("--screencap-method", type=str, default="PipeWire", show_default=True,
              help="Linux screenshot method (e.g. PipeWire).")
@click.option("--input-method", type=str, default="Libei", show_default=True,
              help="Linux input method (e.g. Libei, UInput).")
@pass_ctx
def connect_gamescope_cmd(ctx: CliContext, display_no: int,
                          screencap_method: str, input_method: str) -> None:
    """Connect to a gamescope instance (Linux).

    DISPLAY_NO is the gamescope display number (n in gamescope-<n>),
    as shown by ``device gamescope``.
    Use global ``--on NAME`` to assign a session name (default: 'default').
    """
    name = ctx.on or "default"
    ctx.run(
        do_connect_gamescope,
        display_no=display_no,
        screencap_method=screencap_method,
        input_method=input_method,
        session_name=name,
    )



