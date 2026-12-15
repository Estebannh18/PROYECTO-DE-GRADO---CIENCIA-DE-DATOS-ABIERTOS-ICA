import streamlit as st

from components.estado import conjunto
from components.ui import aviso_demo, encabezado, estado_vacio, pie_pagina, seccion

datos = conjunto()

encabezado(
    "Consulta y descarga",
    "Filtre las tablas del conjunto de datos y descárguelas en CSV. Cada archivo se acompaña "
    "de su diccionario de datos.",
    etiqueta="Datos abiertos",
)
if datos.es_demo:
    aviso_demo()
if not datos.disponible:
    estado_vacio("Sin datos publicados", "Todavía no hay tablas para consultar.")
    st.stop()

pestana_tarifas, pestana_recaudo, pestana_normas = st.tabs(["Tarifas", "Recaudo", "Normas"])

with pestana_tarifas:
    t = datos.tarifas
    c1, c2, c3 = st.columns([1, 1, 2])
    anios = sorted({int(a) for a in t["vigencia_inicio"].dropna()})
    anio = c1.selectbox("Año gravable", list(reversed(range(min(anios), 2027))), index=0)
    sectores = c2.multiselect("Sector", sorted(t["sector"].unique()), placeholder="Todos")
    texto = c3.text_input("Buscar actividad o código", placeholder="p. ej. restaurantes, 301")

    vigente = (t["vigencia_inicio"] <= anio) & (
        t["vigencia_fin"].isna() | (t["vigencia_fin"] >= anio)
    )
    filtro = t[vigente]
    if sectores:
        filtro = filtro[filtro["sector"].isin(sectores)]
    if texto:
        patron = texto.strip()
        filtro = filtro[
            filtro["descripcion_actividad"].str.contains(patron, case=False, na=False)
            | filtro["codigo_actividad"].astype(str).str.contains(patron, na=False)
        ]

    seccion(f"{len(filtro)} actividades vigentes en {anio}")
    st.dataframe(
        filtro,
        hide_index=True,
        use_container_width=True,
        column_config={
            "tarifa_por_mil": st.column_config.NumberColumn("Tarifa (‰)", format="%.2f"),
            "codigo_actividad": "Código",
            "descripcion_actividad": st.column_config.TextColumn("Actividad", width="large"),
            "id_norma": "Norma",
            "vigencia_inicio": st.column_config.NumberColumn("Desde", format="%d"),
            "vigencia_fin": st.column_config.NumberColumn("Hasta", format="%d"),
            "validado": st.column_config.CheckboxColumn("Validado"),
        },
    )
    st.download_button(
        "Descargar selección (CSV)",
        filtro.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"ica_bucaramanga_tarifas_{anio}.csv",
        mime="text/csv",
    )

with pestana_recaudo:
    r = datos.recaudo
    c1, c2, c3 = st.columns(3)
    rango = c1.slider(
        "Periodo",
        int(r["anio"].min()),
        int(r["anio"].max()),
        (int(r["anio"].min()), int(r["anio"].max())),
    )
    fuentes = c2.multiselect("Fuente", sorted(r["fuente"].unique()), default=["hacienda"])
    conceptos = c3.multiselect("Concepto", sorted(r["concepto"].unique()), placeholder="Todos")

    filtro = r[r["anio"].between(*rango)]
    if fuentes:
        filtro = filtro[filtro["fuente"].isin(fuentes)]
    if conceptos:
        filtro = filtro[filtro["concepto"].isin(conceptos)]

    seccion(f"{len(filtro):,} registros".replace(",", "."))
    st.dataframe(
        filtro,
        hide_index=True,
        use_container_width=True,
        column_config={
            "fecha": st.column_config.DateColumn("Periodo", format="YYYY-MM"),
            "anio": st.column_config.NumberColumn("Año", format="%d"),
            "valor_corriente_cop": st.column_config.NumberColumn(
                "Valor corriente (COP)", format="$ %,.0f"
            ),
            "valor_constante_cop": st.column_config.NumberColumn(
                "Valor constante (COP)", format="$ %,.0f"
            ),
        },
    )
    st.download_button(
        "Descargar selección (CSV)",
        filtro.to_csv(index=False).encode("utf-8-sig"),
        file_name="ica_bucaramanga_recaudo.csv",
        mime="text/csv",
    )

with pestana_normas:
    st.dataframe(
        datos.acuerdos,
        hide_index=True,
        use_container_width=True,
        column_config={
            "url_fuente": st.column_config.LinkColumn("Documento"),
            "fecha_expedicion": st.column_config.DateColumn("Expedición"),
            "anio": st.column_config.NumberColumn("Año", format="%d"),
        },
    )

pie_pagina()
