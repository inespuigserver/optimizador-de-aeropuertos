import streamlit as st

from vista_puertas import mostrar_asignacion_puertas

from vista_rutas import mostrar_rutas

st.set_page_config(
    page_title="Optimizador de aeropuertos",
    layout="wide",
)

st.title("Optimizador de aeropuertos")

tab_puertas, tab_rutas, tab_conexiones, tab_operaciones = st.tabs(
    ["Puertas", "Rutas", "Conexiones", "Operaciones"]
)

with tab_puertas:
    mostrar_asignacion_puertas()

with tab_rutas:
    mostrar_rutas()

with tab_conexiones:
    st.info("Pendiente de integrar el módulo de conexiones entre vuelos.")

with tab_operaciones:
    st.info("Pendiente de integrar el módulo de operaciones en tierra.")