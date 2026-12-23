# -*- coding: utf-8 -*-
"""Catálogo de medidas ITV, modelos superventas, rutas y zonas de desguaces/ITV."""

MEDIDAS_ESPANA = [
    (205, 55, 16, 225, 45, 17, "Seat León, VW Golf, Toyota Corolla, Ford Focus, Peugeot 308"),
    (205, 55, 16, 205, 50, 17, "Renault Mégane, Citroën C4, Hyundai i30, Kia Ceed"),
    (205, 60, 16, 215, 55, 16, "Renault Captur, Peugeot 2008, Citroën C4 Picasso, Mazda 3"),
    (215, 55, 16, 225, 45, 17, "Ford Mondeo, VW Passat, Peugeot 508, Citroën C5"),
    (215, 60, 16, 215, 55, 17, "Skoda Karoq, Seat Ateca, Peugeot 3008, Suzuki Vitara"),
    (195, 55, 16, 205, 50, 16, "Peugeot 208, Opel Corsa, Citroën C3, Renault Clio"),
    (195, 60, 16, 205, 55, 16, "Nissan Juke, Renault Arkana, Citroën C3 Aircross"),
    (225, 45, 17, 225, 40, 18, "Seat León FR, VW Golf GTI/GTD, BMW Serie 1, Audi A3, Mercedes Clase A"),
    (215, 55, 17, 225, 50, 17, "VW T-Roc, Hyundai Kona, Kia Niro, Toyota C-HR"),
    (215, 60, 17, 225, 55, 17, "Nissan Qashqai, Dacia Duster, Renault Kadjar, Jeep Renegade"),
    (205, 50, 17, 225, 45, 17, "Mazda 3, Ford Focus ST-Line, Volvo V40, BMW Serie 1"),
    (225, 50, 17, 235, 45, 17, "Audi A4, BMW Serie 3, Mercedes Clase C, Alfa Romeo Giulia"),
    (225, 55, 17, 235, 50, 17, "BMW Serie 5, Audi A6, Mazda 6, Citroën C5 Aircross"),
    (235, 45, 17, 235, 40, 18, "VW Passat R-Line, Audi A4 Avant, Skoda Superb"),
    (215, 45, 17, 225, 45, 17, "Seat Ibiza FR, Polo GTI, Toyota Yaris GR Sport, Mini Cooper"),
    (195, 65, 15, 205, 55, 16, "Seat León I/II, VW Golf IV/V, Skoda Octavia, Audi A3 8L"),
    (185, 65, 15, 195, 60, 15, "Dacia Sandero, Renault Clio, Dacia Logan, Nissan Primera, Hyundai i20"),
    (185, 60, 15, 195, 55, 15, "Seat Ibiza, VW Polo, Skoda Fabia, Toyota Yaris"),
    (195, 50, 15, 195, 45, 16, "Ford Fiesta, Seat Ibiza, Peugeot 206, Mazda MX-5"),
    (195, 55, 15, 205, 50, 15, "Citroën Xsara, Peugeot 206 GTI, Seat Córdoba, Fiat Bravo"),
    (195, 60, 15, 205, 55, 15, "Ford Focus MK1, Opel Astra G, Nissan Almera, Toyota Avensis"),
    (175, 65, 15, 185, 60, 15, "Mini One, Suzuki Swift, Fiat Punto, Toyota Yaris"),
    (175, 65, 14, 185, 60, 14, "Opel Corsa C, Ford Fiesta, Peugeot 206, Citroën C2/C3, Renault Kangoo"),
    (185, 60, 14, 195, 55, 14, "VW Polo, Seat Ibiza, Opel Astra F, Golf III"),
    (185, 65, 14, 195, 60, 14, "Peugeot 306, Citroën ZX/Xsara, Ford Escort/Mondeo"),
    (165, 70, 14, 175, 65, 14, "Citroën Berlingo, Peugeot Partner, Fiat Panda, VW Up!"),
    (165, 65, 14, 175, 60, 14, "Hyundai i10, Kia Picanto, Citroën C1, Peugeot 108"),
    (155, 65, 14, 165, 60, 14, "Toyota Aygo, Peugeot 107, Citroën C1, Twingo"),
    (175, 70, 13, 185, 65, 13, "Seat Toledo, Renault 19, Clio I, Ford Orion"),
    (165, 70, 13, 175, 65, 13, "Opel Corsa B, Fiat Uno, Peugeot 106, Citroën Saxo"),
    (225, 40, 18, 235, 35, 19, "Cupra León, Golf R, Audi S3, BMW M135i, Focus ST"),
    (215, 55, 18, 225, 50, 18, "Nissan Qashqai, Peugeot 2008 GT, Opel Mokka, Mazda CX-30"),
    (225, 55, 18, 235, 50, 18, "Peugeot 3008/5008, Hyundai Tucson, Citroën C5 Aircross, Jeep Compass"),
    (235, 45, 18, 245, 40, 18, "Tesla Model 3, Cupra Formentor, Peugeot 508, Volvo S60"),
    (235, 55, 18, 245, 50, 18, "VW Tiguan, Skoda Kodiaq, Seat Tarraco, Toyota RAV4, Kia Sportage"),
    (235, 60, 18, 255, 55, 18, "Volvo XC60, Audi Q5, Mercedes GLC, Mazda CX-60, Honda CR-V"),
    (245, 40, 18, 255, 35, 18, "Audi A4/A5 S-Line, Mercedes Clase C AMG, BMW Serie 4"),
    (245, 45, 18, 255, 40, 18, "BMW Serie 5, Mercedes Clase E, Opel Insignia, Volvo S90"),
    (225, 45, 18, 235, 40, 18, "Kia Xceed, BMW Serie 2 Gran Coupé, Mercedes CLA, Mini Countryman"),
    (235, 50, 18, 245, 45, 18, "Audi Q3, BMW X1/X3, VW Tiguan, Ford Kuga"),
    (235, 55, 19, 255, 50, 19, "Hyundai Tucson, Kia Sportage, Audi Q5, Volvo XC60, Tesla Model Y"),
    (225, 45, 19, 235, 40, 19, "Nissan Qashqai Tekna, Mazda 6, Cupra Ateca, Renault Austral"),
    (235, 40, 19, 245, 35, 19, "Peugeot 508 GT, Passat R-Line, Alfa Romeo Tonale"),
    (245, 45, 19, 255, 40, 19, "BMW X3/X4, Tucson N-Line, Mercedes Clase S"),
    (255, 35, 19, 265, 30, 19, "Audi RS3/S4, BMW M3/M4, Mercedes C63 AMG"),
    (205, 65, 16, 215, 60, 16, "VW Transporter T5/T6, Mercedes Vito, Renault Trafic, Ford Transit Custom"),
    (215, 65, 16, 225, 60, 16, "Dacia Duster 4x4, Citroën Jumpy, Peugeot Expert, Renault Trafic"),
    (225, 65, 16, 235, 60, 16, "Fiat Ducato, Renault Master, Iveco Daily, Peugeot Boxer"),
    (235, 65, 16, 225, 70, 16, "Mercedes Sprinter, VW Crafter, Ford Transit"),
    (195, 70, 15, 205, 65, 15, "VW Transporter T4, Ford Transit, Mercedes Sprinter Clásica"),
    (265, 65, 17, 265, 60, 18, "Toyota Land Cruiser, Toyota Hilux, Mitsubishi Montero, Ford Ranger")
]

MODELOS_COCHES = [
    ("seat-leon", "Seat León", 205, 55, 16, 225, 45, 17, 5.4),
    ("seat-ibiza", "Seat Ibiza", 185, 60, 15, 205, 40, 17, 5.2),
    ("seat-ateca", "Seat Ateca", 215, 60, 16, 215, 55, 17, 5.8),
    ("seat-arona", "Seat Arona", 205, 60, 16, 205, 55, 17, 5.3),
    ("cupra-formentor", "Cupra Formentor", 245, 45, 18, 245, 40, 19, 6.4),
    ("volkswagen-golf", "Volkswagen Golf", 205, 55, 16, 225, 45, 17, 5.5),
    ("volkswagen-polo", "Volkswagen Polo", 185, 65, 15, 195, 55, 16, 5.2),
    ("volkswagen-tiguan", "Volkswagen Tiguan", 235, 55, 18, 235, 50, 19, 6.2),
    ("volkswagen-passat", "Volkswagen Passat", 215, 55, 17, 235, 45, 18, 5.3),
    ("dacia-sandero", "Dacia Sandero", 185, 65, 15, 195, 55, 16, 5.3),
    ("dacia-duster", "Dacia Duster", 215, 65, 16, 215, 60, 17, 5.8),
    ("renault-clio", "Renault Clio", 185, 65, 15, 195, 55, 16, 5.1),
    ("renault-megane", "Renault Mégane", 205, 55, 16, 205, 50, 17, 5.4),
    ("renault-captur", "Renault Captur", 205, 60, 16, 215, 55, 17, 5.5),
    ("peugeot-208", "Peugeot 208", 195, 55, 16, 205, 45, 17, 5.1),
    ("peugeot-308", "Peugeot 308", 205, 55, 16, 225, 45, 17, 5.3),
    ("peugeot-2008", "Peugeot 2008", 215, 60, 17, 215, 55, 18, 5.6),
    ("peugeot-3008", "Peugeot 3008", 225, 55, 18, 235, 50, 18, 5.8),
    ("citroen-c3", "Citroën C3", 195, 55, 16, 205, 50, 16, 5.2),
    ("citroen-c4", "Citroën C4", 205, 55, 16, 225, 45, 17, 5.4),
    ("citroen-berlingo", "Citroën Berlingo", 205, 60, 16, 215, 55, 16, 5.9),
    ("opel-corsa", "Opel Corsa", 175, 65, 14, 195, 45, 16, 5.1),
    ("opel-astra", "Opel Astra", 205, 55, 16, 225, 45, 17, 5.4),
    ("ford-focus", "Ford Focus", 205, 55, 16, 215, 50, 17, 5.5),
    ("ford-fiesta", "Ford Fiesta", 195, 55, 15, 195, 50, 16, 5.2),
    ("ford-kuga", "Ford Kuga", 225, 60, 18, 235, 55, 18, 6.0),
    ("toyota-corolla", "Toyota Corolla", 205, 55, 16, 225, 45, 17, 4.6),
    ("toyota-yaris", "Toyota Yaris", 185, 60, 15, 195, 50, 16, 4.3),
    ("toyota-chr", "Toyota C-HR", 215, 60, 17, 225, 50, 18, 4.9),
    ("toyota-rav4", "Toyota RAV4", 225, 65, 17, 225, 60, 18, 5.6),
    ("nissan-qashqai", "Nissan Qashqai", 215, 60, 17, 215, 55, 18, 5.7),
    ("nissan-primera", "Nissan Primera", 185, 65, 15, 195, 60, 15, 5.8),
    ("hyundai-tucson", "Hyundai Tucson", 215, 65, 17, 235, 55, 18, 5.9),
    ("kia-sportage", "Kia Sportage", 215, 65, 17, 235, 55, 18, 5.9),
    ("audi-a3", "Audi A3", 205, 55, 16, 225, 45, 17, 5.4),
    ("bmw-serie-1", "BMW Serie 1", 205, 55, 16, 225, 45, 17, 5.6),
    ("mercedes-clase-a", "Mercedes Clase A", 205, 55, 16, 225, 45, 17, 5.5),
    ("skoda-octavia", "Skoda Octavia", 205, 55, 16, 225, 45, 17, 5.1)
]

RUTAS_ESPANA = [
    ("Madrid", "Barcelona", 620, 5.8), ("Madrid", "Valencia", 355, 5.6),
    ("Madrid", "Sevilla", 530, 5.9), ("Madrid", "Málaga", 535, 6.0),
    ("Madrid", "Bilbao", 400, 6.1), ("Madrid", "Alicante", 425, 5.7),
    ("Barcelona", "Valencia", 350, 5.8), ("Barcelona", "Zaragoza", 310, 5.7),
    ("Valencia", "Sevilla", 655, 6.0), ("Bilbao", "Madrid", 400, 5.9),
    ("Madrid", "A Coruña", 595, 6.2), ("Madrid", "Oviedo", 450, 6.1),
    ("Sevilla", "Málaga", 205, 5.5), ("Zaragoza", "Madrid", 315, 5.8),
    ("Madrid", "Lisboa", 625, 6.0), ("Barcelona", "Madrid", 620, 5.8),
    ("Madrid", "Granada", 420, 5.8), ("Madrid", "Murcia", 405, 5.7),
    ("Valencia", "Madrid", 355, 5.6), ("Sevilla", "Cádiz", 120, 5.4),
    ("Aranjuez", "Madrid", 48, 5.5), ("Aranjuez", "Toledo", 42, 5.4)
]

ZONAS_DESGUACES_ITV = [
    (
        "aranjuez-comarca-las-vegas",
        "Aranjuez y comarca de Las Vegas",
        "0 - 20 km (A-4 / M-305 / N-400)",
        "Polígono Aimayr (San Martín de la Vega a 20 min por M-307/A-4), Desguaces en Ocaña (A-4 km 62) y Seseña",
        "Estación ITV Aranjuez (Pol. Ind. Gonzalo Chacón), ITV Ocaña y talleres Norauto/Feu Vert en eje A-4 Sur"
    ),
    (
        "san-martin-de-la-vega-poligono-aimayr",
        "San Martín de la Vega (Polígono Aimayr)",
        "22 km desde Aranjuez / 30 km desde Madrid",
        "El Choque, Desguaces Boyacá, Desguaces Calvo, Desguaces Stop, El Álamo y más de 30 centros CAT autorizados",
        "ITV Pinto / Valdemoro (A-4) y centros de montaje rápido Norauto en Parque Comercial Nassica (Getafe)"
    ),
    (
        "torrejon-de-la-calzada-la-torre",
        "Torrejón de la Calzada y eje A-42 (La Torre)",
        "32 km desde Aranjuez / 25 km desde Madrid",
        "Desguaces La Torre (A-42 km 25) y polígonos de recambio recuperado de Griñón, Humanes y Fuenlabrada",
        "ITV Parla, ITV Illescas / Yeles y centros Norauto / Feu Vert en Parla, Getafe y Fuenlabrada"
    ),
    (
        "ocana-sesena-illescas-toledo",
        "Ocaña, Seseña, Ontígola y La Sagra (Toledo Norte)",
        "5 - 25 km desde Aranjuez (A-4 / CM-4001)",
        "Centros de desguace en Ocaña, Seseña, Yeles e Illescas junto a los corredores A-4 y A-42",
        "ITV Ocaña, ITV Seseña / Illescas y centros de neumáticos y mecánica rápida en Madrid Sur y Toledo"
    ),
    (
        "valdemoro-ciempozuelos-pinto-getafe",
        "Ciempozuelos, Valdemoro, Pinto y Getafe (Eje A-4 Sur)",
        "14 - 32 km desde Aranjuez por A-4",
        "Acceso directo en 10-15 minutos al Polígono Aimayr de San Martín de la Vega (M-841 / M-506) y La Torre",
        "ITV Valdemoro, ITV Pinto, ITV Getafe y centros Norauto / Feu Vert en Nassica y Parque Sur"
    )
]

GARGANTA_POR_ANCHO = {
    155: '4.5" - 5.5"',
    165: '4.5" - 6.0"',
    175: '5.0" - 6.0"',
    185: '5.0" - 6.5"',
    195: '5.5" - 7.0"',
    205: '5.5" - 7.5"',
    215: '6.0" - 7.5"',
    225: '6.0" - 8.0"',
    235: '6.5" - 8.5"',
    245: '7.0" - 9.0"',
    255: '7.5" - 9.5"',
    265: '8.0" - 10.0"',
    275: '8.5" - 10.5"'
}
MEDIDAS_ESPANA.extend([
    (195, 65, 15, 205, 55, 16, "VW Golf IV, Seat Toledo II, Audi A3 8L, Skoda Octavia I"),
    (205, 55, 16, 225, 40, 18, "BMW Serie 3 E46/E90, Audi A4 B6/B7, Mercedes Clase C W203/W204"),
    (185, 65, 15, 195, 65, 15, "Citroën Berlingo, Peugeot Partner, Renault Kangoo, Fiat Doblò"),
    (215, 65, 16, 225, 60, 16, "Renault Trafic, Opel Vivaro, Nissan Primastar, Ford Transit"),
    (175, 65, 14, 185, 55, 15, "Seat Ibiza III, VW Polo 9N, Skoda Fabia, Ford Fiesta MK5/MK6"),
    (205, 70, 15, 215, 65, 16, "Suzuki Jimny, Suzuki Grand Vitara, Honda CR-V, Subaru Forester")
])

MODELOS_COCHES.extend([
    ("bmw-serie-3", "BMW Serie 3", 205, 55, 16, 225, 45, 17, 5.7),
    ("audi-a4", "Audi A4", 205, 55, 16, 225, 45, 17, 5.6),
    ("mercedes-clase-c", "Mercedes Clase C", 205, 55, 16, 225, 45, 17, 5.6),
    ("renault-kangoo", "Renault Kangoo", 185, 65, 15, 195, 65, 15, 5.8),
    ("peugeot-partner", "Peugeot Partner", 195, 65, 15, 205, 60, 16, 5.8),
    ("volkswagen-transporter", "Volkswagen Transporter", 205, 65, 16, 215, 60, 16, 6.9),
    ("seat-toledo", "Seat Toledo", 195, 65, 15, 205, 55, 16, 5.2),
    ("opel-zafira", "Opel Zafira", 205, 55, 16, 225, 45, 17, 5.9),
    ("citroen-xsara", "Citroën Xsara", 195, 55, 15, 205, 50, 15, 5.5),
    ("peugeot-206", "Peugeot 206", 175, 65, 14, 195, 50, 15, 5.3),
    ("suzuki-vitara", "Suzuki Vitara", 215, 60, 16, 215, 55, 17, 5.7),
    ("mazda-3", "Mazda 3", 205, 60, 16, 215, 45, 18, 5.5),
    ("mazda-cx5", "Mazda CX-5", 225, 65, 17, 225, 55, 19, 6.1),
    ("honda-civic", "Honda Civic", 205, 55, 16, 225, 45, 17, 5.4),
    ("fiat-ducato", "Fiat Ducato Camper", 215, 70, 15, 225, 70, 15, 7.8)
])

# Matrículas: (índice de la serie de tres letras, año decimal). El índice cuenta desde BBB = 0
# con el alfabeto sin vocales, Ñ ni Q. Lo usan la calculadora y la guía. Desde diciembre de 2025
# es la última serie asignada al cierre de cada mes. Para actualizarlo, añade la del último mes
# y cambia ULTIMA_SERIE_MATRICULA.
HITOS_MATRICULA = (
    (0, 2000.72), (400, 2002.83), (800, 2004.73), (1200, 2006.41), (1600, 2008.12), (2000, 2010.97),
    (2400, 2014.84), (2800, 2017.47), (3200, 2019.68), (3387, 2021.04), (3522, 2022.04), (3652, 2023.04),
    (3801, 2024.04), (3961, 2025.04), (4000, 2025.29), (4132, 2025.99),
    # 2026: NKF, NLB, NLZ, NMW, NNT, NPT, NRR, NSG, NTB, NTW, NVR y NWC (18 de diciembre).
    (4143, 2026.083), (4160, 2026.160), (4179, 2026.247), (4196, 2026.329), (4214, 2026.414), (4234, 2026.496),
    (4252, 2026.581), (4264, 2026.665), (4280, 2026.748), (4296, 2026.832), (4312, 2026.915), (4321, 2026.964),
)
ULTIMA_SERIE_MATRICULA = ("NWC", "18 de diciembre de 2026")

# Precio medio nacional del día indicado (Geoportal de Gasolineras del Ministerio). Son los
# valores de partida de las calculadoras; el visitante puede cambiarlos.
PRECIO_GASOLINA_95 = 1.43
PRECIO_GASOLEO_A = 1.60
FECHA_PRECIOS_CARBURANTE = "23 de diciembre de 2026"

# Impuesto de matriculación (IEDMT): tipo del tramo alto (200 g/km de CO₂ o más) donde la comunidad
# lo ha subido sobre el 14,75 % estatal. Fuente: Agencia Tributaria, «Tipos impositivos».
IEDMT_TIPO_ALTO_AUTONOMICO = (
    ("asturias", "Asturias", 16.0),
    ("baleares", "Illes Balears", 16.0),
    ("cantabria", "Cantabria", 15.0),
    ("cataluna", "Cataluña", 16.0),
    ("murcia", "Región de Murcia", 15.9),
    ("valencia", "Comunitat Valenciana", 16.0),
)
