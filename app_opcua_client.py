# IMPORTS
import time
import random
import argparse
from asyncua.sync import Client

# Variables fijas:
uri = "urn:freeopcua:python:server"  # namespace registrado por el servidor

# CÓDIGO


def run_opcua_client(port=4840, num_iter=360):
    url = f"opc.tcp://127.0.0.1:{port}/freeopcua/server/"
    estados_leidos = []  # lista que devuelve la función

    with Client(url) as client:
        print(f"[CLIENTE OPC UA] Conectado a {url}")

        # Índice del namespace (no suponemos que vale 2)
        idx = client.get_namespace_index(uri)

        # Nodos de Robot1
        var_posx = client.nodes.root.get_child(
            ["0:Objects", f"{idx}:Robot1", f"{idx}:R1Pos_x"])
        var_posy = client.nodes.root.get_child(
            ["0:Objects", f"{idx}:Robot1", f"{idx}:R1Pos_y"])
        var_bateria = client.nodes.root.get_child(
            ["0:Objects", f"{idx}:Robot1", f"{idx}:Bateria"])
        var_temp_motor = client.nodes.root.get_child(
            ["0:Objects", f"{idx}:Robot1", f"{idx}:TempMotor"])
        var_estado = client.nodes.root.get_child(
            ["0:Objects", f"{idx}:Robot1", f"{idx}:Estado"])

        # Nodo de la planta (temperatura ambiente)
        var_temp_planta = client.nodes.root.get_child(
            ["0:Objects", f"{idx}:PlantaIndustrial", f"{idx}:Temperatura"])

        temp_ambiente = 20.0
        estado_anterior = None
        count = 0

        try:
            while num_iter == 0 or count < num_iter:
                # (1) Escribir la temperatura ambiente simulada
                temp_ambiente += random.uniform(-0.3, 0.3)
                temp_ambiente = round(min(max(temp_ambiente, 15.0), 30.0), 1)
                var_temp_planta.write_value(temp_ambiente)

                # (2) Leer las cinco variables de Robot1
                pos_x = var_posx.read_value()
                pos_y = var_posy.read_value()
                bateria = var_bateria.read_value()
                temp_motor = var_temp_motor.read_value()
                estado = var_estado.read_value()
                estados_leidos.append(estado)

                # Marca si el estado es una alarma
                marca = "  <-- ALARMA" if estado.startswith("ALARM_") else ""
                print(
                    f"[CLIENTE OPC UA] Robot1 | pos=({pos_x}, {pos_y}) | "
                    f"Bateria={bateria}% | TempMotor={temp_motor}°C | "
                    f"Estado={estado} | T.ambiente={temp_ambiente}°C{marca}"
                )

                # (3) Aviso si el estado ha cambiado respecto al ciclo anterior
                if estado_anterior is not None and estado != estado_anterior:
                    print(f"[CAMBIO] Robot1: {estado_anterior} -> {estado}")
                estado_anterior = estado

                count += 1
                time.sleep(0.5)

        except KeyboardInterrupt:
            print("\n[CLIENTE OPC UA] Detenido por el usuario.")

    # Al salir del "with" se cierra la sesión automáticamente
    print(
        f"[CLIENTE OPC UA] Sesión cerrada. {len(estados_leidos)} estados leídos.")
    return estados_leidos


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Cliente OPC UA de la celda (EOII)")
    parser.add_argument("--port", type=int, default=4840,
                        help="Puerto del servidor OPC UA")
    parser.add_argument("--num-iter", type=int, default=360,
                        help="Número de ciclos (0 = sin fin)")

    args = parser.parse_args()

    run_opcua_client(port=args.port, num_iter=args.num_iter)
