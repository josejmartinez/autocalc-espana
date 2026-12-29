//! Ingesta de los catálogos de productos de las redes de afiliación (Awin y Effinity).
//!
//! Lee los feeds CSV (con o sin gzip), los normaliza a [`Offer`] y genera dos índices
//! compactos que la web puede publicar:
//!
//! * [`TyreIndex`]: ofertas de neumáticos agrupadas por medida (ancho/perfil R llanta).
//! * [`EanMatch`]: recambios con el mismo EAN en varias tiendas, para comparar precio.
//!
//! El crate no descarga nada ni conoce claves de API: el workflow descarga los ficheros
//! y se los pasa al binario.

pub mod gasolineras;
pub mod mapa;

use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::fmt;
use std::fs::File;
use std::io::{BufReader, Read};
use std::path::Path;

use serde::{Deserialize, Serialize};

/// Red de afiliación de la que procede un feed. Cada una usa un formato de CSV distinto.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Network {
    /// Awin: CSV separado por comas, columnas `aw_*`/`search_price`.
    Awin,
    /// Effinity: CSV separado por punto y coma, columnas de Google Shopping y `pneu_*`.
    Effinity,
}

#[derive(Debug)]
pub enum FeedError {
    Io(std::io::Error),
    Csv(csv::Error),
    MissingColumn {
        merchant: String,
        column: &'static str,
    },
    Format(String),
}

impl fmt::Display for FeedError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FeedError::Format(m) => write!(f, "{m}"),
            FeedError::Io(e) => write!(f, "error de lectura: {e}"),
            FeedError::Csv(e) => write!(f, "CSV no válido: {e}"),
            FeedError::MissingColumn { merchant, column } => {
                write!(
                    f,
                    "el feed de {merchant} no tiene la columna obligatoria «{column}»"
                )
            }
        }
    }
}

impl std::error::Error for FeedError {}

impl From<std::io::Error> for FeedError {
    fn from(e: std::io::Error) -> Self {
        FeedError::Io(e)
    }
}

impl From<csv::Error> for FeedError {
    fn from(e: csv::Error) -> Self {
        FeedError::Csv(e)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Season {
    Verano,
    Invierno,
    TodoElAno,
}

/// Medida y datos técnicos de un neumático.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct TyreSpec {
    pub width: u16,
    pub profile: u16,
    pub rim: u16,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub load_index: Option<u16>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub speed_rating: Option<char>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub season: Option<Season>,
    /// Etiqueta europea: eficiencia de combustible (A–E).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub fuel_class: Option<char>,
    /// Etiqueta europea: adherencia en mojado (A–E).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub wet_class: Option<char>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub noise_db: Option<u8>,
}

impl TyreSpec {
    /// Clave estable de la medida, p. ej. `205-55-16`.
    pub fn size_key(&self) -> String {
        format!("{}-{}-{}", self.width, self.profile, self.rim)
    }

    /// Medida legible, p. ej. `205/55 R16`.
    pub fn size_label(&self) -> String {
        format!("{}/{} R{}", self.width, self.profile, self.rim)
    }

    fn plausible(&self) -> bool {
        (125..=355).contains(&self.width)
            && (25..=85).contains(&self.profile)
            && (12..=24).contains(&self.rim)
    }
}

/// Oferta normalizada de cualquier tienda.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Offer {
    pub merchant: String,
    pub product_id: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub ean: Option<String>,
    pub title: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub brand: Option<String>,
    pub category: String,
    pub price_eur: f64,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub shipping_eur: Option<f64>,
    /// Enlace de afiliado que entrega la propia red (ya lleva el seguimiento).
    pub url: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub image: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub tyre: Option<TyreSpec>,
}

/// Precio mínimo creíble de un neumático nuevo. Los más baratos de los catálogos rondan los
/// 21 €; por debajo de este valor es un error del feed (p. ej. la tasa de reciclaje como precio)
/// y saldría como la oferta más barata de su medida.
pub const PRECIO_MINIMO_NEUMATICO_EUR: f64 = 15.0;

/// Abre un feed descargado, descomprimiéndolo si termina en `.gz`.
pub fn open_feed(path: &Path) -> Result<Box<dyn Read>, FeedError> {
    let file = BufReader::new(File::open(path)?);
    let gz = path
        .extension()
        .is_some_and(|e| e.eq_ignore_ascii_case("gz"));
    Ok(if gz {
        Box::new(flate2::read::MultiGzDecoder::new(file))
    } else {
        Box::new(file)
    })
}

/// Lee un feed completo y devuelve sus ofertas válidas. Las filas sin precio,
/// sin enlace HTTPS o sin título se descartan, igual que las que enlazan a una imagen en vez
/// de al producto y los neumáticos con un precio imposible.
pub fn read_feed<R: Read>(
    network: Network,
    merchant: &str,
    reader: R,
) -> Result<Vec<Offer>, FeedError> {
    let delimiter = match network {
        Network::Awin => b',',
        Network::Effinity => b';',
    };
    let mut csv = csv::ReaderBuilder::new()
        .delimiter(delimiter)
        .flexible(true)
        .from_reader(reader);
    let headers = csv.headers()?.clone();
    let index: HashMap<&str, usize> = headers
        .iter()
        .enumerate()
        .map(|(i, h)| (h.trim(), i))
        .collect();
    let col = |names: &[&str]| names.iter().find_map(|n| index.get(n).copied());
    let required = |names: &[&'static str]| {
        col(names).ok_or(FeedError::MissingColumn {
            merchant: merchant.to_string(),
            column: names[0],
        })
    };

    let (id, title, price, url) = match network {
        Network::Awin => (
            required(&["aw_product_id"])?,
            required(&["product_name"])?,
            required(&["search_price"])?,
            required(&["aw_deep_link"])?,
        ),
        Network::Effinity => (
            required(&["id"])?,
            required(&["title"])?,
            required(&["price"])?,
            required(&["link"])?,
        ),
    };
    let ean = col(&["ean", "gtin"]);
    let brand = col(&["brand_name", "brand"]);
    let shipping = col(&["delivery_cost", "shipping_cost"]);
    let image = col(&["aw_image_url", "merchant_image_url", "image_link"]);
    let category_cols: Vec<usize> = match network {
        Network::Awin => [
            "merchant_product_category_path",
            "merchant_category",
            "category_name",
        ]
        .iter()
        .filter_map(|n| index.get(n).copied())
        .collect(),
        Network::Effinity => [
            "category",
            "category_level2",
            "category_level3",
            "category_level4",
        ]
        .iter()
        .filter_map(|n| index.get(n).copied())
        .collect(),
    };
    // Columnas de texto donde algunas tiendas ponen la medida cuando el título no la trae
    // (p. ej. Neumaticos.es: «P Zero PZ4 LS» en el título y «225/40 R18 92Y» en la descripción).
    let size_text_cols: Vec<usize> = [
        "product_short_description",
        "description",
        "specifications",
        "product_model",
        "model_number",
        "dimensions",
        "keywords",
        "mpn",
        "custom_1",
        "custom_2",
        "custom_3",
        "custom_4",
        "custom_5",
    ]
    .iter()
    .filter_map(|n| index.get(n).copied())
    .collect();
    let pneu = |name: &str| index.get(name).copied();
    let (pw, ph, pd, pc, pv, ps, pf, pwet, pn) = (
        pneu("pneu_largeur"),
        pneu("pneu_hauteur"),
        pneu("pneu_diametre"),
        pneu("pneu_charge"),
        pneu("pneu_vitesse"),
        pneu("pneu_saison"),
        pneu("pneu_fueleconomy"),
        pneu("pneu_wetadhesion"),
        pneu("pneu_noisedb"),
    );

    let mut offers = Vec::new();
    for record in csv.records() {
        let record = record?;
        let get = |i: Option<usize>| {
            i.and_then(|i| record.get(i))
                .map(str::trim)
                .filter(|s| !s.is_empty())
        };
        let (Some(product_id), Some(title), Some(price), Some(url)) = (
            get(Some(id)),
            get(Some(title)),
            get(Some(price)).and_then(parse_price),
            get(Some(url)),
        ) else {
            continue;
        };
        if !is_affiliate_url(url) || links_to_image(url) || !(0.01..100_000.0).contains(&price) {
            continue;
        }
        let category = match network {
            // Awin: varias columnas posibles; vale la primera que venga rellena en la fila.
            Network::Awin => category_cols
                .iter()
                .find_map(|&i| get(Some(i)))
                .unwrap_or("")
                .to_string(),
            // Effinity: niveles de categoría, del más general al más concreto.
            Network::Effinity => category_cols
                .iter()
                .filter_map(|&i| get(Some(i)))
                .collect::<Vec<_>>()
                .join(" > "),
        };

        let tyre = match (get(pw), get(ph), get(pd)) {
            // Llevan medida, pero no son neumáticos de coche ni de moto.
            _ if excluded_from_tyres(title) => None,
            (Some(w), Some(h), Some(d)) => Some(TyreSpec {
                width: w.parse().unwrap_or(0),
                profile: h.parse().unwrap_or(0),
                rim: d.trim_start_matches(['R', 'r']).parse().unwrap_or(0),
                load_index: get(pc).and_then(|s| s.parse().ok()),
                speed_rating: get(pv).and_then(single_letter),
                season: get(ps).and_then(parse_season),
                fuel_class: get(pf).and_then(single_letter),
                wet_class: get(pwet).and_then(single_letter),
                noise_db: get(pn).and_then(|s| s.trim_end_matches("dB").trim().parse().ok()),
            }),
            _ if is_tyre_category(&category) || title.to_lowercase().starts_with("neum") => {
                parse_tyre_title(title)
                    .or_else(|| {
                        size_text_cols
                            .iter()
                            .find_map(|&i| get(Some(i)).and_then(parse_tyre_title))
                    })
                    .map(|mut t| {
                        // La categoría de la tienda suele decir la temporada aunque el título no.
                        t.season = t
                            .season
                            .or_else(|| parse_season(title))
                            .or_else(|| parse_season(&category));
                        t
                    })
            }
            _ => None,
        }
        .map(|mut t: TyreSpec| {
            // Hay fichas con la medida en columnas y los índices solo en el título.
            if t.load_index.is_none() || t.speed_rating.is_none() {
                if let Some(titulo) = parse_tyre_title(title)
                    .filter(|x| x.size_key() == t.size_key())
                    .filter(|x| t.load_index.is_none() || t.load_index == x.load_index)
                {
                    t.load_index = titulo.load_index.or(t.load_index);
                    t.speed_rating = t.speed_rating.or(titulo.speed_rating);
                }
            }
            t
        })
        .filter(TyreSpec::plausible);
        if tyre.is_some() && price < PRECIO_MINIMO_NEUMATICO_EUR {
            continue;
        }

        offers.push(Offer {
            merchant: merchant.to_string(),
            product_id: product_id.to_string(),
            ean: get(ean).map(normalize_ean).filter(|e| e.len() >= 8),
            title: title.to_string(),
            brand: get(brand).map(str::to_string),
            category,
            price_eur: price,
            shipping_eur: get(shipping).and_then(parse_price),
            url: url.to_string(),
            image: get(image)
                .filter(|u| u.starts_with("https://"))
                .map(str::to_string),
            tyre,
        });
    }
    Ok(offers)
}

fn parse_price(s: &str) -> Option<f64> {
    let cleaned: String = s
        .trim()
        .trim_end_matches("EUR")
        .trim_end_matches('€')
        .trim()
        .replace(',', ".");
    cleaned.parse::<f64>().ok().filter(|p| p.is_finite())
}

fn single_letter(s: &str) -> Option<char> {
    let mut chars = s.chars().filter(|c| c.is_ascii_alphabetic());
    let c = chars.next()?.to_ascii_uppercase();
    chars.next().is_none().then_some(c)
}

fn parse_season(s: &str) -> Option<Season> {
    let s = s.to_lowercase();
    if ["all", "estaci", "todo", "4season", "4 season"]
        .iter()
        .any(|k| s.contains(k))
    {
        Some(Season::TodoElAno)
    } else if s.contains("invier") || s.contains("winter") || s.contains("hiver") {
        Some(Season::Invierno)
    } else if s.contains("veran") || s.contains("summer") || s.contains("été") {
        Some(Season::Verano)
    } else {
        None
    }
}

fn is_tyre_category(category: &str) -> bool {
    let c = category.to_lowercase();
    ["neumátic", "neumatic", "tyre", "tire", "pneu"]
        .iter()
        .any(|w| c.contains(w))
}

/// Solo se publican enlaces de seguimiento de las redes de afiliación (Awin y Effinity), en HTTPS.
/// Así un catálogo no puede colar en la web un enlace a otro sitio.
pub fn is_affiliate_url(url: &str) -> bool {
    let Some(rest) = url.strip_prefix("https://") else {
        return false;
    };
    let host = rest
        .split(['/', '?', '#'])
        .next()
        .unwrap_or("")
        .to_ascii_lowercase();
    matches!(
        host.as_str(),
        "www.awin1.com" | "awin1.com" | "track.effiliation.com"
    )
}

/// ¿El enlace de seguimiento acaba en una imagen en vez de en la ficha del producto?
fn links_to_image(url: &str) -> bool {
    // Effinity lleva el destino codificado en el parámetro «url».
    let target = url
        .split(['?', '&'])
        .find_map(|p| p.strip_prefix("url="))
        .unwrap_or(url)
        .to_ascii_lowercase()
        .replace("%3f", "?")
        .replace("%23", "#");
    let path = target.split(['?', '#']).next().unwrap_or("");
    [".jpg", ".jpeg", ".png", ".webp", ".gif"]
        .iter()
        .any(|ext| path.ends_with(ext))
}

/// Productos con medida de neumático que no van en un coche o una moto: cadenas y fundas de
/// nieve, kits de rueda de repuesto (rueda completa de emergencia) y neumáticos de remolque.
fn excluded_from_tyres(title: &str) -> bool {
    let t = title.to_lowercase();
    [
        "cadena",
        "funda de nieve",
        "fundas de nieve",
        "rueda de repuesto",
        "remolque",
    ]
    .iter()
    .any(|w| t.contains(w))
}

/// Para tiendas que solo venden neumáticos: deduce la medida del título aunque la categoría no lo diga.
pub fn infer_tyres_from_titles(offers: &mut [Offer], merchant: &str) -> usize {
    let mut found = 0;
    for o in offers.iter_mut().filter(|o| {
        o.merchant == merchant
            && o.tyre.is_none()
            && o.price_eur >= PRECIO_MINIMO_NEUMATICO_EUR
            && !excluded_from_tyres(&o.title)
    }) {
        if let Some(mut t) = parse_tyre_title(&o.title) {
            t.season = t.season.or_else(|| parse_season(&o.category));
            o.tyre = Some(t);
            found += 1;
        }
    }
    found
}

fn normalize_ean(s: &str) -> String {
    s.chars()
        .filter(char::is_ascii_digit)
        .collect::<String>()
        .trim_start_matches('0')
        .to_string()
}

/// Extrae la medida de títulos como `Hankook Ventus 205/55 R16 91V` o `205/55ZR17 94W`.
pub fn parse_tyre_title(title: &str) -> Option<TyreSpec> {
    let b = title.as_bytes();
    let digits = |from: usize| b[from..].iter().take_while(|c| c.is_ascii_digit()).count();
    for start in 0..b.len() {
        if start > 0 && b[start - 1].is_ascii_digit() {
            continue;
        }
        if digits(start) != 3 {
            continue;
        }
        let mut i = start + 3;
        if b.get(i) != Some(&b'/') {
            continue;
        }
        i += 1;
        let pl = digits(i);
        if pl != 2 {
            continue;
        }
        let profile = &title[i..i + 2];
        i += 2;
        while matches!(b.get(i), Some(b' ')) {
            i += 1;
        }
        if matches!(b.get(i), Some(b'Z' | b'z')) {
            i += 1;
        }
        if !matches!(b.get(i), Some(b'R' | b'r')) {
            continue;
        }
        i += 1;
        while matches!(b.get(i), Some(b' ')) {
            i += 1;
        }
        let rl = digits(i);
        if rl != 2 {
            continue;
        }
        let rim = &title[i..i + 2];
        i += 2;
        let (load_index, speed_rating) = leer_indices(&title[i..]);
        let spec = TyreSpec {
            width: title[start..start + 3].parse().ok()?,
            profile: profile.parse().ok()?,
            rim: rim.parse().ok()?,
            load_index,
            speed_rating,
            season: parse_season(title),
            fuel_class: None,
            wet_class: None,
            noise_db: None,
        };
        return spec.plausible().then_some(spec);
    }
    None
}

/// Índice de carga y código de velocidad de lo que sigue a la llanta en un título:
/// «91V», «91 V», «94 (y) XL», «c 115/113 R» (furgoneta: vale el primero, rueda simple).
fn leer_indices(resto: &str) -> (Option<u16>, Option<char>) {
    let mut t = resto.trim_start();
    // La «C» de comercial va pegada a la llanta o suelta: «R16c 115/113», «R14 C 102/100».
    if let Some(sin_c) = t.strip_prefix(['c', 'C']) {
        if sin_c.starts_with(' ') {
            t = sin_c.trim_start();
        }
    }
    let cifras = |s: &str| s.bytes().take_while(u8::is_ascii_digit).count();
    let n = cifras(t);
    if !(2..=3).contains(&n) {
        return (None, None);
    }
    let carga = t[..n].parse().ok();
    t = &t[n..];
    if let Some(doble) = t.strip_prefix('/') {
        let m = cifras(doble);
        if m >= 2 {
            t = &doble[m..];
        }
    }
    // Pegada al número vale tal cual; separada, tiene que ser una letra suelta («95 XL» no lo es).
    let pegada = t.bytes().next().is_some_and(|c| c.is_ascii_alphabetic());
    let t = t.trim_start().trim_start_matches('(');
    let mut letras = t.chars();
    let velocidad = letras
        .next()
        .filter(char::is_ascii_alphabetic)
        .filter(|_| pegada || !letras.next().is_some_and(|c| c.is_ascii_alphanumeric()))
        .map(|c| c.to_ascii_uppercase());
    (carga, velocidad)
}

/// Oferta de neumático dentro del índice por medida.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct TyreOffer {
    pub merchant: String,
    pub title: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub brand: Option<String>,
    pub price_eur: f64,
    pub url: String,
    #[serde(flatten)]
    pub spec: TyreSpec,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct TyreSize {
    pub label: String,
    /// Número total de ofertas de esta medida antes de recortar a las `top` más baratas.
    pub offer_count: usize,
    pub min_price_eur: f64,
    /// Entre qué precios está la mitad central de las ofertas: el mínimo suele ser de una marca
    /// muy económica y no dice lo que cuesta un neumático normal. Vacío con pocas ofertas.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub p25_eur: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub p75_eur: Option<f64>,
    pub merchants: BTreeSet<String>,
    pub offers: Vec<TyreOffer>,
}

/// Con menos ofertas de una medida, los percentiles no dicen lo que es habitual.
const MIN_OFERTAS_RANGO: usize = 8;

/// Neumáticos por medida (`205-55-16` → ofertas más baratas).
pub type TyreIndex = BTreeMap<String, TyreSize>;

/// Agrupa los neumáticos por medida. `excluded_merchants` deja fuera tiendas cuyos
/// neumáticos no generan comisión (AUTODOC no paga comisión por neumáticos).
pub fn build_tyre_index(
    offers: &[Offer],
    top: usize,
    excluded_merchants: &BTreeSet<String>,
) -> TyreIndex {
    let mut by_size: BTreeMap<String, Vec<&Offer>> = BTreeMap::new();
    for offer in offers {
        if excluded_merchants.contains(&offer.merchant) {
            continue;
        }
        if let Some(spec) = &offer.tyre {
            by_size.entry(spec.size_key()).or_default().push(offer);
        }
    }
    by_size
        .into_iter()
        .map(|(key, mut list)| {
            list.sort_by(|a, b| {
                a.price_eur
                    .total_cmp(&b.price_eur)
                    .then_with(|| a.title.cmp(&b.title))
            });
            let spec = list[0].tyre.as_ref().expect("solo hay ofertas con medida");
            let elegidas = elegir_variadas(&list, top);
            let precios: Vec<f64> = list.iter().map(|o| o.price_eur).collect();
            let habitual = |p| (precios.len() >= MIN_OFERTAS_RANGO).then(|| percentil(&precios, p));
            let size = TyreSize {
                label: spec.size_label(),
                offer_count: list.len(),
                min_price_eur: list[0].price_eur,
                p25_eur: habitual(0.25),
                p75_eur: habitual(0.75),
                merchants: list.iter().map(|o| o.merchant.clone()).collect(),
                offers: elegidas
                    .into_iter()
                    .map(|o| TyreOffer {
                        merchant: o.merchant.clone(),
                        title: titulo_legible(&o.title, o.brand.as_deref()),
                        brand: o.brand.clone(),
                        price_eur: o.price_eur,
                        url: o.url.clone(),
                        spec: o.tyre.clone().expect("filtrado arriba"),
                    })
                    .collect(),
            };
            (key, size)
        })
        .collect()
}

/// Velocidad máxima (km/h) de un código de velocidad. `H` va entre `U` y `V`, así que no
/// se pueden comparar las letras por orden alfabético.
fn velocidad_kmh(codigo: char) -> Option<u16> {
    Some(match codigo.to_ascii_uppercase() {
        'J' => 100,
        'K' => 110,
        'L' => 120,
        'M' => 130,
        'N' => 140,
        'P' => 150,
        'Q' => 160,
        'R' => 170,
        'S' => 180,
        'T' => 190,
        'U' => 200,
        'H' => 210,
        'V' => 240,
        'W' => 270,
        'Y' => 300,
        _ => return None,
    })
}

/// Elige hasta `top` ofertas (ya ordenadas por precio), por este orden:
///
/// 1. la más barata de cada tienda, para que una tienda no tape a las demás;
/// 2. las que ninguna oferta más barata de su tienda iguala en índice de carga y velocidad.
///    Así, exija lo que exija la ficha técnica, está la más barata que cumple de cada tienda;
/// 3. el resto, por precio.
///
/// El resultado vuelve a quedar ordenado por precio.
fn elegir_variadas<'a>(ordenadas: &[&'a Offer], top: usize) -> Vec<&'a Offer> {
    let mut tiendas = BTreeSet::new();
    let mut elegidas: BTreeSet<usize> = BTreeSet::new();
    for (i, o) in ordenadas.iter().enumerate() {
        if elegidas.len() < top && tiendas.insert(o.merchant.as_str()) {
            elegidas.insert(i);
        }
    }
    let indices = |o: &Offer| {
        let t = o.tyre.as_ref()?;
        Some((t.load_index?, velocidad_kmh(t.speed_rating?)?))
    };
    let mut vistas: BTreeMap<&str, Vec<(u16, u16)>> = BTreeMap::new();
    for (i, o) in ordenadas.iter().enumerate() {
        let Some((carga, velocidad)) = indices(o) else {
            continue;
        };
        let previas = vistas.entry(o.merchant.as_str()).or_default();
        if previas.iter().any(|&(c, v)| c >= carga && v >= velocidad) {
            continue;
        }
        previas.push((carga, velocidad));
        if elegidas.len() < top {
            elegidas.insert(i);
        }
    }
    for i in 0..ordenadas.len() {
        if elegidas.len() >= top {
            break;
        }
        elegidas.insert(i);
    }
    elegidas.into_iter().map(|i| ordenadas[i]).collect()
}

/// Palabras de tipo de producto que algunos catálogos ponen en el título y no
/// ayudan a elegir («Neumático - Coche - AERIX FS01 - Aplus - 205-55-16-91-V»).
const PALABRAS_GENERICAS: &[&str] = &[
    "neumático",
    "neumatico",
    "neumáticos",
    "neumaticos",
    "coche",
    "turismo",
    "4x4",
    "suv",
    "furgoneta",
    "camioneta",
    "todoterreno",
    "moto",
];

fn es_medida(parte: &str) -> bool {
    let digitos = parte.chars().filter(|c| c.is_ascii_digit()).count();
    digitos >= 5 && parte.chars().any(|c| matches!(c, '-' | '/'))
}

/// Título corto para mostrar: «Aplus AERIX FS01» en vez del título largo del
/// catálogo. Quita el tipo de producto y la medida (ya se muestran aparte) y pone
/// la marca delante si el título no la lleva.
pub fn titulo_legible(titulo: &str, marca: Option<&str>) -> String {
    let marca = marca.map(str::trim).filter(|m| !m.is_empty());
    let partes: Vec<&str> = titulo
        .split(" - ")
        .map(str::trim)
        .filter(|p| !p.is_empty())
        .collect();
    let mut texto = if partes.len() >= 3 {
        partes
            .iter()
            .filter(|p| !PALABRAS_GENERICAS.contains(&p.to_lowercase().as_str()))
            .filter(|p| !es_medida(p))
            .filter(|p| marca.is_none_or(|m| !p.eq_ignore_ascii_case(m)))
            .copied()
            .collect::<Vec<_>>()
            .join(" ")
    } else {
        // «Neumático Headway HH301…»: la palabra sobra dentro de una lista de neumáticos.
        let limpio = titulo.trim();
        match limpio.split_once(' ') {
            Some((primera, resto))
                if PALABRAS_GENERICAS.contains(&primera.to_lowercase().as_str()) =>
            {
                resto.trim().to_string()
            }
            _ => limpio.to_string(),
        }
    };
    texto = texto.split_whitespace().collect::<Vec<_>>().join(" ");
    if texto.is_empty() {
        return titulo.trim().to_string();
    }
    match marca {
        Some(m) if !texto.to_lowercase().contains(&m.to_lowercase()) => format!("{m} {texto}"),
        _ => texto,
    }
}

/// Lo que cuesta una familia de recambio en una tienda: la mitad central de los precios.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct PartPrices {
    /// Referencias distintas con precio.
    pub count: usize,
    /// Una de cada cuatro cuesta menos que esto.
    pub p25_eur: f64,
    /// La mitad cuesta menos y la mitad, más.
    pub median_eur: f64,
    /// Una de cada cuatro cuesta más que esto.
    pub p75_eur: f64,
}

/// Precios por familia de recambio («Alternador», «Kit de embrague»…) de una tienda, con el
/// último nivel de su categoría como nombre. Las familias con menos de `min_offers`
/// referencias no se publican: con pocas, la mediana no dice nada.
pub fn build_part_prices(
    offers: &[Offer],
    merchant: &str,
    min_offers: usize,
) -> BTreeMap<String, PartPrices> {
    let mut familias: BTreeMap<&str, Vec<f64>> = BTreeMap::new();
    for o in offers
        .iter()
        .filter(|o| o.merchant == merchant && o.tyre.is_none())
    {
        let familia = o.category.rsplit('>').next().unwrap_or("").trim();
        if !familia.is_empty() {
            familias.entry(familia).or_default().push(o.price_eur);
        }
    }
    familias
        .into_iter()
        .filter(|(_, precios)| precios.len() >= min_offers.max(1))
        .map(|(familia, mut precios)| {
            precios.sort_by(f64::total_cmp);
            let resumen = PartPrices {
                count: precios.len(),
                p25_eur: percentil(&precios, 0.25),
                median_eur: percentil(&precios, 0.50),
                p75_eur: percentil(&precios, 0.75),
            };
            (familia.to_string(), resumen)
        })
        .collect()
}

/// Percentil con interpolación lineal de una lista ya ordenada y no vacía, al céntimo.
fn percentil(ordenados: &[f64], p: f64) -> f64 {
    let pos = p * (ordenados.len() - 1) as f64;
    let (abajo, arriba) = (pos.floor() as usize, pos.ceil() as usize);
    let valor = ordenados[abajo] + (ordenados[arriba] - ordenados[abajo]) * (pos - pos.floor());
    (valor * 100.0).round() / 100.0
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct MatchedOffer {
    pub merchant: String,
    pub price_eur: f64,
    pub url: String,
}

/// Mismo producto (mismo EAN) a la venta en varias tiendas.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct EanMatch {
    pub ean: String,
    pub title: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub brand: Option<String>,
    pub category: String,
    /// Diferencia entre la tienda más cara y la más barata, en euros.
    pub spread_eur: f64,
    pub offers: Vec<MatchedOffer>,
}

/// Recambios (no neumáticos) con el mismo EAN en al menos dos tiendas, ordenados por
/// la diferencia de precio de mayor a menor.
pub fn build_ean_matches(offers: &[Offer], limit: usize) -> Vec<EanMatch> {
    let mut by_ean: BTreeMap<&str, Vec<&Offer>> = BTreeMap::new();
    for offer in offers.iter().filter(|o| o.tyre.is_none()) {
        if let Some(ean) = &offer.ean {
            by_ean.entry(ean).or_default().push(offer);
        }
    }
    let mut matches: Vec<EanMatch> = by_ean
        .into_iter()
        .filter_map(|(ean, list)| {
            // La oferta más barata de cada tienda.
            let mut best: BTreeMap<&str, &Offer> = BTreeMap::new();
            for o in list {
                best.entry(&o.merchant)
                    .and_modify(|cur| {
                        if o.price_eur < cur.price_eur {
                            *cur = o
                        }
                    })
                    .or_insert(o);
            }
            if best.len() < 2 {
                return None;
            }
            let mut offers: Vec<&Offer> = best.into_values().collect();
            offers.sort_by(|a, b| a.price_eur.total_cmp(&b.price_eur));
            let first = offers[0];
            let spread = offers[offers.len() - 1].price_eur - first.price_eur;
            Some(EanMatch {
                ean: ean.to_string(),
                title: first.title.clone(),
                brand: first.brand.clone(),
                category: first.category.clone(),
                spread_eur: (spread * 100.0).round() / 100.0,
                offers: offers
                    .iter()
                    .map(|o| MatchedOffer {
                        merchant: o.merchant.clone(),
                        price_eur: o.price_eur,
                        url: o.url.clone(),
                    })
                    .collect(),
            })
        })
        .collect();
    matches.sort_by(|a, b| {
        b.spread_eur
            .total_cmp(&a.spread_eur)
            .then_with(|| a.ean.cmp(&b.ean))
    });
    matches.truncate(limit);
    matches
}

/// Precio medio de España, el de partida de las calculadoras.
#[derive(Debug, Serialize, PartialEq)]
pub struct MediasCarburante {
    /// Día de los datos, en AAAA-MM-DD.
    pub fecha: String,
    pub medias: BTreeMap<&'static str, f64>,
}

/// Columnas del boletín que se usan: clave de la web y texto de su cabecera.
const CARBURANTES: [(&str, &str); 2] = [
    ("gasolina95", "Euro-super 95"),
    ("diesel", "Automotive gas oil"),
];

/// Lee la hoja «precios con impuestos» del Weekly Oil Bulletin de la Comisión Europea: la fecha en
/// A2, una fila por país y los precios en euros por 1.000 litros. Si el formato cambia, da error y
/// no se toca el precio publicado.
pub fn medias_carburante(filas: &[Vec<calamine::Data>]) -> Result<MediasCarburante, String> {
    use calamine::DataType;
    let [cabecera, unidades, paises @ ..] = filas else {
        return Err("la hoja no tiene filas".to_string());
    };
    // Según la semana, la fecha viene como fecha de Excel o como texto («2026-12-21»).
    let fecha = unidades
        .first()
        .and_then(|c| match c.get_string() {
            Some(t) => fecha_iso(t.trim()),
            None => c
                .get_datetime()
                .map(|d| d.as_f64())
                .or_else(|| c.get_float())
                .filter(|d| (44_000.0..80_000.0).contains(d))
                .map(|d| fecha_de_excel(d as i64)),
        })
        .ok_or_else(|| {
            let ver = |f: &[calamine::Data]| format!("{:?}", &f[..f.len().min(3)]);
            format!("no hay fecha en A2: {} / {}", ver(cabecera), ver(unidades))
        })?;
    let espana = paises
        .iter()
        .find(|f| {
            f.first()
                .and_then(|c| c.get_string())
                .is_some_and(|t| t.trim() == "Spain")
        })
        .ok_or("falta la fila de España")?;
    let mut medias = BTreeMap::new();
    for (clave, titulo) in CARBURANTES {
        let columna = cabecera
            .iter()
            .position(|c| c.get_string().is_some_and(|t| t.contains(titulo)))
            .ok_or_else(|| format!("falta la columna «{titulo}»"))?;
        let unidad = unidades.get(columna).and_then(|c| c.get_string());
        if !unidad.is_some_and(|u| u.trim().eq_ignore_ascii_case("1000 l")) {
            return Err(format!("unidad inesperada en «{titulo}»: {unidad:?}"));
        }
        let precio = espana
            .get(columna)
            .and_then(|c| c.as_f64())
            .map(|p| p.round() / 1000.0)
            .filter(|p| (0.5..=5.0).contains(p))
            .ok_or_else(|| format!("precio de España no válido en «{titulo}»"))?;
        medias.insert(clave, precio);
    }
    Ok(MediasCarburante { fecha, medias })
}

/// El mismo texto si es AAAA-MM-DD.
fn fecha_iso(texto: &str) -> Option<String> {
    let partes: Vec<&str> = texto.split('-').collect();
    let [anio, mes, dia] = partes.as_slice() else {
        return None;
    };
    let numero = |t: &str, largo: usize| {
        (t.len() == largo && t.bytes().all(|b| b.is_ascii_digit()))
            .then(|| t.parse::<u32>().ok())?
    };
    let valida = (2020..=2100).contains(&numero(anio, 4)?)
        && (1..=12).contains(&numero(mes, 2)?)
        && (1..=31).contains(&numero(dia, 2)?);
    valida.then(|| texto.to_string())
}

/// Número de día de Excel (desde el 30 de diciembre de 1899) a AAAA-MM-DD.
fn fecha_de_excel(serie: i64) -> String {
    // Algoritmo civil_from_days de Howard Hinnant, con el 1 de marzo como inicio de año.
    let z = serie - 25_569 + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z.rem_euclid(146_097);
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let (dia, mes) = (
        doy - (153 * mp + 2) / 5 + 1,
        if mp < 10 { mp + 3 } else { mp - 9 },
    );
    let anio = yoe + era * 400 + i64::from(mes <= 2);
    format!("{anio}-{mes:02}-{dia:02}")
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ejemplo_oferta() -> Offer {
        Offer {
            merchant: "norauto".into(),
            product_id: "1".into(),
            ean: None,
            title: "Neumático".into(),
            brand: None,
            category: "Neumáticos".into(),
            price_eur: 1.0,
            shipping_eur: None,
            url: "https://track.effiliation.com/x".into(),
            image: None,
            tyre: None,
        }
    }

    #[test]
    fn siempre_esta_la_mas_barata_que_cumple_la_ficha() {
        let oferta = |tienda: &str, precio: f64, carga: u16, velocidad: char| {
            let mut o = ejemplo_oferta();
            o.merchant = tienda.into();
            o.title = format!("{tienda} {precio}");
            o.price_eur = precio;
            o.tyre = Some(TyreSpec {
                width: 205,
                profile: 55,
                rim: 16,
                load_index: Some(carga),
                speed_rating: Some(velocidad),
                season: None,
                fuel_class: None,
                wet_class: None,
                noise_db: None,
            });
            o
        };
        // Diez ofertas baratas de índice bajo no deben esconder la primera que llega a 94W.
        let mut ofertas: Vec<Offer> = (0..10)
            .map(|i| oferta("norauto", 30.0 + f64::from(i), 91, 'H'))
            .collect();
        ofertas.push(oferta("norauto", 60.0, 94, 'W'));
        ofertas.push(oferta("norauto", 70.0, 94, 'V'));
        ofertas.push(oferta("neumaticos", 80.0, 91, 'V'));
        let refs: Vec<&Offer> = ofertas.iter().collect();
        let precios: Vec<f64> = elegir_variadas(&refs, 5)
            .iter()
            .map(|o| o.price_eur)
            .collect();
        assert_eq!(precios, vec![30.0, 31.0, 32.0, 60.0, 80.0]);
        // La letra H (210 km/h) está por debajo de V (240), no por encima de T.
        assert!(velocidad_kmh('H') > velocidad_kmh('U') && velocidad_kmh('H') < velocidad_kmh('V'));
        assert_eq!(velocidad_kmh('?'), None);
    }

    #[test]
    fn titulos_legibles() {
        assert_eq!(
            titulo_legible(
                "Neumático - Coche - AERIX FS01 - Aplus - 205-55-16-91-V",
                Some("Aplus")
            ),
            "Aplus AERIX FS01"
        );
        assert_eq!(
            titulo_legible(
                "Neumático - Turismo - HH318 - Headway - 225-45-17-94-Y",
                Some("Headway")
            ),
            "Headway HH318"
        );
        assert_eq!(
            titulo_legible("P Zero PZ4 LS Run Flat", Some("Pirelli")),
            "Pirelli P Zero PZ4 LS Run Flat"
        );
        assert_eq!(
            titulo_legible("Michelin Primacy 4 205/55 R16", Some("Michelin")),
            "Michelin Primacy 4 205/55 R16"
        );
        assert_eq!(titulo_legible("Primacy 4", None), "Primacy 4");
    }

    #[test]
    fn cada_tienda_tiene_hueco_en_las_ofertas() {
        let oferta = |tienda: &str, precio: f64| Offer {
            merchant: tienda.to_string(),
            price_eur: precio,
            ..ejemplo_oferta()
        };
        let lista = [
            oferta("norauto", 30.0),
            oferta("norauto", 31.0),
            oferta("norauto", 32.0),
            oferta("neumaticos", 40.0),
        ];
        let refs: Vec<&Offer> = lista.iter().collect();
        let elegidas = elegir_variadas(&refs, 3);
        let precios: Vec<f64> = elegidas.iter().map(|o| o.price_eur).collect();
        assert_eq!(precios, vec![30.0, 31.0, 40.0]);
    }

    #[test]
    fn rango_habitual_de_una_medida() {
        let indice = |precios: &[f64]| {
            let ofertas: Vec<Offer> = precios
                .iter()
                .map(|&p| Offer {
                    price_eur: p,
                    tyre: parse_tyre_title("Neumático 205/55 R16 91V"),
                    ..ejemplo_oferta()
                })
                .collect();
            let indice = build_tyre_index(&ofertas, 3, &BTreeSet::new());
            indice.into_values().next().expect("una medida")
        };
        let muchas = indice(&[30.0, 90.0, 80.0, 70.0, 60.0, 50.0, 40.0, 100.0, 300.0]);
        assert_eq!(muchas.min_price_eur, 30.0);
        assert_eq!((muchas.p25_eur, muchas.p75_eur), (Some(50.0), Some(90.0)));
        assert_eq!(
            muchas.offers.len(),
            3,
            "cuentan todas, no solo las que salen"
        );

        let pocas = indice(&[30.0, 90.0]);
        assert_eq!((pocas.p25_eur, pocas.p75_eur), (None, None));
        assert!(!serde_json::to_string(&pocas).unwrap().contains("p25_eur"));
    }

    #[test]
    fn precios_por_familia_de_recambio() {
        let pieza = |tienda: &str, categoria: &str, precio: f64| Offer {
            merchant: tienda.into(),
            category: categoria.into(),
            price_eur: precio,
            ..ejemplo_oferta()
        };
        let mut ofertas: Vec<Offer> = [400.0, 100.0, 200.0, 300.0, 150.0]
            .iter()
            .map(|&p| pieza("autodoc", "Recambios > Eléctrica > Alternador", p))
            .collect();
        ofertas.push(pieza("autodoc", "Bocina", 9.0));
        ofertas.push(pieza("norauto", "Alternador", 9999.0));
        let precios = build_part_prices(&ofertas, "autodoc", 5);
        assert_eq!(
            precios.len(),
            1,
            "las familias con pocas referencias no salen"
        );
        assert_eq!(
            precios["Alternador"],
            PartPrices {
                count: 5,
                p25_eur: 150.0,
                median_eur: 200.0,
                p75_eur: 300.0
            }
        );
        assert_eq!(percentil(&[10.0, 20.0], 0.5), 15.0);
        assert_eq!(percentil(&[7.5], 0.75), 7.5);
    }

    #[test]
    fn indices_escritos_de_varias_formas() {
        let leer = |t: &str| {
            let t = parse_tyre_title(t).unwrap();
            (t.load_index, t.speed_rating)
        };
        assert_eq!(
            leer("Neumático Headway Hh301 195/65 R15 91 H"),
            (Some(91), Some('H'))
        );
        assert_eq!(
            leer("Eagle F1 255/30 Zr21 93 (y) Xl"),
            (Some(93), Some('Y'))
        );
        assert_eq!(
            leer("Roadian Ct8 235/65 R16c 115/113 R"),
            (Some(115), Some('R'))
        );
        assert_eq!(
            leer("Cargo 2 185/75 R14 C 102/100 R"),
            (Some(102), Some('R'))
        );
        assert_eq!(leer("Aplus A609 215/45 R16 90 W Xl"), (Some(90), Some('W')));
        assert_eq!(leer("Sin código 215/45 R16 95 XL"), (Some(95), None));
        assert_eq!(leer("Solo medida 215/45 R16"), (None, None));
        assert_eq!(
            titulo_legible("Neumático Headway Hh301 195/65 R15 91 H", Some("Headway")),
            "Headway Hh301 195/65 R15 91 H"
        );
    }

    #[test]
    fn titulo_con_medida_completa() {
        let t = parse_tyre_title("Neumático Michelin Primacy 4 205/55 R16 91V").unwrap();
        assert_eq!((t.width, t.profile, t.rim), (205, 55, 16));
        assert_eq!(t.load_index, Some(91));
        assert_eq!(t.speed_rating, Some('V'));
    }

    #[test]
    fn titulo_zr_sin_espacios() {
        let t = parse_tyre_title("Pirelli P Zero 225/40ZR18 92Y XL").unwrap();
        assert_eq!(t.size_key(), "225-40-18");
        assert_eq!(t.speed_rating, Some('Y'));
    }

    #[test]
    fn medida_en_la_descripcion_si_el_titulo_no_la_trae() {
        let csv = "aw_product_id,product_name,search_price,aw_deep_link,category_name,brand_name,description\n\
            1,Winter SottoZero 3,120.50,https://www.awin1.com/pclick.php?p=1,tyres,Pirelli,Neumático 225/40 R18 92V XL invierno\n\
            2,P Zero PZ4,150,https://www.awin1.com/pclick.php?p=2,tyres,Pirelli,Sin medida en el texto\n\
            3,Llanta 7x17,90,https://www.awin1.com/pclick.php?p=3,Wheels,OZ,Para 225/45 R17\n";
        let offers = read_feed(Network::Awin, "neumaticos", csv.as_bytes()).unwrap();
        let t = offers[0]
            .tyre
            .as_ref()
            .expect("medida desde la descripción");
        assert_eq!(
            (t.width, t.profile, t.rim, t.load_index),
            (225, 40, 18, Some(92))
        );
        assert_eq!(t.season, Some(Season::Invierno));
        assert!(offers[1].tyre.is_none());
        assert!(offers[2].tyre.is_none(), "las llantas no son neumáticos");
    }

    #[test]
    fn solo_enlaces_de_redes_de_afiliacion() {
        assert!(is_affiliate_url(
            "https://www.awin1.com/pclick.php?p=1&a=2&m=3"
        ));
        assert!(is_affiliate_url(
            "https://track.effiliation.com/servlet/effi.redir?id_compteur=1&url=x"
        ));
        assert!(!is_affiliate_url("http://www.awin1.com/pclick.php"));
        assert!(!is_affiliate_url("https://www.awin1.com.evil.example/x"));
        assert!(!is_affiliate_url(
            "https://example.com/?u=https://www.awin1.com"
        ));
    }

    const CABECERA_EFFINITY: &str =
        "id;title;price;link;category;pneu_largeur;pneu_hauteur;pneu_diametre\n";
    const ENLACE_EFFINITY: &str =
        "https://track.effiliation.com/servlet/effi.redir?id_compteur=1&url=https%3A%2F%2F";

    #[test]
    fn descarta_enlaces_a_imagenes_y_neumaticos_con_precio_imposible() {
        let csv = format!(
            "{CABECERA_EFFINITY}\
             1;Neumático 4 Seasons 235/55 R17;80;{ENLACE_EFFINITY}s1.medias-norauto.es%2Ffoto-1.jpg;Neumáticos;235;55;17\n\
             2;Neumático Barato 235/55 R17;2,18;{ENLACE_EFFINITY}www.norauto.es%2Fp%2F2.html;Neumáticos;235;55;17\n\
             3;Neumático Bueno 235/55 R17;80;{ENLACE_EFFINITY}www.norauto.es%2Fp%2F3.html;Neumáticos;235;55;17\n\
             4;Tapón de válvula;2,18;{ENLACE_EFFINITY}www.norauto.es%2Fp%2F4.html;Accesorios;;;\n"
        );
        let offers = read_feed(Network::Effinity, "norauto", csv.as_bytes()).unwrap();
        let ids: Vec<&str> = offers.iter().map(|o| o.product_id.as_str()).collect();
        assert_eq!(ids, ["3", "4"], "las piezas baratas se conservan");
    }

    #[test]
    fn enlaces_a_imagenes() {
        assert!(links_to_image(&format!(
            "{ENLACE_EFFINITY}x.es%2Fa.JPG%3Fw%3D9"
        )));
        assert!(!links_to_image(&format!(
            "{ENLACE_EFFINITY}x.es%2Fa-jpg-1.html"
        )));
        assert!(!links_to_image(
            "https://www.awin1.com/pclick.php?p=1&a=2&m=3"
        ));
    }

    #[test]
    fn cadenas_y_ruedas_de_repuesto_no_son_neumaticos() {
        let csv = format!(
            "{CABECERA_EFFINITY}\
             1;Cadenas De Nieve Metálicas 9mm T65;24,99;{ENLACE_EFFINITY}www.norauto.es%2Fp%2F1.html;Neumáticos;185;70;14\n\
             2;Neumático Nieve 185/70 R14;50;{ENLACE_EFFINITY}www.norauto.es%2Fp%2F2.html;Neumáticos;185;70;14\n"
        );
        let offers = read_feed(Network::Effinity, "norauto", csv.as_bytes()).unwrap();
        assert!(offers[0].tyre.is_none());
        assert!(excluded_from_tyres(
            "2 Cadenas Textiles Para Nieve Norauto Wintertex 3d Grip N3"
        ));
        assert!(excluded_from_tyres(
            "Kit Rueda De Repuesto Galleta Acero 125/70 R18 - Eurasteel M7"
        ));
        assert!(excluded_from_tyres("Neumático De Remolque 155/70r13"));
        assert!(!excluded_from_tyres(
            "Neumático Trazano Z-107 155/65 R14 75 T"
        ));
        assert!(!excluded_from_tyres(
            "Neumático Moto Pirelli Diablo 180/55 R17"
        ));
        assert!(offers[1].tyre.is_some());
    }

    #[test]
    fn categorias_de_neumaticos_en_varios_idiomas() {
        assert!(is_tyre_category("Car Tyres > Summer"));
        assert!(is_tyre_category("Neumáticos turismo"));
        assert!(!is_tyre_category("Escobillas"));
    }

    #[test]
    fn titulo_sin_medida() {
        assert!(parse_tyre_title("Kit de distribución Gates K015603XS").is_none());
        assert!(parse_tyre_title("Escobilla 1234/56 R12").is_none());
    }

    #[test]
    fn precio_con_coma_y_moneda() {
        assert_eq!(parse_price("93,50 EUR"), Some(93.5));
        assert_eq!(parse_price("abc"), None);
    }

    #[test]
    fn temporadas() {
        assert_eq!(parse_season("All Seasons"), Some(Season::TodoElAno));
        assert_eq!(
            parse_season("Neumáticos 4 estaciones"),
            Some(Season::TodoElAno)
        );
        assert_eq!(
            parse_season("Nexen N blue 4Season 205/60 R16 92H"),
            Some(Season::TodoElAno)
        );
        assert_eq!(
            parse_season("Michelin CrossClimate 4 Seasons"),
            Some(Season::TodoElAno)
        );
        assert_eq!(parse_season("Invierno"), Some(Season::Invierno));
        assert_eq!(parse_season("Verano"), Some(Season::Verano));
    }

    #[test]
    fn ean_sin_ceros_iniciales() {
        assert_eq!(normalize_ean("05414465195143"), "5414465195143");
    }
}

/// Programas de Awin aprobados para la cuenta, a partir de la respuesta de
/// `GET /publishers/{id}/programmes?relationship=joined` de la API de Awin.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ProgramasAwin {
    pub generated_at_unix: u64,
    /// Números de anunciante (awinmid) aprobados, ordenados.
    pub aprobados: Vec<u64>,
    /// Nombre de cada programa, para revisar el archivo a simple vista.
    pub nombres: BTreeMap<u64, String>,
}

/// Lee la respuesta de la API. Falla si no es una lista de programas: así un error
/// de la API (token caducado, límite de peticiones) no borra la lista anterior.
pub fn programas_awin(json: &str, generated_at_unix: u64) -> Result<ProgramasAwin, FeedError> {
    #[derive(Deserialize)]
    struct Programa {
        id: u64,
        #[serde(default)]
        name: String,
    }
    let lista: Vec<Programa> = serde_json::from_str(json).map_err(|e| {
        FeedError::Format(format!(
            "la API de Awin no devolvió una lista de programas: {e}"
        ))
    })?;
    let nombres: BTreeMap<u64, String> = lista.into_iter().map(|p| (p.id, p.name)).collect();
    Ok(ProgramasAwin {
        generated_at_unix,
        aprobados: nombres.keys().copied().collect(),
        nombres,
    })
}

#[cfg(test)]
mod tests_programas {
    use super::*;

    #[test]
    fn lista_de_programas_aprobados() {
        let json = r#"[{"id":96499,"name":"Ottocast","primaryRegion":{"countryCode":"ES"}},{"id":11552,"name":"Neumaticos ES"}]"#;
        let p = programas_awin(json, 1).unwrap();
        assert_eq!(p.aprobados, vec![11552, 96499]);
        assert_eq!(p.nombres[&96499], "Ottocast");
    }

    #[test]
    fn un_error_de_la_api_no_se_toma_como_lista_vacia() {
        assert!(programas_awin(r#"{"error":"unauthorized"}"#, 1).is_err());
    }

    #[test]
    fn precio_de_espana_en_el_boletin_europeo() {
        use calamine::Data;
        let t = |x: &str| Data::String(x.to_string());
        let mut filas = vec![
            vec![
                t("in EUR"),
                t("Euro-super 95 (I)"),
                t("Gas oil automobile Automotive gas oil Dieselkraftstoff (I)"),
            ],
            vec![Data::Float(46377.0), t("1000 l"), t("1000 L")],
            vec![t("Austria"), Data::Float(1600.0), Data::Float(1700.0)],
            vec![t("Spain"), Data::Float(1427.89), Data::Float(1601.4)],
        ];
        let m = medias_carburante(&filas).unwrap();
        assert_eq!(m.fecha, "2026-12-21");
        assert_eq!((m.medias["gasolina95"], m.medias["diesel"]), (1.428, 1.601));
        filas[1][0] = t("2026-12-21");
        assert_eq!(medias_carburante(&filas).unwrap(), m, "fecha como texto");
        filas[1][0] = t("21/12/2026");
        assert!(medias_carburante(&filas).is_err(), "otra forma de fecha");
        filas[1][0] = Data::Float(46377.0);
        filas[1][2] = t("t");
        assert!(medias_carburante(&filas).is_err(), "otra unidad");
        filas.truncate(3);
        assert!(medias_carburante(&filas).is_err(), "sin España");
        assert_eq!(fecha_de_excel(46_081), "2026-02-28");
        assert_eq!(fecha_de_excel(46_082), "2026-03-01");
        assert_eq!(fecha_de_excel(46_812), "2028-02-29");
    }
}
