"""Push the vector map and cleaning path to the card, outside entity attributes."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_subscribe_map)


def _find_coordinator(hass: HomeAssistant, entity_id: str):
    registered = er.async_get(hass).async_get(entity_id)
    if registered is None or registered.platform != DOMAIN:
        return None
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        for device_id, coordinator in entry.runtime_data.coordinators.items():
            if registered.unique_id == f"{device_id}_vacuum":
                return coordinator
    return None


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/map/subscribe", vol.Required("entity_id"): str}
)
@callback
def ws_subscribe_map(hass: HomeAssistant, connection: Any, msg: dict[str, Any]) -> None:
    """Send the current scene now and after each map read."""
    if not connection.user.permissions.check_entity(msg["entity_id"], POLICY_READ):
        connection.send_error(msg["id"], websocket_api.ERR_UNAUTHORIZED, "Not allowed to read this vacuum")
        return
    coordinator = _find_coordinator(hass, msg["entity_id"])
    if coordinator is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Not a TCL Sweeva vacuum")
        return

    sent_key: str | None = None
    sent_points: list = []

    @callback
    def send() -> None:
        """Send the plan only when it changed, and only the new part of the path."""
        nonlocal sent_key, sent_points
        message = dict(coordinator.map_scene_message)
        if message["key"] is not None and message["key"] == sent_key:
            del message["scene"]
        points = message["path"]["points"]
        known = len(sent_points) if points[:len(sent_points)] == sent_points else 0
        message["path"] = {**message["path"], "from": known, "points": points[known:]}
        sent_key, sent_points = message["key"], points
        connection.send_message(websocket_api.event_message(msg["id"], message))

    connection.subscriptions[msg["id"]] = coordinator.async_add_map_listener(send)
    connection.send_result(msg["id"])
    send()
