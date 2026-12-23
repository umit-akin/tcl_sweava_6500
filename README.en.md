# Carvis V12 — TCL Sweeva 6500 for Home Assistant

[Turkish documentation](README.md) · [Installation (TR)](KURULUM.md) · [Changelog](CHANGELOG.md)

An unofficial adaptation of the MIT-licensed [iwanstudio/ha-tcl-sweeva](https://github.com/iwanstudio/ha-tcl-sweeva) integration, developed and physically tested with one TCL Sweeva 6500. No affiliation with TCL.

**Core fix:** the original return-to-dock test used a placeholder map ID. V12 fetches the active map through the TCL Cloud current-map endpoint, reads the actual map ID and compact dock metadata, then invokes `chargeSwitch=1` with the correct ID. The developer confirmed successful docking after this change on their device. The robot itself plans the route; no navigation algorithm runs in Home Assistant.

## Install

[Carvis_V12_Tam_Paket.zip](https://github.com/umit-akin/tcl_sweava_6500/blob/tcl-6500/downloads/Carvis_V12_Tam_Paket.zip) contains the full installable source package.

1. Back up the previous integration and copy the complete `custom_components/tcl_sweeva/` directory into your HA configuration's `custom_components/` directory.
2. Copy `www/carvis-test-card.js` to `/config/www/`.
3. Restart Home Assistant. Use Settings → Devices & services → Add integration → TCL Sweeva, with your TCL Home credentials (or keep your existing config entry).
4. Register `/local/carvis-test-card.js?v=12` as a JavaScript module in dashboard resources and refresh your browser. The experimental gear injection detects the current compatible V12 vacuum. If it is not visible, add a manual card with your actual entity:

```yaml
type: custom:carvis-test-card
entity: vacuum.example_sweeva
```

5. Open the panel and choose **Haritayı sorgula** (Read map). Confirm an active map ID before testing the normal return-to-dock control.

HACS metadata is included, but a fresh HACS installation has not been tested. The JS resource must be installed separately. Do not install the upstream integration and this adaptation simultaneously; they share the same domain.

## Features and limits

- Native start, pause, resume, stop and return-to-dock controls; four fan settings.
- Whole-home, room, zone and point plans; target IDs/coordinates must be verified. Individual physical tests for each target mode are not documented.
- Current map and dock metadata; no rendered floor plan or live robot path yet.
- Cloud-dependent (TCL + AWS), no local/offline control; EMQ service conversion is not implemented.
- If the optional map lookup fails, the V11 compatibility path uses reported/manual map ID or, as last resort, the old tested value 1. This is not a reliable universal map ID. Inspect the command source and avoid sending unknown targets.
- Python compilation, JS syntax and mocked service regression checks are included; the consolidated package and new generic frontend behavior require a real Home Assistant installation test.

## Credits and security

Upstream: iwanstudio/ha-tcl-sweeva (MIT); TCL account flow derived from nemesa/ha-tcl-home-unofficial-integration (MIT). Sweeva 6500 adaptation and device verification: @umit-akin. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

Do not share credentials, tokens, diagnostic files or real floor plans. Manufacturer APK sources and app assets are not included. [Technical notes (Turkish)](docs/PROTOKOL.md) · [Map roadmap (Turkish)](docs/HARITA_YOL_HARITASI.md).
