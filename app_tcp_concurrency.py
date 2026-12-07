# IMPORTS
import threading
import socket
import json
import time
import argparse

# Variables fijas:
direccion_ip = "127.0.0.1"

# CÓDIGO


def evaluate_status(trama):
    temp_motor = trama.get("temp_motor", 0.0)
    battery = trama.get("battery", 100.0)

    if temp_motor > 40.0:
        return "ALARM_HIGH_TEMP"
    elif battery < 20.0:
        return "ALARM_LOW_BATTERY"
    else:
        return "NORMAL"


def send_json(conn, mensaje):
    conn.sendall((json.dumps(mensaje) + "\n").encode("utf-8"))


class MultithreadedTCPApp:
    def __init__(self, port=5000, num_iter=360, process_delay=0.0):
        self.port = port
        self.num_iter = num_iter
        self.process_delay = process_delay

    def client_handler_thread(self, conn, addr):
        print(f"[SERVIDOR TCP] Cliente conectado desde {addr}")
        count = 0

        try:
            # Lectura con makefile:
            with conn.makefile("r", encoding="utf-8") as lector:
                for linea in lector:
                    if self.num_iter > 0 and count >= self.num_iter:
                        break

                    linea_clean = linea.strip()
                    if not linea_clean:
                        continue

                    # Simulación de retardo de procesamiento si se pasa por CLI
                    if self.process_delay > 0:
                        time.sleep(self.process_delay)

                    try:
                        trama = json.loads(linea_clean)
                        robot_id = trama.get("robot_id", "DESCONOCIDO")
                        seq = trama.get("seq", 0)

                        server_status = evaluate_status(trama)

                        respuesta = {
                            "status": "ACK",
                            "robot_id": robot_id,
                            "seq": seq,
                            "server_status": server_status
                        }

                        print(
                            f"[Hilo {threading.current_thread().name}] "
                            f"Procesado seq={seq} del robot {robot_id} -> {server_status}"
                        )

                    # Si la trama no es un JSON válido:
                    except json.JSONDecodeError:
                        respuesta = {
                            "status": "NACK",
                            "reason": "INVALID_JSON"
                        }
                        print(
                            f"[Hilo {threading.current_thread().name}] Trama JSON inválida recibida")

                    # Enviamos el ACK/NACK por el socket de este cliente
                    send_json(conn, respuesta)

                    count += 1
        except Exception as e:
            print(f"[SERVIDOR TCP] Error atendiendo a {addr}: {e}")
        finally:
            print(f"[SERVIDOR TCP] Cerrando conexión con {addr}")
            conn.close()

    def run_application(self):
        servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        # Permite reutilizar el puerto rápidamente si cerramos el programa
        servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            servidor.bind((direccion_ip, self.port))
            servidor.listen(5)
            print(
                f"[SERVIDOR TCP] Escuchando en {direccion_ip} con puerto {self.port}...")

            while True:
                conexion, direccion = servidor.accept()
                print(f"[SERVIDOR TCP] Conexión establecida desde {direccion}")

                hilo_cliente = threading.Thread(
                    target=self.client_handler_thread,
                    args=(conexion, direccion)
                )
                hilo_cliente.start()

        except KeyboardInterrupt:
            print("[SERVIDOR TCP] Interrupción por teclado. Cerrando servidor...")
        finally:
            servidor.close()
            print("[SERVIDOR TCP] Servidor cerrado.")


def run_self_test(port, clients_count, process_delay):
    def cliente_prueba(client_id):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((direccion_ip, port))

        with sock.makefile("r", encoding="utf-8") as lector:
            trama_test = {
                "robot_id": f"TEST_Robot_{client_id}",
                "seq": 1,
                "battery": 50.0,
                "temp_motor": 30.0
            }

            sock.sendall((json.dumps(trama_test) + "\n").encode("utf-8"))

            respuesta = lector.readline()
            print(
                f"[Cliente de Prueba {client_id}] Reecibió: {respuesta.strip()}")

        sock.close()

    print(f"\n--- Ejecutando Self-Test con {clients_count} cliente(s) ---")
    hilos = []
    for i in range(clients_count):
        h = threading.Thread(target=cliente_prueba, args=(i + 1,))
        hilos.append(h)
        h.start()

    for h in hilos:
        h.join()
    print("--- Fin del Self-Test ---\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Servidor TCP concurrente de control (EOII)")
    parser.add_argument("--port", type=int, default=5000,
                        help="Puerto TCP de escucha")
    parser.add_argument("--num-iter", type=int, default=360,
                        help="Tramas máximas a atender por cliente (0 = sin fin)")
    parser.add_argument("--self-test", action="store_true",
                        help="Lanza un cliente de prueba interno")
    parser.add_argument("--clients", type=int, default=1,
                        help="Número de clientes de prueba concurrente (con --self-test)")
    parser.add_argument("--process-delay", type=float, default=0.0,
                        help="Segundos de retardo simulado por trama")

    args = parser.parse_args()

    app = MultithreadedTCPApp(
        port=args.port, num_iter=args.num_iter, process_delay=args.process_delay)

    # Si se activa el self-test, se lanza un hilo para el servidor y luego se ejecuta la prueba de clientes
    if args.self_test:
        hilo_servidor = threading.Thread(
            target=app.run_application, daemon=True)
        hilo_servidor.start()
        time.sleep(0.5)  # Breve pausa para dar tiempo a que se abra el socket

        run_self_test(args.port, args.clients, args.process_delay)
    else:
        app.run_application()
