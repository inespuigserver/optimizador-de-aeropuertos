from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import time
import pandas as pd


PESOS_TIPO_OPERACION = {
    "EMBARQUE": 3,
    "DESEMBARQUE": 2,
    "LIMPIEZA": 1,
}

PESOS_TAMANO_AVION = {
    "L": 3,
    "M": 2,
    "S": 1,
}


@dataclass(order=True)
class OperacionPriorizada:
    """Elemento comparable para Max-Heap (ordenado por mayor prioridad)."""

    clave_orden: tuple = field(init=False, repr=False)
    prioridad: int
    id_operacion: str
    id_vuelo: str
    tipo_operacion: str
    inicio_programado: pd.Timestamp
    duracion_min: int
    tamano_avion: str = "M"
    tipo_vuelo: str = "SCHENGEN"
    pasajeros_conexion: int = 0
    urgencia_temporal: int = 0

    def __post_init__(self) -> None:
        # Mayor prioridad primero; en caso de empate, la más temprana primero
        # y finalmente desempate determinista por id_operacion.
        self.clave_orden = (
            self.prioridad,
            -self.inicio_programado.value,
            -int("".join(ch for ch in self.id_operacion if ch.isdigit()) or 0),
        )


class MaxHeapOperaciones:
    """Implementación propia de Cola de Prioridad mediante montículo binario máximo."""

    def __init__(self, elementos: list[OperacionPriorizada] | None = None) -> None:
        self._heap: list[OperacionPriorizada] = []
        if elementos:
            self._heap = list(elementos)
            self._construir_heap()

    def __len__(self) -> int:
        return len(self._heap)

    def esta_vacia(self) -> bool:
        return len(self._heap) == 0

    def ver_siguiente(self) -> OperacionPriorizada | None:
        return self._heap[0] if self._heap else None

    def insertar(self, operacion: OperacionPriorizada) -> None:
        self._heap.append(operacion)
        self._flotar(len(self._heap) - 1)

    def extraer_max(self) -> OperacionPriorizada | None:
        if not self._heap:
            return None
        if len(self._heap) == 1:
            return self._heap.pop()

        maximo = self._heap[0]
        self._heap[0] = self._heap.pop()
        self._hundir(0)
        return maximo

    def vaciar_ordenado(self) -> list[OperacionPriorizada]:
        copia = MaxHeapOperaciones(self._heap)
        resultado: list[OperacionPriorizada] = []
        while not copia.esta_vacia():
            item = copia.extraer_max()
            if item is not None:
                resultado.append(item)
        return resultado

    def _construir_heap(self) -> None:
        for idx in range((len(self._heap) // 2) - 1, -1, -1):
            self._hundir(idx)

    def _flotar(self, idx: int) -> None:
        while idx > 0:
            padre = (idx - 1) // 2
            if self._heap[idx] > self._heap[padre]:
                self._heap[idx], self._heap[padre] = self._heap[padre], self._heap[idx]
                idx = padre
            else:
                break

    def _hundir(self, idx: int) -> None:
        n = len(self._heap)
        while True:
            mayor = idx
            izq = 2 * idx + 1
            der = 2 * idx + 2

            if izq < n and self._heap[izq] > self._heap[mayor]:
                mayor = izq
            if der < n and self._heap[der] > self._heap[mayor]:
                mayor = der

            if mayor != idx:
                self._heap[idx], self._heap[mayor] = self._heap[mayor], self._heap[idx]
                idx = mayor
            else:
                break


def calcular_prioridad_operacion(
    tipo_operacion: str,
    inicio_programado: pd.Timestamp,
    duracion_min: int,
    tamano_avion: str = "M",
    tipo_vuelo: str = "SCHENGEN",
    pasajeros_conexion: int = 0,
    referencia_tiempo: pd.Timestamp | None = None,
) -> tuple[int, int]:
    """
    Calcula la prioridad numérica (escala 1..10) y el componente de urgencia temporal
    de una operación aeroportuaria en tierra.
    """
    peso_tipo = PESOS_TIPO_OPERACION.get(str(tipo_operacion).upper(), 1)
    peso_avion = PESOS_TAMANO_AVION.get(str(tamano_avion).upper(), 2)
    bonus_no_schengen = 1 if str(tipo_vuelo).upper() == "NO_SCHENGEN" else 0
    bonus_conexiones = min(2, pasajeros_conexion // 20)

    urgencia_temporal = 0
    if referencia_tiempo is not None and pd.notna(inicio_programado):
        minutos_restantes = (inicio_programado - referencia_tiempo).total_seconds() / 60.0
        if minutos_restantes <= 0:
            urgencia_temporal = 3
        elif minutos_restantes <= 30:
            urgencia_temporal = 2
        elif minutos_restantes <= 60:
            urgencia_temporal = 1

    # Penalización leve si una operación muy larga requiere iniciarse cuanto antes
    bonus_duracion = 1 if duracion_min >= 20 and peso_tipo == 3 else 0

    puntuacion = (
        peso_tipo
        + peso_avion
        + bonus_no_schengen
        + bonus_conexiones
        + urgencia_temporal
        + bonus_duracion
    )
    prioridad = max(1, min(10, int(puntuacion)))
    return prioridad, urgencia_temporal


def preparar_operaciones_priorizadas(
    operaciones: pd.DataFrame,
    vuelos: pd.DataFrame | None = None,
    conexiones: pd.DataFrame | None = None,
    referencia_tiempo: pd.Timestamp | None = None,
) -> list[OperacionPriorizada]:
    """Enriquece el DataFrame de operaciones con datos de vuelos y conexiones."""
    df = operaciones.copy()
    df["inicio_programado"] = pd.to_datetime(df["inicio_programado"])

    if referencia_tiempo is None and not df.empty:
        referencia_tiempo = df["inicio_programado"].min()

    if vuelos is not None and not vuelos.empty:
        cols_vuelo = [c for c in ["id_vuelo", "tamano_avion", "tipo_vuelo"] if c in vuelos.columns]
        df = df.merge(vuelos[cols_vuelo].drop_duplicates("id_vuelo"), on="id_vuelo", how="left")
    else:
        df["tamano_avion"] = "M"
        df["tipo_vuelo"] = "SCHENGEN"

    df["tamano_avion"] = df["tamano_avion"].fillna("M")
    df["tipo_vuelo"] = df["tipo_vuelo"].fillna("SCHENGEN")

    if conexiones is not None and not conexiones.empty and "id_vuelo_salida" in conexiones.columns:
        pax_por_vuelo = (
            conexiones.groupby("id_vuelo_salida", as_index=False)["pasajeros"]
            .sum()
            .rename(columns={"id_vuelo_salida": "id_vuelo", "pasajeros": "pasajeros_conexion"})
        )
        df = df.merge(pax_por_vuelo, on="id_vuelo", how="left")
    else:
        df["pasajeros_conexion"] = 0

    df["pasajeros_conexion"] = df["pasajeros_conexion"].fillna(0).astype(int)

    lista_operaciones: list[OperacionPriorizada] = []
    for fila in df.itertuples(index=False):
        prioridad, urgencia = calcular_prioridad_operacion(
            tipo_operacion=fila.tipo_operacion,
            inicio_programado=fila.inicio_programado,
            duracion_min=int(fila.duracion_min),
            tamano_avion=fila.tamano_avion,
            tipo_vuelo=fila.tipo_vuelo,
            pasajeros_conexion=int(fila.pasajeros_conexion),
            referencia_tiempo=referencia_tiempo,
        )
        lista_operaciones.append(
            OperacionPriorizada(
                prioridad=prioridad,
                id_operacion=str(fila.id_operacion),
                id_vuelo=str(fila.id_vuelo),
                tipo_operacion=str(fila.tipo_operacion),
                inicio_programado=fila.inicio_programado,
                duracion_min=int(fila.duracion_min),
                tamano_avion=str(fila.tamano_avion),
                tipo_vuelo=str(fila.tipo_vuelo),
                pasajeros_conexion=int(fila.pasajeros_conexion),
                urgencia_temporal=urgencia,
            )
        )

    return lista_operaciones


def quick_sort_operaciones(lista: list[OperacionPriorizada]) -> list[OperacionPriorizada]:
    """Ordena operaciones de mayor a menor prioridad usando Quick Sort."""
    if len(lista) <= 1:
        return list(lista)

    pivote = lista[len(lista) // 2]
    mayores = [x for x in lista if x > pivote]
    iguales = [x for x in lista if x == pivote]
    menores = [x for x in lista if x < pivote]

    return quick_sort_operaciones(mayores) + iguales + quick_sort_operaciones(menores)


def merge_sort_operaciones(lista: list[OperacionPriorizada]) -> list[OperacionPriorizada]:
    """Ordena operaciones de mayor a menor prioridad usando Merge Sort."""
    if len(lista) <= 1:
        return list(lista)

    mitad = len(lista) // 2
    izquierda = merge_sort_operaciones(lista[:mitad])
    derecha = merge_sort_operaciones(lista[mitad:])

    return _mezclar_listas(izquierda, derecha)


def _mezclar_listas(
    izq: list[OperacionPriorizada], der: list[OperacionPriorizada]
) -> list[OperacionPriorizada]:
    resultado: list[OperacionPriorizada] = []
    i = 0
    j = 0

    while i < len(izq) and j < len(der):
        if izq[i] >= der[j]:
            resultado.append(izq[i])
            i += 1
        else:
            resultado.append(der[j])
            j += 1

    resultado.extend(izq[i:])
    resultado.extend(der[j:])
    return resultado


def comparar_algoritmos_prioridad(
    lista_operaciones: list[OperacionPriorizada],
    repeticiones: int = 25,
) -> pd.DataFrame:
    """
    Compara tiempos de ejecución y complejidad teórica entre:
    - Max-Heap (construcción + extracción completa)
    - Quick Sort
    - Merge Sort
    Además mide la operación incremental (inserción + extracción del máximo).
    """
    if not lista_operaciones:
        return pd.DataFrame(
            columns=[
                "Algoritmo",
                "Complejidad_Construccion_Orden",
                "Complejidad_Siguiente_Op",
                "Tiempo_Total_ms",
                "Tiempo_Extraccion_1_Op_us",
            ]
        )

    # 1. Max-Heap completo
    t0 = time.perf_counter()
    for _ in range(repeticiones):
        heap = MaxHeapOperaciones(lista_operaciones)
        _ = heap.vaciar_ordenado()
    t_heap_total = ((time.perf_counter() - t0) / repeticiones) * 1000.0

    # 2. Quick Sort completo
    t0 = time.perf_counter()
    for _ in range(repeticiones):
        _ = quick_sort_operaciones(lista_operaciones)
    t_qs_total = ((time.perf_counter() - t0) / repeticiones) * 1000.0

    # 3. Merge Sort completo
    t0 = time.perf_counter()
    for _ in range(repeticiones):
        _ = merge_sort_operaciones(lista_operaciones)
    t_ms_total = ((time.perf_counter() - t0) / repeticiones) * 1000.0

    # Medición incremental (atender / insertar 1 operación)
    muestra = lista_operaciones[0]
    heap_base = MaxHeapOperaciones(lista_operaciones)
    t0 = time.perf_counter()
    for _ in range(repeticiones * 20):
        heap_base.insertar(muestra)
        _ = heap_base.extraer_max()
    t_heap_inc = ((time.perf_counter() - t0) / (repeticiones * 20)) * 1_000_000.0

    t0 = time.perf_counter()
    for _ in range(repeticiones):
        lista_tmp = list(lista_operaciones) + [muestra]
        ordenada = quick_sort_operaciones(lista_tmp)
        _ = ordenada.pop(0)
    t_qs_inc = ((time.perf_counter() - t0) / repeticiones) * 1_000_000.0

    t0 = time.perf_counter()
    for _ in range(repeticiones):
        lista_tmp = list(lista_operaciones) + [muestra]
        ordenada = merge_sort_operaciones(lista_tmp)
        _ = ordenada.pop(0)
    t_ms_inc = ((time.perf_counter() - t0) / repeticiones) * 1_000_000.0

    return pd.DataFrame(
        [
            {
                "Algoritmo": "Max-Heap (Cola de Prioridad)",
                "Complejidad_Construccion_Orden": "O(n) construir / O(n log n) vaciar",
                "Complejidad_Siguiente_Op": "O(log n)",
                "Tiempo_Total_ms": round(t_heap_total, 4),
                "Tiempo_Extraccion_1_Op_us": round(t_heap_inc, 2),
            },
            {
                "Algoritmo": "Quick Sort",
                "Complejidad_Construccion_Orden": "O(n log n) promedio",
                "Complejidad_Siguiente_Op": "O(n log n) al reordenar",
                "Tiempo_Total_ms": round(t_qs_total, 4),
                "Tiempo_Extraccion_1_Op_us": round(t_qs_inc, 2),
            },
            {
                "Algoritmo": "Merge Sort",
                "Complejidad_Construccion_Orden": "O(n log n) garantizado",
                "Complejidad_Siguiente_Op": "O(n log n) al reordenar",
                "Tiempo_Total_ms": round(t_ms_total, 4),
                "Tiempo_Extraccion_1_Op_us": round(t_ms_inc, 2),
            },
        ]
    )


def operaciones_a_dataframe(operaciones: list[OperacionPriorizada]) -> pd.DataFrame:
    """Convierte una lista de OperacionPriorizada en DataFrame legible."""
    return pd.DataFrame(
        [
            {
                "id_operacion": op.id_operacion,
                "id_vuelo": op.id_vuelo,
                "tipo_operacion": op.tipo_operacion,
                "inicio_programado": op.inicio_programado,
                "duracion_min": op.duracion_min,
                "tamano_avion": op.tamano_avion,
                "tipo_vuelo": op.tipo_vuelo,
                "pasajeros_conexion": op.pasajeros_conexion,
                "prioridad": op.prioridad,
            }
            for op in operaciones
        ]
    )


if __name__ == "__main__":
    ruta_datos = Path(__file__).resolve().parents[1] / "datos"
    df_ops = pd.read_csv(ruta_datos / "operaciones.csv")
    df_vuelos = pd.read_csv(ruta_datos / "vuelos.csv")
    df_conexiones = pd.read_csv(ruta_datos / "conexiones.csv")

    ops = preparar_operaciones_priorizadas(df_ops, df_vuelos, df_conexiones)
    heap = MaxHeapOperaciones(ops)
    print(f"Total operaciones cargadas en Heap: {len(heap)}")
    siguiente = heap.ver_siguiente()
    if siguiente:
        print(
            f"Operación más prioritaria: {siguiente.id_operacion} "
            f"({siguiente.tipo_operacion} - Vuelo {siguiente.id_vuelo}) "
            f"-> Prioridad {siguiente.prioridad}/10"
        )
    print("
Comparativa de tiempos:")
    print(comparar_algoritmos_prioridad(ops).to_string(index=False))
