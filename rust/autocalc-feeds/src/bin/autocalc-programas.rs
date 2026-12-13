//! Convierte la respuesta de la API de Awin (programas aprobados) en
//! `data/feeds/awin-programas.json`, que la web usa para mostrar solo las tiendas
//! cuyo programa ya está aprobado.
//!
//! Uso: `autocalc-programas RESPUESTA_API.json SALIDA.json`

use std::process::ExitCode;
use std::time::{SystemTime, UNIX_EPOCH};

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [entrada, salida] = args.as_slice() else {
        eprintln!("Uso: autocalc-programas RESPUESTA_API.json SALIDA.json");
        return ExitCode::from(2);
    };
    let ahora = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    let resultado = std::fs::read_to_string(entrada)
        .map_err(|e| e.to_string())
        .and_then(|json| autocalc_feeds::programas_awin(&json, ahora).map_err(|e| e.to_string()))
        .and_then(|p| {
            let texto = serde_json::to_string_pretty(&p).map_err(|e| e.to_string())?;
            std::fs::write(salida, texto + "\n").map_err(|e| e.to_string())?;
            Ok(p)
        });
    match resultado {
        Ok(p) => {
            println!("{} programas de Awin aprobados", p.aprobados.len());
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("error: {e}");
            ExitCode::FAILURE
        }
    }
}
