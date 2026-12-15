"""Experimento OE4: mismos modelos, datos crudos vs. curados, validación temporal.

Escribe en reports/metricas:
- metricas.csv      MAE, RMSE y MAPE por modelo y versión de los datos
- pronosticos.csv   real vs. pronóstico en cada origen de la validación
- efecto.csv        mejora atribuible a la curaduría por modelo

Uso:  python scripts/ejecutar_experimento.py --fuente hacienda --prueba 8
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ica.config import DIR_METRICAS  # noqa: E402
from ica.datos.carga import cargar_conjunto  # noqa: E402
from ica.modelado.evaluacion import comparar, efecto_curaduria, serie_recaudo  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fuente", default="hacienda", choices=["hacienda", "chip"])
    parser.add_argument("--prueba", type=int, default=8, help="Periodos reservados para validación")
    parser.add_argument("--estacionalidad", type=int, default=4, help="4 trimestral, 12 mensual")
    args = parser.parse_args()

    conjunto = cargar_conjunto()
    if conjunto.recaudo_crudo is None:
        sys.exit(
            "No se encontró recaudo_crudo.csv: se requiere la versión sin curar para comparar."
        )

    crudo = conjunto.recaudo_crudo.assign(
        fecha=lambda d: pd.to_datetime(d["fecha"], errors="coerce")
    )
    series = {
        "cruda": serie_recaudo(crudo, args.fuente),
        "curada": serie_recaudo(conjunto.recaudo, args.fuente),
    }
    # Ambas versiones se califican contra los valores verificados (serie curada).
    metricas, pronosticos = comparar(
        series, args.prueba, args.estacionalidad, verdad=series["curada"]
    )

    DIR_METRICAS.mkdir(parents=True, exist_ok=True)
    metricas.to_csv(DIR_METRICAS / "metricas.csv", index=False)
    pronosticos.to_csv(DIR_METRICAS / "pronosticos.csv", index=False)
    efecto_curaduria(metricas).to_csv(DIR_METRICAS / "efecto.csv", index=False)

    origen = "SINTÉTICOS (demo)" if conjunto.es_demo else "curados"
    print(f"Experimento ejecutado con datos {origen}.")
    print(metricas.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
