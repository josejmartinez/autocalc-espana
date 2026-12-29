//! Prepara los puntos fijos del mapa a partir de los ficheros oficiales.
//!
//! `autocalc-mapa camaras|radares FICHERO.xml CARPETA`: escribe `camaras.json` o `radares.json`.
//! `autocalc-mapa cargadores FICHERO.xml CARPETA`: `cargadores.json` con el resumen y
//! `cargadores-NN.json` con los de cada provincia, para bajar solo la que se mira.
//! `autocalc-mapa lugares OSM.json CARPETA`: `lugares.json`, con tiendas, ITV y áreas de servicio.

use std::fs::{self, File};
use std::io::BufReader;
use std::path::Path;
use std::process::ExitCode;

use autocalc_feeds::mapa;
use serde::Serialize;

fn escribir(carpeta: &str, nombre: &str, datos: &impl Serialize) -> Result<(), String> {
    let texto = serde_json::to_string(datos).map_err(|e| e.to_string())?;
    fs::write(Path::new(carpeta).join(nombre), texto + "\n").map_err(|e| format!("{nombre}: {e}"))
}

fn ejecutar(args: &[&str]) -> Result<String, String> {
    let [que, fichero, carpeta] = args else {
        return Err("uso: autocalc-mapa camaras|radares|cargadores|lugares FICHERO CARPETA".into());
    };
    let entrada = BufReader::new(File::open(fichero).map_err(|e| format!("{fichero}: {e}"))?);
    fs::create_dir_all(carpeta).map_err(|e| e.to_string())?;
    match *que {
        "camaras" => {
            let c = mapa::camaras(entrada)?;
            escribir(carpeta, "camaras.json", &c)?;
            Ok(format!("{}: {} cámaras", c.fecha, c.camaras.len()))
        }
        "radares" => {
            let r = mapa::radares(entrada)?;
            escribir(carpeta, "radares.json", &r)?;
            Ok(format!(
                "{}: {} radares fijos y {} de tramo",
                r.fecha,
                r.fijos.len(),
                r.tramos.len()
            ))
        }
        "cargadores" => {
            let (resumen, provincias) = mapa::cargadores(entrada)?;
            for (provincia, lista) in &provincias {
                escribir(carpeta, &format!("cargadores-{provincia}.json"), lista)?;
            }
            escribir(carpeta, "cargadores.json", &resumen)?;
            Ok(format!(
                "{}: {} sitios de recarga con {} tomas en {} provincias, {} de 50 kW o más",
                resumen.fecha,
                resumen.sitios,
                resumen.tomas,
                provincias.len(),
                resumen.rapidos
            ))
        }
        "lugares" => {
            let l = mapa::lugares(&fs::read(fichero).map_err(|e| format!("{fichero}: {e}"))?)?;
            escribir(carpeta, "lugares.json", &l)?;
            let tiendas: usize = l.tiendas.values().map(Vec::len).sum();
            Ok(format!(
                "{}: {} ITV, {tiendas} tiendas y {} áreas de servicio o descanso",
                l.fecha,
                l.itv.len(),
                l.areas.len()
            ))
        }
        otro => Err(format!("no sé preparar «{otro}»")),
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match ejecutar(&args.iter().map(String::as_str).collect::<Vec<_>>()) {
        Ok(m) => {
            println!("{m}");
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("error: {e}");
            ExitCode::FAILURE
        }
    }
}
