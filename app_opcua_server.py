import argparse
import time
from asyncua.sync import Server


def run_opcua_server(port=4840, runtime_sec=0):

    # arrancamos el servidor
    server = Server()

    # configuramos el endpoint del servidor OPC-UA
    endpoint = f"opc.tcp://127.0.0.1:{port}/freeopcua/server/"
    server.set_endpoint(endpoint)

    uri = "urn:freeopcua:python:server"
    idx = server.register_namespace(uri)

    objects_folder = server.nodes.objects
    robot_objects = objects_folder.add_object(idx, "Robot1")

    # Variables de Robot1 (nombres y valores iniciales del enunciado)
    r1_pos_x = robot_objects.add_variable(idx, "R1Pos_x", 0.0)
    r1_pos_y = robot_objects.add_variable(idx, "R1Pos_y", 0.0)
    bateria = robot_objects.add_variable(idx, "Bateria", 100.0)
    temp_motor = robot_objects.add_variable(idx, "TempMotor", 0.0)
    estado = robot_objects.add_variable(idx, "Estado", "SIN_DATOS")

    # Objeto de la planta con la temperatura ambiente
    planta_objects = objects_folder.add_object(idx, "PlantaIndustrial")
    planta_temp = planta_objects.add_variable(idx, "Temperatura", 20.0)

    r1_pos_x.set_writable()
    r1_pos_y.set_writable()
    bateria.set_writable()
    temp_motor.set_writable()
    estado.set_writable()
    planta_temp.set_writable()

    server.start()
    print(f"[OPC UA SERVER] Servidor escuchando en: {endpoint}")
    print(f"[OPC UA SERVER] Namespace registrado con índice idx={idx}")

    start_time = time.time()
    try:
        while True:
            if runtime_sec > 0 and (time.time() - start_time) >= runtime_sec:
                print(
                    f"[OPC UA SERVER] Límite de tiempo alcanzado ({runtime_sec} s).")
                break
            time.sleep(1)

            # Mostramos el estado actual de Robot1 (lo escribe el bridge)
            print(
                f"[OPC UA SERVER] Robot1 | pos=({r1_pos_x.read_value():.2f}, "
                f"{r1_pos_y.read_value():.2f}) | Bateria={bateria.read_value():.1f}% | "
                f"TempMotor={temp_motor.read_value()}°C | Estado={estado.read_value()} | "
                f"T.ambiente={planta_temp.read_value()}°C"
            )
    except KeyboardInterrupt:
        print("\n[OPC UA SERVER] Deteniendo servidor por el usuario...")
    finally:
        server.stop()
        print("[OPC UA SERVER] Servidor detenido correctamente.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Servidor de datos OPC UA (EOII)")
    parser.add_argument("--port", type=int, default=4840,
                        help="Puerto de escucha TCP para el servidor OPC UA",)
    parser.add_argument("--runtime", type=int, default=0,
                        help="Tiempo máximo de ejecución en segundos (0 = sin fin)",)

    args = parser.parse_args()

    run_opcua_server(port=args.port, runtime_sec=args.runtime)
