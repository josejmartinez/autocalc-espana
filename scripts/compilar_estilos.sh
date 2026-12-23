#!/usr/bin/env bash
# Compila src/estilos/tailwind.css con las clases que usan las calculadoras.
#
# Solo hace falta cuando se añade una clase nueva: scripts/test_estilos.py avisa. El resultado
# se guarda en el repositorio, así que la web se genera en el alojamiento sin instalar nada.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 src/build.py >/dev/null
trabajo="$(mktemp -d)"
trap 'rm -rf "$trabajo"' EXIT
printf '@tailwind base;\n@tailwind components;\n@tailwind utilities;\n' > "$trabajo/entrada.css"
npx --yes tailwindcss@3.4.17 -i "$trabajo/entrada.css" -o src/estilos/tailwind.css --minify \
  --content "public/index.html,public/carga-vehiculo-electrico.html,src/*.py"
wc -c src/estilos/tailwind.css
