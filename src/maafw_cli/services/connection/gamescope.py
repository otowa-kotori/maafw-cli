"""
Gamescope connection service.
"""
from __future__ import annotations

from typing import Any

from maa.define import MaaLinuxInputMethodEnum, MaaLinuxScreencapMethodEnum

from maafw_cli.core.errors import DeviceConnectionError
from maafw_cli.core.log import logger
from maafw_cli.maafw import init_toolkit
from maafw_cli.services.connection._common import _parse_method_flags
from maafw_cli.services.registry import service


def _connect_gamescope_inner(
    display_no: int,
    screencap_method: str = "PipeWire",
    input_method: str = "Libei",
) -> tuple[dict[str, Any], Any]:
    """Connect to a running gamescope instance by display number.

    Returns (result_dict, Controller) — no side effects.
    """
    init_toolkit()

    from maafw_cli.maafw.controllers.gamescope import (
        connect_gamescope as _connect,
        find_gamescope_instances,
    )

    instance = next(
        (i for i in find_gamescope_instances() if i.display_no == display_no),
        None,
    )
    if instance is None:
        raise DeviceConnectionError(
            f"No gamescope instance found for display {display_no}. "
            f"Use 'device gamescope' to list instances."
        )

    sc = _parse_method_flags(screencap_method, MaaLinuxScreencapMethodEnum, "screencap_method")
    inp = _parse_method_flags(input_method, MaaLinuxInputMethodEnum, "input_method")

    logger.info("Connecting to gamescope display %s...", display_no)
    controller = _connect(
        sc,
        inp,
        pipewire_node_id=instance.pipewire_node_id,
        eis_socket_path=instance.eis_socket_path,
    )
    if controller is None:
        raise DeviceConnectionError(
            f"Failed to connect to gamescope display {display_no}."
        )

    result = {
        "type": "gamescope",
        "display_no": display_no,
        "pipewire_node_id": instance.pipewire_node_id,
        "eis_socket_path": instance.eis_socket_path,
    }
    return result, controller


@service(
    name="connect_gamescope",
    needs_session=False,
    human=lambda r: f"Connected to gamescope display {r.get('display_no', '?')} as '{r.get('session', 'default')}'",
)
def do_connect_gamescope(
    display_no: int,
    screencap_method: str = "PipeWire",
    input_method: str = "Libei",
    session_name: str = "default",
) -> dict:
    """Connect to a gamescope instance (direct-call fallback for DISPATCH table)."""
    result, _controller = _connect_gamescope_inner(display_no, screencap_method, input_method)
    result["session"] = session_name
    return result
