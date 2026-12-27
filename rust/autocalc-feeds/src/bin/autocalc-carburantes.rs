//! Convierte la respuesta de la API de carburantes del Ministerio (todas las estaciones) en
//! `data/feeds/carburantes.json`: la media nacional del día, precio de partida de las calculadoras.
//!
//! Uso: `autocalc-carburantes RESPUESTA_API.json SALIDA.json`

use std::process::ExitCode;

/// En España hay unas 12.000: con menos de estas, la respuesta ha llegado incompleta.
const MIN_ESTACIONES: usize = 8000;

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [entrada, salida] = args.as_slice() else {
        eprintln!("Uso: autocalc-carburantes RESPUESTA_API.json SALIDA.json");
        return ExitCode::from(2);
    };
    let resultado = std::fs::read_to_string(entrada)
        .map_err(|e| e.to_string())
        .and_then(|json| {
            autocalc_feeds::medias_carburante(json.trim_start_matches('\u{feff}'), MIN_ESTACIONES)
        })
        .and_then(|m| {
            let texto = serde_json::to_string_pretty(&m).map_err(|e| e.to_string())?;
            std::fs::write(salida, texto + "\n").map_err(|e| e.to_string())?;
            Ok(m)
        });
    match resultado {
        Ok(m) => {
            println!("{}: {} estaciones, {:?}", m.fecha, m.estaciones, m.medias);
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("error: {e}");
            ExitCode::FAILURE
        }
    }
}
