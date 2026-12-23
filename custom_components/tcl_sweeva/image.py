"""Private image entity for an explicitly refreshed Carvis map."""
from __future__ import annotations

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SweevaConfigEntry
from .coordinator import SweevaCoordinator
from .entity import SweevaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: SweevaConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities(CarvisMapImage(hass, coordinator) for coordinator in entry.runtime_data.coordinators.values())


class CarvisMapImage(SweevaEntity, ImageEntity):
    """Active map; image requests return cached PNG bytes, not more TCL requests."""

    _attr_translation_key = "map"
    _attr_content_type = "image/png"

    def __init__(self, hass: HomeAssistant, coordinator: SweevaCoordinator) -> None:
        SweevaEntity.__init__(self, coordinator, "map_image")
        ImageEntity.__init__(self, hass)
        self._attr_image_last_updated = coordinator.map_image_updated_at

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.coordinator.map_image_entity_id = self.entity_id
        self.coordinator.async_update_listeners()

    async def async_will_remove_from_hass(self) -> None:
        if self.coordinator.map_image_entity_id == self.entity_id:
            self.coordinator.map_image_entity_id = None
        await super().async_will_remove_from_hass()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._attr_image_last_updated = self.coordinator.map_image_updated_at
        super()._handle_coordinator_update()

    async def async_image(self) -> bytes | None:
        return self.coordinator.map_png
