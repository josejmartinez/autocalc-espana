//! Puntos fijos del mapa: cámaras y radares de la DGT, puntos de recarga del Ministerio, y tiendas,
//! ITV y áreas de servicio de OpenStreetMap.
//!
//! Los oficiales llegan en DATEX II, el XML europeo de tráfico, y ocupan hasta 85 MB. Aquí se leen de
//! corrido y se quedan en lo que pinta el mapa. Las incidencias no pasan por aquí: cambian cada
//! minuto y las pide el navegador de quien mira.

use std::collections::{BTreeMap, BTreeSet};
use std::io::BufRead;

use quick_xml::escape::unescape;
use quick_xml::events::{BytesStart, Event};
use quick_xml::Reader;
use serde::{Deserialize, Serialize};

/// Un trozo del XML ya leído, sin prefijos: DATEX los cambia de una versión a otra.
#[derive(Debug, Default)]
pub struct Elemento {
    nombre: String,
    id: String,
    texto: String,
    hijos: Vec<Elemento>,
}

impl Elemento {
    fn nuevo(e: &BytesStart) -> Result<Self, String> {
        let mut id = String::new();
        for a in e.attributes() {
            let a = a.map_err(|e| e.to_string())?;
            if a.key.as_ref() == "id" {
                id = a.value.into_owned();
            }
        }
        Ok(Self {
            nombre: local(e),
            id,
            ..Self::default()
        })
    }

    /// El primer descendiente con ese nombre.
    fn busca(&self, nombre: &str) -> Option<&Elemento> {
        self.hijos.iter().find_map(|h| {
            if h.nombre == nombre {
                Some(h)
            } else {
                h.busca(nombre)
            }
        })
    }

    fn todos<'a>(&'a self, nombre: &str, salida: &mut Vec<&'a Elemento>) {
        for h in &self.hijos {
            if h.nombre == nombre {
                salida.push(h);
            } else {
                h.todos(nombre, salida);
            }
        }
    }

    fn lista(&self, nombre: &str) -> Vec<&Elemento> {
        let mut salida = Vec::new();
        self.todos(nombre, &mut salida);
        salida
    }

    /// Texto del primer descendiente con ese nombre, sin espacios repetidos.
    fn dato(&self, nombre: &str) -> String {
        self.busca(nombre).map(Elemento::limpio).unwrap_or_default()
    }

    fn limpio(&self) -> String {
        self.texto.split_whitespace().collect::<Vec<_>>().join(" ")
    }

    fn numero(&self, nombre: &str) -> Option<f64> {
        self.dato(nombre)
            .parse()
            .ok()
            .filter(|n: &f64| n.is_finite())
    }

    fn punto(&self) -> Option<Punto> {
        let (lat, lon) = (self.numero("latitude")?, self.numero("longitude")?);
        let en_espana = (27.0..44.5).contains(&lat) && (-19.0..5.0).contains(&lon);
        en_espana.then(|| (redondo(lat, 5), redondo(lon, 5)))
    }
}

pub type Punto = (f64, f64);

fn local(e: &BytesStart) -> String {
    e.local_name().as_ref().to_string()
}

fn redondo(n: f64, decimales: i32) -> f64 {
    let m = 10f64.powi(decimales);
    (n * m).round() / m
}

/// Llama a `con` con cada elemento `nombre`, de uno en uno: el fichero entero no cabe bien en memoria.
/// Devuelve la fecha de publicación.
pub fn recorrer<R: BufRead>(
    entrada: R,
    nombre: &str,
    mut con: impl FnMut(&Elemento),
) -> Result<String, String> {
    let mut lector = Reader::from_reader(entrada);
    let (mut buf, mut pila, mut fecha) = (Vec::new(), Vec::<Elemento>::new(), String::new());
    let mut en_fecha = false;
    loop {
        match lector
            .read_event_into(&mut buf)
            .map_err(|e| e.to_string())?
        {
            Event::Start(e) => {
                en_fecha = fecha.is_empty() && e.local_name().as_ref() == "publicationTime";
                if !pila.is_empty() || e.local_name().as_ref() == nombre {
                    pila.push(Elemento::nuevo(&e)?);
                }
            }
            Event::Empty(e) => {
                if let Some(padre) = pila.last_mut() {
                    padre.hijos.push(Elemento::nuevo(&e)?);
                }
            }
            Event::Text(t) => {
                if en_fecha {
                    fecha = t.trim().to_string();
                } else if let Some(actual) = pila.last_mut() {
                    actual.texto.push_str(&t);
                }
            }
            // Las versiones nuevas del lector dan «&amp;» como un trozo aparte.
            Event::GeneralRef(r) => {
                if let Some(actual) = pila.last_mut() {
                    let entidad = format!("&{};", &*r);
                    actual
                        .texto
                        .push_str(&unescape(&entidad).map_err(|e| e.to_string())?);
                }
            }
            Event::End(_) => {
                en_fecha = false;
                if let Some(hecho) = pila.pop() {
                    match pila.last_mut() {
                        Some(padre) => padre.hijos.push(hecho),
                        None => con(&hecho),
                    }
                }
            }
            Event::Eof => break,
            _ => {}
        }
        buf.clear();
    }
    if !pila.is_empty() {
        return Err("el fichero está cortado".into());
    }
    Ok(fecha.get(..10).unwrap_or_default().to_string())
}

/// «CORUÑA, A» → «A Coruña» y «VALENCIA/VALÈNCIA» → «Valencia».
fn provincia(texto: &str) -> String {
    let nombre = texto.split('/').next().unwrap_or_default().trim();
    capital(&match nombre.split_once(", ") {
        Some((resto, articulo)) => format!("{articulo} {resto}"),
        None => nombre.to_string(),
    })
}

/// «MIRANDA DE EBRO» → «Miranda de Ebro»: la DGT lo escribe todo en mayúsculas.
fn capital(texto: &str) -> String {
    const MENORES: [&str; 11] = [
        "de", "del", "la", "las", "los", "el", "y", "e", "a", "do", "da",
    ];
    let mut salida = String::new();
    let mut palabra = String::new();
    let cerrar = |palabra: &mut String, salida: &mut String| {
        let baja = palabra.to_lowercase();
        if !salida.is_empty() && MENORES.contains(&baja.as_str()) {
            salida.push_str(&baja);
        } else if palabra.chars().any(|c| c.is_ascii_digit()) {
            salida.push_str(palabra);
        } else {
            let mut letras = baja.chars();
            salida.extend(letras.next().into_iter().flat_map(char::to_uppercase));
            salida.push_str(letras.as_str());
        }
        palabra.clear();
    };
    for c in texto.chars() {
        if c.is_alphanumeric() {
            palabra.push(c);
        } else {
            if !palabra.is_empty() {
                cerrar(&mut palabra, &mut salida);
            }
            salida.push(c);
        }
    }
    if !palabra.is_empty() {
        cerrar(&mut palabra, &mut salida);
    }
    salida
}

/// Identificador, latitud, longitud, carretera, punto kilométrico, hacia dónde y provincia.
#[derive(Debug, Serialize, PartialEq)]
pub struct Camara(u32, f64, f64, String, Option<f64>, String, String);

#[derive(Debug, Serialize)]
pub struct Camaras {
    pub fecha: String,
    pub camaras: Vec<Camara>,
}

pub fn camaras<R: BufRead>(entrada: R) -> Result<Camaras, String> {
    let mut lista = Vec::new();
    let fecha = recorrer(entrada, "device", |e| {
        // La imagen se llama como la cámara; si algún día no, mejor sin ella que con otra.
        let Ok(id) = e.id.parse::<u32>() else { return };
        if !e
            .dato("deviceUrl")
            .ends_with(&format!("/camarasEtraffic/{id}.jpg"))
        {
            return;
        }
        let Some((lat, lon)) = e.punto() else { return };
        lista.push(Camara(
            id,
            lat,
            lon,
            e.dato("roadName"),
            e.numero("kilometerPoint").map(|k| redondo(k, 1)),
            capital(&e.dato("roadDestination")),
            provincia(&e.dato("province")),
        ));
    })?;
    lista.sort_by_key(|c| c.0);
    lista.dedup_by_key(|c| c.0);
    minimo("cámaras", lista.len(), 1000)?;
    Ok(Camaras {
        fecha,
        camaras: lista,
    })
}

/// Latitud, longitud, carretera, punto kilométrico, hacia dónde y provincia.
#[derive(Debug, Serialize, PartialEq)]
pub struct Radar(f64, f64, String, f64, String, String);

/// Un radar de tramo: dónde empieza y dónde acaba, que es donde mide.
#[derive(Debug, Serialize, PartialEq)]
pub struct Tramo(f64, f64, f64, f64, String, f64, f64, String, String);

#[derive(Debug, Serialize)]
pub struct Radares {
    pub fecha: String,
    pub fijos: Vec<Radar>,
    pub tramos: Vec<Tramo>,
}

pub fn radares<R: BufRead>(entrada: R) -> Result<Radares, String> {
    let (mut fijos, mut tramos) = (Vec::new(), Vec::new());
    let fecha = recorrer(entrada, "predefinedLocation", |e| {
        let pk = |e: &Elemento| {
            e.numero("referencePointDistance")
                .map(|m| redondo(m / 1000.0, 1))
        };
        let (via, hacia, donde) = (
            e.dato("roadNumber"),
            capital(&e.dato("directionNamed")),
            provincia(
                &e.busca("administrativeArea")
                    .map(|a| a.dato("value"))
                    .unwrap_or_default(),
            ),
        );
        match (e.busca("from"), e.busca("to")) {
            (Some(desde), Some(hasta)) => {
                let puntos = e.lista("referencePoint");
                let (Some(a), Some(b)) = (desde.punto(), hasta.punto()) else {
                    return;
                };
                let (Some(ini), Some(fin)) = (
                    puntos.first().and_then(|p| pk(p)),
                    puntos.last().and_then(|p| pk(p)),
                ) else {
                    return;
                };
                tramos.push(Tramo(a.0, a.1, b.0, b.1, via, ini, fin, hacia, donde));
            }
            _ => {
                if let (Some(p), Some(pk)) = (e.punto(), pk(e)) {
                    fijos.push(Radar(p.0, p.1, via, pk, hacia, donde));
                }
            }
        }
    })?;
    fijos.sort_by(|a, b| (&a.2, a.3).partial_cmp(&(&b.2, b.3)).unwrap());
    fijos.dedup();
    tramos.sort_by(|a, b| (&a.4, a.5).partial_cmp(&(&b.4, b.5)).unwrap());
    minimo("radares fijos", fijos.len(), 300)?;
    Ok(Radares {
        fecha,
        fijos,
        tramos,
    })
}

/// Latitud, longitud, nombre, operador, dirección, municipio, kW máximos, número de tomas,
/// conectores (suma de 1 tipo 2, 2 CCS, 4 CHAdeMO, 8 enchufe normal, 16 otro) y
/// avisos (suma de 1 abierto siempre, 2 admite tarjeta bancaria).
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Cargador(
    pub f64,
    pub f64,
    pub String,
    pub String,
    pub String,
    pub String,
    pub f64,
    pub u32,
    pub u8,
    pub u8,
);

#[derive(Debug, Default, Serialize)]
pub struct ZonaCargadores {
    pub sitios: usize,
    pub tomas: u32,
    /// Sitios con 50 kW o más.
    pub rapidos: usize,
    /// Sur, oeste, norte y este de donde están casi todos, para saber qué provincia se está mirando.
    pub caja: [f64; 4],
}

#[derive(Debug, Serialize)]
pub struct ResumenCargadores {
    pub fecha: String,
    pub sitios: usize,
    pub tomas: u32,
    pub rapidos: usize,
    pub provincias: BTreeMap<String, ZonaCargadores>,
}

pub type CargadoresPorProvincia = BTreeMap<String, Vec<Cargador>>;

/// El registro da la razón social; en la calle se conocen por la marca.
fn marca(operador: &str) -> String {
    const MARCAS: [(&str, &str); 22] = [
        ("ENDESA", "Endesa"),
        ("IBERDROLA", "Iberdrola"),
        ("REPSOL", "Repsol"),
        ("ETECNIC", "Etecnic"),
        ("EDP ", "EDP"),
        ("ERANOVUM", "Eranovum"),
        ("WENEA", "Wenea"),
        ("TOTALENERGIES", "TotalEnergies"),
        ("FENIE", "Feníe Energía"),
        ("PLENOIL", "Plenoil"),
        ("ACCIONA", "Acciona"),
        ("GALP", "Galp"),
        ("ZUNDER", "Zunder"),
        ("EASYCHARG", "Zunder"),
        ("QWELLO", "Qwello"),
        ("TESLA", "Tesla"),
        ("CEPSA", "Moeve (Cepsa)"),
        ("CARREFOUR", "Carrefour"),
        ("IONITY", "Ionity"),
        ("ALLEGO", "Allego"),
        ("CORTE INGL", "El Corte Inglés"),
        ("ATLANTE", "Atlante"),
    ];
    let mayusculas = operador.to_uppercase();
    MARCAS
        .iter()
        .find(|(clave, _)| mayusculas.contains(clave))
        .map_or_else(|| operador.trim().to_string(), |(_, m)| m.to_string())
}

fn kilovatios(vatios: f64) -> Option<f64> {
    // El dato va en vatios, pero algunos escriben 60 queriendo decir 60 kW.
    let kw = if vatios < 1000.0 {
        vatios
    } else {
        vatios / 1000.0
    };
    (1.0..=1000.0).contains(&kw).then(|| redondo(kw, 1))
}

fn siempre_abierto(horario: &str) -> bool {
    const DIAS: [&str; 7] = [
        "Lunes",
        "Martes",
        "Miercoles",
        "Jueves",
        "Viernes",
        "Sabado",
        "Domingo",
    ];
    DIAS.iter()
        .all(|d| horario.contains(&format!("{d} (00:00 - 23:59)")))
}

fn cargador(e: &Elemento) -> Option<(String, Cargador)> {
    let (lat, lon) = e.punto()?;
    // «8401» es «08401»: a unos cuantos les falta el cero.
    let postal = format!("{:0>5}", e.dato("postcode"));
    let provincia: String = postal.get(..2)?.to_string();
    if !(1..=52).contains(&provincia.parse::<u8>().ok()?) || postal.len() != 5 {
        return None;
    }
    let lineas: Vec<String> = e
        .lista("addressLine")
        .iter()
        .map(|l| l.dato("value"))
        .collect();
    let linea = |clave: &str| {
        lineas
            .iter()
            .find_map(|l| l.strip_prefix(clave))
            .unwrap_or_default()
            .trim()
            .to_string()
    };
    let (mut kw, mut conectores) = (0f64, 0u8);
    for c in e.lista("connector") {
        if let Some(k) = c.numero("maxPowerAtSocket").and_then(kilovatios) {
            kw = kw.max(k);
        }
        conectores |= match c.dato("connectorType").as_str() {
            "iec62196T2" => 1,
            "iec62196T2COMBO" => 2,
            "chademo" => 4,
            "domesticF" | "domesticE" => 8,
            _ => 16,
        };
    }
    if kw == 0.0 {
        return None;
    }
    let paga_con_tarjeta = e
        .lista("authenticationAndIdentificationMethods")
        .iter()
        .any(|m| matches!(m.limpio().as_str(), "creditCard" | "debitCard"));
    let avisos = u8::from(siempre_abierto(&e.dato("label"))) | (u8::from(paga_con_tarjeta) << 1);
    let operador = e.busca("operator").map(|o| marca(&o.dato("value")));
    Some((
        provincia,
        Cargador(
            lat,
            lon,
            e.busca("name").map(|n| n.dato("value")).unwrap_or_default(),
            operador.unwrap_or_default(),
            linea("Dirección:").trim_end_matches(",0").to_string(),
            linea("Municipio:"),
            kw,
            e.lista("refillPoint").len() as u32,
            conectores,
            avisos,
        ),
    ))
}

/// Los límites sin los dos puntos de cada extremo: uno con el código postal mal no debe agrandar la provincia.
fn caja(lista: &[Cargador]) -> [f64; 4] {
    let corte = |mut v: Vec<f64>| {
        v.sort_by(f64::total_cmp);
        let fuera = (v.len() / 20).min(2);
        (redondo(v[fuera], 2), redondo(v[v.len() - 1 - fuera], 2))
    };
    let (sur, norte) = corte(lista.iter().map(|c| c.0).collect());
    let (oeste, este) = corte(lista.iter().map(|c| c.1).collect());
    [sur, oeste, norte, este]
}

pub fn cargadores<R: BufRead>(
    entrada: R,
) -> Result<(ResumenCargadores, CargadoresPorProvincia), String> {
    let mut por_provincia = CargadoresPorProvincia::new();
    let mut vistos = BTreeSet::new();
    let fecha = recorrer(entrada, "energyInfrastructureSite", |e| {
        if !vistos.insert(e.id.clone()) {
            return;
        }
        if let Some((provincia, c)) = cargador(e) {
            por_provincia.entry(provincia).or_default().push(c);
        }
    })?;
    let mut resumen = ResumenCargadores {
        fecha,
        sitios: 0,
        tomas: 0,
        rapidos: 0,
        provincias: BTreeMap::new(),
    };
    for (provincia, lista) in &mut por_provincia {
        lista.sort_by(|a, b| {
            (a.0, a.1, &a.2)
                .partial_cmp(&(b.0, b.1, &b.2))
                .unwrap_or(std::cmp::Ordering::Equal)
        });
        let zona = ZonaCargadores {
            sitios: lista.len(),
            tomas: lista.iter().map(|c| c.7).sum(),
            rapidos: lista.iter().filter(|c| c.6 >= 50.0).count(),
            caja: caja(lista),
        };
        resumen.sitios += zona.sitios;
        resumen.tomas += zona.tomas;
        resumen.rapidos += zona.rapidos;
        resumen.provincias.insert(provincia.clone(), zona);
    }
    minimo("puntos de recarga", resumen.sitios, 8000)?;
    Ok((resumen, por_provincia))
}

/// Un sitio de OpenStreetMap tal como lo da Overpass con `out center`.
#[derive(Debug, Deserialize)]
struct Sitio {
    lat: Option<f64>,
    lon: Option<f64>,
    center: Option<Centro>,
    #[serde(default)]
    tags: BTreeMap<String, String>,
}

#[derive(Debug, Deserialize)]
struct Centro {
    lat: f64,
    lon: f64,
}

#[derive(Debug, Deserialize)]
struct Overpass {
    osm3s: Cabecera,
    elements: Vec<Sitio>,
}

#[derive(Debug, Deserialize)]
struct Cabecera {
    timestamp_osm_base: String,
}

/// Latitud, longitud, nombre, empresa, horario y teléfono.
#[derive(Debug, Serialize, PartialEq)]
pub struct Local(f64, f64, String, String, String, String);

/// Latitud, longitud, nombre y si es área de servicio (o solo de descanso).
#[derive(Debug, Serialize, PartialEq)]
pub struct Area(f64, f64, String, bool);

#[derive(Debug, Serialize)]
pub struct Lugares {
    pub fecha: String,
    pub itv: Vec<Local>,
    pub tiendas: BTreeMap<String, Vec<Local>>,
    pub areas: Vec<Area>,
}

/// «Mo-Fr 07:00-21:00; PH off» → «L-V 07:00-21:00; festivos cerrado».
fn horario(texto: &str) -> String {
    const CAMBIOS: [(&str, &str); 23] = [
        ("Jan", "ene"),
        ("Feb", "feb"),
        ("Mar", "mar"),
        ("Apr", "abr"),
        ("May", "may"),
        ("Jun", "jun"),
        ("Jul", "jul"),
        ("Aug", "ago"),
        ("Sep", "sep"),
        ("Oct", "oct"),
        ("Nov", "nov"),
        ("Dec", "dic"),
        ("Mo", "L"),
        ("Tu", "M"),
        ("We", "X"),
        ("Th", "J"),
        ("Fr", "V"),
        ("Sa", "S"),
        ("Su", "D"),
        ("PH", "festivos"),
        ("SH", "vacaciones"),
        ("off", "cerrado"),
        ("closed", "cerrado"),
    ];
    // Los larguísimos o con notas en inglés se entienden peor que si no están.
    if texto.len() > 110 || texto.contains('"') {
        return String::new();
    }
    let mut salida = texto.to_string();
    for (ingles, espanol) in CAMBIOS {
        salida = salida.replace(ingles, espanol);
    }
    salida
}

/// Metros entre dos puntos cercanos.
fn metros(a: Punto, b: Punto) -> f64 {
    let alto = (a.0 - b.0) * 111_320.0;
    let ancho = (a.1 - b.1) * 111_320.0 * a.0.to_radians().cos();
    alto.hypot(ancho)
}

/// Tiendas de afiliados con centros a pie de calle: clave en la web y nombre en OpenStreetMap.
const TIENDAS: [(&str, &str); 1] = [("norauto", "norauto")];

pub fn lugares(texto: &[u8]) -> Result<Lugares, String> {
    let mut datos: Overpass = serde_json::from_slice(texto).map_err(|e| e.to_string())?;
    // El mismo sitio suele estar dos veces, como punto y como edificio: gana el que trae más datos.
    datos
        .elements
        .sort_by_key(|s| std::cmp::Reverse(s.tags.len()));
    let mut salida = Lugares {
        fecha: datos
            .osm3s
            .timestamp_osm_base
            .get(..10)
            .unwrap_or_default()
            .to_string(),
        itv: Vec::new(),
        tiendas: BTreeMap::new(),
        areas: Vec::new(),
    };
    for s in &datos.elements {
        let Some(p) = s
            .lat
            .zip(s.lon)
            .or(s.center.as_ref().map(|c| (c.lat, c.lon)))
            .map(|(a, b)| (redondo(a, 5), redondo(b, 5)))
        else {
            continue;
        };
        let dato = |claves: &[&str]| {
            claves
                .iter()
                .find_map(|c| s.tags.get(*c))
                .map(|v| v.trim().to_string())
                .unwrap_or_default()
        };
        let local = || {
            Local(
                p.0,
                p.1,
                dato(&["name:es", "name"]),
                dato(&["operator", "brand"]),
                horario(&dato(&["opening_hours"])),
                dato(&["phone", "contact:phone"]),
            )
        };
        let nombres = format!("{} {}", dato(&["brand"]), dato(&["name"])).to_lowercase();
        let tienda = TIENDAS.iter().find(|(_, busca)| nombres.contains(busca));
        if let Some((clave, _)) = tienda {
            let lista = salida.tiendas.entry(clave.to_string()).or_default();
            if lista.iter().all(|l| metros((l.0, l.1), p) > 400.0) {
                lista.push(local());
            }
        } else if dato(&["amenity"]) == "vehicle_inspection" {
            if salida.itv.iter().all(|l| metros((l.0, l.1), p) > 250.0) {
                salida.itv.push(local());
            }
        } else if ["services", "rest_area"].contains(&dato(&["highway"]).as_str()) {
            let servicio = dato(&["highway"]) == "services";
            // A cada lado de la autovía hay una: solo sobra la que está dibujada dos veces.
            if salida.areas.iter().all(|a| metros((a.0, a.1), p) > 60.0) {
                salida
                    .areas
                    .push(Area(p.0, p.1, dato(&["name:es", "name"]), servicio));
            }
        }
    }
    let orden = |a: &Local, b: &Local| (a.0, a.1).partial_cmp(&(b.0, b.1)).unwrap();
    salida.itv.sort_by(orden);
    salida.tiendas.values_mut().for_each(|l| l.sort_by(orden));
    salida
        .areas
        .sort_by(|a, b| (a.0, a.1).partial_cmp(&(b.0, b.1)).unwrap());
    minimo("estaciones de ITV", salida.itv.len(), 250)?;
    minimo("áreas", salida.areas.len(), 1000)?;
    Ok(salida)
}

/// Un fichero a medias no debe vaciar el mapa: se queda el de la última vez.
fn minimo(que: &str, hay: usize, esperado: usize) -> Result<(), String> {
    if cfg!(test) || hay >= esperado {
        Ok(())
    } else {
        Err(format!("solo {hay} {que}: se esperaban {esperado} o más"))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const CAMARA: &str = r#"<d2:payload xmlns:d2="x"><com:publicationTime>2026-12-29T13:00:01+01:00</com:publicationTime>
      <ns2:device id="176130"><ns2:pointLocation><loc:roadDestination>MIRANDA DE EBRO</loc:roadDestination><loc:roadName>A-62</loc:roadName>
      <loc:latitude>42.2624</loc:latitude><loc:longitude>-3.9403</loc:longitude><lse:kilometerPoint>25.34</lse:kilometerPoint><lse:province>CORUÑA, A</lse:province>
      </ns2:pointLocation><fse:deviceUrl>https://etraffic.dgt.es/camarasEtraffic/176130.jpg</fse:deviceUrl></ns2:device>
      <ns2:device id="7"><loc:latitude>42</loc:latitude><loc:longitude>-3</loc:longitude><fse:deviceUrl>https://otro.es/8.jpg</fse:deviceUrl></ns2:device>
      <ns2:device id="8"><loc:latitude>0</loc:latitude><loc:longitude>0</loc:longitude><fse:deviceUrl>https://etraffic.dgt.es/camarasEtraffic/8.jpg</fse:deviceUrl></ns2:device></d2:payload>"#;

    #[test]
    fn lee_las_camaras_y_descarta_las_que_no_se_pueden_pintar() {
        let c = camaras(CAMARA.as_bytes()).unwrap();
        assert_eq!(c.fecha, "2026-12-29");
        assert_eq!(
            c.camaras,
            [Camara(
                176130,
                42.2624,
                -3.9403,
                "A-62".into(),
                Some(25.3),
                "Miranda de Ebro".into(),
                "A Coruña".into()
            )]
        );
    }

    #[test]
    fn un_fichero_cortado_es_un_error() {
        assert!(camaras(&CAMARA.as_bytes()[..700]).is_err());
    }

    #[test]
    fn distingue_radares_fijos_y_de_tramo() {
        let punto = |pk: &str| {
            format!("<referencePoint><administrativeArea><value>LEÓN</value></administrativeArea><roadNumber>N-120</roadNumber><referencePointDistance>{pk}</referencePointDistance><directionNamed>ASTORGA</directionNamed></referencePoint>")
        };
        let xml = format!("<m><publicationTime>2025-12-18T09:56:52</publicationTime><set>\
            <predefinedLocation id='a'><predefinedLocation><to><latitude>42.5</latitude><longitude>-5.7</longitude></to><from><latitude>42.6</latitude><longitude>-5.8</longitude></from>{}{}</predefinedLocation></predefinedLocation>\
            <predefinedLocation id='b'><predefinedLocation><latitude>41.3</latitude><longitude>-1.9</longitude>{}</predefinedLocation></predefinedLocation></set></m>",
            punto("319600.0"), punto("317600.0"), punto("202330.0"));
        let r = radares(xml.as_bytes()).unwrap();
        assert_eq!(
            r.tramos,
            [Tramo(
                42.6,
                -5.8,
                42.5,
                -5.7,
                "N-120".into(),
                319.6,
                317.6,
                "Astorga".into(),
                "León".into()
            )]
        );
        assert_eq!(
            r.fijos,
            [Radar(
                41.3,
                -1.9,
                "N-120".into(),
                202.3,
                "Astorga".into(),
                "León".into()
            )]
        );
    }

    #[test]
    fn resume_un_punto_de_recarga() {
        let conector = |t: &str, w: &str| {
            format!("<refillPoint id='r{w}'><connector><connectorType>{t}</connectorType><maxPowerAtSocket>{w}</maxPowerAtSocket></connector></refillPoint>")
        };
        let dias: String = [
            "Lunes",
            "Martes",
            "Miercoles",
            "Jueves",
            "Viernes",
            "Sabado",
            "Domingo",
        ]
        .map(|d| format!("{d} (00:00 - 23:59) "))
        .concat();
        let sitio = |id: &str, postal: &str| {
            format!("<egi:energyInfrastructureSite xmlns:egi='x' id='{id}'><name><value>Área &amp; café</value></name><label>{dias}</label><postcode>{postal}</postcode>\
            <addressLine><value>Dirección: Calle Mayor,0</value></addressLine><addressLine><value>Municipio: Vic</value></addressLine><latitude>41.9</latitude><longitude>2.2</longitude>\
            <operator><name><value>IBERDROLA CLIENTES S.A.U</value></name></operator>\
            <authenticationAndIdentificationMethods>debitCard</authenticationAndIdentificationMethods>{}{}</egi:energyInfrastructureSite>",
            conector("iec62196T2", "22170.0"), conector("iec62196T2COMBO", "60.0"))
        };
        let xml = format!(
            "<d><publicationTime>2026-12-29T10:16:31</publicationTime>{}{}{}</d>",
            sitio("1", "8500"),
            sitio("1", "8500"),
            sitio("2", "99999")
        );
        let (resumen, provincias) = cargadores(xml.as_bytes()).unwrap();
        assert_eq!((resumen.sitios, resumen.tomas, resumen.rapidos), (1, 2, 1));
        assert_eq!(resumen.provincias["08"].caja, [41.9, 2.2, 41.9, 2.2]);
        assert_eq!(
            provincias["08"],
            [Cargador(
                41.9,
                2.2,
                "Área & café".into(),
                "Iberdrola".into(),
                "Calle Mayor".into(),
                "Vic".into(),
                60.0,
                2,
                3,
                3
            )]
        );
    }

    #[test]
    fn junta_los_lugares_repetidos_y_traduce_el_horario() {
        let json = r#"{"osm3s":{"timestamp_osm_base":"2026-12-29T13:25:39Z"},"elements":[
          {"lat":40.247073,"lon":-3.7833489,"tags":{"name":"Norauto Tienda"}},
          {"lat":40.2470008,"lon":-3.7835268,"tags":{"brand":"Norauto","name":"Norauto Taller","opening_hours":"Mo-Sa 09:00-21:00; PH off"}},
          {"center":{"lat":41.4350793,"lon":2.237788},"tags":{"amenity":"vehicle_inspection","name":"ITV Badalona","operator":"Applus+","phone":"+34 900 000 000"}},
          {"lat":41.7,"lon":-1.1,"tags":{"highway":"rest_area"}},{"lat":41.7003,"lon":-1.1,"tags":{"highway":"rest_area"}},
          {"lat":41.701,"lon":-1.1,"tags":{"highway":"services","name":"Monegros"}},{"tags":{"highway":"services"}}]}"#;
        let l = lugares(json.as_bytes()).unwrap();
        assert_eq!(l.fecha, "2026-12-29");
        assert_eq!(l.tiendas["norauto"].len(), 1);
        assert_eq!(
            l.tiendas["norauto"][0].4,
            "L-S 09:00-21:00; festivos cerrado"
        );
        assert_eq!(l.itv[0].3, "Applus+");
        assert_eq!(
            l.areas,
            [
                Area(41.7, -1.1, String::new(), false),
                Area(41.701, -1.1, "Monegros".into(), true)
            ]
        );
    }
}
