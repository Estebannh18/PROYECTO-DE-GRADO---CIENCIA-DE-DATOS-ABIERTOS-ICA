import time
from collections import deque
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


# La plataforma es pública y el plan gratuito de Groq tiene una cuota diaria compartida: se limitan
# las consultas por visitante y por hora para que nadie la agote solo.
MAX_CARACTERES = 400
MAX_POR_SESION = 15
MAX_POR_HORA = 20


@st.cache_resource
def consultas_recientes() -> deque:
    """Momentos de las consultas de todos los visitantes en la última hora."""
    return deque()


def limite_alcanzado() -> str | None:
    if st.session_state.get("consultas_sesion", 0) >= MAX_POR_SESION:
        return (
            f"Alcanzó el máximo de {MAX_POR_SESION} preguntas por visita. Recargue la página más "
            "tarde para seguir consultando."
        )
    recientes = consultas_recientes()
    ahora = time.time()
    while recientes and ahora - recientes[0] > 3600:
        recientes.popleft()
    if len(recientes) >= MAX_POR_HORA:
        minutos = max(1, int((3600 - (ahora - recientes[0])) // 60) + 1)
        return (
            "El asistente recibió muchas consultas en la última hora. Intente de nuevo en unos "
            f"{minutos} minutos."
        )
    return None


def registrar_consulta() -> None:
    st.session_state["consultas_sesion"] = st.session_state.get("consultas_sesion", 0) + 1
    consultas_recientes().append(time.time())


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
    if st.button("Nueva conversación", width="stretch"):
        conversaciones[codigo] = []
        st.rerun()

if not chat:
    st.markdown("**Preguntas de ejemplo**")
    # Las mismas preguntas de la evaluación (reports/fase3/evaluacion_asistente.csv).
    ejemplos = [
        "¿Cuál es la tarifa del ICA para restaurantes, cafés y bares?",
        "¿Cuál es la base gravable y la tarifa del impuesto de avisos y tableros?",
        "¿Cuál es el tope de ingresos para pertenecer al régimen preferencial?",
    ]
    for ejemplo in ejemplos:
        if st.button(ejemplo, icon=":material/north_east:"):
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

pregunta = st.chat_input(
    f"Pregunte sobre la norma de {municipio}", max_chars=MAX_CARACTERES
) or st.session_state.pop("pendiente", None)
if pregunta and (motivo := limite_alcanzado()):
    st.info(motivo, icon=":material/hourglass_top:")
    pregunta = None
if pregunta:
    registrar_consulta()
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
    "norma. Pueden contener errores: verifique siempre contra el documento oficial. Al modelo "
    "se envían su pregunta y fragmentos de normas públicas; no escriba datos personales."
)
pie_pagina()
