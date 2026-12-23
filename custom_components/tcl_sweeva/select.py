"""Select entities for TCL Sweeva."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SweevaConfigEntry
from .coordinator import CLEAN_MODES, SweevaCoordinator
from .entity import SweevaEntity

SUCTION_OPTIONS = ["quiet", "standard", "strong", "turbo"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SweevaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    entities: list[SweevaEntity] = []
    for coordinator in entry.runtime_data.coordinators.values():
        entities.append(SuctionSelect(coordinator))
        entities.append(CleaningModeSelect(coordinator))
    async_add_entities(entities)


class SuctionSelect(SweevaEntity, SelectEntity):
    """Suction strength."""

    _attr_translation_key = "suction"
    _attr_options = SUCTION_OPTIONS

    def __init__(self, coordinator: SweevaCoordinator) -> None:
        super().__init__(coordinator, "suction")

    @property
    def current_option(self) -> str | None:
        suction = self.coordinator.data.state.suction
        if suction is None or not 0 <= suction < len(SUCTION_OPTIONS):
            return None
        return SUCTION_OPTIONS[suction]

    async def async_select_option(self, option: str) -> None:
        if option not in SUCTION_OPTIONS:
            raise ServiceValidationError(f"Unsupported suction: {option!r}")
        await self.coordinator.async_command({"fanMode": SUCTION_OPTIONS.index(option)})


class CleaningModeSelect(SweevaEntity, SelectEntity):
    """Select the next cleaning mode without starting the robot."""

    _attr_translation_key = "cleaning_mode"
    _attr_options = list(CLEAN_MODES)

    def __init__(self, coordinator: SweevaCoordinator) -> None:
        super().__init__(coordinator, "cleaning_mode")

    @property
    def current_option(self) -> str | None:
        return self.coordinator.clean_plan["mode"]

    async def async_select_option(self, option: str) -> None:
        if option not in CLEAN_MODES:
            raise ServiceValidationError(f"Unsupported cleaning mode: {option!r}")
        self.coordinator.set_clean_plan(option)
