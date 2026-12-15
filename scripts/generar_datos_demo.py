"""Genera datos SINTÉTICOS en data/demo para desarrollar y probar la plataforma.

Estos datos no representan cifras reales de Bucaramanga. Solo existen para que el
dashboard y el pipeline puedan construirse mientras se recopilan las fuentes oficiales.
La plataforma muestra un aviso visible cuando los usa.

Uso:  python scripts/generar_datos_demo.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ica.config import DIR_DEMO, SEMILLA  # noqa: E402

rng = np.random.default_rng(SEMILLA)


def acuerdos() -> pd.DataFrame:
    return pd.DataFrame(
        [
            (
                "DEMO-ACU-01",
                "acuerdo",
                "001",
                2008,
                "2008-03-15",
                "Estatuto tributario municipal (sintético)",
            ),
            (
                "DEMO-ACU-02",
                "acuerdo",
                "002",
                2017,
                "2017-11-30",
                "Modificación de tarifas ICA (sintético)",
            ),
            (
                "DEMO-DEC-01",
                "decreto",
                "003",
                2022,
                "2022-02-10",
                "Compilación del régimen tributario (sintético)",
            ),
        ],
        columns=["id_norma", "tipo_norma", "numero", "anio", "fecha_expedicion", "titulo"],
    ).assign(url_fuente=None)


ACTIVIDADES = [
    ("101", "Producción de alimentos", "industrial", 4.0),
    ("102", "Fabricación de calzado y marroquinería", "industrial", 3.5),
    ("103", "Fabricación de prendas de vestir", "industrial", 3.5),
    ("104", "Industria metalmecánica", "industrial", 5.0),
    ("105", "Demás actividades industriales", "industrial", 6.0),
    ("201", "Venta de alimentos y productos agrícolas", "comercial", 4.0),
    ("202", "Venta de textiles y prendas de vestir", "comercial", 5.0),
    ("203", "Venta de combustibles", "comercial", 8.0),
    ("204", "Venta de vehículos y repuestos", "comercial", 7.0),
    ("205", "Venta de medicamentos", "comercial", 4.0),
    ("206", "Demás actividades comerciales", "comercial", 8.0),
    ("301", "Restaurantes y cafeterías", "servicios", 7.0),
    ("302", "Transporte de pasajeros y carga", "servicios", 6.0),
    ("303", "Servicios de salud", "servicios", 5.0),
    ("304", "Educación privada", "servicios", 4.0),
    ("305", "Consultoría profesional", "servicios", 8.0),
    ("306", "Servicios de telecomunicaciones", "servicios", 10.0),
    ("307", "Demás actividades de servicios", "servicios", 9.0),
    ("401", "Bancos y corporaciones financieras", "financiero", 5.0),
    ("402", "Compañías de seguros", "financiero", 5.0),
]


def tarifas() -> pd.DataFrame:
    filas = []
    for codigo, desc, sector, tarifa in ACTIVIDADES:
        filas.append(("DEMO-ACU-01", codigo, desc, sector, tarifa, 2008, 2017))
        ajuste = rng.choice([0.0, 0.0, 0.5, 1.0])
        filas.append(("DEMO-ACU-02", codigo, desc, sector, min(tarifa + ajuste, 10.0), 2018, None))
    df = pd.DataFrame(
        filas,
        columns=[
            "id_norma",
            "codigo_actividad",
            "descripcion_actividad",
            "sector",
            "tarifa_por_mil",
            "vigencia_inicio",
            "vigencia_fin",
        ],
    )
    df["articulo"] = None
    df["metodo_extraccion"] = rng.choice(["llm", "manual"], size=len(df), p=[0.8, 0.2])
    df["validado"] = True
    return df


def recaudo() -> tuple[pd.DataFrame, pd.DataFrame]:
    fechas = pd.date_range("2008-01-01", "2025-10-01", freq="QS")
    t = np.arange(len(fechas))
    estacional = np.tile([1.45, 0.85, 0.82, 0.88], len(fechas) // 4 + 1)[: len(fechas)]
    tendencia = 24e9 * (1.018**t)
    choque = np.where((fechas >= "2020-04-01") & (fechas < "2021-01-01"), 0.72, 1.0)
    base = tendencia * estacional * choque * rng.normal(1, 0.035, len(fechas))

    conceptos = {
        "ICA vigencia actual": 0.86,
        "ICA vigencias anteriores": 0.08,
        "Avisos y tableros": 0.06,
    }
    filas = []
    for fecha, total in zip(fechas, base, strict=True):
        for concepto, peso in conceptos.items():
            valor = total * peso
            filas.append((fecha, "hacienda", concepto, valor))
            filas.append((fecha, "chip", concepto, valor * rng.normal(1, 0.004)))
    curado = pd.DataFrame(filas, columns=["fecha", "fuente", "concepto", "valor_corriente_cop"])
    curado["anio"] = curado["fecha"].dt.year
    curado["periodicidad"] = "trimestral"
    ipc = {a: 100 * 1.045 ** (a - 2018) for a in range(2008, 2026)}
    curado["valor_constante_cop"] = curado["valor_corriente_cop"] * 100 / curado["anio"].map(ipc)
    curado = curado[
        [
            "fecha",
            "anio",
            "periodicidad",
            "concepto",
            "fuente",
            "valor_corriente_cop",
            "valor_constante_cop",
        ]
    ]

    # Versión "cruda": problemas típicos de fuentes heterogéneas (Rahm y Do, 2000)
    crudo = curado.drop(columns="valor_constante_cop").copy()
    crudo["valor_corriente_cop"] = crudo["valor_corriente_cop"].astype(object)
    idx = crudo.sample(frac=0.25, random_state=SEMILLA).index
    crudo.loc[idx, "valor_corriente_cop"] = crudo.loc[idx, "valor_corriente_cop"].map(
        lambda v: f"$ {v:,.0f}".replace(",", ".")
    )
    crudo.loc[crudo.sample(frac=0.05, random_state=1).index, "valor_corriente_cop"] = None
    escala = crudo.sample(n=6, random_state=2).index
    crudo.loc[escala, "valor_corriente_cop"] = (
        pd.to_numeric(crudo.loc[escala, "valor_corriente_cop"], errors="coerce") / 1000
    )
    crudo["concepto"] = crudo["concepto"].where(
        rng.random(len(crudo)) > 0.15, crudo["concepto"].str.upper() + " "
    )
    crudo = pd.concat([crudo, crudo.sample(frac=0.04, random_state=3)], ignore_index=True)
    return curado, crudo


def main() -> None:
    DIR_DEMO.mkdir(parents=True, exist_ok=True)
    acuerdos().to_csv(DIR_DEMO / "acuerdos.csv", index=False)
    tarifas().to_csv(DIR_DEMO / "tarifas.csv", index=False)
    curado, crudo = recaudo()
    curado.to_csv(DIR_DEMO / "recaudo.csv", index=False)
    crudo.to_csv(DIR_DEMO / "recaudo_crudo.csv", index=False)
    print(f"Datos sintéticos escritos en {DIR_DEMO}")


if __name__ == "__main__":
    main()
