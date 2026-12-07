import argparse
import time
from asyncua.sync import Server

def run_opcua_server(port=4840, runtime_sec=0):

    # arrancamos el servidor
    server = Server()

    # configuramos el endpoint del servidor OPC-UA
    endpoint = f"opc.tcp://localhost:{port}/freeopcua/server/"
    server.set_endpoint(endpoint)

    uri = "http://localhost/mynamespace"
    idx = server.register_namespace(uri)

    objects_folder = server.get_objects_node()
    robot_objects = objects_folder.add_object(idx, "Robot1")

    r1_pos_x = robot_objects.add_variable(idx, "R1_PosX", 0.0)
    r1_pos_y = robot_objects.add_variable(idx, "R1_PosY", 0.0)
    bateria = robot_objects.add_variable(idx, "R1_Bateria", 100.0)
    temp_motor = robot_objects.add_variable(idx, "R1_TempMotor", 25.0)
    estado = robot_objects.add_variable(idx, "R1_Estado", "MOVING")

    planta_objects = objects_folder.add_object(idx, "Planta")
    planta_temp = planta_objects.add_variable(idx, "Planta_Temp", 22.0)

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
                print(f"[OPC UA SERVER] Límite de tiempo alcanzado ({runtime_sec} s).")
                break
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[OPC UA SERVER] Deteniendo servidor por el usuario...")
    finally:
        server.stop()
        print("[OPC UA SERVER] Servidor detenido correctamente.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Servidor de datos OPC UA (EOII)")
    parser.add_argument("--port", type=int, default=4840, help="Puerto de escucha TCP para el servidor OPC UA",)
    parser.add_argument("--runtime", type=int, default=0, help="Tiempo máximo de ejecución en segundos (0 = sin fin)",)

    args = parser.parse_args()

    run_opcua_server(port=args.port, runtime_sec=args.runtime)