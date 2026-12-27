//! Binario `autocalc-feeds`: convierte los feeds descargados en los índices JSON de la web.
//!
//! ```text
//! autocalc-feeds \
//!   --effinity norauto=feeds/norauto.csv \
//!   --awin neumaticos=feeds/neumaticos.csv.gz \
//!   --awin autodoc=feeds/autodoc.csv.gz \
//!   --sin-neumaticos autodoc \
//!   --min-ofertas norauto=10000 \
//!   --salida ../data/feeds
//! ```
//!
//! Escribe `neumaticos.json` (resumen por medida), `neumaticos/<medida>.json` (ofertas) y `recambios-ean.json` (mismo EAN en
//! varias tiendas). Si una tienda trae menos ofertas que su mínimo, termina con error y
//! no escribe nada: así un feed vacío o roto nunca borra los datos publicados.

use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;
use std::process::ExitCode;
use std::time::{SystemTime, UNIX_EPOCH};

use autocalc_feeds::{
    build_ean_matches, build_part_prices, build_tyre_index, infer_tyres_from_titles, open_feed,
    read_feed, Network, Offer,
};
use serde::Serialize;

struct Args {
    feeds: Vec<(Network, String, PathBuf)>,
    no_tyres: BTreeSet<String>,
    tyre_shops: BTreeSet<String>,
    min_offers: BTreeMap<String, usize>,
    out_dir: PathBuf,
    top: usize,
    ean_limit: usize,
    /// Tienda de la que se publican los precios por familia de recambio.
    part_prices: Option<String>,
}

fn usage() -> &'static str {
    "uso: autocalc-feeds (--awin TIENDA=FICHERO | --effinity TIENDA=FICHERO)... --salida DIR \
     [--sin-neumaticos TIENDA]... [--tienda-neumaticos TIENDA]... [--min-ofertas TIENDA=N]... [--precios-recambios TIENDA] [--top N] [--max-ean N]"
}

fn parse_args() -> Result<Args, String> {
    let mut args = Args {
        feeds: Vec::new(),
        no_tyres: BTreeSet::new(),
        tyre_shops: BTreeSet::new(),
        min_offers: BTreeMap::new(),
        out_dir: PathBuf::new(),
        top: 12,
        ean_limit: 500,
        part_prices: None,
    };
    let mut it = std::env::args().skip(1);
    while let Some(flag) = it.next() {
        let mut value = || it.next().ok_or_else(|| format!("falta el valor de {flag}"));
        let pair = |v: String| -> Result<(String, String), String> {
            let (k, val) = v
                .split_once('=')
                .ok_or_else(|| format!("se esperaba TIENDA=VALOR en «{v}»"))?;
            let k = k.trim().to_lowercase();
            if k.is_empty() || !k.chars().all(|c| c.is_ascii_alphanumeric() || c == '-') {
                return Err(format!("nombre de tienda no válido: «{k}»"));
            }
            Ok((k, val.to_string()))
        };
        match flag.as_str() {
            "--awin" | "--effinity" => {
                let (merchant, path) = pair(value()?)?;
                let network = if flag == "--awin" {
                    Network::Awin
                } else {
                    Network::Effinity
                };
                args.feeds.push((network, merchant, PathBuf::from(path)));
            }
            "--tienda-neumaticos" => {
                args.tyre_shops.insert(value()?.to_lowercase());
            }
            "--sin-neumaticos" => {
                args.no_tyres.insert(value()?.to_lowercase());
            }
            "--min-ofertas" => {
                let (merchant, n) = pair(value()?)?;
                args.min_offers.insert(
                    merchant,
                    n.parse().map_err(|_| format!("número no válido: {n}"))?,
                );
            }
            "--salida" => args.out_dir = PathBuf::from(value()?),
            "--precios-recambios" => args.part_prices = Some(value()?),
            "--top" => {
                args.top = value()?
                    .parse()
                    .map_err(|_| "--top necesita un número".to_string())?
            }
            "--max-ean" => {
                args.ean_limit = value()?
                    .parse()
                    .map_err(|_| "--max-ean necesita un número".to_string())?
            }
            "-h" | "--help" => return Err(usage().to_string()),
            other => return Err(format!("opción desconocida: {other}\n{}", usage())),
        }
    }
    if args.feeds.is_empty() || args.out_dir.as_os_str().is_empty() {
        return Err(usage().to_string());
    }
    Ok(args)
}

/// Con menos referencias, la mediana de una familia no es de fiar.
const MIN_REFERENCIAS_FAMILIA: usize = 25;

#[derive(Serialize)]
struct SizeSummary<'a> {
    label: &'a str,
    offer_count: usize,
    min_price_eur: f64,
    #[serde(skip_serializing_if = "Option::is_none")]
    p25_eur: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    p75_eur: Option<f64>,
    merchants: &'a BTreeSet<String>,
}

#[derive(Serialize)]
struct Output<'a, T: Serialize> {
    generated_at_unix: u64,
    sources: &'a BTreeMap<String, usize>,
    data: T,
}

/// Resumen por tienda en el registro del flujo: ofertas leídas y neumáticos reconocidos.
/// Si una tienda que debería aportar neumáticos no aporta ninguno, se muestran sus categorías
/// más frecuentes y unos títulos de ejemplo para poder ajustar el reconocimiento.
fn report_source(merchant: &str, feed: &[Offer], tyres_excluded: bool) {
    let tyres = feed.iter().filter(|o| o.tyre.is_some()).count();
    println!(
        "{merchant}: {} ofertas, {tyres} neumáticos reconocidos",
        feed.len()
    );
    if tyres > 0 || tyres_excluded || feed.is_empty() {
        return;
    }
    let mut cats: BTreeMap<&str, usize> = BTreeMap::new();
    for o in feed {
        *cats.entry(o.category.as_str()).or_default() += 1;
    }
    let mut cats: Vec<_> = cats.into_iter().collect();
    cats.sort_by_key(|c| std::cmp::Reverse(c.1));
    println!("  categorías más frecuentes:");
    for (c, n) in cats.iter().take(8) {
        println!("    {n:>7}  {}", if c.is_empty() { "(vacía)" } else { c });
    }
    println!("  títulos de ejemplo:");
    for o in feed.iter().take(5) {
        println!("    {}", o.title);
    }
}

fn run() -> Result<(), String> {
    let args = parse_args()?;
    let mut offers: Vec<Offer> = Vec::new();
    let mut counts: BTreeMap<String, usize> = BTreeMap::new();
    for (network, merchant, path) in &args.feeds {
        let reader =
            open_feed(path).map_err(|e| format!("{merchant}: {e} ({})", path.display()))?;
        let mut feed =
            read_feed(*network, merchant, reader).map_err(|e| format!("{merchant}: {e}"))?;
        if args.tyre_shops.contains(merchant) {
            infer_tyres_from_titles(&mut feed, merchant);
        }
        report_source(merchant, &feed, args.no_tyres.contains(merchant));
        *counts.entry(merchant.clone()).or_default() += feed.len();
        offers.append(&mut feed);
    }
    for (merchant, &min) in &args.min_offers {
        let got = counts.get(merchant).copied().unwrap_or(0);
        if got < min {
            return Err(format!(
                "{merchant}: {got} ofertas, por debajo del mínimo {min}; no se escriben los índices"
            ));
        }
    }

    let tyres = build_tyre_index(&offers, args.top, &args.no_tyres);
    let matches = build_ean_matches(&offers, args.ean_limit);
    let generated_at_unix = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);

    std::fs::create_dir_all(&args.out_dir)
        .map_err(|e| format!("{}: {e}", args.out_dir.display()))?;
    let write = |name: &str, json: String| {
        let path = args.out_dir.join(name);
        std::fs::write(&path, json + "\n").map_err(|e| format!("{}: {e}", path.display()))
    };
    // Resumen ligero (medida → precio mínimo y nº de ofertas) y un fichero por medida,
    // para que la web descargue solo la medida que se consulta.
    let summary: BTreeMap<&String, SizeSummary> = tyres
        .iter()
        .map(|(k, v)| {
            let s = SizeSummary {
                label: &v.label,
                offer_count: v.offer_count,
                min_price_eur: v.min_price_eur,
                p25_eur: v.p25_eur,
                p75_eur: v.p75_eur,
                merchants: &v.merchants,
            };
            (k, s)
        })
        .collect();
    write(
        "neumaticos.json",
        serde_json::to_string(&Output {
            generated_at_unix,
            sources: &counts,
            data: &summary,
        })
        .map_err(|e| e.to_string())?,
    )?;
    let size_dir = args.out_dir.join("neumaticos");
    if size_dir.exists() {
        std::fs::remove_dir_all(&size_dir).map_err(|e| format!("{}: {e}", size_dir.display()))?;
    }
    std::fs::create_dir_all(&size_dir).map_err(|e| format!("{}: {e}", size_dir.display()))?;
    for (key, size) in &tyres {
        let json = serde_json::to_string(&Output {
            generated_at_unix,
            sources: &counts,
            data: size,
        })
        .map_err(|e| e.to_string())?;
        write(&format!("neumaticos/{key}.json"), json)?;
    }
    write(
        "recambios-ean.json",
        serde_json::to_string(&Output {
            generated_at_unix,
            sources: &counts,
            data: &matches,
        })
        .map_err(|e| e.to_string())?,
    )?;

    if let Some(tienda) = &args.part_prices {
        let familias = build_part_prices(&offers, tienda, MIN_REFERENCIAS_FAMILIA);
        println!(
            "{tienda}: {} familias de recambio con precio",
            familias.len()
        );
        write(
            "recambios-precios.json",
            serde_json::to_string(&Output {
                generated_at_unix,
                sources: &counts,
                data: &familias,
            })
            .map_err(|e| e.to_string())?,
        )?;
    }

    let tyre_offers: usize = tyres.values().map(|s| s.offer_count).sum();
    println!(
        "[OK] {} ofertas leídas ({}); {} medidas de neumático con {} ofertas; {} recambios con el mismo EAN en varias tiendas.",
        offers.len(),
        counts.iter().map(|(m, n)| format!("{m}: {n}")).collect::<Vec<_>>().join(", "),
        tyres.len(),
        tyre_offers,
        matches.len()
    );
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("[ERROR] {e}");
            ExitCode::FAILURE
        }
    }
}
