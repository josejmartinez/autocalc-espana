#!/usr/bin/env python3
"""Regression checks for compact mobile navigation and safe registration-date estimates."""
from pathlib import Path
import subprocess, sys
ROOT=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(ROOT/"src"/"build.py")],cwd=ROOT,check=True)
html=(ROOT/"public"/"index.html").read_text(encoding="utf-8")
# Menú lateral (como QCONTA y CONTALLER): en el móvil es un cajón que se abre con ☰,
# así la cabecera se queda en una sola línea en vez de una franja alta de botones.
assert 'class="ac-topbar' in html and 'id="ac-menu-boton"' in html, "Falta la cabecera compacta con el botón del menú"
assert 'aria-controls="ac-menu"' in html and 'id="ac-menu"' in html, "El botón ☰ debe controlar el menú lateral"
assert '@media (max-width:900px)' in html and 'translateX(-105%)' in html, "En el móvil el menú debe ser un cajón oculto"
assert '.ac-acciones .ac-boton:not(.ac-compartir){display:none}' in html, "En el móvil solo queda «Compartir» en la cabecera"
assert 'translateX(-105%);visibility:hidden' in html, "El cajón cerrado no debe recibir el foco del teclado"
tira = html[html.index('<nav class="ac-tira'):]; tira = tira[:tira.index("</nav>")]
for tab in ("itv", "consumo", "amortizacion", "dgt", "preitv", "desguace"):
    assert f'id="tab-{tab}" class="ac-nav" data-tab="{tab}"' in html, f"Falta la calculadora {tab} en el menú"
    assert f'data-tab="{tab}" href="/?tab={tab}#sec-{tab}"' in tira, f"Falta la calculadora {tab} en los accesos del móvil"
assert 'id="mat-num" value=""' in html and 'id="mat-letras" value=""' in html, "Registration inputs must not prefill a misleading plate"
assert 'id="mat-rematriculado"' in html, "Rematriculated vehicles need an explicit safe path"
assert 'No estimamos la antigüedad a partir de la placa actual' in html, "Rematriculated vehicles must not get an inferred age"
assert 'El año de la placa actual no debe sobrescribir los datos del vehículo.' in html, "Plate estimate must not override the vehicle year used for environmental estimates"
assert 'Solicitar informe oficial del vehículo' in html and 'Consultar distintivo DGT' in html, "Official DGT verification links must be present"
print("UX móvil y matrícula: navegación compacta, campos vacíos, rematriculación y enlaces oficiales validados.")
