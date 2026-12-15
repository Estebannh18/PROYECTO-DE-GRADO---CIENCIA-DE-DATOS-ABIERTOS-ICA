"""Lectura del conjunto de datos publicado.

La plataforma lee ``data/processed``. Mientras el conjunto curado no exista, recurre a
``data/demo`` (datos sintéticos generados por ``scripts/generar_datos_demo.py``) e
informa de ello para que la interfaz lo advierta.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from ica.config import DIR_DEMO, DIR_PROCESSED

COLUMNAS_FECHA = {"recaudo": ["fecha"], "acuerdos": ["fecha_expedicion"]}


@dataclass
class Conjunto:
    acuerdos: pd.DataFrame
    tarifas: pd.DataFrame
    recaudo: pd.DataFrame
    recaudo_crudo: pd.DataFrame | None
    es_demo: bool

    @property
    def disponible(self) -> bool:
        return not (self.recaudo.empty and self.tarifas.empty)


def _leer(directorio, nombre: str) -> pd.DataFrame:
    ruta = directorio / f"{nombre}.csv"
    if not ruta.exists():
        return pd.DataFrame()
    return pd.read_csv(ruta, parse_dates=COLUMNAS_FECHA.get(nombre, []))


def cargar_conjunto() -> Conjunto:
    for directorio, es_demo in ((DIR_PROCESSED, False), (DIR_DEMO, True)):
        if (directorio / "recaudo.csv").exists() or (directorio / "tarifas.csv").exists():
            crudo = _leer(directorio, "recaudo_crudo")
            return Conjunto(
                acuerdos=_leer(directorio, "acuerdos"),
                tarifas=_leer(directorio, "tarifas"),
                recaudo=_leer(directorio, "recaudo"),
                recaudo_crudo=None if crudo.empty else crudo,
                es_demo=es_demo,
            )
    vacio = pd.DataFrame()
    return Conjunto(vacio, vacio, vacio, None, es_demo=False)
