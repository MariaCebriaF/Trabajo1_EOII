# IMPORTS
import socket
import math
import random


# CÓDIGO

def run_udp_sensor(port=3000, iterations=360, scada_port=0, period = 0.5):

    # Socket UPD:
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # Variables robot:
    robot_id = "ROBOT_AGV_01" 
    seq = 1 # nº de secuencia
    # timestamp = "" # instante de la medida (no se si aqui hace falta)
    pos_x, pos_y = 0.0 # metros
    battery = 100.0 # %
    temp_motor = 30.0 # ºC
    status = "MOVING" # puede ser: MOVING, IDLE o CHARGING

    # Variables auxiliares:
    angle = 0.0
    count = 0

    try:
        while True:
            if iterations > 0 and count >= iterations:
                break # límite de iteraciones alcanzado

        if status == "MOVING":
            battery -= 0.33
            if battery < 0.0:
                battery = 0.0 # para que no sea negativa

            # MOVIMIENTO DEL ROBOT, REVISAR CÓMO HACERLO PORQUE ESTO ES DE GEMINI
            angle += 0.1
            pos_x = round(5.0 + 3.0 * math.cos(angle), 2)
            pos_y = round(5.0 + 3.0 * math.sin(angle), 2)

            if battery < 15.0:
                status = "CHARCHING"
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