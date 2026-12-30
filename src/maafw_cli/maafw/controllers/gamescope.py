"""
Gamescope discovery and connection — thin wrapper around MaaFramework.

Gamescope instances are captured through LinuxController with PipeWire
node attachment and libei (EIS) input.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from maa.controller import LinuxController
from maa.toolkit import Toolkit

from maafw_cli.core.log import Timer

_log = logging.getLogger("maafw_cli.gamescope")


@dataclass
class GamescopeInstanceInfo:
    display_no: int
    pipewire_node_id: int
    eis_socket_path: str


def find_gamescope_instances() -> list[GamescopeInstanceInfo]:
    with Timer("gamescope discovery", log=_log):
        instances = Toolkit.find_gamescope_instances()
    return [
        GamescopeInstanceInfo(
            display_no=int(i.display_no),
            pipewire_node_id=int(i.pipewire_node_id),
            eis_socket_path=str(i.eis_socket_path),
        )
        for i in instances
    ]


def connect_gamescope(
    screencap_method: int,
    input_method: int,
    pipewire_node_id: int = 0,
    eis_socket_path: str = "",
    use_win32_vk_code: bool = True,
) -> LinuxController | None:
    config: dict = {
        "screencap_method": screencap_method,
        "input_method": input_method,
        "use_win32_vk_code": use_win32_vk_code,
    }
    if pipewire_node_id > 0:
        config["pw_node_id"] = pipewire_node_id
    if eis_socket_path:
        config["eis_socket_path"] = eis_socket_path

    ctrl = LinuxController(config)
    with Timer("Gamescope connection", log=_log):
        if not ctrl.post_connection().wait().succeeded:
            if hasattr(ctrl, "destroy"):
                ctrl.destroy()
            return None
    return ctrl
