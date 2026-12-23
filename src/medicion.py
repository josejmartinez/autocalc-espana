"""Medición con Google Analytics 4: aviso de consentimiento y clics a tiendas.

Nada se envía sin permiso: la etiqueta de Google solo se carga cuando el visitante
elige «Aceptar analítica», y el evento ``clic_tienda`` no sale si no la ha aceptado
o si la retira después.
"""

from __future__ import annotations

import json
import os
from html import escape

from patrocinadores import PATROCINADORES

_CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")
with open(_CONFIG, encoding="utf-8") as _f:
    _CFG = json.load(_f)
GA_ID = str(_CFG.get("google_analytics_id", "") or "").strip()

# Número de anunciante de Awin -> nombre de la tienda en los informes.
TIENDAS_AWIN = {str(p.awinmid): p.clave for p in PATROCINADORES}
TIENDAS_AWIN.update({str(mid): clave for clave, mid in _CFG.get("awin_advertiser_ids", {}).items()})
TIENDAS_AWIN["67740"] = "evdance"

# Dominio de la tienda -> nombre, para los enlaces directos.
TIENDAS_DOMINIO = {
    "amazon.es": "amazon",
    "autodoc.es": "autodoc",
    "tidd.ly": "autodoc",  # enlace corto de Awin fijado en config.json
    "norauto.es": "norauto",
    "motoblouz.es": "motoblouz",
    "neumaticos.es": "neumaticoses",
    "evdances.com": "evdance",
}

# Identificador de Effinity -> nombre: enlaces de config.json y catálogo de Norauto.
TIENDAS_EFFINITY = {"23335562": "norauto", "23353519": "norauto", "23335564": "motoblouz"}

_CLICS = r"""
(function(){
  var AWIN=__AWIN__,EFFINITY=__EFFINITY__,DOMINIOS=__DOMINIOS__,GA_ID=__GA_ID__;
  function porDominio(host){
    host=String(host||'').toLowerCase();
    for(var d in DOMINIOS){if(host===d||host.slice(-d.length-1)==='.'+d)return DOMINIOS[d];}
    return null;
  }
  function tiendaDeEnlace(href){
    var u;try{u=new URL(href,location.href);}catch(e){return null;}
    if(/(^|[.])awin1[.]com$/.test(u.hostname)){
      return AWIN[u.searchParams.get('awinmid')||u.searchParams.get('m')]||'awin-otra';
    }
    if(/(^|[.])effiliation[.]com$/.test(u.hostname)){
      return EFFINITY[u.searchParams.get('id_compteur')]||'effinity-otra';
    }
    return porDominio(u.hostname);
  }
  // Página, calculadora y botón, para ver en Awin y Effinity qué sitio vende. No identifica a nadie.
  function procedencia(a){
    var pag=(location.pathname.split('/').pop()||'').replace(/[.]html$/,'')||(/guias/.test(location.pathname)?'guias':'portada');
    var sec=a.closest('section[id^="sec-"]'),zona=a.id?a:a.closest('[id]');
    return [pag==='index'?'portada':pag,sec?sec.id.slice(4):'',zona&&zona!==sec?zona.id:''].filter(Boolean).join('.').replace(/[^\w.-]/g,'').slice(0,50);
  }
  function marcar(e){
    var a=e.target&&e.target.closest?e.target.closest('a[href]'):null;
    if(!a)return;
    var h=a.href;
    if(/^https:[/][/](www[.])?awin1[.]com[/]/.test(h)&&!/[?&]clickref=/.test(h))a.href=h.replace(/[?]/,'?clickref='+procedencia(a)+'&');
    else if(/^https:[/][/]track[.]effiliation[.]com[/]/.test(h)&&!/[?&]effi_id=/.test(h))a.href=h.replace(/(id_compteur=[0-9]+)/,'$1&effi_id='+procedencia(a));
  }
  ['pointerdown','click','auxclick','contextmenu'].forEach(function(t){document.addEventListener(t,marcar,true);});
  function medir(e){
    if(e.type==='auxclick'&&e.button!==1)return;
    var a=e.target&&e.target.closest?e.target.closest('a[href]'):null;
    if(!a)return;
    // Sin «Aceptar analítica» no existe gtag; si se retira el permiso, ga-disable vuelve a true.
    if(!GA_ID||typeof window.gtag!=='function'||window['ga-disable-'+GA_ID]!==false)return;
    var tienda=tiendaDeEnlace(a.href);
    if(!tienda)return;
    var sec=a.closest('section[id^="sec-"]');
    window.gtag('event','clic_tienda',{tienda:tienda,pagina:location.pathname,seccion:sec?sec.id.slice(4):'general'});
  }
  document.addEventListener('click',medir,true);
  document.addEventListener('auxclick',medir,true);
  window.acTiendaDeEnlace=tiendaDeEnlace;
})();
"""


def script_clics() -> str:
    """JavaScript que envía ``clic_tienda``. Va solo en páginas con aviso de consentimiento."""
    return (_CLICS.replace("__AWIN__", json.dumps(TIENDAS_AWIN, sort_keys=True))
            .replace("__EFFINITY__", json.dumps(TIENDAS_EFFINITY, sort_keys=True))
            .replace("__DOMINIOS__", json.dumps(TIENDAS_DOMINIO, sort_keys=True))
            .replace("__GA_ID__", json.dumps(GA_ID)))


BOTON_CONFIGURAR = (
    '<button type="button" onclick="mostrarPreferenciasCookies()" style="padding:0;border:0;background:transparent;'
    'color:#fff;font:inherit;text-decoration:underline;cursor:pointer">Configurar cookies</button>'
)

_AVISO = r'''<div id="cookie-banner" role="dialog" aria-label="Preferencias de privacidad" aria-live="polite" hidden style="position:fixed;z-index:100;bottom:0;left:0;right:0;background:#0f172a;color:white;padding:16px;border-top:1px solid #334155;box-shadow:0 -8px 30px #0f172a22">
<div style="width:min(1000px,calc(100% - 32px));margin:auto;display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap;font-size:.875rem">
<p style="flex:1;min-width:240px;margin:0;color:#e2e8f0">La analítica solo se activará si la aceptas. Puedes rechazarla sin perder acceso a las herramientas. Consulta la <a style="color:white;text-decoration:underline" href="__BASE__/privacidad-cookies.html">política de privacidad y cookies</a>.</p>
<div style="display:flex;gap:8px;flex-wrap:wrap">
<button type="button" onclick="gestionarCookies('essential')" style="padding:9px 12px;border:1px solid #94a3b8;border-radius:8px;background:transparent;color:white">Rechazar analítica</button>
<button type="button" onclick="gestionarCookies('analytics')" style="padding:9px 12px;border:1px solid #94a3b8;border-radius:8px;background:transparent;color:white">Aceptar analítica</button>
</div></div></div>
<script>
(function(){
"use strict";
const CONSENT_KEY="autocalc_privacidad_v2";
const GA_ID="__GA_ID__";
function readChoice(){
 try { const raw=localStorage.getItem(CONSENT_KEY); if(!raw)return null; const d=JSON.parse(raw); if(!d||!["analytics","essential"].includes(d.choice)||!Number.isFinite(d.timestamp)||Date.now()-d.timestamp>180*86400000||d.timestamp>Date.now()){localStorage.removeItem(CONSENT_KEY);return null;} return d.choice; } catch(e){return null;}
}
function clearAnalyticsCookies(){
 (document.cookie?document.cookie.split(";"):[]).forEach(c=>{const n=c.split("=")[0].trim();if(!/^_ga(?:_|$)/.test(n))return;const exp=n+"=; Max-Age=0; path=/; SameSite=Lax; Secure";document.cookie=exp;document.cookie=exp+"; domain="+location.hostname;});
}
function updateAnalytics(allow){
 if(!GA_ID)return;
 window["ga-disable-"+GA_ID]=!allow;
 if(!allow){if(typeof window.gtag==="function")window.gtag("consent","update",{analytics_storage:"denied",ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"});clearAnalyticsCookies();return;}
 if(document.querySelector("script[data-autocalc-analytics]")){if(typeof window.gtag==="function")window.gtag("consent","update",{analytics_storage:"granted"});return;}
 window.dataLayer=window.dataLayer||[];window.gtag=window.gtag||function(){window.dataLayer.push(arguments);};
 window.gtag("consent","default",{analytics_storage:"denied",ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"});
 window.gtag("consent","update",{analytics_storage:"granted"});window.gtag("js",new Date());window.gtag("config",GA_ID,{allow_google_signals:false,allow_ad_personalization_signals:false});
 const s=document.createElement("script");s.async=true;s.src="https://www.googletagmanager.com/gtag/js?id="+encodeURIComponent(GA_ID);s.dataset.autocalcAnalytics="true";document.head.appendChild(s);
}
window.gestionarCookies=function(choice){const allow=choice==="analytics";try{localStorage.setItem(CONSENT_KEY,JSON.stringify({choice:allow?"analytics":"essential",timestamp:Date.now()}));}catch(e){}updateAnalytics(allow);document.getElementById("cookie-banner").hidden=true;};
window.mostrarPreferenciasCookies=function(){document.getElementById("cookie-banner").hidden=false;};
window.addEventListener("DOMContentLoaded",function(){const choice=readChoice();if(choice==="analytics")updateAnalytics(true);else if(choice==="essential")updateAnalytics(false);else{clearAnalyticsCookies();document.getElementById("cookie-banner").hidden=false;}});
})();
</script>'''


def aviso_consentimiento(base: str) -> str:
    """Aviso de cookies, carga de GA4 tras aceptarlo y medición de clics (guías)."""
    return (_AVISO.replace("__BASE__", escape(base, quote=True)).replace("__GA_ID__", escape(GA_ID, quote=True))
            + f"\n<script>{script_clics()}</script>")
