# IMPORTS
import threading
import socket
import json
import time
import argparse

# CÓDIGO

# FUNCIONES:


def evaluate_status(trama):
    temp_motor = trama.get("temp_motor", 0.0)
    battery = trama.get("battery", 100.0)

    if temp_motor > 40.0:
        return "ALARM_HIGH_TEMP"
    elif battery < 20.0:
        return "ALARM_LOW_BATTERY"
    else:
        return "NORMAL"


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

                    payload_respuesta = (json.dumps(
                        respuesta) + "\n").encode("utf-8")
                    # ESTO NO SE QUÉ ES !!!!!!!!!!!!!
                    conn.sendall(payload_respuesta)

                    count += 1
        except Exception as e:
            print(f"[SERVIDOR TCP] Error atendiendo a {addr}: {e}")
        finally:
            print(f"[SERVIDOR TCP] Cerrando conexión con {addr}")
            conn.close()


def run_application(self):
