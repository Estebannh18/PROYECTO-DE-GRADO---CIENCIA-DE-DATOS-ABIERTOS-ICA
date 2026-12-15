"""Modelos de pronóstico comparados en el experimento (OE4).

Todos exponen la misma interfaz: ``ajustar(serie)`` y ``pronosticar(h)``, de modo que el
protocolo de evaluación es idéntico para datos crudos y curados.

- Línea base estadística: ingenuo estacional y suavizamiento exponencial (ETS).
- Machine learning: regresión Ridge, Random Forest y XGBoost sobre rezagos de la serie.
"""

from __future__ import annotations

import warnings
from abc import ABC, abstractmethod

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from ica.config import SEMILLA


class Pronosticador(ABC):
    nombre: str = "modelo"
    familia: str = "estadístico"

    def __init__(self, estacionalidad: int = 4):
        self.m = estacionalidad

    @abstractmethod
    def ajustar(self, serie: pd.Series) -> Pronosticador: ...

    @abstractmethod
    def pronosticar(self, h: int) -> np.ndarray: ...


class IngenuoEstacional(Pronosticador):
    nombre = "Ingenuo estacional"

    def ajustar(self, serie):
        self._ultimos = serie.to_numpy()[-self.m :]
        return self

    def pronosticar(self, h):
        return np.resize(self._ultimos, h)


class ETS(Pronosticador):
    nombre = "ETS (Holt-Winters)"

    def ajustar(self, serie):
        estacional = "mul" if len(serie) >= 2 * self.m and (serie > 0).all() else None
        # Los avisos de convergencia son frecuentes en series cortas; no afectan el pronóstico
        # y se omiten para no saturar la salida del experimento.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self._modelo = ExponentialSmoothing(
                serie.to_numpy(),
                trend="add",
                seasonal=estacional,
                seasonal_periods=self.m if estacional else None,
                initialization_method="estimated",
            ).fit()
        return self

    def pronosticar(self, h):
        return self._modelo.forecast(h)


class RegresorRezagos(Pronosticador):
    """Envuelve un regresor de scikit-learn con rezagos y pronóstico recursivo."""

    familia = "machine learning"

    def __init__(self, estimador, nombre: str, estacionalidad: int = 4, rezagos: int | None = None):
        super().__init__(estacionalidad)
        self.estimador = estimador
        self.nombre = nombre
        self.rezagos = rezagos or estacionalidad

    def _matriz(self, valores: np.ndarray, inicio: int) -> np.ndarray:
        # Rezagos + posición dentro del ciclo estacional + tendencia
        filas = []
        for t in range(self.rezagos, len(valores)):
            filas.append([*valores[t - self.rezagos : t], (inicio + t) % self.m, inicio + t])
        return np.array(filas)

    def ajustar(self, serie):
        self._historia = serie.to_numpy(dtype=float)
        x = self._matriz(self._historia, 0)
        y = self._historia[self.rezagos :]
        self.estimador.fit(x, y)
        return self

    def pronosticar(self, h):
        historia = list(self._historia)
        salida = []
        for _ in range(h):
            t = len(historia)
            fila = [*historia[t - self.rezagos : t], t % self.m, t]
            y_hat = float(self.estimador.predict(np.array([fila]))[0])
            salida.append(y_hat)
            historia.append(y_hat)
        return np.array(salida)


def catalogo(estacionalidad: int = 4) -> list[Pronosticador]:
    """Modelos incluidos en el experimento, en el orden en que se reportan."""
    modelos: list[Pronosticador] = [
        IngenuoEstacional(estacionalidad),
        ETS(estacionalidad),
        RegresorRezagos(
            make_pipeline(StandardScaler(), Ridge(alpha=1.0)), "Regresión Ridge", estacionalidad
        ),
        RegresorRezagos(
            RandomForestRegressor(n_estimators=300, min_samples_leaf=2, random_state=SEMILLA),
            "Random Forest",
            estacionalidad,
        ),
    ]
    try:
        from xgboost import XGBRegressor

        modelos.append(
            RegresorRezagos(
                XGBRegressor(
                    n_estimators=300, max_depth=3, learning_rate=0.05, random_state=SEMILLA
                ),
                "XGBoost",
                estacionalidad,
            )
        )
    except ImportError:
        pass
    return modelos
