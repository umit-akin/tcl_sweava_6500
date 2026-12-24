# TCL Sweeva 6500 — Carvis / Home Assistant

**0.14.0** | [Türkçe](README.md) | [Installation (TR)](KURULUM.md) | [Changelog](CHANGELOG.md)

An independent Home Assistant custom integration for the TCL Sweeva 6500 using your own TCL Home cloud account. Based on [iwanstudio/ha-tcl-sweeva](https://github.com/iwanstudio/ha-tcl-sweeva).

## New in 0.14.0

<img src="docs/gorseller/rota.svg" width="560" alt="Robot following its path on a sample map">

The floor plan is drawn as vectors, the path reported by the robot is shown and can be replayed, and you can name rooms yourself. The picture uses a made-up sample map. This version is not yet tested on a live Home Assistant or a real robot. [What changed and why, file by file (TR)](docs/SURUM_0.14.0.md).

## Install

[![HACS](https://img.shields.io/badge/HACS-TCL%20Sweeva%206500-41BDF5?style=for-the-badge&logo=homeassistant)](https://my.home-assistant.io/redirect/hacs_repository/?owner=umit-akin&repository=tcl_sweava_6500&category=integration)

[![Setup TCL Sweeva 6500](https://img.shields.io/badge/Setup-TCL%20Sweeva%206500-15968a?style=for-the-badge&logo=homeassistant)](https://my.home-assistant.io/redirect/config_flow_start/?domain=tcl_sweeva)

1. Back up your HA configuration. Target: Home Assistant 2025.1 or later.
2. With HACS installed, open the HACS link or add `https://github.com/umit-akin/tcl_sweava_6500` as a custom repository (Integration), then download. Alternatively download [TCL_Sweeva_6500_0.14.0_Tam_Paket.zip](https://github.com/umit-akin/tcl_sweava_6500/raw/refs/heads/main/downloads/TCL_Sweeva_6500_0.14.0_Tam_Paket.zip), extract and copy the entire `custom_components/tcl_sweeva` directory into HA's `/config/custom_components/`.
3. Upgrading? Keep the same existing configuration entry and entities. Remove any old `/local/carvis-test-card.js` Lovelace resource and old Carvis frontend YAML module registration. Do not install both upstream and this fork under the same domain.
4. Restart Home Assistant, hard-refresh your browser and use **Setup TCL Sweeva 6500** (new installations only). Alternatively Settings → Devices & services → Add integration → **TCL Sweeva 6500**. Enter your existing TCL Home credentials in HA.
5. Open the robot's More Info dialog. Map pin toggles the map, gear opens the grouped menu. Select Refresh map to request a read-only rendering. The frontend bundle is registered automatically. No separate `www` copy is required.

If the More Info injection does not work with your HA version, use a standalone dashboard card:

```yaml
type: custom:carvis-test-card
entity: vacuum.your_robot
```

For a map-only card use `type: custom:carvis-map-card`. Replace the example entity ID. If automatic JS loading fails, add a dashboard JavaScript module resource `/tcl_sweeva/static/carvis-test-card.js?v=0.14.0` and reload; remove any old resource first.

## What is included

- Normal vacuum start/pause/resume/stop/return-to-base and four suction levels.
- AWS IoT service invocation with active map ID from TCL REST for new tasks and docking.
- Whole-house, room, zone and spot cleaning plans; manually verified target parameters required.
- Read-only active map: Base64/LZ4 decoding, original PNG drawing, raster room IDs, dock marker via millimetre-to-pixel conversion. The card draws it as vectors at any size. You can name rooms yourself; names stay in Home Assistant.
- Path (0.14.0): while the robot moves, the map is read about every 10 seconds and the path it reports is drawn and can be replayed. The path format is not yet confirmed on a real device.
- Grouped menu: everyday use (cleaning mode, find robot), map/dock tools, developer diagnostics (command, Shadow, MQTT and discovery). Only one section expands under normal controls.
- HA Image entity serves image bytes in memory via the HA image proxy. The bundled UI is Turkish; the integration includes TR/EN/PL translations.
- Sensors, history, consumables and switches inherited from the base integration.

## Development & verification

The initial return-to-base command worked with a fixed map ID but could lead to detours. V12 obtains the active map ID before commands; the developer confirmed docking on their own Sweeva 6500. The robot, rather than HA, chooses the route. V13-A investigated the map format and V13-B rendered the actual map, which the user confirmed. V13-C reorganizes the controls; the consolidated version adds packaging, setup naming and frontend auto-registration.

Version 0.14.0 is checked offline only; HACS installation and the revised menu inside a live Home Assistant browser still require end-to-end confirmation. Device support is not universal. Internet and TCL/AWS cloud services are required. EMQ (`cloudType=1`) is not supported by the new command path. If active map retrieval fails, historical fallback to reported ID or 1 is retained, not a guarantee of correctness. Verify actual target IDs and coordinates before movement. Automatic TCL room names, polygon selection, forbidden-zone editing and favorite launch are future work.

[Protocol notes (TR)](docs/PROTOKOL.md) · [Test and privacy notes (TR)](docs/TEST_VE_GIZLILIK.md) · [Map roadmap (TR)](docs/HARITA_YOL_HARITASI.md)

## License

MIT. Based on **iwanstudio/ha-tcl-sweeva**, with TCL account-login attribution to **nemesa/ha-tcl-home-unofficial-integration**. 6500 adaptation and physical device testing: **@umit-akin**. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

Unofficial, not endorsed by TCL. No manufacturer APK, decompiled files, proprietary app animations, real home map, credentials, or real session traces are included. Do not share raw diagnostics publicly.
