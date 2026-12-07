# IMPORTS
import socket
import math
import random
import datetime
import json
import time
import argparse

# CÓDIGO


def run_udp_sensor(port=3000, iterations=360, scada_port=0, period=0.5):

    # Socket UPD:
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # Variables robot:
    robot_id = "ROBOT_AGV_01"
    seq = 1  # nº de secuencia
    pos_x, pos_y = 0.0, 0.0  # metros
    battery = 100.0  # %
    temp_motor = 30.0  # ºC
    status = "MOVING"  # puede ser: MOVING, IDLE o CHARGING

    # Variables auxiliares:
    count = 0

    try:
        while True:
            if iterations > 0 and count >= iterations:
                break  # límite de iteraciones alcanzado

            # instante:
            timestamp = datetime.datetime.now().isoformat(timespec="seconds")

            if status == "MOVING":
                battery -= 0.33
                if battery < 0.0:
                    battery = 0.0  # para que no sea negativa

                pos_x += random.uniform(-1.0, 1.0)
                pos_y += random.uniform(-1.0, 1.0)

                if battery < 15.0:
                    status = "CHARGING"
                # REVISAR ESTO TAMBIÉN PORQUE TAMBIÉN ES GEMINI
                elif random.random() < 0.05:
                    status = "IDLE"

            elif status == "IDLE":
                # ESTO TAMBIÉN ES GEMINI Y NO SE SI ES ASÍ
                if random.random() < 0.3:
                    status = "MOVING"

            elif status == "CHARGING":
                battery += 2.0
                if battery >= 95.0:
                    status = "MOVING"

            # Simulación de la temperatura (varía con el ruido):
            noise = random.uniform(-0.5, 0.5)
            # La temperatura tiende a 35 °C (moviendo) o a 28 °C (parado/cargando)
            objetivo = 35.0 if status == "MOVING" else 28.0
            temp_motor = round(temp_motor + (objetivo - temp_motor) * 0.1 + noise, 1)

            # Simulación para probar la alarma de temperatura alta:
            if random.random() < 0.05:
                temp_motor = round(random.uniform(40.5, 43.0), 1)

            # Mensaje JSON:
            msg_robot = {
                "robot_id": robot_id,
                "seq": seq,
                "timestamp": timestamp,
                "pos_x": round(pos_x, 2),
                "pos_y": round(pos_y, 2),
                "battery": round(battery, 2),
                "temp_motor": temp_motor,
                "status": status
            }

            payload = json.dumps(msg_robot).encode("utf-8")

            udp_socket.sendto(payload, ("127.0.0.1", port))

            if scada_port > 0:
                udp_socket.sendto(payload, ("127.0.0.1", scada_port))

            print(f"[SENSOR UDP -> {port}] seq={seq} | payload={msg_robot}")

            # contadores:
            seq += 1
            count += 1

            # pausa:
            time.sleep(period)

    except KeyboardInterrupt:
        print("\nSensor detenido.")
    finally:
        udp_socket.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Servidor UDP del robot AGV (EOII)")

    parser.add_argument("--port", type=int, default=3000,
                        help="Puerto UDP de escucha de la pasarela (Gateway)")
    parser.add_argument("--scada-port", type=int, default=0,
                        help="Puerto UDP para enviar copia a Ignition (0 = deshabilitado)")
    parser.add_argument("--num-iter", type=int, default=360,
                        help="Número de iteraciones a enviar (0 = sin fin)")
    parser.add_argument("--period", type=float, default=0.5,
                        help="Periodo entre envíos en segundos")

    args = parser.parse_args()

    run_udp_sensor(
        port=args.port,
        scada_port=args.scada_port,
        iterations=args.num_iter,
        period=args.period
    )
