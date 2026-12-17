"""Actualiza el texto de las normas del asistente, construye su índice y lo evalúa.

Con --actualizar-corpus:
  Entrada: normas en PDF de data/raw/acuerdos (repositorio de la dirección del proyecto) y el
           Decreto 0040 de 2022 de Bucaramanga (data/raw/bucaramanga/normas).
  Salida:  data/processed/normativo/texto_normas.parquet, el texto anonimizado que se publica.
Siempre:
  data/interim/asistente/indice_normas.pkl  índice de búsqueda (local, no se versiona)
  reports/fase3/evaluacion_asistente.csv    resultado de cada pregunta de control

Las preguntas de control tienen respuesta conocida en el Decreto 0040 de 2022. Se mide si la
página correcta está entre los fragmentos recuperados y si la respuesta contiene la cifra y la
cita esperadas. La última pregunta no tiene respuesta en la norma: el asistente debe decirlo.

Uso: python scripts/construir_indice_asistente.py [--actualizar-corpus] [--sin-evaluar]
                                                    [--solo N ...]
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from ica.asistente.rag import (  # noqa: E402
    RUTA_CORPUS,
    actualizar_corpus,
    cargar_indice,
    citas_no_respaldadas,
    responder,
)

SALIDA = RAIZ / "reports" / "fase3" / "evaluacion_asistente.csv"
BUCARAMANGA = (68001, "Bucaramanga (Santander)")

# (pregunta, página esperada, textos que deben aparecer en la respuesta)
PREGUNTAS = [
    ("¿Cuál es la tarifa del ICA para restaurantes, cafés y bares?", 25, ["10", "p. 25"]),
    ("¿Qué tarifa paga la actividad financiera vigilada por la Superintendencia Financiera?", 25, ["14", "p. 25"]),
    ("¿Cuál es la tarifa del ICA para la industria del cuero?", 24, ["5", "p. 24"]),
    ("¿Cuál es la base gravable y la tarifa del impuesto de avisos y tableros?", 34, ["15", "p. 34"]),
    ("¿Cuál es la tarifa de la sobretasa bomberil?", 34, ["10", "p. 34"]),
    ("¿Cuál es el tope de ingresos para pertenecer al régimen preferencial?", 30, ["1500", "p. 30"]),
    ("¿Cuál es la tarifa de retención para pagos con tarjetas de crédito o débito?", 113, ["5", "p. 113"]),
    ("¿Cuántos funcionarios tiene la Secretaría de Hacienda de Bucaramanga?", None, ["no encontré"]),
]  # fmt: skip


def normalizar(texto: str) -> str:
    """Minúsculas y sin separador de miles («1 500» y «1.500» -> «1500»)."""
    texto = re.sub(r"[\u00a0\u2009\u202f]", " ", texto.lower())  # espacios no separables
    return re.sub(r"(?<=\d)[ .](?=\d{3}\b)", "", texto)


def evaluar(indice, solo: list[int] | None = None) -> pd.DataFrame:
    """Evalúa las preguntas de control (todas, o las de los números en ``solo``, desde 1)."""
    filas = []
    for numero, (pregunta, pagina, esperados) in enumerate(PREGUNTAS, start=1):
        if solo and numero not in solo:
            continue
        inicio = time.time()
        texto, recuperados = responder(pregunta, indice, *BUCARAMANGA)
        paginas = [r.pagina for r in recuperados]
        filas.append(
            {
                "numero": numero,
                "pregunta": pregunta,
                "pagina_esperada": pagina,
                "paginas_recuperadas": " ".join(map(str, paginas)),
                "recuperacion_correcta": pagina is None or pagina in paginas,
                # Si la norma sí trae la respuesta, decir «no encontré» es un error aunque la
                # respuesta mencione las cifras esperadas.
                "respuesta_correcta": all(e in normalizar(texto) for e in esperados)
                and (pagina is None or "no encontr" not in normalizar(texto)),
                "citas_no_respaldadas": " ".join(citas_no_respaldadas(texto, recuperados)),
                "segundos": round(time.time() - inicio, 1),
                "respuesta": texto,
            }
        )
    return pd.DataFrame(filas)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sin-evaluar", action="store_true")
    parser.add_argument(
        "--actualizar-corpus",
        action="store_true",
        help="relee los PDF de data/raw y regenera el texto publicado de las normas",
    )
    parser.add_argument(
        "--solo",
        type=int,
        nargs="+",
        help="reevalúa solo estas preguntas (desde 1) y actualiza sus filas en el informe",
    )
    args = parser.parse_args()

    inicio = time.time()
    if args.actualizar_corpus:
        actualizar_corpus()
        print(f"Corpus actualizado: {RUTA_CORPUS.relative_to(RAIZ)}")
    indice = cargar_indice()
    if indice is None:
        sys.exit("No existe el corpus publicado; ejecute con --actualizar-corpus.")
    frag = indice.fragmentos
    print(
        f"{frag['documento'].nunique()} normas con texto; "
        f"{frag['codigo_dane'].nunique()} municipios; {len(frag):,} fragmentos "
        f"({time.time() - inicio:.0f} s)"
    )
    if args.sin_evaluar:
        return
    resultado = evaluar(indice, args.solo)
    if args.solo and SALIDA.exists():
        # Cada llamada consume cuota diaria de Groq: se conservan las filas no reevaluadas.
        previo = pd.read_csv(SALIDA)
        previo = previo[~previo["numero"].isin(args.solo)] if "numero" in previo else previo
        resultado = pd.concat([previo, resultado]).sort_values("numero", ignore_index=True)
    resultado["citas_no_respaldadas"] = (
        resultado["citas_no_respaldadas"].astype(object).fillna("").astype(str)
    )
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    resultado.to_csv(SALIDA, index=False)
    print(
        resultado[
            ["pregunta", "recuperacion_correcta", "respuesta_correcta", "segundos"]
        ].to_string()
    )
    print(
        f"Recuperación: {resultado['recuperacion_correcta'].mean():.0%} · "
        f"respuestas: {resultado['respuesta_correcta'].mean():.0%} · "
        f"citas no respaldadas: {resultado['citas_no_respaldadas'].str.len().gt(0).sum()}"
    )


if __name__ == "__main__":
    main()
