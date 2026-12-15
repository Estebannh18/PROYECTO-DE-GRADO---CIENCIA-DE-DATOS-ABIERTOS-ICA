"""Protocolo de evaluación: validación temporal con origen móvil (expanding window).

Para cada origen se entrena con toda la historia anterior y se pronostica el periodo
siguiente; así ningún modelo usa información futura (Hyndman y Athanasopoulos, 2021).
El mismo protocolo se ejecuta sobre la serie cruda y sobre la serie curada.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ica.modelado import metricas
from ica.modelado.modelos import Pronosticador, catalogo


def serie_recaudo(
    recaudo: pd.DataFrame, fuente: str | None = None, columna: str = "valor_corriente_cop"
) -> pd.Series:
    """Agrega el recaudo total por fecha (todos los conceptos) como serie ordenada."""
    df = recaudo if fuente is None else recaudo[recaudo["fuente"] == fuente]
    df = df.assign(valor=pd.to_numeric(df[columna], errors="coerce"))
    return df.groupby("fecha")["valor"].sum(min_count=1).sort_index().dropna()


def backtest(
    serie: pd.Series,
    modelo: Pronosticador,
    periodos_prueba: int,
    verdad: pd.Series | None = None,
) -> pd.DataFrame:
    """Pronóstico un paso adelante para cada uno de los últimos ``periodos_prueba`` periodos.

    El modelo se entrena con ``serie`` hasta antes de cada periodo de prueba, y el pronóstico se
    contrasta con ``verdad`` (por defecto, la misma serie). Al comparar datos crudos y curados,
    ``verdad`` debe ser la serie verificada: así ambas versiones se califican contra los mismos
    valores reales y la diferencia de error se atribuye solo a los datos de entrenamiento.
    """
    verdad = serie if verdad is None else verdad
    filas = []
    for fecha in verdad.index[-periodos_prueba:]:
        entrenamiento = serie[serie.index < fecha]
        pronostico = modelo.ajustar(entrenamiento).pronosticar(1)[0]
        filas.append({"fecha": fecha, "real": verdad[fecha], "pronostico": pronostico})
    return pd.DataFrame(filas)


def comparar(
    series: dict[str, pd.Series],
    periodos_prueba: int = 8,
    estacionalidad: int = 4,
    verdad: pd.Series | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ejecuta todos los modelos sobre cada versión de la serie (p. ej. 'cruda' y 'curada').

    Devuelve (metricas, pronosticos): una fila por modelo y versión con MAE/RMSE/MAPE, y el
    detalle de cada pronóstico para graficar.
    """
    resultados, detalle = [], []
    for version, serie in series.items():
        for modelo in catalogo(estacionalidad):
            try:
                bt = backtest(serie, modelo, periodos_prueba, verdad)
            except Exception as error:  # un modelo que falla no detiene el experimento
                resultados.append(
                    {"version": version, "modelo": modelo.nombre, "error": str(error)}
                )
                continue
            resultados.append(
                {
                    "version": version,
                    "modelo": modelo.nombre,
                    "familia": modelo.familia,
                    **metricas.resumen(bt["real"].to_numpy(), bt["pronostico"].to_numpy()),
                }
            )
            detalle.append(bt.assign(version=version, modelo=modelo.nombre))
    return pd.DataFrame(resultados), pd.concat(
        detalle, ignore_index=True
    ) if detalle else pd.DataFrame()


def efecto_curaduria(tabla_metricas: pd.DataFrame, metrica: str = "MAPE") -> pd.DataFrame:
    """Diferencia por modelo entre la versión cruda y la curada (positivo = mejora)."""
    pivote = tabla_metricas.pivot_table(index="modelo", columns="version", values=metrica)
    if not {"cruda", "curada"} <= set(pivote.columns):
        return pd.DataFrame()
    pivote["mejora"] = pivote["cruda"] - pivote["curada"]
    pivote["mejora_relativa_%"] = np.where(
        pivote["cruda"] != 0, pivote["mejora"] / pivote["cruda"] * 100, np.nan
    )
    return pivote.reset_index().sort_values("mejora", ascending=False)
