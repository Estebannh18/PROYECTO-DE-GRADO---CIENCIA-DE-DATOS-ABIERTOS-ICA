from html import escape

import streamlit as st

from components import estado
from components.ui import encabezado, estado_vacio, nota_fuente, pie_pagina
from ica.config import GROQ_MODEL, groq_api_key
from ica.datos.publicado import CODIGO_BUCARAMANGA

encabezado(
    "Asistente normativo",
    "Pregunte en lenguaje natural sobre la norma del ICA de un municipio. Las respuestas se "
    "construyen solo con los fragmentos recuperados de esa norma y citan documento y página.",
    etiqueta="LLM + RAG",
)


@st.cache_resource(show_spinner="Cargando el índice de normas…")
def indice():
    from ica.asistente.rag import cargar_indice

    return cargar_indice()


if not groq_api_key():
    estado_vacio(
        "Asistente en configuración",
        "El asistente responde con base en el texto de las normas mediante un modelo de lenguaje "
        "de Groq. Se habilita al definir GROQ_API_KEY en .env o en los secretos de Streamlit.",
    )
    st.stop()

idx = indice()
if idx is None:
    estado_vacio(
        "No hay normas indexadas",
        "Falta data/processed/normativo/texto_normas.parquet; ejecute "
        "scripts/construir_indice_asistente.py --actualizar-corpus.",
    )
    st.stop()

norm = estado.normativo()
nombres = norm.municipios.set_index("codigo_dane")
disponibles = [c for c in idx.municipios() if c in nombres.index]


def nombre_municipio(codigo: int) -> str:
    fila = nombres.loc[codigo]
    return f"{fila['municipio'].title()} ({fila['departamento'].title()})"


codigo = st.selectbox(
    f"Municipio · {len(disponibles)} con norma en texto",
    disponibles,
    index=disponibles.index(CODIGO_BUCARAMANGA) if CODIGO_BUCARAMANGA in disponibles else 0,
    format_func=nombre_municipio,
)
municipio = nombre_municipio(codigo)
st.caption("Norma consultada: " + " · ".join(idx.documentos(codigo)))

# Cada municipio tiene su propia conversación.
conversaciones = st.session_state.setdefault("chat_por_municipio", {})
chat = conversaciones.setdefault(codigo, [])

with st.sidebar:
    if st.button("Nueva conversación", use_container_width=True):
        conversaciones[codigo] = []
        st.rerun()

if not chat:
    st.markdown("**Preguntas de ejemplo**")
    ejemplos = [
        "¿Cuál es la tarifa del ICA para restaurantes?",
        "¿Cuál es la tarifa del impuesto de avisos y tableros?",
        "¿Quiénes pueden pertenecer al régimen preferencial?",
    ]
    for col, ejemplo in zip(st.columns(len(ejemplos)), ejemplos, strict=True):
        if col.button(ejemplo, use_container_width=True):
            st.session_state.pendiente = ejemplo
            st.rerun()


def relevancia(similitud: float) -> str:
    return f"similitud {similitud:.2f}" if similitud > 0 else "fragmento contiguo"


def mensaje_de_error(error: Exception) -> str:
    """Mensaje para el usuario sin detalles internos de la cuenta de Groq."""
    nombre = type(error).__name__
    if nombre == "RateLimitError":
        return (
            "Se alcanzó el límite de consultas del modelo en el plan gratuito de Groq. "
            "Intente de nuevo en unos minutos."
        )
    if nombre in {"APIConnectionError", "APITimeoutError"}:
        return "No fue posible conectarse con el modelo. Revise la conexión e intente de nuevo."
    return "No fue posible obtener respuesta del modelo en este momento."


def mostrar_aviso(citas: list[str]) -> None:
    if citas:
        st.warning(
            "Estas citas no corresponden a los fragmentos consultados; verifíquelas en el "
            "documento: " + ", ".join(citas),
            icon=":material/fact_check:",
        )


def mostrar_fuentes(fuentes: list[dict]) -> None:
    if not fuentes:
        return
    with st.expander(f"Fragmentos consultados ({len(fuentes)})"):
        for f in fuentes:
            st.markdown(
                f'<div class="fuente"><strong>{escape(f["etiqueta"])}, p. {f["pagina"]}</strong>'
                f" · {relevancia(f['similitud'])}<br>{escape(f['texto'][:500])}…</div>",
                unsafe_allow_html=True,
            )


for mensaje in chat:
    with st.chat_message(mensaje["role"]):
        st.markdown(mensaje["content"])
        mostrar_aviso(mensaje.get("citas_dudosas", []))
        mostrar_fuentes(mensaje.get("fuentes", []))

pregunta = st.chat_input(f"Pregunte sobre la norma de {municipio}") or st.session_state.pop(
    "pendiente", None
)
if pregunta:
    from ica.asistente.rag import citas_no_respaldadas, responder

    with st.chat_message("user"):
        st.markdown(pregunta)
    with st.chat_message("assistant"):
        with st.spinner("Consultando la norma…"):
            try:
                texto, recuperados = responder(
                    pregunta,
                    idx,
                    codigo,
                    municipio,
                    [{"role": m["role"], "content": m["content"]} for m in chat],
                )
            except Exception as error:  # se informa sin exponer el detalle técnico
                texto, recuperados = mensaje_de_error(error), []
        fuentes = [
            {
                "etiqueta": r.etiqueta,
                "pagina": r.pagina,
                "similitud": r.similitud,
                "texto": r.texto,
            }
            for r in recuperados
        ]
        citas_dudosas = citas_no_respaldadas(texto, recuperados)
        st.markdown(texto)
        mostrar_aviso(citas_dudosas)
        mostrar_fuentes(fuentes)
    if recuperados:  # un error no se guarda en el historial que se envía al modelo
        chat += [
            {"role": "user", "content": pregunta},
            {
                "role": "assistant",
                "content": texto,
                "fuentes": fuentes,
                "citas_dudosas": citas_dudosas,
            },
        ]

nota_fuente(
    f"Respuestas generadas por el modelo {escape(GROQ_MODEL)} en Groq a partir del texto de la "
    "norma. Pueden contener errores: verifique siempre contra el documento oficial. Solo se "
    "envía al modelo texto de normas públicas."
)
pie_pagina()
