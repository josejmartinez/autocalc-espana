"""Comprueba que awin_publisher_id + awin_advertiser_ids generan deeplinks Awin válidos."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SNIPPET = r'''
import sys
sys.path.insert(0, "src")
import build
print(build.AFFILIATE_LINK_TEMPLATES.get("norauto", ""))
print(build.build_affiliate_url("norauto", "https://www.norauto.es/neumaticos"))
'''


def run_with(config: dict) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)
        (tmp_root / "src").symlink_to(ROOT / "src")
        for extra in ("data",):
            if (ROOT / extra).exists():
                (tmp_root / extra).symlink_to(ROOT / extra)
        (tmp_root / "config.json").write_text(json.dumps(config), encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-c", SNIPPET], cwd=tmp_root, capture_output=True, text=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )


def main() -> int:
    base = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))

    ok = dict(base, awin_publisher_id="3126791", awin_advertiser_ids={"norauto": "12345"})
    ok["affiliate_link_templates"] = dict(base.get("affiliate_link_templates", {}), norauto="")
    result = run_with(ok)
    if result.returncode != 0:
        raise AssertionError("Config Awin válida falló:\n" + result.stderr)
    template, url = result.stdout.strip().splitlines()[-2:]
    expected = "https://www.awin1.com/cread.php?awinmid=12345&awinaffid=3126791&ued={destination}"
    if template != expected:
        raise AssertionError(f"Plantilla Awin inesperada: {template}")
    if url != "https://www.awin1.com/cread.php?awinmid=12345&awinaffid=3126791&ued=https%3A%2F%2Fwww.norauto.es%2Fneumaticos":
        raise AssertionError(f"Deeplink Awin inesperado: {url}")

    bad = dict(ok, awin_advertiser_ids={"norauto": "abc"})
    if run_with(bad).returncode == 0:
        raise AssertionError("Se aceptó un awinmid no numérico.")

    both = dict(ok)
    both["affiliate_link_templates"] = dict(ok["affiliate_link_templates"], norauto="https://x.example/?u={destination}")
    if run_with(both).returncode == 0:
        raise AssertionError("Se aceptó plantilla manual y awinmid a la vez.")

    unknown = dict(ok, awin_advertiser_ids={"inventado": "1"})
    if run_with(unknown).returncode == 0:
        raise AssertionError("Se aceptó un comercio desconocido en awin_advertiser_ids.")

    print("[OK] Generación de deeplinks Awin validada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
