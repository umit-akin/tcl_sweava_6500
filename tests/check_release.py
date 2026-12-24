"""Offline release structure, metadata, translation, and privacy smoke checks."""
import ast
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
PKG=ROOT/"custom_components/tcl_sweeva"
manifest=json.loads((PKG/"manifest.json").read_text())
assert manifest["domain"]=="tcl_sweeva" and manifest["version"]=="0.14.0" and manifest["name"]=="TCL Sweeva 6500"
assert manifest["config_flow"] is True and manifest["requirements"]
assert manifest["documentation"]=="https://github.com/umit-akin/tcl_sweava_6500"
assert (ROOT/"LICENSE").is_file() and "iwanstudio" in (ROOT/"LICENSE").read_text()
assert (ROOT/"NOTICE").is_file() and "nemesa" in (ROOT/"NOTICE").read_text()
modules={p.stem for p in PKG.glob("*.py")}
assert {"__init__", "api", "map_data", "map_probe", "map_image", "map_scene", "room_names", "websocket", "image", "frontend_assets", "coordinator", "config_flow", "vacuum", "select", "sensor", "binary_sensor", "switch", "button", "history", "entity", "const", "models", "diagnostics", "carvis_mqtt", "carvis_discovery"}<=modules
for f in PKG.glob("*.py"):
    parsed=ast.parse(f.read_text())
    for node in ast.walk(parsed):
        if isinstance(node,ast.ImportFrom) and node.level==1 and node.module:
            assert node.module.split(".")[0] in modules,(f,node.module)
for f in [PKG/"strings.json",*(PKG/"translations").glob("*.json")]:
    d=json.loads(f.read_text())
    assert d["title"]==d["config"]["step"]["user"]["title"]=="TCL Sweeva 6500"
    assert d["entity"]["image"]["map"]["name"]
    assert set(d["entity"]["select"]["cleaning_mode"]["state"])=={"auto","room","zone","point"},f
    assert set(d["entity"]["select"]["suction"]["state"])=={"quiet","standard","strong","turbo"},f
    assert set(d["entity"]["sensor"]["last_clean_mode"]["state"])=={"auto","zone","room","point","favorite_zone","favorite_room","favorite_auto","unknown"},f
    assert set(d["entity"]["sensor"]["last_clean_suction"]["state"])=={"quiet","standard","strong","turbo","unknown"},f
assert json.loads((ROOT/"hacs.json").read_text())["name"]=="TCL Sweeva 6500"
assert (PKG/"frontend/carvis-test-card.js").read_bytes()==(ROOT/"www/carvis-test-card.js").read_bytes()
assert (PKG/"frontend/carvis-loader.js").is_file()
# Common secret patterns; this is a smoke check, not a comprehensive secret scanner.
pattern=re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}")
for f in ROOT.rglob("*"):
    if f.is_file() and "__pycache__" not in f.parts:
        assert f.suffix not in {".apk",".xapk",".apks",".jsonl",".log"},f
        if f.suffix in {".py",".js",".json",".md"}:
            text=f.read_text()
            assert pattern.search(text) is None,f
print("Release manifest, dependency files, translations, license, and privacy smoke check passed.")
