from html import escape

import streamlit as st

from components.ui import encabezado, estado_vacio, pie_pagina
from ica.config import groq_api_key

encabezado(
    "Asistente normativo",
    "Pregunte en lenguaje natural sobre los acuerdos municipales del ICA. Las respuestas se "
    "construyen solo a partir de los fragmentos recuperados de las normas y citan su fuente.",
    etiqueta="LLM + RAG",
)


@st.cache_resource(show_spinner="Indexando acuerdos…")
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
    estado_vacio("No hay normas indexadas", "Agregue los PDF de las normas en data/raw/acuerdos.")
    st.stop()

if "chat" not in st.session_state:
    st.session_state.chat = []

with st.sidebar:
    if st.button("Nueva conversación", use_container_width=True):
        st.session_state.chat = []
    st.caption(f"{len(idx.fragmentos)} fragmentos indexados")

if not st.session_state.chat:
    st.markdown("**Preguntas de ejemplo**")
    ejemplos = [
        "¿Cuál es la tarifa del ICA para restaurantes?",
        "¿Qué norma compila el régimen tributario de Bucaramanga?",
        "¿Cómo se calcula el impuesto de avisos y tableros?",
    ]
    cols = st.columns(len(ejemplos))
    for col, ejemplo in zip(cols, ejemplos, strict=True):
        if col.button(ejemplo, use_container_width=True):
            st.session_state.pendiente = ejemplo
            st.rerun()

for mensaje in st.session_state.chat:
    with st.chat_message(mensaje["role"]):
        st.markdown(mensaje["content"])

pregunta = st.chat_input("Escriba su pregunta sobre el ICA") or st.session_state.pop(
    "pendiente", None
)
if pregunta:
    from ica.asistente.rag import responder

    with st.chat_message("user"):
        st.markdown(pregunta)
    with st.chat_message("assistant"):
        with st.spinner("Consultando las normas…"):
            try:
                texto, fuentes = responder(pregunta, idx, st.session_state.chat)
            except Exception as error:
                texto, fuentes = f"No fue posible obtener respuesta del modelo: {error}", []
        st.markdown(texto)
        if fuentes:
            with st.expander("Fragmentos consultados"):
                for f, puntaje in fuentes:
                    st.markdown(
                        f'<div class="fuente"><strong>{escape(f.documento)}</strong>, p. {f.pagina} '
                        f"· similitud {puntaje:.2f}<br>{escape(f.texto[:400])}…</div>",
                        unsafe_allow_html=True,
                    )
    st.session_state.chat += [
        {"role": "user", "content": pregunta},
        {"role": "assistant", "content": texto},
    ]

st.caption(
    "Las respuestas son generadas por un modelo de lenguaje y pueden contener errores. "
    "Verifique siempre contra el texto oficial de la norma."
)
pie_pagina()
