import argparse
import json
import time
import paho.mqtt.client as mqtt

# Contadores globales
mensajes_recibidos = 0
alarmas_recibidas = 0


def on_connect(client, userdata, flags, rc):

    if rc == 0:
        print("[MQTT] Conectado exitosamente al bróker.")

        topic_sub = f"{userdata['topic_base']}/+"
        client.subscribe(topic_sub)
        print(f"[MQTT] Suscrito a: {topic_sub}")
    else:
        print(f"[MQTT] Error de conexión, código de retorno: {rc}")


def on_message(client, userdata, msg):
    """Callback que procesa cada mensaje recibido del bróker."""
    global mensajes_recibidos, alarmas_recibidas
    mensajes_recibidos += 1

    try:
        payload_str = msg.payload.decode("utf-8")
        data = json.loads(payload_str)

        robot_id = data.get("robot_id", "DESCONOCIDO")
        seq = data.get("seq", 0)
        temp_motor = data.get("temp_motor", 0.0)
        battery = data.get("battery", 0.0)
        server_status = data.get("server_status", "SIN_EVALUAR")

        # Muestra cada mensaje recibido en consola
        print(
            f"[MQTT RX] Topic: {msg.topic} | Robot: {robot_id} | seq={seq} | "
            f"Temp: {temp_motor}°C | Batería: {battery}% | Estado: {server_status}"
        )

        # Regla de alarmas: Si server_status es ALARM_*, se avisa con una línea formateada
        if server_status.startswith("ALARM_"):
            alarmas_recibidas += 1

            # Identificamos el valor que provocó la alarma para el aviso
            if server_status == "ALARM_HIGH_TEMP":
                causa = f"temp_motor={temp_motor} °C"
            elif server_status == "ALARM_LOW_BATTERY":
                causa = f"battery={battery} %"
            else:
                causa = "causa desconocida"

            print(
                f"[ALARMA] {robot_id} seq={seq} {server_status} {causa}"
            )

    except json.JSONDecodeError:
        print(
            f"[MQTT RX] Mensaje recibido no es un JSON válido: {msg.payload}")


def run_mqtt_demo(broker="127.0.0.1", port=1883, count=360, topic_base="planta1/celda1/robots"):
    # Función de prueba de ejecución
    global mensajes_recibidos, alarmas_recibidas
    mensajes_recibidos = 0
    alarmas_recibidas = 0

    userdata = {"topic_base": topic_base}
    client = mqtt.Client(userdata=userdata)

    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(broker, port, 60)

    print(f"[MQTT] Escuchando mensajes (esperando {count} tramas)...")

    # Procesamos la red en el hilo principal usando loop()
    try:
        while count == 0 or mensajes_recibidos < count:
            client.loop(timeout=0.5)
    except KeyboardInterrupt:
        print("\n[MQTT] Detenido por el usuario.")
    finally:
        client.disconnect()
        print(
            f"\n[RESUMEN MQTT] Resumen de recepción: {mensajes_recibidos} mensajes recibidos, "
            f"{alarmas_recibidas} alarmas detectadas."
        )


def run_mqtt_publisher(broker="127.0.0.1", port=1883, count=10, topic_base="planta1/celda1/robots"):
    # Modo publicador simulado para pruebas individuales.
    client = mqtt.Client()
    client.connect(broker, port, 60)

    topic_pub = f"{topic_base}/telemetria"
    print(f"[MQTT PUB] Publicando {count} tramas en {topic_pub}...")

    for i in range(1, count + 1):
        # Generamos una trama sintética con sobretemperatura opcional para probar alarmas
        status_test = "ALARM_HIGH_TEMP" if i % 3 == 0 else "NORMAL"
        temp_test = 42.5 if status_test == "ALARM_HIGH_TEMP" else 35.0

        trama_test = {
            "robot_id": "ROBOT_AGV_01",
            "seq": i,
            "timestamp": "2026-11-26T12:00:00",
            "pos_x": 1.0,
            "pos_y": 2.0,
            "battery": 80.0,
            "temp_motor": temp_test,
            "status": "MOVING",
            "server_status": status_test,
        }

        client.publish(topic_pub, json.dumps(trama_test), qos=1)
        print(f"[MQTT PUB] Enviada trama {i}/{count} ({status_test})")
        time.sleep(0.5)

    client.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Publicador y Suscriptor MQTT (EOII)")
    parser.add_argument("--port", type=int, default=1883,
                        help="Puerto del bróker Mosquitto")
    parser.add_argument(
        "--mode",
        choices=["sub", "pub", "both"],
        default="sub",
        help="Modo de ejecución: sub (monitor), pub (publicador de prueba) o both",
    )
    parser.add_argument(
        "--topic-base",
        type=str,
        default="planta1/celda1/robots",
        help="Topic base de la jerarquía",
    )
    parser.add_argument(
        "--num-iter",
        type=int,
        default=360,
        help="Número de mensajes a procesar/publicar (0 = sin fin)",
    )

    args = parser.parse_args()

    if args.mode == "sub":
        run_mqtt_demo(port=args.port, count=args.num_iter,
                      topic_base=args.topic_base)
    elif args.mode == "pub":
        run_mqtt_publisher(port=args.port, count=args.num_iter,
                           topic_base=args.topic_base)
    elif args.mode == "both":
        # Ejecuta primero una publicación de prueba y luego pasa a monitorear
        run_mqtt_publisher(port=args.port, count=5, topic_base=args.topic_base)
        run_mqtt_demo(port=args.port, count=args.num_iter,
                      topic_base=args.topic_base)
