"""Serve bundled Carvis frontend files without copying any user map to /local."""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
_ASSETS = Path(__file__).parent / "frontend"
_STATIC = "/tcl_sweeva/static"
_LOADER = f"{_STATIC}/carvis-loader.js?v=0.14.0"
_KEY_LOCK = f"{DOMAIN}_frontend_lock"
_KEY_PATHS = f"{DOMAIN}_frontend_paths"
_KEY_REGISTERED = f"{DOMAIN}_frontend_registered"


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Register once per HA process, even with several account entries or reloads."""
    if "frontend" not in hass.config.components:
        return
    lock = hass.data.setdefault(_KEY_LOCK, asyncio.Lock())
    async with lock:
        if hass.data.get(_KEY_REGISTERED):
            return
        try:
            if not hass.data.get(_KEY_PATHS):
                files = [_ASSETS / "carvis-loader.js", _ASSETS / "carvis-test-card.js"]
                if not await hass.async_add_executor_job(lambda: all(p.is_file() for p in files)):
                    _LOGGER.warning("Carvis frontend assets are missing; robot controls remain available")
                    return
                await hass.http.async_register_static_paths(
                    [StaticPathConfig(f"{_STATIC}/{p.name}", str(p), False) for p in files]
                )
                hass.data[_KEY_PATHS] = True
            add_extra_js_url(hass, _LOADER)
            hass.data[_KEY_REGISTERED] = True
        except Exception as err:
            # Frontend availability must never break an already working vacuum entry.
            _LOGGER.warning("Could not register Carvis frontend (%s); robot controls remain available", type(err).__name__)
