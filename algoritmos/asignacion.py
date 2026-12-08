from pathlib import Path
import pandas as pd
from scipy.optimize import linear_sum_assignment

ruta_datos = Path(__file__).resolve().parents[1] / "datos"

vuelos = pd.read_csv(
    ruta_datos / "vuelos.csv",
    parse_dates=["inicio_ocupacion", "fin_ocupacion"],
)
puertas = pd.read_csv(ruta_datos / "puertas.csv")
conexiones = pd.read_csv(ruta_datos / "conexiones.csv")
operaciones = pd.read_csv(ruta_datos / "operaciones.csv")

print(f"Vuelos: {len(vuelos)} | Puertas: {len(puertas)}")
print(f"Conexiones: {len(conexiones)} | Operaciones: {len(operaciones)}")

ORDEN_TAMANOS = {"S": 1, "M": 2, "L": 3}


def puertas_compatibles(vuelo, puertas):
    tamano_avion = ORDEN_TAMANOS[vuelo["tamano_avion"]]

    cabe_el_avion = puertas["tamano_maximo"].map(ORDEN_TAMANOS) >= tamano_avion
    admite_el_tipo = puertas["tipo_admitido"].isin(
        [vuelo["tipo_vuelo"], "AMBOS"]
    )

    return puertas.loc[cabe_el_avion & admite_el_tipo, "id_puerta"].tolist()

def agrupar_vuelos(vuelos, margen):
    grupo = []
    fin_comun = None

    for vuelo in vuelos.sort_values("inicio_ocupacion").to_dict("records"):
        inicio = vuelo["inicio_ocupacion"]
        fin = vuelo["fin_ocupacion"] + margen

        if grupo and inicio >= fin_comun:
            yield grupo
            grupo = []
            fin_comun = None

        grupo.append(vuelo)
        fin_comun = fin if fin_comun is None else min(fin_comun, fin)

    if grupo:
        yield grupo


def asignar_puertas_hungaro(vuelos, puertas, margen_minutos=10):
    margen = pd.Timedelta(minutes=margen_minutos)
    lista_puertas = puertas.to_dict("records")
    libre_desde = {}
    asignaciones = []

    for grupo in agrupar_vuelos(vuelos, margen):
        coste_sin_puerta = 6 * len(grupo) + 1
        matriz = []

        for vuelo in grupo:
            compatibles = set(puertas_compatibles(vuelo, puertas))
            inicio = vuelo["inicio_ocupacion"]
            costes = []

            for puerta in lista_puertas:
                id_puerta = puerta["id_puerta"]
                libre = id_puerta not in libre_desde or inicio >= libre_desde[id_puerta]

                if id_puerta in compatibles and libre:
                    diferencia = (
                        ORDEN_TAMANOS[puerta["tamano_maximo"]]
                        - ORDEN_TAMANOS[vuelo["tamano_avion"]]
                    )
                    coste = 2 * diferencia + int(puerta["tipo_admitido"] == "AMBOS")
                else:
                    coste = coste_sin_puerta + 1

                costes.append(coste)

            matriz.append(costes + [coste_sin_puerta] * len(grupo))

        filas, columnas = linear_sum_assignment(matriz)

        for fila, columna in zip(filas, columnas):
            vuelo = grupo[fila]
            id_puerta = None

            if columna < len(lista_puertas):
                id_puerta = lista_puertas[columna]["id_puerta"]
                libre_desde[id_puerta] = vuelo["fin_ocupacion"] + margen

            asignaciones.append({
                "id_vuelo": vuelo["id_vuelo"],
                "id_puerta": id_puerta,
            })

    return pd.DataFrame(asignaciones, columns=["id_vuelo", "id_puerta"])


resultado = asignar_puertas_hungaro(vuelos, puertas)
print(resultado.head(10).to_string(index=False))
print("Vuelos asignados:", resultado["id_puerta"].notna().sum())
print("Vuelos sin puerta:", resultado["id_puerta"].isna().sum())

# Unimos cada asignación con los datos del vuelo y de la puerta.
revision = (
    resultado.dropna(subset=["id_puerta"])
    .merge(vuelos, on="id_vuelo", validate="one_to_one")
    .merge(puertas, on="id_puerta", validate="many_to_one")
    .sort_values(["id_puerta", "inicio_ocupacion"])
)

tamano_valido = (
    revision["tamano_avion"].map(ORDEN_TAMANOS)
    <= revision["tamano_maximo"].map(ORDEN_TAMANOS)
)
tipo_valido = (
    revision["tipo_admitido"].eq(revision["tipo_vuelo"])
    | revision["tipo_admitido"].eq("AMBOS")
)

fin_anterior = revision.groupby("id_puerta")["fin_ocupacion"].shift()
horario_valido = fin_anterior.isna() | (
    revision["inicio_ocupacion"] >= fin_anterior + pd.Timedelta(minutes=10)
)

print("Errores de tamaño:", (~tamano_valido).sum())
print("Errores de tipo Schengen:", (~tipo_valido).sum())
print("Conflictos de horario:", (~horario_valido).sum())

if __name__ == "__main__":
    pass