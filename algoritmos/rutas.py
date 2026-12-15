import csv
import time
from pathlib import Path


METROS_PUERTA_TRAMO = 5
METROS_ENTRE_TRAMOS = 20
METROS_ACCESO = 10


def crear_grafo():
    grafo = {
        "Entrada": {"Control": 100},
        "Control": {"Entrada": 100, "Tiendas": 60, "Restaurante": 80},
        "Tiendas": {"Control": 60, "Restaurante": 50, "T1": 50},
        "Restaurante": {"Control": 80, "Tiendas": 50, "T2": 40},
        "T1": {"Tiendas": 50, "T2": 90},
        "T2": {"Restaurante": 40, "T1": 90},
    }

    pasillos = {}
    archivo = Path(__file__).resolve().parents[1] / "datos" / "puertas.csv"
    with archivo.open(encoding="utf-8-sig", newline="") as datos:
        for fila in csv.DictReader(datos):
            puerta = f"Puerta {fila['id_puerta']}"
            terminal = fila["terminal"]
            numero = int(fila["tramo"])
            pasillo = pasillos.setdefault(terminal, [terminal])
            while len(pasillo) <= numero:
                anterior = pasillo[-1]
                tramo = f"{terminal} - Tramo {len(pasillo)}"
                metros = METROS_ACCESO if anterior == terminal else METROS_ENTRE_TRAMOS
                grafo[anterior][tramo] = metros
                grafo[tramo] = {anterior: metros}
                pasillo.append(tramo)

            tramo = pasillo[numero]
            grafo[tramo][puerta] = METROS_PUERTA_TRAMO
            grafo[puerta] = {tramo: METROS_PUERTA_TRAMO}

    return grafo


def dijkstra(grafo, inicio, destino):
    if inicio not in grafo or destino not in grafo:
        return [], float("inf")
    
    distancias = {}
    anteriores = {}
    pendientes = []

    for lugar in grafo:
        distancias[lugar] = float("inf")
        anteriores[lugar] = None
        pendientes.append(lugar)

    distancias[inicio] = 0

    while pendientes:
        actual = min(pendientes, key=lambda lugar: distancias[lugar])
        
        if distancias[actual] == float("inf"):
            break
        pendientes.remove(actual)

        if actual == destino:
            break

        for vecino, distancia in grafo[actual].items():
            nueva_distancia = distancias[actual] + distancia

            if nueva_distancia < distancias[vecino]:
                distancias[vecino] = nueva_distancia
                anteriores[vecino] = actual
    
    ruta = []
    actual = destino

    while actual is not None:
        ruta.insert(0, actual)
        actual = anteriores[actual]

    if distancias[destino] == float("inf"):
        return [], float("inf")

    return ruta, distancias[destino]



def floyd_warshall(grafo):

    distancias = {}

    for origen in grafo:
        distancias[origen] = {}

        for destino in grafo:
            if origen == destino: distancias[origen][destino] = 0
            elif destino in grafo[origen]: distancias[origen][destino] = grafo[origen][destino]
            else: distancias[origen][destino] = float("inf")

    for intermedio in grafo:
        for origen in grafo:
            for destino in grafo:

                nueva_distancia = (distancias[origen][intermedio]+ distancias[intermedio][destino])

                if nueva_distancia < distancias[origen][destino]:
                    distancias[origen][destino] = nueva_distancia
    
    return distancias



def comparar_algoritmos(grafo):

    repeticiones = 1000

    inicio = time.perf_counter()

    for _ in range(repeticiones):
        for origen in grafo:
            for destino in grafo:
                dijkstra(grafo, origen, destino)

    tiempo_dijkstra = (time.perf_counter() - inicio) / repeticiones
    inicio = time.perf_counter()

    for _ in range(repeticiones):
        floyd_warshall(grafo)

    tiempo_floyd = (time.perf_counter() - inicio) / repeticiones

    print("\nComparacion de eficiencia:")
    print("Tiempo medio Dijkstra:", tiempo_dijkstra, "segundos")
    print("Tiempo medio Floyd-Warshall:", tiempo_floyd, "segundos")



if __name__ == "__main__":
    grafo = crear_grafo()
    print("Grafo del aeropuerto:")
    for lugar in grafo:
        print(lugar, "->", grafo[lugar])
    
    ruta, distancia = dijkstra(grafo, "Entrada", "Puerta P01")

    print("Ruta mas corta:", ruta)
    print("Distancia total:", distancia, "metros")
    
    distancias = floyd_warshall(grafo)

    print("\nDistancias minimas entre ubicaciones:")

    for origen in distancias:
        for destino in distancias[origen]:
            print(origen, "->", destino, ":", distancias[origen][destino], "metros")
    comparar_algoritmos(grafo)
