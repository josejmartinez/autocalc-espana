"""Precios reales de neumáticos en la calculadora: se publican filtrados y la página los usa."""
import json
import os
import shutil
import sys
import tempfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))
import build  # noqa: E402


def main():
    tmp = tempfile.mkdtemp()
    try:
        origen = os.path.join(tmp, "data", "feeds", "neumaticos")
        os.makedirs(origen)
        oferta = {"merchant": "norauto", "title": "Neumático 205/55 R16 91V", "brand": "Aplus", "price_eur": 50.5,
                  "url": "https://track.effiliation.com/servlet/effi.redir?id_compteur=1&url=x", "season": "verano"}
        malas = [dict(oferta, price_eur=1, url="https://evil.example/x"),
                 dict(oferta, price_eur=2, url="http://track.effiliation.com/x"),
                 dict(oferta, price_eur=3, url="https://track.effiliation.com.evil.example/x")]
        with open(os.path.join(origen, "205-55-16.json"), "w", encoding="utf-8") as f:
            json.dump({"generated_at_unix": 1, "data": {"label": "205/55 R16", "offer_count": 4,
                                                         "offers": malas + [dict(oferta, extra="no")]}}, f)
        with open(os.path.join(origen, "solo-malas.json"), "w", encoding="utf-8") as f:
            json.dump({"data": {"offers": [oferta]}}, f)
        with open(os.path.join(origen, "195-65-15.json"), "w", encoding="utf-8") as f:
            json.dump({"data": {"offers": malas}}, f)

        base, out = build.BASE_DIR, build.OUTPUT_DIR
        build.BASE_DIR, build.OUTPUT_DIR = tmp, os.path.join(tmp, "public")
        try:
            assert build.publicar_precios_neumaticos() == 1
        finally:
            build.BASE_DIR, build.OUTPUT_DIR = base, out
        publicados = os.listdir(os.path.join(tmp, "public", "datos", "neumaticos"))
        assert publicados == ["205-55-16.json"], publicados
        with open(os.path.join(tmp, "public", "datos", "neumaticos", "205-55-16.json"), encoding="utf-8") as f:
            d = json.load(f)
        assert [o["price_eur"] for o in d["data"]["offers"]] == [50.5], d
        assert d["data"]["min_price_eur"] == 50.5
        assert "extra" not in d["data"]["offers"][0]
    finally:
        shutil.rmtree(tmp)

    with open(os.path.join(BASE, "public", "index.html"), encoding="utf-8") as f:
        html = f.read()
    assert 'id="precios-neumaticos"' in html
    assert "cargarPreciosNeumaticos([[a1, p1, l1], [a2, p2, l2]])" in html
    assert "fetch(`/datos/neumaticos/" in html and 'rel="nofollow sponsored noopener"' in html
    with open(os.path.join(BASE, "vercel.json"), encoding="utf-8") as f:
        vercel = json.load(f)
    datos = [h for h in vercel["headers"] if h["source"] == "/datos/(.*)"]
    assert datos and {"key": "X-Robots-Tag", "value": "noindex"} in datos[0]["headers"]
    print("OK precios de neumáticos")


if __name__ == "__main__":
    main()
