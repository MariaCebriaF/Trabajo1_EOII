import argparse
import json
import socket
from asyncua.sync import Client
from app_mqtt_pubsub import crear_cliente_mqtt


class DataGatewayBridge:
    """Pasarela de integración multiprotocolo:

    UDP (sensor) -> TCP (servidor control) -> MQTT (bróker) -> OPC UA
    (servidor)
    """

    def __init__(
        self,
        udp_port=3000,
        tcp_port=5000,
        num_iter=360,
        mqtt_port=1883,
        opcua_port=4840,
    ):
        self.udp_port = udp_port
        self.tcp_port = tcp_port
        self.mqtt_port = mqtt_port
        self.opcua_port = opcua_port
        self.num_iter = num_iter

        # Clientes de protocolo
        self.tcp_sock = None
        self.tcp_lector = None  # lector de líneas (ACK) creado una sola vez
        self.mqtt_client = None
        self.opcua_client = None
        self.opcua_nodes = {}

    def init_connections(self):
        """Abre las conexiones persistentes hacia TCP, MQTT y OPC UA."""
        print("[GATEWAY] Iniciando conexiones persistentes...")

        # 1. Conexión TCP persistente al servidor de control
        try:
            self.tcp_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_sock.connect(("127.0.0.1", self.tcp_port))
            # Lector de líneas persistente: se crea una vez y se reutiliza
            self.tcp_lector = self.tcp_sock.makefile("r", encoding="utf-8")
            print(
                f"  -> Conectado por TCP al Servidor de Control en puerto {self.tcp_port}")
        except Exception as e:
            print(
                f"  [!] ADVERTENCIA: No se pudo conectar al Servidor TCP ({e}). Se usará 'SIN_EVALUAR'.")
            self.tcp_sock = None

        # 2. Conexión persistente al Bróker MQTT
        try:
            self.mqtt_client = crear_cliente_mqtt()
            self.mqtt_client.connect("127.0.0.1", self.mqtt_port, 60)
            self.mqtt_client.loop_start()  # Loop en segundo plano para MQTT
            print(
                f"  -> Conectado al Bróker MQTT Mosquitto en puerto {self.mqtt_port}")
        except Exception as e:
            print(
                f"  [!] ADVERTENCIA: No se pudo conectar al Bróker MQTT ({e}).")
            self.mqtt_client = None

        # 3. Conexión persistente al Servidor OPC UA
        try:
            endpoint = f"opc.tcp://127.0.0.1:{self.opcua_port}/freeopcua/server/"
            self.opcua_client = Client(endpoint)
            self.opcua_client.connect()

            # Obtener el índice del namespace
            uri = "urn:freeopcua:python:server"
            idx = self.opcua_client.get_namespace_index(uri)

            # Localizar los nodos de Robot1 para escrituras rápidas
            objects = self.opcua_client.nodes.objects
            robot1 = objects.get_child([f"{idx}:Robot1"])

            self.opcua_nodes = {
                "pos_x": robot1.get_child([f"{idx}:R1Pos_x"]),
                "pos_y": robot1.get_child([f"{idx}:R1Pos_y"]),
                "battery": robot1.get_child([f"{idx}:Bateria"]),
                "temp_motor": robot1.get_child([f"{idx}:TempMotor"]),
                "estado": robot1.get_child([f"{idx}:Estado"]),
            }
            print(
                f"  -> Conectado al Servidor OPC UA en puerto {self.opcua_port}")

        except Exception as e:
            print(
                f"  [!] ADVERTENCIA: No se pudo conectar al Servidor OPC UA ({e}).")
            self.opcua_client = None

    def ask_tcp_server(self, trama_raw_bytes):
        """Envía la trama al servidor TCP y lee el ACK con la decisión del estado."""
        if not self.tcp_sock:
            return "SIN_EVALUAR"

        try:
            # REGLA CRÍTICA: La trama enviada por TCP debe terminar en '\n'
            trama_str = trama_raw_bytes.decode("utf-8").strip() + "\n"
            self.tcp_sock.sendall(trama_str.encode("utf-8"))

            # Leer la línea de respuesta ACK con el lector persistente
            linea_ack = self.tcp_lector.readline()

            if not linea_ack:
                return "SIN_EVALUAR"

            res_json = json.loads(linea_ack.strip())
            if res_json.get("status") == "ACK":
                return res_json.get("server_status", "SIN_EVALUAR")
            else:
                return "SIN_EVALUAR"

        except Exception as e:
            print(f"[GATEWAY] Fallo en comunicación TCP: {e}")
            self.tcp_sock = None
            return "SIN_EVALUAR"

    def publish_mqtt(self, trama_dict):
        """Publica la trama enriquecida en el topic MQTT especificado."""
        if not self.mqtt_client:
            return

        topic = "planta1/celda1/robots/telemetria"
        try:
            payload = json.dumps(trama_dict)
            self.mqtt_client.publish(topic, payload, qos=1)
        except Exception as e:
            print(f"[GATEWAY] Fallo al publicar en MQTT: {e}")

    def write_opcua(self, trama_dict, server_status):
        """Escribe las variables del robot en el espacio de direcciones OPC UA."""
        if not self.opcua_client or not self.opcua_nodes:
            return

        try:
            self.opcua_nodes["pos_x"].write_value(
                float(trama_dict.get("pos_x", 0.0)))
            self.opcua_nodes["pos_y"].write_value(
                float(trama_dict.get("pos_y", 0.0)))
            self.opcua_nodes["battery"].write_value(
                float(trama_dict.get("battery", 100.0)))
            self.opcua_nodes["temp_motor"].write_value(
                float(trama_dict.get("temp_motor", 0.0)))
            self.opcua_nodes["estado"].write_value(str(server_status))
        except Exception as e:
            print(f"[GATEWAY] Fallo al escribir en OPC UA: {e}")

    def start_bridge(self):
        """Bucle principal: Escucha UDP e inicia el procesamiento en cadena."""
        # Socket UDP donde escucha la pasarela
        udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp_sock.bind(("127.0.0.1", self.udp_port))

        self.init_connections()

        print(
            f"\n[GATEWAY BRIDGE] Escuchando datagramas UDP en puerto {self.udp_port}...")
        count = 0

        try:
            while self.num_iter == 0 or count < self.num_iter:
                # 1. Recibir datagrama UDP del sensor
                data_bytes, _ = udp_sock.recvfrom(4096)
                if not data_bytes:
                    continue

                try:
                    trama_dict = json.loads(data_bytes.decode("utf-8"))
                except json.JSONDecodeError:
                    print("[GATEWAY] Datagrama UDP no válido (JSON incorrecto)")
                    continue

                seq = trama_dict.get("seq", 0)

                # 2. Consultar decisión al Servidor TCP
                server_status = self.ask_tcp_server(data_bytes)

                # 3. Enriquecer trama con el server_status
                trama_dict["server_status"] = server_status

                # 4. Difundir por MQTT
                self.publish_mqtt(trama_dict)

                # 5. Actualizar Servidor OPC UA
                self.write_opcua(trama_dict, server_status)

                print(
                    f"[BRIDGE] Procesada trama seq={seq} | "
                    f"Estado={server_status} -> Difundida a MQTT y OPC UA"
                )

                count += 1

        except KeyboardInterrupt:
            print("\n[GATEWAY BRIDGE] Pasarela detenida por el usuario.")
        finally:
            udp_sock.close()

            # Cerrar clientes de red ordenadamente
            if self.tcp_lector:
                self.tcp_lector.close()
            if self.tcp_sock:
                self.tcp_sock.close()
            if self.mqtt_client:
                self.mqtt_client.loop_stop()
                self.mqtt_client.disconnect()
            if self.opcua_client:
                self.opcua_client.disconnect()

            print("[GATEWAY BRIDGE] Conexiones cerradas.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Pasarela de integración Gateway Bridge (EOII)")
    parser.add_argument("--udp-port", type=int, default=3000,
                        help="Puerto UDP de escucha de telemetría")
    parser.add_argument("--tcp-port", type=int, default=5000,
                        help="Puerto TCP del Servidor de Control")
    parser.add_argument("--mqtt-port", type=int, default=1883,
                        help="Puerto del Bróker Mosquitto")
    parser.add_argument("--opcua-port", type=int, default=4840,
                        help="Puerto del Servidor OPC UA")
    parser.add_argument("--num-iter", type=int, default=360,
                        help="Número de tramas a procesar (0 = sin fin)")

    args = parser.parse_args()

    bridge = DataGatewayBridge(
        udp_port=args.udp_port,
        tcp_port=args.tcp_port,
        mqtt_port=args.mqtt_port,
        opcua_port=args.opcua_port,
        num_iter=args.num_iter,
    )

    bridge.start_bridge()
