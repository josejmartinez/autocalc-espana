//! Saca el precio medio de España del Weekly Oil Bulletin de la Comisión Europea y lo escribe en
//! `data/feeds/carburantes.json`: es el precio de partida de las calculadoras.
//!
//! Uso: `autocalc-carburantes BOLETIN.xlsx SALIDA.json`

use std::process::ExitCode;

use calamine::{open_workbook, Reader, Xlsx};

fn leer(entrada: &str) -> Result<autocalc_feeds::MediasCarburante, String> {
    let mut libro: Xlsx<_> =
        open_workbook(entrada).map_err(|e: calamine::XlsxError| e.to_string())?;
    let hoja = libro
        .worksheet_range_at(0)
        .ok_or("el libro no tiene hojas")?
        .map_err(|e| e.to_string())?;
    let filas: Vec<Vec<calamine::Data>> = hoja.rows().map(<[_]>::to_vec).collect();
    autocalc_feeds::medias_carburante(&filas)
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [entrada, salida] = args.as_slice() else {
        eprintln!("Uso: autocalc-carburantes BOLETIN.xlsx SALIDA.json");
        return ExitCode::from(2);
    };
    let resultado = leer(entrada).and_then(|m| {
        let texto = serde_json::to_string_pretty(&m).map_err(|e| e.to_string())?;
        std::fs::write(salida, texto + "\n").map_err(|e| e.to_string())?;
        Ok(m)
    });
    match resultado {
        Ok(m) => {
            println!("{}: {:?}", m.fecha, m.medias);
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("error: {e}");
            ExitCode::FAILURE
        }
    }
}
