import streamlit as st

from components.ui import encabezado, pie_pagina, seccion
from ica.datos.esquema import TABLAS, diccionario

encabezado(
    "Metodología y metadatos",
    "Cómo se construyó el conjunto de datos, qué contiene cada tabla y en qué condiciones puede reutilizarse.",
    etiqueta="Proyecto",
)

c1, c2 = st.columns([1.4, 1])
with c1:
    seccion("Proceso")
    st.markdown(
        """
El conjunto se construyó siguiendo el modelo de ciclo de vida de curaduría del Digital Curation
Centre (Higgins, 2008) y la metodología CRISP-DM (Chapman et al., 2000) para el componente predictivo.

1. **Valoración.** Inventario de variables, vigencias y formatos de las fuentes y diagnóstico de calidad.
2. **Extracción.** Las tarifas se extraen de los acuerdos con un modelo de lenguaje y se validan manualmente por muestreo.
3. **Limpieza.** Corrección de faltantes, duplicados, errores de formato y conflictos entre fuentes.
4. **Estandarización.** Organización en formato *tidy data* (Wickham, 2014) con diccionario de datos.
5. **Control de calidad.** Medición de completitud, exactitud, consistencia y actualidad.
"""
    )
with c2:
    seccion("Ficha del conjunto de datos")
    st.markdown(
        """
| | |
|---|---|
| **Cobertura geográfica** | Bucaramanga, Santander |
| **Fuentes** | Acuerdos municipales, Secretaría de Hacienda, CHIP (CGN) |
| **Formato** | CSV (UTF-8) |
| **Licencia** | CC BY 4.0 |
| **Frecuencia de actualización** | Anual |
| **Marco normativo** | Ley 1712 de 2014 · Res. MinTIC 1519 de 2020 |
"""
    )

seccion("Diccionario de datos")
for nombre, tabla in TABLAS.items():
    with st.expander(f"{nombre}.csv — {tabla.descripcion}"):
        st.caption(f"Llave: {', '.join(tabla.llave)}")
        st.dataframe(diccionario(tabla), hide_index=True, use_container_width=True)

seccion("Autores")
st.markdown(
    "Juan Esteban Hernández Esparza · Smichell Steve Contreras Ortiz  \n"
    "Dirección: Yuli Andrea Álvarez Pizarro · Codirección: Sandra Milena López Ortiz  \n"
    "Tecnología en Desarrollo de Sistemas Informáticos — Unidades Tecnológicas de Santander"
)
pie_pagina()
