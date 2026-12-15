"""Asistente de consultas en lenguaje natural sobre los acuerdos (RAG, Lewis et al., 2020).

Recuperación: TF-IDF con n-gramas de palabras sobre fragmentos de los acuerdos. Se eligió
sobre embeddings neuronales porque no requiere descargar modelos, corre en el plan
gratuito de Streamlit Community Cloud y funciona bien con vocabulario normativo.

Generación: el LLM de Groq responde solo con base en los fragmentos recuperados y cita
documento y página.
"""

from __future__ import annotations

import pickle
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from groq import Groq
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ica.config import DIR_ACUERDOS, DIR_INTERIM, GROQ_MODEL, groq_api_key
from ica.extraccion.documentos import Fragmento, fragmentar, leer_pdf

RUTA_INDICE = DIR_INTERIM / "indice_acuerdos.pkl"

PROMPT_ASISTENTE = """Eres el asistente de consulta del conjunto de datos abiertos del ICA de Bucaramanga.
Responde en español, de forma breve y precisa, usando únicamente los fragmentos de normas
que se te entregan. Cita la fuente entre corchetes como [documento, p. N].
Si los fragmentos no contienen la respuesta, dilo explícitamente y no inventes cifras."""


@dataclass
class Indice:
    fragmentos: list[Fragmento]
    vectorizador: TfidfVectorizer
    matriz: object

    def buscar(self, consulta: str, k: int = 5) -> list[tuple[Fragmento, float]]:
        similitud = cosine_similarity(self.vectorizador.transform([consulta]), self.matriz).ravel()
        mejores = np.argsort(similitud)[::-1][:k]
        return [(self.fragmentos[i], float(similitud[i])) for i in mejores if similitud[i] > 0]


def construir_indice(directorio: Path = DIR_ACUERDOS) -> Indice:
    fragmentos: list[Fragmento] = []
    for pdf in sorted(directorio.glob("*.pdf")):
        fragmentos.extend(fragmentar(leer_pdf(pdf)))
    if not fragmentos:
        raise FileNotFoundError(f"No hay acuerdos en PDF en {directorio}")
    vectorizador = TfidfVectorizer(
        ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode", lowercase=True
    )
    matriz = vectorizador.fit_transform([f.texto for f in fragmentos])
    indice = Indice(fragmentos, vectorizador, matriz)
    RUTA_INDICE.parent.mkdir(parents=True, exist_ok=True)
    with RUTA_INDICE.open("wb") as fh:
        pickle.dump(indice, fh)
    return indice


def cargar_indice() -> Indice | None:
    if RUTA_INDICE.exists():
        with RUTA_INDICE.open("rb") as fh:
            return pickle.load(fh)
    try:
        return construir_indice()
    except FileNotFoundError:
        return None


def responder(
    pregunta: str, indice: Indice, historial: list[dict] | None = None, k: int = 5
) -> tuple[str, list[tuple[Fragmento, float]]]:
    clave = groq_api_key()
    if not clave:
        raise RuntimeError("Falta GROQ_API_KEY.")
    recuperados = indice.buscar(pregunta, k)
    contexto = "\n\n".join(f"[{f.documento}, p. {f.pagina}]\n{f.texto}" for f, _ in recuperados)
    mensajes = [{"role": "system", "content": PROMPT_ASISTENTE}]
    mensajes += (historial or [])[-6:]
    mensajes.append({"role": "user", "content": f"Fragmentos:\n{contexto}\n\nPregunta: {pregunta}"})
    respuesta = Groq(api_key=clave).chat.completions.create(
        model=GROQ_MODEL, temperature=0.1, messages=mensajes
    )
    return respuesta.choices[0].message.content or "", recuperados
