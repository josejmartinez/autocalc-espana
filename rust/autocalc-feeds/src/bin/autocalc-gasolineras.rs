//! Prepara los datos de las páginas de gasolineras a partir de la lista del Ministerio.
//!
//! `autocalc-gasolineras hoy LISTA.json CARPETA`: resumen por provincia y el punto de hoy.
//! `autocalc-gasolineras dia LISTA.json AAAA-MM-DD CARPETA`: solo añade ese día al histórico.
//! `autocalc-gasolineras faltan CARPETA`: escribe los días que faltan, uno por línea.

use std::fs;
use std::path::Path;
use std::process::ExitCode;
use std::time::{SystemTime, UNIX_EPOCH};

use autocalc_feeds::gasolineras::{
    comprobar_reciente, dia_numero, escribir_historico, faltan, medias_del_dia, podar, resumir,
    Dia, Historico, Respuesta,
};

const HISTORICO: &str = "gasolineras-historico.json";

fn leer(ruta: &str) -> Result<Respuesta, String> {
    let texto = fs::read(ruta).map_err(|e| format!("{ruta}: {e}"))?;
    serde_json::from_slice(&texto).map_err(|e| format!("{ruta}: {e}"))
}

fn historico(carpeta: &str) -> Result<Historico, String> {
    match fs::read(Path::new(carpeta).join(HISTORICO)) {
        Ok(t) => serde_json::from_slice(&t).map_err(|e| e.to_string()),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(Historico::new()),
        Err(e) => Err(e.to_string()),
    }
}

fn anotar(carpeta: &str, fecha: &str, dia: Dia) -> Result<usize, String> {
    dia_numero(fecha).ok_or(format!("fecha no válida: {fecha}"))?;
    let mut h = historico(carpeta)?;
    h.insert(fecha.to_string(), dia);
    podar(&mut h);
    fs::write(Path::new(carpeta).join(HISTORICO), escribir_historico(&h)?)
        .map_err(|e| e.to_string())?;
    Ok(h.len())
}

fn ahora() -> Result<u64, String> {
    let t = SystemTime::now().duration_since(UNIX_EPOCH);
    Ok(t.map_err(|e| e.to_string())?.as_secs())
}

fn ejecutar(args: &[&str]) -> Result<String, String> {
    match args {
        ["hoy", lista, carpeta] => {
            let r = leer(lista)?;
            let resumen = resumir(&r)?;
            comprobar_reciente(&resumen.fecha, ahora()?)?;
            let texto = serde_json::to_string(&resumen).map_err(|e| e.to_string())?;
            fs::write(Path::new(carpeta).join("gasolineras.json"), texto + "\n")
                .map_err(|e| e.to_string())?;
            let dias = anotar(carpeta, &resumen.fecha[..10], medias_del_dia(&r)?)?;
            Ok(format!(
                "{}: {} gasolineras, medias {:?}, {dias} días guardados",
                resumen.fecha, resumen.espana.estaciones, resumen.espana.medias
            ))
        }
        ["dia", lista, fecha, carpeta] => {
            let dias = anotar(carpeta, fecha, medias_del_dia(&leer(lista)?)?)?;
            Ok(format!("{fecha}: {dias} días guardados"))
        }
        ["faltan", carpeta] => {
            let hoy = (ahora()? / 86_400) as i64;
            Ok(faltan(&historico(carpeta)?, hoy).join("\n"))
        }
        _ => Err("uso: autocalc-gasolineras hoy LISTA CARPETA | dia LISTA FECHA CARPETA | faltan CARPETA".into()),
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
