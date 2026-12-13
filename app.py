import streamlit as st

from vista_puertas import mostrar_asignacion_puertas

from vista_rutas import mostrar_rutas

from vista_operaciones import mostrar_operaciones

st.set_page_config(
    page_title="Optimizador de aeropuertos",
    layout="wide",
)

st.title("Optimizador de aeropuertos")

tab_puertas, tab_rutas, tab_operaciones = st.tabs(
    ["Puertas", "Rutas", "Operaciones"]
)

with tab_puertas:
    mostrar_asignacion_puertas()

with tab_rutas:
    mostrar_rutas()

with tab_operaciones:
    mostrar_operaciones()