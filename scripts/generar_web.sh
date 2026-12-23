#!/usr/bin/env bash
# Genera la web completa en public/. Es la orden de compilación de Cloudflare.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 src/build.py
python3 scripts/build_reviews.py
python3 scripts/build_ev_guide.py
python3 scripts/preparar_cloudflare.py
