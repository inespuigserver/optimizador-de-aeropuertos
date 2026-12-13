from pathlib import Path

import pandas as pd
import streamlit as st

from algoritmos.prioridades import (
    MaxHeapOperaciones,
    comparar_algoritmos_prioridad,
    operaciones_a_dataframe,
    preparar_operaciones_priorizadas,
)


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
        st.metric(
            "Primera operación del filtro",
            f"{primera['tipo_operacion'].capitalize()} · {primera['id_vuelo']}",
        )
        st.caption(f"{len(tabla_filtrada)} de {len(tabla)} operaciones")

        st.dataframe(
            tabla_filtrada,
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

        st.dataframe(comparativa, hide_index=True)
        st.caption("La comparación usa todas las operaciones cargadas.")