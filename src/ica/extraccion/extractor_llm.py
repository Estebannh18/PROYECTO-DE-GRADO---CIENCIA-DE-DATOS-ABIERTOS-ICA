"""Extracción asistida por LLM (Groq) de tarifas del ICA desde los acuerdos municipales.

Flujo:
1. Se filtran los fragmentos que mencionan tarifas.
2. El modelo devuelve JSON con una lista de tarifas; se valida con Pydantic.
3. Cada registro queda con ``metodo_extraccion = "llm"`` y ``validado = False`` hasta que
   se verifique manualmente (validación por muestreo con ``muestra_validacion``).

Solo se envían textos de normas públicas; nunca datos de contribuyentes.
"""

from __future__ import annotations

import json
from collections.abc import Iterable

import pandas as pd
from groq import Groq
from pydantic import BaseModel, Field, ValidationError

from ica.config import GROQ_MODEL, groq_api_key
from ica.extraccion.documentos import Fragmento, contiene_tarifas

PROMPT_SISTEMA = """Eres un asistente que extrae información tributaria de normas municipales colombianas.
Del texto recibido, extrae SOLO las tarifas del Impuesto de Industria y Comercio (ICA) que
aparezcan de forma explícita. No infieras ni completes valores.

Responde exclusivamente con un objeto JSON con esta forma:
{"tarifas": [{"codigo_actividad": str, "descripcion_actividad": str,
  "sector": "industrial"|"comercial"|"servicios"|"financiero",
  "tarifa_por_mil": number, "articulo": str|null}]}

Si la tarifa está en porcentaje, conviértela a por mil (0,7 % = 7). Si el texto no contiene
tarifas, responde {"tarifas": []}."""


class TarifaExtraida(BaseModel):
    codigo_actividad: str
    descripcion_actividad: str
    sector: str = Field(pattern="^(industrial|comercial|servicios|financiero)$")
    tarifa_por_mil: float = Field(ge=0, le=30)
    articulo: str | None = None


class RespuestaExtraccion(BaseModel):
    tarifas: list[TarifaExtraida]


class ExtractorTarifas:
    def __init__(self, modelo: str = GROQ_MODEL, temperatura: float = 0.0):
        clave = groq_api_key()
        if not clave:
            raise RuntimeError("Falta GROQ_API_KEY en .env o en los secretos de Streamlit.")
        self.cliente = Groq(api_key=clave)
        self.modelo = modelo
        self.temperatura = temperatura

    def extraer_fragmento(self, fragmento: Fragmento) -> list[TarifaExtraida]:
        respuesta = self.cliente.chat.completions.create(
            model=self.modelo,
            temperature=self.temperatura,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": PROMPT_SISTEMA},
                {"role": "user", "content": fragmento.texto},
            ],
        )
        contenido = respuesta.choices[0].message.content or "{}"
        try:
            return RespuestaExtraccion.model_validate(json.loads(contenido)).tarifas
        except (json.JSONDecodeError, ValidationError):
            return []

    def extraer(
        self, fragmentos: Iterable[Fragmento], id_norma: str, vigencia_inicio: int
    ) -> pd.DataFrame:
        filas = []
        for f in fragmentos:
            if not contiene_tarifas(f.texto):
                continue
            for t in self.extraer_fragmento(f):
                filas.append(
                    {
                        "id_norma": id_norma,
                        **t.model_dump(),
                        "vigencia_inicio": vigencia_inicio,
                        "vigencia_fin": None,
                        "metodo_extraccion": "llm",
                        "validado": False,
                        "pagina_fuente": f.pagina,
                    }
                )
        return pd.DataFrame(filas)


def muestra_validacion(
    df: pd.DataFrame, proporcion: float = 0.2, semilla: int = 42
) -> pd.DataFrame:
    """Muestra aleatoria estratificada por sector para verificación manual contra el PDF."""
    return (
        df.groupby("sector", group_keys=False)
        .apply(lambda g: g.sample(frac=proporcion, random_state=semilla) if len(g) > 1 else g)
        .reset_index(drop=True)
    )
