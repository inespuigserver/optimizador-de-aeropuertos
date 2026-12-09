from pathlib import Path
import pandas as pd
import streamlit as st

from algoritmos.asignacion import asignar_puertas_hungaro


ESTILOS = """
<style>
.st-key-vista_puertas .puertas-cabecera {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 1.5rem;
    padding: clamp(1.5rem, 4vw, 2.75rem);
    border: 1px solid #28485e;
    border-radius: 1.15rem;
    color: #f4faff;
    background:
        radial-gradient(ellipse at 100% 0%, #145b62 0%, transparent 57%),
        linear-gradient(125deg, #10243b, #16394e);
    box-shadow: 0 12px 30px rgba(13, 36, 58, 0.13);
}
.st-key-vista_puertas .puertas-cabecera h1 {
    color: #f4faff;
    font-size: clamp(1.85rem, 4.6vw, 3.15rem);
    line-height: 1.1;
    letter-spacing: -0.045em;
    margin: 0;
    padding: 0;
}
.st-key-vista_puertas .puertas-fecha {
    color: #b6f1e7;
    font-size: 0.78rem;
    font-weight: 650;
    letter-spacing: 0.11em;
    margin: 0 0 0.6rem;
    text-transform: uppercase;
}
.st-key-vista_puertas .puertas-margen {
    border-left: 2px solid #73d6c6;
    color: #d9e7f2;
    padding: 0.1rem 0 0.1rem 0.85rem;
    font-size: 0.83rem;
}
.st-key-vista_puertas .puertas-margen strong {
    display: block;
    color: #f4faff;
    margin-top: 0.2rem;
    font-size: 1.3rem;
}
.st-key-vista_puertas .puertas-indicadores {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 10rem), 1fr));
    gap: 0.8rem;
    margin: 0.4rem 0 0.8rem;
}
.st-key-vista_puertas .puertas-indicador {
    background: #f6f9fc;
    border: 1px solid #dce5ed;
    border-radius: 0.85rem;
    padding: 0.95rem 1.15rem;
}
.st-key-vista_puertas .puertas-indicador span {
    color: #42586c;
    font-size: 0.84rem;
}
.st-key-vista_puertas .puertas-indicador strong {
    display: block;
    margin-top: 0.2rem;
    color: #173a53;
    font-size: 1.8rem;
    font-variant-numeric: tabular-nums;
    line-height: 1.2;
}
.st-key-vista_puertas .puertas-indicador .puertas-valor-alerta { color: #a44023; }
.st-key-vista_puertas .puertas-indicador .puertas-valor-correcto { color: #106457; }
</style>
"""

MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def mostrar_plano_puertas(vuelos_asignados, puertas):
    from html import escape

    vuelos_por_puerta = {
        puerta: grupo.sort_values("inicio_ocupacion")
        for puerta, grupo in vuelos_asignados.groupby("id_puerta")
    }

    terminales = []
    for terminal, puertas_terminal in puertas.groupby("terminal", sort=True):
        tarjetas = []

        for puerta in puertas_terminal["id_puerta"].sort_values():
            vuelos_puerta = vuelos_por_puerta.get(puerta)
            etiquetas = []

            if vuelos_puerta is not None:
                for vuelo in vuelos_puerta.itertuples(index=False):
                    horario = f"{vuelo.inicio_ocupacion:%H:%M}–{vuelo.fin_ocupacion:%H:%M}"
                    detalle = escape(f"{horario} · {vuelo.tipo_vuelo}", quote=True)
                    clase = "fuera-schengen" if vuelo.tipo_vuelo == "No Schengen" else "schengen"
                    etiquetas.append(
                        f'<li class="{clase}" title="{detalle}">{escape(str(vuelo.id_vuelo))}</li>'
                    )

            contenido = (
                f'<ul class="plano-vuelos">{"".join(etiquetas)}</ul>'
                if etiquetas
                else '<p class="plano-vacia">Sin vuelos asignados</p>'
            )
            tarjetas.append(
                f'<article class="plano-puerta"><h4>Puerta {escape(str(puerta))}</h4>'
                f'{contenido}</article>'
            )

        mitad = (len(tarjetas) + 1) // 2
        terminales.append(
            f'<section class="plano-terminal"><h3>Terminal {escape(str(terminal))}</h3>'
            f'<div class="plano-fila">{"".join(tarjetas[:mitad])}</div>'
            '<div class="plano-pasillo">Pasillo de embarque</div>'
            f'<div class="plano-fila">{"".join(tarjetas[mitad:])}</div>'
            '</section>'
        )

    st.html(
        """
        <style>
        .plano-terminales { display: grid; gap: 1.25rem; }
        .plano-terminal {
            background: #e9f1f7;
            border: 1px solid #cddce8;
            border-radius: 1rem;
            padding: 1rem;
        }
        .plano-terminal h3 { margin: 0 0 .75rem; padding: 0; color: #16384f; }
        .plano-fila {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr));
            gap: .75rem;
        }
        .plano-puerta {
            background: #fff;
            border: 1px solid #cddce8;
            border-radius: .65rem;
            padding: .8rem;
        }
        .plano-puerta h4 { margin: 0 0 .6rem; padding: 0; color: #16384f; }
        .plano-pasillo {
            margin: .55rem 0;
            border-radius: .4rem;
            padding: .55rem;
            background: #23465e;
            color: #fff;
            text-align: center;
        }
        .plano-vuelos, .plano-leyenda {
            display: flex;
            flex-wrap: wrap;
            gap: .35rem;
            margin: 0;
            padding: 0;
            list-style: none;
        }
        .plano-leyenda { margin-bottom: .75rem; }
        .plano-vuelos li, .plano-leyenda span {
            border-radius: .3rem;
            padding: .12rem .45rem;
            font-size: .82rem;
            font-weight: 600;
        }
        .plano-terminal .schengen, .plano-leyenda .schengen {
            background: #d7eeec;
            color: #155756;
        }
        .plano-terminal .fuera-schengen, .plano-leyenda .fuera-schengen {
            background: #f9e6d9;
            color: #863f20;
        }
        .plano-vacia { margin: 0; color: #536a7b; }
        </style>
        <div class="plano-leyenda">
            <span class="schengen">Schengen</span>
            <span class="fuera-schengen">No Schengen</span>
        </div>
        """
        + '<div class="plano-terminales">'
        + "".join(terminales)
        + "</div>"
    )


def mostrar_asignacion_puertas():
    ruta_datos = Path(__file__).resolve().parent / "datos"

    vuelos = pd.read_csv(
        ruta_datos / "vuelos.csv",
        parse_dates=["inicio_ocupacion", "fin_ocupacion"],
    )
    puertas = pd.read_csv(ruta_datos / "puertas.csv")

    margen_minutos = st.slider(
        "Margen mínimo entre vuelos en la misma puerta (min)",
        min_value=0,
        max_value=30,
        value=10,
        step=5,
    )

    resultado = asignar_puertas_hungaro(
        vuelos, puertas, margen_minutos=margen_minutos
    )

    tabla = vuelos.merge(resultado, on="id_vuelo", validate="one_to_one")
    tabla = tabla.sort_values(["inicio_ocupacion", "id_vuelo"])

    fecha_inicio = tabla["inicio_ocupacion"].min()
    fecha_fin = tabla["fin_ocupacion"].max()
    jornada_unica = False
    periodo = "Sin vuelos programados"

    if pd.notna(fecha_inicio) and pd.notna(fecha_fin):
        jornada_unica = fecha_inicio.date() == fecha_fin.date()
        if jornada_unica:
            mes = MESES[fecha_inicio.month - 1]
            periodo = f"{fecha_inicio.day} {mes} {fecha_inicio.year}"
        else:
            periodo = f"{fecha_inicio:%d/%m/%Y} – {fecha_fin:%d/%m/%Y}"

    asignados = int(tabla["id_puerta"].notna().sum())
    pendientes = len(tabla) - asignados
    total_puertas = len(puertas)
    puertas_utilizadas = tabla["id_puerta"].nunique()
    clase_pendientes = "puertas-valor-alerta" if pendientes else "puertas-valor-correcto"

    columnas = [
        "id_vuelo",
        "id_puerta",
        "inicio_ocupacion",
        "fin_ocupacion",
        "tamano_avion",
        "tipo_vuelo",
    ]
    vista = tabla[columnas].copy()
    vista["tipo_vuelo"] = vista["tipo_vuelo"].replace(
        {"SCHENGEN": "Schengen", "NO_SCHENGEN": "No Schengen"}
    )

    vuelos_asignados = vista.dropna(subset=["id_puerta"])
    vista["id_puerta"] = vista["id_puerta"].fillna("Sin asignar")
    formato_hora = "HH:mm" if jornada_unica else "DD/MM/YYYY HH:mm"

    with st.container(key="vista_puertas"):
        st.markdown(ESTILOS, unsafe_allow_html=True)
        st.markdown(
            f"""
<header class="puertas-cabecera">
    <div>
        <p class="puertas-fecha">{periodo}</p>
        <h1>Asignación de puertas</h1>
    </div>
    <div class="puertas-margen">Margen entre vuelos<strong>{margen_minutos} min</strong></div>
</header>
<div class="puertas-indicadores">
    <div class="puertas-indicador"><span>Vuelos asignados</span><strong>{asignados}</strong></div>
    <div class="puertas-indicador"><span>Vuelos sin puerta</span>
        <strong class="{clase_pendientes}">{pendientes}</strong>
    </div>
    <div class="puertas-indicador"><span>Puertas utilizadas</span>
        <strong>{puertas_utilizadas} / {total_puertas}</strong>
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

        st.subheader("Plano de puertas")
        mostrar_plano_puertas(vuelos_asignados, puertas)

        st.subheader("Detalle de asignaciones")
        st.dataframe(
            vista,
            hide_index=True,
            height=460,
            column_config={
                "id_vuelo": "Vuelo",
                "id_puerta": "Puerta",
                "inicio_ocupacion": st.column_config.DatetimeColumn(
                    "Desde", format=formato_hora
                ),
                "fin_ocupacion": st.column_config.DatetimeColumn(
                    "Hasta", format=formato_hora
                ),
                "tamano_avion": "Tamaño",
                "tipo_vuelo": "Tipo de vuelo",
            },
        )