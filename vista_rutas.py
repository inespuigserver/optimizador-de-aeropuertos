from math import isfinite

import pandas as pd
import streamlit as st

from algoritmos.rutas import crear_grafo, dijkstra, floyd_warshall


TERMINALES = {"T1": "Terminal 1", "T2": "Terminal 2"}


def nombre_ubicacion(punto):
    if punto in TERMINALES:
        return f"Acceso a {TERMINALES[punto]}"
    return punto


def etiquetas_ruta(ruta):
    etiquetas = []
    i = 0
    while i < len(ruta):
        punto = ruta[i]
        if punto in TERMINALES and i + 1 < len(ruta) and ruta[i + 1] in TERMINALES:
            origen = TERMINALES[punto]
            destino = TERMINALES[ruta[i + 1]]
            etiquetas.append(f"Traslado de {origen} a {destino}")
            i += 2
        else:
            etiquetas.append(nombre_ubicacion(punto))
            i += 1
    return etiquetas


def mostrar_rutas():
    grafo = crear_grafo()
    ubicaciones = list(grafo)

    st.header("Optimización de rutas del aeropuerto")
    st.write("Selecciona el origen y el destino para calcular la ruta más corta.")
    st.caption("Las distancias son simuladas y dependen del tramo de pasillo de cada puerta")
    origen = st.selectbox("Punto de origen", ubicaciones, format_func=nombre_ubicacion)
    destino = st.selectbox(
        "Punto de destino", ubicaciones, index=len(ubicaciones) - 1, format_func=nombre_ubicacion
    )

    if st.button("Calcular ruta"):
        if origen == destino:
            st.warning("El origen y el destino deben ser diferentes.")
        else:
            ruta, distancia = dijkstra(grafo, origen, destino)
            if ruta:
                st.subheader("Ruta más corta")
                st.markdown(" → ".join(f":green-badge[{punto}]" for punto in etiquetas_ruta(ruta)))
                st.metric("Distancia total", f"{distancia} m", border=True)
            else:
                st.error("No existe una ruta entre estos puntos.")

    st.subheader("Distancias mínimas entre ubicaciones (m)")
    st.caption("Matriz de Floyd-Warshall. Un color más intenso indica una distancia mayor.")
    distancias = pd.DataFrame(floyd_warshall(grafo))
    distancias.rename(index=nombre_ubicacion, columns=nombre_ubicacion, inplace=True)
    maximo = max((d for d in distancias.to_numpy().flat if isfinite(d)), default=0)

    def color_distancia(valor):
        if not isfinite(valor) or not maximo:
            return ""
        opacidad = 0.35 * valor / maximo
        return f"background-color: rgba(13, 148, 136, {opacidad:.3f})"

    tabla = distancias.style.map(color_distancia).format(
        lambda valor: f"{valor:g}" if isfinite(valor) else "—"
    )
    st.dataframe(tabla, width="stretch")
