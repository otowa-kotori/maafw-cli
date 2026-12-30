"""
Tests for gamescope controller — maafw wrapper + service inner + service decorator.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from maafw_cli.core.errors import DeviceConnectionError


# ── maafw wrapper ────────────────────────────────────────────────


class TestConnectGamescopeWrapper:
    def test_success(self):
        from maafw_cli.maafw.controllers.gamescope import connect_gamescope

        mock_ctrl = MagicMock()
        mock_ctrl.post_connection.return_value.wait.return_value.succeeded = True

        with patch("maafw_cli.maafw.controllers.gamescope.LinuxController", return_value=mock_ctrl) as ctor:
            result = connect_gamescope(4, 4, pipewire_node_id=70, eis_socket_path="/run/user/1000/gamescope-0-ei")

        assert result is mock_ctrl
        config = ctor.call_args.args[0]
        assert config == {
            "screencap_method": 4,
            "input_method": 4,
            "use_win32_vk_code": True,
            "pw_node_id": 70,
            "eis_socket_path": "/run/user/1000/gamescope-0-ei",
        }

    def test_omits_missing_instance_fields(self):
        from maafw_cli.maafw.controllers.gamescope import connect_gamescope

        mock_ctrl = MagicMock()
        mock_ctrl.post_connection.return_value.wait.return_value.succeeded = True

        with patch("maafw_cli.maafw.controllers.gamescope.LinuxController", return_value=mock_ctrl) as ctor:
            connect_gamescope(4, 2, pipewire_node_id=0, eis_socket_path="")

        config = ctor.call_args.args[0]
        assert "pw_node_id" not in config
        assert "eis_socket_path" not in config

    def test_failure_returns_none(self):
        from maafw_cli.maafw.controllers.gamescope import connect_gamescope

        mock_ctrl = MagicMock()
        mock_ctrl.post_connection.return_value.wait.return_value.succeeded = False

        with patch("maafw_cli.maafw.controllers.gamescope.LinuxController", return_value=mock_ctrl):
            result = connect_gamescope(4, 4, pipewire_node_id=70)

        assert result is None
        mock_ctrl.destroy.assert_called_once()


class TestFindGamescopeInstancesWrapper:
    def test_find(self):
        from maa.toolkit import GamescopeInstance

        from maafw_cli.maafw.controllers.gamescope import find_gamescope_instances

        fake = [GamescopeInstance(display_no=0, pipewire_node_id=70, eis_socket_path="/run/g-0-ei")]
        with patch("maafw_cli.maafw.controllers.gamescope.Toolkit.find_gamescope_instances", return_value=fake):
            result = find_gamescope_instances()

        assert len(result) == 1
        assert result[0].display_no == 0
        assert result[0].pipewire_node_id == 70
        assert result[0].eis_socket_path == "/run/g-0-ei"


# ── service inner ────────────────────────────────────────────────


class TestConnectGamescopeInner:
    def _patch(self, instances, mock_ctrl=None):
        if mock_ctrl is None:
            mock_ctrl = MagicMock()
            mock_ctrl.post_connection.return_value.wait.return_value.succeeded = True
        return (
            patch("maafw_cli.services.connection.gamescope.init_toolkit"),
            patch(
                "maafw_cli.maafw.controllers.gamescope.find_gamescope_instances",
                return_value=instances,
            ),
            patch(
                "maafw_cli.maafw.controllers.gamescope.LinuxController",
                return_value=mock_ctrl,
            ),
            mock_ctrl,
        )

    def test_success(self):
        from maafw_cli.maafw.controllers.gamescope import GamescopeInstanceInfo
        from maafw_cli.services.connection.gamescope import _connect_gamescope_inner

        instances = [GamescopeInstanceInfo(0, 70, "/run/user/1000/gamescope-0-ei")]
        p1, p2, p3, mock_ctrl = self._patch(instances)
        with p1, p2, p3:
            result, controller = _connect_gamescope_inner(0)

        assert result == {
            "type": "gamescope",
            "display_no": 0,
            "pipewire_node_id": 70,
            "eis_socket_path": "/run/user/1000/gamescope-0-ei",
        }
        assert controller is mock_ctrl

    def test_instance_not_found(self):
        from maafw_cli.services.connection.gamescope import _connect_gamescope_inner

        p1, p2, p3, _ = self._patch([])
        with p1, p2, p3:
            with pytest.raises(DeviceConnectionError, match="No gamescope instance"):
                _connect_gamescope_inner(3)

    def test_failure_raises(self):
        from maafw_cli.maafw.controllers.gamescope import GamescopeInstanceInfo
        from maafw_cli.services.connection.gamescope import _connect_gamescope_inner

        mock_ctrl = MagicMock()
        mock_ctrl.post_connection.return_value.wait.return_value.succeeded = False
        instances = [GamescopeInstanceInfo(0, 70, "/run/g-0-ei")]
        p1, p2, p3, _ = self._patch(instances, mock_ctrl)
        with p1, p2, p3:
            with pytest.raises(DeviceConnectionError, match="Failed to connect"):
                _connect_gamescope_inner(0)

    def test_invalid_method_name(self):
        from maafw_cli.maafw.controllers.gamescope import GamescopeInstanceInfo
        from maafw_cli.services.connection.gamescope import _connect_gamescope_inner

        instances = [GamescopeInstanceInfo(0, 70, "/run/g-0-ei")]
        p1, p2, p3, _ = self._patch(instances)
        with p1, p2, p3:
            with pytest.raises(DeviceConnectionError, match="Invalid screencap_method"):
                _connect_gamescope_inner(0, screencap_method="Bogus")


# ── service decorator ────────────────────────────────────────────


class TestConnectGamescopeService:
    def test_dispatch_key(self):
        from maafw_cli.services.connection.gamescope import do_connect_gamescope
        assert do_connect_gamescope.dispatch_key == "connect_gamescope"

    def test_needs_session_false(self):
        from maafw_cli.services.connection.gamescope import do_connect_gamescope
        assert do_connect_gamescope.needs_session is False

    def test_service_calls_inner(self):
        from maafw_cli.services.connection.gamescope import do_connect_gamescope

        mock_ctrl = MagicMock()
        inner_result = ({"type": "gamescope", "display_no": 0}, mock_ctrl)

        with patch("maafw_cli.services.connection.gamescope._connect_gamescope_inner", return_value=inner_result):
            result = do_connect_gamescope(display_no=0, session_name="test")

        assert result["session"] == "test"
        assert result["type"] == "gamescope"


class TestDeviceGamescopeList:
    def test_list_gamescope(self):
        from maafw_cli.maafw.controllers.gamescope import GamescopeInstanceInfo
        from maafw_cli.services.connection.device import do_device_list

        instances = [GamescopeInstanceInfo(0, 70, "/run/g-0-ei")]
        with patch("maafw_cli.services.connection.device.init_toolkit"), \
             patch("maafw_cli.maafw.gamescope.find_gamescope_instances", return_value=instances):
            result = do_device_list(adb=False, win32=False, gamescope=True)

        assert result == {
            "gamescope": [{
                "display_no": 0,
                "pipewire_node_id": 70,
                "eis_socket_path": "/run/g-0-ei",
            }]
        }
