from pathlib import Path

import pandas as pd
import streamlit as st

from algoritmos.prioridades import (
    MaxHeapOperaciones,
    comparar_algoritmos_prioridad,
    operaciones_a_dataframe,
    preparar_operaciones_priorizadas,
)


COLORES_TIPO = {
    "EMBARQUE": "background-color: rgba(13, 148, 136, 0.22)",
    "DESEMBARQUE": "background-color: rgba(59, 130, 246, 0.22)",
    "LIMPIEZA": "background-color: rgba(245, 158, 11, 0.22)",
}


def mostrar_operaciones():
    st.subheader("Priorización de operaciones en tierra")

    ruta_datos = Path(__file__).resolve().parent / "datos"

    operaciones = pd.read_csv(ruta_datos / "operaciones.csv")
    vuelos = pd.read_csv(ruta_datos / "vuelos.csv")
    conexiones = pd.read_csv(ruta_datos / "conexiones.csv")

    operaciones_priorizadas = preparar_operaciones_priorizadas(
        operaciones, vuelos, conexiones
    )

    if not operaciones_priorizadas:
        st.info("No hay operaciones para priorizar.")
        return

    cola = MaxHeapOperaciones(operaciones_priorizadas)
    tabla = operaciones_a_dataframe(cola.vaciar_ordenado())

    col_tipo, col_prioridad = st.columns(2)

    with col_tipo:
        tipos = sorted(tabla["tipo_operacion"].unique())
        tipo = st.selectbox("Tipo de operación", ["Todas", *tipos])

    with col_prioridad:
        prioridad_minima = st.slider("Prioridad mínima", 1, 10, 1)

    tabla_filtrada = tabla[tabla["prioridad"] >= prioridad_minima]

    if tipo != "Todas":
        tabla_filtrada = tabla_filtrada[
            tabla_filtrada["tipo_operacion"] == tipo
        ]

    if tabla_filtrada.empty:
        st.info("No hay operaciones que cumplan estos filtros.")
    else:
        primera = tabla_filtrada.iloc[0]
        with st.container(border=True):
            st.caption("Primera operación del filtro")
            st.markdown(
                f"### {primera['tipo_operacion'].capitalize()} · Vuelo {primera['id_vuelo']}"
            )
            st.markdown(
                f"Inicio previsto **{primera['inicio_programado']:%d/%m %H:%M}** "
                f"· :green-badge[Prioridad {primera['prioridad']}/10]"
            )

        st.caption(f"{len(tabla_filtrada)} de {len(tabla)} operaciones")

        st.dataframe(
            tabla_filtrada.style.map(COLORES_TIPO.get, subset=["tipo_operacion"]),
            hide_index=True,
            height=360,
            column_order=[
                "prioridad", "id_operacion", "id_vuelo", "tipo_operacion",
                "inicio_programado", "duracion_min", "tamano_avion",
                "tipo_vuelo", "pasajeros_conexion",
            ],
            column_config={
                "prioridad": st.column_config.ProgressColumn(
                    "Prioridad (1–10)", min_value=0, max_value=10
                ),
                "id_operacion": "Operación",
                "id_vuelo": "Vuelo",
                "tipo_operacion": "Tipo de operación",
                "inicio_programado": st.column_config.DatetimeColumn(
                    "Inicio previsto", format="DD/MM HH:mm"
                ),
                "duracion_min": "Duración (min)",
                "tamano_avion": "Tamaño del avión",
                "tipo_vuelo": "Tipo de vuelo",
                "pasajeros_conexion": "Pasajeros en conexión",
            },
        )

    st.subheader("Comparación de algoritmos")

    if st.button("Comparar algoritmos"):
        comparativa = comparar_algoritmos_prioridad(operaciones_priorizadas)
        comparativa = comparativa.rename(columns={
            "Complejidad_Construccion_Orden": "Complejidad del orden completo",
            "Complejidad_Siguiente_Op": "Complejidad al actualizar la cola",
            "Tiempo_Total_ms": "Orden completo (ms)",
            "Tiempo_Extraccion_1_Op_us": "Inserción y extracción (µs)",
        })

        tiempos = comparativa["Orden completo (ms)"]
        minimo = tiempos.min()

        def resaltar_fila(fila):
            estilo = "background-color: rgba(13, 148, 136, 0.22)"
            return [estilo if tiempos[fila.name] == minimo else ""] * len(fila)

        st.dataframe(comparativa.style.apply(resaltar_fila, axis=1), hide_index=True)
        st.caption(
            "Se resalta el menor tiempo de ordenación completa "
            "entre los algoritmos comparados con todas las operaciones cargadas."
        )
