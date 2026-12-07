use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::process::Command;

use autocalc_feeds::{
    build_ean_matches, build_tyre_index, open_feed, read_feed, Network, Offer, Season,
};

fn fixture(name: &str) -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("tests/fixtures")
        .join(name)
}

fn load(network: Network, merchant: &str, file: &str) -> Vec<Offer> {
    read_feed(network, merchant, open_feed(&fixture(file)).unwrap()).unwrap()
}

fn all_offers() -> Vec<Offer> {
    let mut v = load(Network::Effinity, "norauto", "norauto_effinity.csv");
    v.extend(load(Network::Awin, "autodoc", "autodoc_awin.csv.gz"));
    v.extend(load(Network::Awin, "neumaticos", "neumaticos_awin.csv.gz"));
    v
}

#[test]
fn effinity_lee_neumaticos_y_descarta_filas_invalidas() {
    let offers = load(Network::Effinity, "norauto", "norauto_effinity.csv");
    // 6 filas: una sin precio y otra con enlace http quedan fuera.
    assert_eq!(offers.len(), 4);
    let hankook = offers.iter().find(|o| o.product_id == "2450418").unwrap();
    let t = hankook.tyre.as_ref().unwrap();
    assert_eq!(t.size_key(), "205-60-16");
    assert_eq!((t.load_index, t.speed_rating), (Some(92), Some('H')));
    assert_eq!(
        (t.fuel_class, t.wet_class, t.noise_db),
        (Some('B'), Some('A'), Some(69))
    );
    assert_eq!(t.season, Some(Season::Verano));
    assert_eq!(hankook.category, "Neumáticos > Neumaticos turismo Verano");
    let all_season = offers.iter().find(|o| o.product_id == "2819443").unwrap();
    assert_eq!(
        all_season.tyre.as_ref().unwrap().season,
        Some(Season::TodoElAno)
    );
    let gates = offers.iter().find(|o| o.product_id == "401759").unwrap();
    assert!(gates.tyre.is_none());
    assert_eq!(gates.ean.as_deref(), Some("5414465195143"));
}

#[test]
fn awin_gzip_precio_con_coma_y_medida_en_el_titulo() {
    let autodoc = load(Network::Awin, "autodoc", "autodoc_awin.csv.gz");
    assert_eq!(autodoc.len(), 3);
    let bosch = autodoc.iter().find(|o| o.product_id == "900003").unwrap();
    assert_eq!(bosch.price_eur, 21.9);
    let michelin = autodoc.iter().find(|o| o.product_id == "900002").unwrap();
    assert_eq!(michelin.tyre.as_ref().unwrap().size_key(), "205-55-16");
    let gates = autodoc.iter().find(|o| o.product_id == "900001").unwrap();
    assert_eq!(
        gates.ean.as_deref(),
        Some("5414465195143"),
        "el cero inicial del EAN se normaliza"
    );
    assert_eq!(gates.shipping_eur, Some(4.95));
}

#[test]
fn awin_usa_la_primera_categoria_rellena() {
    let neumaticos = load(Network::Awin, "neumaticos", "neumaticos_awin.csv.gz");
    // merchant_product_category_path viene vacía en este feed; se usa merchant_category.
    assert_eq!(neumaticos.len(), 2);
    assert!(neumaticos
        .iter()
        .all(|o| o.category.starts_with("Neumáticos")));
    assert!(neumaticos.iter().all(|o| o.tyre.is_some()));
}

#[test]
fn indice_de_neumaticos_excluye_autodoc_y_ordena_por_precio() {
    let offers = all_offers();
    let excluded: BTreeSet<String> = ["autodoc".to_string()].into();
    let index = build_tyre_index(&offers, 8, &excluded);
    assert!(
        !index.contains_key("205-55-16"),
        "el neumático de AUTODOC no genera comisión"
    );
    let size = &index["205-60-16"];
    assert_eq!(size.label, "205/60 R16");
    assert_eq!(size.offer_count, 3);
    assert_eq!(size.min_price_eur, 68.4);
    let prices: Vec<f64> = size.offers.iter().map(|o| o.price_eur).collect();
    assert_eq!(prices, vec![68.4, 79.9, 93.0]);
    assert_eq!(
        size.merchants,
        BTreeSet::from(["neumaticos".to_string(), "norauto".to_string()])
    );

    let nexen = size
        .offers
        .iter()
        .find(|o| o.title.starts_with("Nexen"))
        .unwrap();
    assert_eq!(
        nexen.spec.season,
        Some(Season::TodoElAno),
        "4Season en el título"
    );
    let hankook_awin = size
        .offers
        .iter()
        .find(|o| o.merchant == "neumaticos" && o.title.starts_with("Hankook"))
        .unwrap();
    assert_eq!(
        hankook_awin.spec.season,
        Some(Season::Verano),
        "temporada tomada de la categoría"
    );

    let top1 = build_tyre_index(&offers, 1, &excluded);
    assert_eq!(top1["205-60-16"].offers.len(), 1);
    assert_eq!(top1["205-60-16"].offer_count, 3);
}

#[test]
fn mismo_ean_en_dos_tiendas() {
    let matches = build_ean_matches(&all_offers(), 10);
    assert_eq!(matches.len(), 1);
    let m = &matches[0];
    assert_eq!(m.ean, "5414465195143");
    assert_eq!(
        m.offers
            .iter()
            .map(|o| o.merchant.as_str())
            .collect::<Vec<_>>(),
        vec!["autodoc", "norauto"]
    );
    assert_eq!(m.spread_eur, 47.58);
}

#[test]
fn binario_escribe_los_indices_y_respeta_el_minimo() {
    let out = std::env::temp_dir().join(format!("autocalc-feeds-test-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&out);
    let bin = env!("CARGO_BIN_EXE_autocalc-feeds");
    let feed_args = |cmd: &mut Command| {
        cmd.arg("--effinity")
            .arg(format!(
                "norauto={}",
                fixture("norauto_effinity.csv").display()
            ))
            .arg("--awin")
            .arg(format!(
                "autodoc={}",
                fixture("autodoc_awin.csv.gz").display()
            ))
            .arg("--sin-neumaticos")
            .arg("autodoc")
            .arg("--salida")
            .arg(&out);
    };

    let mut too_strict = Command::new(bin);
    feed_args(&mut too_strict);
    let res = too_strict
        .args(["--min-ofertas", "norauto=1000"])
        .output()
        .unwrap();
    assert!(!res.status.success());
    assert!(
        !out.join("neumaticos.json").exists(),
        "con un feed corto no se escribe nada"
    );

    let mut ok = Command::new(bin);
    feed_args(&mut ok);
    let res = ok.args(["--min-ofertas", "norauto=4"]).output().unwrap();
    assert!(
        res.status.success(),
        "{}",
        String::from_utf8_lossy(&res.stderr)
    );
    let tyres: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(out.join("neumaticos.json")).unwrap())
            .unwrap();
    assert_eq!(tyres["sources"]["norauto"], 4);
    assert_eq!(tyres["data"]["205-60-16"]["min_price_eur"], 93.0);
    assert!(
        tyres["data"]["205-60-16"].get("offers").is_none(),
        "el resumen no lleva las ofertas"
    );
    let size: serde_json::Value = serde_json::from_str(
        &std::fs::read_to_string(out.join("neumaticos/205-60-16.json")).unwrap(),
    )
    .unwrap();
    assert_eq!(size["data"]["offers"][0]["load_index"], 92);
    assert_eq!(size["data"]["label"], "205/60 R16");
    let eans: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(out.join("recambios-ean.json")).unwrap())
            .unwrap();
    assert_eq!(eans["data"][0]["ean"], "5414465195143");
    std::fs::remove_dir_all(&out).unwrap();
}
