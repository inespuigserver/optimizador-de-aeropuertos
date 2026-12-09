import streamlit as st
from algoritmos.rutas import crear_grafo, dijkstra, floyd_warshall


def mostrar_rutas():

    grafo = crear_grafo()

    st.header("Optimizacion de rutas del aeropuerto")
    st.write("Selecciona el punto de origen y el destino para calcular la ruta mas corta.")

    ubicaciones = list(grafo.keys())

    origen = st.selectbox("Punto de origen", ubicaciones)
    destino = st.selectbox("Punto de destino", ubicaciones, index=len(ubicaciones)-1)

    if st.button("Calcular ruta"):
        if origen == destino:
            st.warning("El origen y el destino deben ser diferentes.")
        else:
            ruta, distancia = dijkstra(grafo, origen, destino)

            if ruta:
                st.success("Ruta mas corta encontrada")
                st.write("Recorrido:")
                st.write(" → ".join(ruta))
                st.metric("Distancia total", str(distancia) + " metros")
            else:
                st.error("No existe una ruta entre estos puntos.")

    st.subheader("Distancias entre todas las ubicaciones")

    distancias = floyd_warshall(grafo)

    st.dataframe(distancias, use_container_width=True)