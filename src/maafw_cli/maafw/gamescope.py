"""
Backward-compatible re-export — actual implementation lives in
``maafw_cli.maafw.controllers.gamescope``.
"""
from maafw_cli.maafw.controllers.gamescope import *  # noqa: F401,F403
from maafw_cli.maafw.controllers.gamescope import (  # noqa: F811
    GamescopeInstanceInfo,
    connect_gamescope,
    find_gamescope_instances,
)

__all__ = ["GamescopeInstanceInfo", "find_gamescope_instances", "connect_gamescope"]
