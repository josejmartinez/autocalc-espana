//! Resume la lista de gasolineras del Ministerio para las páginas de cada provincia: precio medio,
//! las más baratas, municipios y marcas. Y guarda un punto al día para dibujar la evolución.

use std::collections::{BTreeMap, BTreeSet};

use serde::{Deserialize, Serialize};

/// Combustibles que se resumen: clave de la web y campo del Ministerio. Los dos primeros son los
/// que llevan lista de baratas, municipios, marcas e histórico.
const COMBUSTIBLES: [(&str, &str); 6] = [
    ("gasolina95", "Precio Gasolina 95 E5"),
    ("diesel", "Precio Gasoleo A"),
    ("gasolina98", "Precio Gasolina 98 E5"),
    ("dieselplus", "Precio Gasoleo Premium"),
    ("dieselrenovable", "Precio Diésel Renovable"),
    ("glp", "Precio Gases licuados del petróleo"),
];
const PRINCIPALES: usize = 2;
const BARATAS: usize = 15;
const MAX_MUNICIPIOS: usize = 30;
/// Con menos estaciones, la media de un municipio o de una marca no dice nada.
const MIN_GRUPO: usize = 3;
/// La lista completa ronda las 12.000; con muchas menos, la descarga ha venido cortada.
const MIN_ESTACIONES: usize = 9_000;
const PROVINCIAS: usize = 52;

/// Marcas que se comparan y los rótulos con los que aparecen.
const MARCAS: [(&str, &[&str]); 17] = [
    (
        "Repsol, Campsa y Petronor",
        &["repsol", "campsa", "petronor"],
    ),
    ("Moeve y Cepsa", &["moeve", "cepsa"]),
    ("BP", &["bp"]),
    ("Galp", &["galp"]),
    ("Shell", &["shell"]),
    ("Plenergy", &["plenergy", "plenoil"]),
    ("Ballenoil", &["ballenoil"]),
    ("Petroprix", &["petroprix"]),
    ("Carrefour", &["carrefour"]),
    ("Alcampo", &["alcampo"]),
    ("Eroski", &["eroski"]),
    ("E.Leclerc", &["leclerc"]),
    ("Costco", &["costco"]),
    ("Avia", &["avia"]),
    ("Q8", &["q8"]),
    ("Disa", &["disa"]),
    ("Esclatoil", &["esclatoil", "bonarea"]),
];

type Ficha = serde_json::Map<String, serde_json::Value>;

#[derive(Deserialize)]
pub struct Respuesta {
    #[serde(rename = "Fecha", default)]
    fecha: String,
    #[serde(rename = "ListaEESSPrecio", default)]
    lista: Vec<Ficha>,
}

#[derive(Serialize, Debug, PartialEq)]
pub struct Barata {
    pub id: String,
    pub rotulo: String,
    pub direccion: String,
    pub municipio: String,
    pub horario: String,
    pub precio: f64,
}

#[derive(Serialize, Debug, PartialEq)]
pub struct Grupo {
    pub nombre: String,
    pub estaciones: usize,
    /// Precio medio y más bajo de cada combustible principal.
    pub medias: BTreeMap<&'static str, f64>,
    pub minimos: BTreeMap<&'static str, f64>,
}

#[derive(Serialize, Debug, Default)]
pub struct Zona {
    pub estaciones: usize,
    pub medias: BTreeMap<&'static str, f64>,
    pub minimos: BTreeMap<&'static str, f64>,
    /// Cuántas gasolineras venden cada combustible.
    pub venden: BTreeMap<&'static str, usize>,
    pub baratas: BTreeMap<&'static str, Vec<Barata>>,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub municipios: Vec<Grupo>,
    pub marcas: Vec<Grupo>,
}

#[derive(Serialize, Debug)]
pub struct Resumen {
    /// Hora de los datos en España, AAAA-MM-DDTHH:MM.
    pub fecha: String,
    pub espana: Zona,
    pub provincias: BTreeMap<String, Zona>,
}

/// Un día: por zona («ES» o el código de la provincia), la media de gasolina 95 y de gasóleo A.
pub type Dia = BTreeMap<String, [Option<f64>; PRINCIPALES]>;
pub type Historico = BTreeMap<String, Dia>;

fn campo<'a>(f: &'a Ficha, nombre: &str) -> &'a str {
    f.get(nombre)
        .and_then(serde_json::Value::as_str)
        .unwrap_or("")
        .trim()
}

/// «1,428» → 1,428. Fuera de un precio creíble es un error de quien lo declaró.
fn precio(f: &Ficha, nombre: &str) -> Option<f64> {
    let p: f64 = campo(f, nombre).replace(',', ".").parse().ok()?;
    (0.4..=3.5).contains(&p).then_some(p)
}

fn redondeo(x: f64) -> f64 {
    (x * 1000.0).round() / 1000.0
}

/// «Rozas de Madrid (Las)» → «Las Rozas de Madrid».
pub fn municipio(nombre: &str) -> String {
    let nombre = nombre.trim();
    if let Some((resto, articulo)) = nombre.strip_suffix(')').and_then(|n| n.rsplit_once(" (")) {
        let pegado = if articulo.ends_with(['\'', '’']) {
            ""
        } else {
            " "
        };
        return format!("{articulo}{pegado}{resto}");
    }
    nombre.to_string()
}

/// «CARRETERA A-4 KM. 47» → «Carretera A-4 km. 47». Lo que lleva cifras se deja como está.
pub fn direccion(texto: &str) -> String {
    const MENORES: [&str; 20] = [
        "de", "del", "la", "las", "el", "los", "y", "a", "en", "con", "por", "km", "km.", "s/n",
        "esq.", "i", "da", "do", "dos", "nº",
    ];
    // «CALLE CONSTITUCION (DE LA), 100» → «CALLE DE LA CONSTITUCION, 100».
    let mut texto = texto.trim().to_string();
    if let Some((antes, resto)) = texto.split_once(" (") {
        if let Some((dentro, cola)) = resto.split_once(')') {
            let articulos = dentro.split_whitespace().all(|p| {
                ["de", "del", "la", "las", "el", "los"].contains(&p.to_lowercase().as_str())
            });
            if let (true, Some((via, nombre))) =
                (articulos && !dentro.is_empty(), antes.split_once(' '))
            {
                texto = format!("{via} {dentro} {nombre}{cola}");
            }
        }
    }
    // «AVENIDA AVENIDA DE LAS MORCILLERAS»: el tipo de vía llega a veces repetido.
    let mut palabras: Vec<&str> = texto.split_whitespace().collect();
    if palabras.len() > 2 && palabras[0].eq_ignore_ascii_case(palabras[1]) {
        palabras.remove(0);
    }
    palabras
        .into_iter()
        .enumerate()
        .map(|(i, palabra)| {
            let baja = palabra.to_lowercase();
            if palabra.chars().any(|c| c.is_ascii_digit()) {
                return palabra.to_string();
            }
            if i > 0 && MENORES.contains(&baja.trim_end_matches(',')) {
                return baja;
            }
            let mut mayuscula = true;
            baja.chars()
                .map(|c| {
                    let sale = if mayuscula {
                        c.to_uppercase().next().unwrap_or(c)
                    } else {
                        c
                    };
                    mayuscula = !c.is_alphanumeric() && c != '\'' && c != '·';
                    sale
                })
                .collect()
        })
        .collect::<Vec<String>>()
        .join(" ")
}

fn marca(rotulo: &str) -> Option<&'static str> {
    let bajo = rotulo.to_lowercase();
    let palabras: BTreeSet<&str> = bajo.split(|c: char| !c.is_alphanumeric()).collect();
    MARCAS
        .iter()
        .find(|(_, claves)| claves.iter().any(|c| palabras.contains(c)))
        .map(|(nombre, _)| *nombre)
}

#[derive(Default)]
struct Cuenta {
    estaciones: usize,
    precios: BTreeMap<&'static str, (f64, usize, f64)>,
}

impl Cuenta {
    fn anota(&mut self, precios: &[(&'static str, f64)]) {
        self.estaciones += 1;
        for (clave, p) in precios {
            let e = self.precios.entry(clave).or_insert((0.0, 0, f64::MAX));
            *e = (e.0 + p, e.1 + 1, e.2.min(*p));
        }
    }
    fn medias(&self) -> BTreeMap<&'static str, f64> {
        let media = |v: &(f64, usize, f64)| redondeo(v.0 / v.1 as f64);
        self.precios.iter().map(|(k, v)| (*k, media(v))).collect()
    }
    fn minimos(&self) -> BTreeMap<&'static str, f64> {
        self.precios.iter().map(|(k, v)| (*k, v.2)).collect()
    }
    fn grupo(&self, nombre: String) -> Grupo {
        let solo = |m: BTreeMap<&'static str, f64>| {
            let principal = |k: &str| COMBUSTIBLES[..PRINCIPALES].iter().any(|(c, _)| *c == k);
            m.into_iter().filter(|(k, _)| principal(k)).collect()
        };
        Grupo {
            nombre,
            estaciones: self.estaciones,
            medias: solo(self.medias()),
            minimos: solo(self.minimos()),
        }
    }
}

#[derive(Default)]
struct Acumulado<'a> {
    total: Cuenta,
    municipios: BTreeMap<String, Cuenta>,
    marcas: BTreeMap<&'static str, Cuenta>,
    fichas: Vec<(&'a Ficha, Vec<(&'static str, f64)>)>,
}

impl<'a> Acumulado<'a> {
    fn anota(&mut self, f: &'a Ficha, precios: &[(&'static str, f64)]) {
        self.total.anota(precios);
        self.municipios
            .entry(municipio(campo(f, "Municipio")))
            .or_default()
            .anota(precios);
        if let Some(m) = marca(campo(f, "Rótulo")) {
            self.marcas.entry(m).or_default().anota(precios);
        }
        self.fichas.push((f, precios.to_vec()));
    }

    fn baratas(&self, clave: &str) -> Vec<Barata> {
        let mut lista: Vec<(f64, &Ficha)> = self
            .fichas
            .iter()
            .filter_map(|(f, ps)| Some((ps.iter().find(|(k, _)| *k == clave)?.1, *f)))
            .collect();
        // A igual precio, siempre el mismo orden: si no, el fichero cambiaría sin que cambie nada.
        lista.sort_by(|a, b| {
            a.0.total_cmp(&b.0)
                .then_with(|| campo(a.1, "IDEESS").cmp(campo(b.1, "IDEESS")))
        });
        lista
            .into_iter()
            .take(BARATAS)
            .map(|(p, f)| Barata {
                id: campo(f, "IDEESS").to_string(),
                rotulo: campo(f, "Rótulo")
                    .split_whitespace()
                    .collect::<Vec<_>>()
                    .join(" "),
                direccion: direccion(campo(f, "Dirección")),
                municipio: municipio(campo(f, "Municipio")),
                horario: campo(f, "Horario").to_string(),
                precio: p,
            })
            .collect()
    }

    fn zona(&self, con_municipios: bool, min_marca: usize) -> Zona {
        let por_tamano = |mut g: Vec<Grupo>| {
            g.sort_by(|a, b| {
                b.estaciones
                    .cmp(&a.estaciones)
                    .then_with(|| a.nombre.cmp(&b.nombre))
            });
            g
        };
        let mut municipios = Vec::new();
        if con_municipios {
            municipios = por_tamano(
                self.municipios
                    .iter()
                    .filter(|(_, c)| c.estaciones >= MIN_GRUPO)
                    .map(|(n, c)| c.grupo(n.clone()))
                    .collect(),
            );
            municipios.truncate(MAX_MUNICIPIOS);
        }
        Zona {
            estaciones: self.total.estaciones,
            medias: self.total.medias(),
            minimos: self.total.minimos(),
            venden: self.total.precios.iter().map(|(k, v)| (*k, v.1)).collect(),
            baratas: COMBUSTIBLES[..PRINCIPALES]
                .iter()
                .map(|(k, _)| (*k, self.baratas(k)))
                .collect(),
            municipios,
            marcas: por_tamano(
                self.marcas
                    .iter()
                    .filter(|(_, c)| c.estaciones >= min_marca)
                    .map(|(n, c)| c.grupo((*n).to_string()))
                    .collect(),
            ),
        }
    }
}

/// «28/12/2026 14:03:27» → «2026-12-28T14:03».
fn hora(fecha: &str) -> Result<String, String> {
    let mal = || format!("fecha no reconocida: {fecha:?}");
    let (dia, hora) = fecha.trim().split_once(' ').ok_or_else(mal)?;
    let d: Vec<u32> = dia.split('/').filter_map(|x| x.parse().ok()).collect();
    let h: Vec<u32> = hora.split(':').filter_map(|x| x.parse().ok()).collect();
    match (d.as_slice(), h.as_slice()) {
        ([dd, mm @ 1..=12, aaaa], [hh, mi, ..]) => {
            Ok(format!("{aaaa:04}-{mm:02}-{dd:02}T{hh:02}:{mi:02}"))
        }
        _ => Err(mal()),
    }
}

/// Falla si la lista tiene más de tres horas: alguien por el camino ha dado una copia guardada.
/// La hora del Ministerio es la de España, una o dos por delante de la universal.
pub fn comprobar_reciente(fecha: &str, ahora_unix: u64) -> Result<(), String> {
    let mal = || format!("fecha no reconocida: {fecha:?}");
    let (dia, hora) = fecha.split_once('T').ok_or_else(mal)?;
    let (hh, mi) = hora.split_once(':').ok_or_else(mal)?;
    let numero = |x: &str| x.parse::<i64>().map_err(|_| mal());
    let minuto = dia_numero(dia).ok_or_else(mal)? * 1_440 + numero(hh)? * 60 + numero(mi)?;
    let retraso = (ahora_unix / 60) as i64 - minuto;
    if retraso > 180 {
        return Err(format!(
            "la lista es de {fecha}, de hace {} horas",
            retraso / 60 + 1
        ));
    }
    Ok(())
}

/// Resume la respuesta completa. Falla si la lista viene cortada: mejor los precios de esta mañana
/// que una media de media España.
pub fn resumir(r: &Respuesta) -> Result<Resumen, String> {
    resumir_con(r, MIN_ESTACIONES, PROVINCIAS)
}

pub fn resumir_con(r: &Respuesta, min: usize, provincias: usize) -> Result<Resumen, String> {
    let fecha = hora(&r.fecha)?;
    let (espana, zonas) = acumular(r, min, provincias)?;
    Ok(Resumen {
        fecha,
        espana: espana.zona(false, 40),
        provincias: zonas
            .iter()
            .map(|(k, a)| (k.clone(), a.zona(true, MIN_GRUPO)))
            .collect(),
    })
}

fn acumular(
    r: &Respuesta,
    min: usize,
    provincias: usize,
) -> Result<(Acumulado<'_>, BTreeMap<String, Acumulado<'_>>), String> {
    let mut espana = Acumulado::default();
    let mut zonas: BTreeMap<String, Acumulado> = BTreeMap::new();
    for f in &r.lista {
        // «R» es venta restringida: cooperativas y flotas.
        if !matches!(campo(f, "Tipo Venta"), "" | "P" | "p") {
            continue;
        }
        let precios: Vec<(&'static str, f64)> = COMBUSTIBLES
            .iter()
            .filter_map(|(k, c)| Some((*k, precio(f, c)?)))
            .collect();
        let provincia = campo(f, "IDProvincia");
        if precios.is_empty() || provincia.is_empty() {
            continue;
        }
        espana.anota(f, &precios);
        zonas
            .entry(format!("{provincia:0>2}"))
            .or_default()
            .anota(f, &precios);
    }
    if espana.total.estaciones < min {
        return Err(format!(
            "solo {} gasolineras: lista cortada",
            espana.total.estaciones
        ));
    }
    if zonas.len() != provincias {
        return Err(format!("{} provincias en vez de {provincias}", zonas.len()));
    }
    Ok((espana, zonas))
}

/// Las medias de un día, para el histórico.
pub fn medias_del_dia(r: &Respuesta) -> Result<Dia, String> {
    medias_del_dia_con(r, MIN_ESTACIONES, PROVINCIAS)
}

pub fn medias_del_dia_con(r: &Respuesta, min: usize, provincias: usize) -> Result<Dia, String> {
    let (espana, zonas) = acumular(r, min, provincias)?;
    let par = |a: &Acumulado| {
        let m = a.total.medias();
        std::array::from_fn(|i| m.get(COMBUSTIBLES[i].0).copied())
    };
    let mut dia: Dia = zonas.iter().map(|(k, a)| (k.clone(), par(a))).collect();
    dia.insert("ES".to_string(), par(&espana));
    Ok(dia)
}

/// Días desde el 1 de enero de 1970 (algoritmo de Howard Hinnant). `None` si no es AAAA-MM-DD.
pub fn dia_numero(fecha: &str) -> Option<i64> {
    let p: Vec<i64> = fecha
        .split('-')
        .map(str::parse)
        .collect::<Result<_, _>>()
        .ok()?;
    let [a, m, d] = p.as_slice() else { return None };
    if fecha.len() != 10 || !(1..=12).contains(m) || !(1..=31).contains(d) {
        return None;
    }
    let a = if *m <= 2 { a - 1 } else { *a };
    let era = a.div_euclid(400);
    let ae = a - era * 400;
    let da = (153 * ((m + 9) % 12) + 2) / 5 + d - 1;
    Some(era * 146_097 + ae * 365 + ae / 4 - ae / 100 + da - 719_468)
}

/// Deja el detalle diario de los dos últimos meses, un punto por semana hasta dos años y nada más.
pub fn podar(h: &mut Historico) {
    let Some(ultimo) = h.keys().next_back().and_then(|f| dia_numero(f)) else {
        return;
    };
    h.retain(|f, _| {
        dia_numero(f).is_some_and(|n| {
            let edad = ultimo - n;
            // El 1 de enero de 1970 fue jueves: los lunes caen en resto 4.
            edad <= 60 || (edad <= 750 && n.rem_euclid(7) == 4)
        })
    });
}

/// AAAA-MM-DD de un número de día (la inversa de [`dia_numero`]).
pub fn dia_texto(n: i64) -> String {
    let z = n + 719_468;
    let era = z.div_euclid(146_097);
    let de = z - era * 146_097;
    let ae = (de - de / 1_460 + de / 36_524 - de / 146_096) / 365;
    let da = de - (365 * ae + ae / 4 - ae / 100);
    let mp = (5 * da + 2) / 153;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    let a = ae + era * 400 + i64::from(m <= 2);
    format!("{a:04}-{m:02}-{:02}", da - (153 * mp + 2) / 5 + 1)
}

/// Días que faltan antes de `hoy`: todos los de los dos últimos meses y los lunes del último año.
pub fn faltan(h: &Historico, hoy: i64) -> Vec<String> {
    (1..=364)
        .map(|edad| hoy - edad)
        .filter(|n| hoy - n <= 60 || n.rem_euclid(7) == 4)
        .map(dia_texto)
        .filter(|f| !h.contains_key(f))
        .collect()
}

/// Un día por línea: así cada actualización toca una línea del fichero.
pub fn escribir_historico(h: &Historico) -> Result<String, String> {
    let lineas: Result<Vec<String>, serde_json::Error> = h
        .iter()
        .map(|(f, d)| Ok(format!("\"{f}\":{}", serde_json::to_string(d)?)))
        .collect();
    Ok(format!(
        "{{\n{}\n}}\n",
        lineas.map_err(|e| e.to_string())?.join(",\n")
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn respuesta() -> Respuesta {
        let e = |id: &str,
                 prov: &str,
                 mun: &str,
                 rotulo: &str,
                 g95: &str,
                 go: &str,
                 venta: &str| {
            serde_json::json!({"IDEESS": id, "IDProvincia": prov, "Municipio": mun, "Rótulo": rotulo,
                "Dirección": "CARRETERA A-4 KM. 47", "Horario": "L-D: 24H", "Tipo Venta": venta,
                "Precio Gasolina 95 E5": g95, "Precio Gasoleo A": go})
        };
        serde_json::from_value(
            serde_json::json!({"Fecha": "28/12/2026 9:03:27", "ListaEESSPrecio": [
                e("3", "28", "Rozas de Madrid (Las)", "REPSOL", "1,500", "1,600", "P"),
                e("1", "28", "Rozas de Madrid (Las)", "CAMPSA  EXPRESS", "1,400", "1,500", "P"),
                e("2", "28", "Rozas de Madrid (Las)", "E.S. LOPEZ", "1,400", "", "P"),
                e("4", "28", "Aranjuez", "COOPERATIVA", "1,000", "1,000", "R"),
                e("5", "1", "Vitoria-Gasteiz", "BP", "14,500", "1,700", "P"),
            ]}),
        )
        .unwrap()
    }

    #[test]
    fn resume_por_provincia_sin_venta_restringida_ni_precios_imposibles() {
        let r = resumir_con(&respuesta(), 1, 2).unwrap();
        assert_eq!(r.fecha, "2026-12-28T09:03");
        let madrid = &r.provincias["28"];
        assert_eq!((madrid.estaciones, madrid.medias["gasolina95"]), (3, 1.433));
        assert_eq!(madrid.minimos["diesel"], 1.5);
        let ids: Vec<&str> = madrid.baratas["gasolina95"]
            .iter()
            .map(|b| b.id.as_str())
            .collect();
        assert_eq!(ids, ["1", "2", "3"]);
        assert_eq!(madrid.municipios[0].nombre, "Las Rozas de Madrid");
        assert!(
            madrid.marcas.is_empty(),
            "con dos estaciones no hay media de marca"
        );
        assert!(!r.provincias["01"].medias.contains_key("gasolina95"));
        assert_eq!(r.espana.medias["diesel"], 1.6);
    }

    #[test]
    fn no_acepta_una_lista_cortada() {
        assert!(resumir(&respuesta()).unwrap_err().contains("cortada"));
        assert!(resumir_con(&respuesta(), 1, 52).is_err());
    }

    #[test]
    fn no_acepta_una_lista_de_ayer() {
        let ahora = 1_798_532_400; // 29 de diciembre de 2026, 8:20 UTC, 9:20 en Madrid
        assert!(comprobar_reciente("2026-12-29T09:15", ahora).is_ok());
        assert!(comprobar_reciente("2026-12-29T07:15", ahora).is_ok());
        let e = comprobar_reciente("2026-12-28T15:42", ahora).unwrap_err();
        assert!(e.contains("de hace 17 horas"), "{e}");
        assert!(comprobar_reciente("ayer", ahora).is_err());
    }

    #[test]
    fn nombres_y_marcas() {
        assert_eq!(
            municipio("Hospitalet de Llobregat (L')"),
            "L'Hospitalet de Llobregat"
        );
        assert_eq!(municipio("Madrid"), "Madrid");
        assert_eq!(direccion("CALLE DE LA MAR, S/N"), "Calle de la Mar, s/n");
        assert_eq!(direccion("CARRETERA A-4 KM. 47"), "Carretera A-4 km. 47");
        assert_eq!(
            direccion("CALLE CONSTITUCION (DE LA), 100"),
            "Calle de la Constitucion, 100"
        );
        assert_eq!(
            direccion("AVENIDA AVENIDA DEL SUR, 1"),
            "Avenida del Sur, 1"
        );
        assert_eq!(
            direccion("CALLE MAYOR (ESQUINA), 1"),
            "Calle Mayor (Esquina), 1"
        );
        assert_eq!(marca("CEPSA-MOEVE"), Some("Moeve y Cepsa"));
        assert_eq!(marca("BPX"), None);
    }

    #[test]
    fn el_historico_se_poda_y_se_lee_igual() {
        assert_eq!(dia_numero("1970-01-05"), Some(4));
        assert_eq!(dia_numero("2026-12-28").unwrap().rem_euclid(7), 4);
        let dia: Dia = [("ES".to_string(), [Some(1.4), None])].into();
        let mut h: Historico = [
            "2020-01-06",
            "2026-09-07",
            "2026-09-08",
            "2026-12-26",
            "2026-12-28",
        ]
        .map(|f| (f.to_string(), dia.clone()))
        .into();
        podar(&mut h);
        assert_eq!(
            h.keys().collect::<Vec<_>>(),
            ["2026-09-07", "2026-12-26", "2026-12-28"]
        );
        let hoy = dia_numero("2026-12-29").unwrap();
        let huecos = faltan(&h, hoy);
        assert_eq!(
            (huecos.len(), huecos[0].as_str()),
            (60 + 43 - 3, "2026-12-27")
        );
        assert!((0..40_000).all(|n| dia_numero(&dia_texto(n)) == Some(n)));
        let vuelta: Historico = serde_json::from_str(&escribir_historico(&h).unwrap()).unwrap();
        assert_eq!(vuelta, h);
    }
}
