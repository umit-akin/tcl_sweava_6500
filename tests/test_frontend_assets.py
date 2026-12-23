"""Offline verification of the bundled frontend registration lifecycle."""
import asyncio
import ast
import logging
from pathlib import Path
from types import SimpleNamespace
from dataclasses import dataclass

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "custom_components/tcl_sweeva/frontend_assets.py"
tree = ast.parse(SOURCE.read_text())
# The actual implementation, with Home Assistant interfaces mocked.
tree.body = [n for n in tree.body if not isinstance(n, (ast.Import, ast.ImportFrom))]
@dataclass
class StaticPathConfig:
    url_path: str
    path: str
    cache_headers: bool

requests = []
def add_extra_js_url(hass, url):
    if hass.fail_js:
        raise RuntimeError("simulated URL registration failure")
    requests.append(url)

namespace = dict(
    __file__=str(SOURCE), asyncio=asyncio, logging=logging, Path=Path,
    DOMAIN="tcl_sweeva", HomeAssistant=object, StaticPathConfig=StaticPathConfig,
    add_extra_js_url=add_extra_js_url,
)
exec(compile(tree, str(SOURCE), "exec"), namespace)
register = namespace["async_register_frontend"]

class FakeHass:
    def __init__(self, frontend=True):
        self.config = SimpleNamespace(components={"frontend"} if frontend else set())
        self.http = SimpleNamespace(async_register_static_paths=self.register_paths)
        self.data = {}
        self.paths = []
        self.fail_paths = self.fail_js = False

    async def async_add_executor_job(self, func):
        return func()

    async def register_paths(self, paths):
        await asyncio.sleep(0)
        if self.fail_paths:
            raise RuntimeError("simulated HTTP failure")
        self.paths.extend(paths)

async def main():
    h = FakeHass(False)
    await register(h)
    assert not h.paths and not requests
    h = FakeHass()
    await asyncio.gather(register(h), register(h))
    await register(h)
    assert len(h.paths) == 2 and len(requests) == 1
    assert {p.url_path for p in h.paths} == {
        "/tcl_sweeva/static/carvis-loader.js",
        "/tcl_sweeva/static/carvis-test-card.js",
    }
    assert all(Path(p.path).is_file() and p.cache_headers is False for p in h.paths)
    assert requests[-1] == "/tcl_sweeva/static/carvis-loader.js?v=0.13.0"
    assert "/tcl_sweeva/static/carvis-test-card.js?v=0.13.0" in (SOURCE.parent / "frontend/carvis-loader.js").read_text()
    h = FakeHass()
    h.fail_paths = True
    await register(h)
    assert not h.paths
    h.fail_paths = False
    h.fail_js = True
    await register(h)
    assert len(h.paths) == 2 and len(requests) == 1
    h.fail_js = False
    await register(h)
    assert len(h.paths) == 2 and len(requests) == 2
    print("Frontend registration: skip, concurrency, reload and recovery passed.")

asyncio.run(main())
