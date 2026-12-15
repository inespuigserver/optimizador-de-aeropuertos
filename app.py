import streamlit as st

from vista_puertas import mostrar_asignacion_puertas

from vista_rutas import mostrar_rutas

from vista_operaciones import mostrar_operaciones

st.set_page_config(
    page_title="Optimizador de aeropuertos",
    layout="wide",
)

st.html(
    """
<style>
.cabecera-aeropuerto {
    padding: clamp(1.5rem, 4vw, 2.75rem);
    border: 1px solid #28485e;
    border-radius: 1.15rem;
    color: #f4faff;
    background:
        radial-gradient(ellipse at 100% 0%, #145b62 0%, transparent 57%),
        linear-gradient(125deg, #10243b, #16394e);
    box-shadow: 0 12px 30px rgba(13, 36, 58, 0.13);
}
.cabecera-aeropuerto h1 {
    color: #f4faff;
    font-size: clamp(1.85rem, 4.6vw, 3.15rem);
    line-height: 1.1;
    letter-spacing: -0.045em;
    margin: 0;
    padding: 0;
}

.cabecera-aeropuerto p {
    color: #d9e7f2;
    margin: 0.6rem 0 0;
    font-size: 1.05rem;
}
</style>
<header class="cabecera-aeropuerto">
    <h1>Optimizador de aeropuertos</h1>
    <p>Planificación de vuelos y operaciones en tierra</p>
</header>
"""
)

tab_puertas, tab_rutas, tab_operaciones = st.tabs(
    ["Puertas", "Rutas", "Operaciones"]
)

with tab_puertas:
    mostrar_asignacion_puertas()

with tab_rutas:
    mostrar_rutas()

with tab_operaciones:
    mostrar_operaciones()