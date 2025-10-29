import socket
import threading
import json
import time
from datetime import datetime


class LayerChatServer:
    """Servidor principal para el protocolo Chat"""
    
    def __init__(self, host='0.0.0.0', port=5000):
        self.host = host
        self.port = port
        self.server_socket = None
        self.clients = {}  # {socket: {'username': str, 'address': tuple}}
        self.running = False
        self.lock = threading.Lock()
    
    def start(self):
        """Inicia el servidor"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.running = True
            
            print("\n" + "="*60)
            print("SERVER INICIADO")
            print("="*60)
            print(f"Escuchando en {self.host}:{self.port}")
            print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("="*60 + "\n")
            
            # Hilo para aceptar conexiones
            accept_thread = threading.Thread(target=self.accept_connections)
            accept_thread.daemon = True
            accept_thread.start()
            
            # Mantener el servidor corriendo
            while self.running:
                time.sleep(1)
                
        except Exception as e:
            print(f"Error al iniciar servidor: {e}")
            self.stop()
    
    def accept_connections(self):
        """Acepta nuevas conexiones de clientes"""
        while self.running:
            try:
                client_socket, address = self.server_socket.accept()
                
                print(f"\n Nueva conexión desde: {address[0]}:{address[1]}")
                
                # Crear hilo para manejar al cliente
                client_thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket, address)
                )
                client_thread.daemon = True
                client_thread.start()
                
            except Exception as e:
                if self.running:
                    print(f"Error aceptando conexión: {e}")
    
    def handle_client(self, client_socket, address):
        """Maneja la comunicación con un cliente"""
        username = None
        
        try:
            # Recibir nombre de usuario
            data = client_socket.recv(4096).decode('utf-8')
            if data:
                handshake = json.loads(data)
                username = handshake.get('username', f'User_{address[1]}')
                
                # Registrar cliente
                with self.lock:
                    self.clients[client_socket] = {
                        'username': username,
                        'address': address
                    }
                
                print(f"Usuario conectado: {username} ({address[0]}:{address[1]})")
                print(f"Clientes conectados: {len(self.clients)}")
                
                # Enviar confirmación
                response = {
                    'type': 'CONNECTED',
                    'message': f'Bienvenido al servidor Chat, {username}!',
                    'clients_count': len(self.clients)
                }
                client_socket.send(json.dumps(response).encode('utf-8'))
                
                # Notificar a otros clientes
                self.broadcast_system_message(f"{username} se ha unido al chat", client_socket)
            
            # Loop principal - recibir mensajes
            while self.running:
                data = client_socket.recv(1024 * 1024)  # 1MB buffer para imágenes
                
                if not data:
                    break
                
                # Procesar paquete recibido
                try:
                    packet = json.loads(data.decode('utf-8'))
                    self.process_packet(packet, client_socket)
                except json.JSONDecodeError:
                    print(f"Paquete inválido recibido de {username}")
                
        except ConnectionResetError:
            print(f"Conexión perdida con {username}")
        except Exception as e:
            print(f"Error manejando cliente {username}: {e}")
        finally:
            self.disconnect_client(client_socket, username)
    
    def process_packet(self, packet, sender_socket):
        """Procesa un paquete recibido según el protocolo LayerChat"""
        try:
            # Extraer información de las capas
            packet_type = packet.get('type', 'UNKNOWN')
            
            if packet_type == 'MESSAGE':
                # Es un mensaje de chat, retransmitir
                if sender_socket in self.clients:
                    username = self.clients[sender_socket]['username']
                    
                    print(f"\n📨 Paquete MESSAGE recibido de {username}:")
                    print(f"   Tipo: {packet_type}")
                    
                    # Analizar capas del paquete
                    if 'layer' in packet:
                        print(f"   Capa: {packet['layer']}")
                    
                    if 'data' in packet and isinstance(packet['data'], dict):
                        if 'src_ip' in packet['data']:
                            print(f"   IP Origen: {packet['data']['src_ip']}")
                        if 'dst_ip' in packet['data']:
                            print(f"   IP Destino: {packet['data']['dst_ip']}")
                    
                    # Retransmitir a todos los clientes excepto el emisor
                    print(f"   📤 Retransmitiendo a {len(self.clients)-1} clientes...")
                    self.broadcast_packet(packet, sender_socket)
                else:
                    print(f"⚠️ Mensaje de cliente no registrado")
            
            elif packet_type == 'IMAGE':
                # Es una imagen, retransmitir
                if sender_socket in self.clients:
                    username = self.clients[sender_socket]['username']
                    
                    print(f"\n📷 Imagen recibida de {username}:")
                    print(f"   Tipo: {packet_type}")
                    
                    # Analizar capas del paquete
                    if 'layer' in packet:
                        print(f"   Capa: {packet['layer']}")
                    
                    if 'data' in packet and isinstance(packet['data'], dict):
                        if 'src_ip' in packet['data']:
                            print(f"   IP Origen: {packet['data']['src_ip']}")
                        if 'dst_ip' in packet['data']:
                            print(f"   IP Destino: {packet['data']['dst_ip']}")
                    
                    # Retransmitir imagen a todos los clientes excepto el emisor
                    print(f"   📤 Retransmitiendo imagen a {len(self.clients)-1} clientes...")
                    self.broadcast_packet(packet, sender_socket)
                else:
                    print(f"⚠️ Imagen de cliente no registrado")
                
            elif packet_type == 'PING':
                # Responder a ping
                pong = {'type': 'PONG', 'timestamp': time.time()}
                sender_socket.send(json.dumps(pong).encode('utf-8'))
            
            else:
                print(f"⚠️ Tipo de paquete desconocido: {packet_type}")
            
        except Exception as e:
            print(f"❌ Error procesando paquete: {e}")
            import traceback
            traceback.print_exc()
    
    def broadcast_packet(self, packet, sender_socket=None):
        """Retransmite un paquete a todos los clientes"""
        with self.lock:
            disconnected = []
            sent_count = 0
            
            for client_socket in list(self.clients.keys()):
                if client_socket != sender_socket:
                    try:
                        data = (json.dumps(packet) + "\n").encode('utf-8')
                        client_socket.send(data)
                        sent_count += 1
                        print(f"   ✅ Enviado a {self.clients[client_socket]['username']}")
                    except Exception as e:
                        print(f"   ❌ Error enviando a {self.clients.get(client_socket, {}).get('username', 'Unknown')}: {e}")
                        disconnected.append(client_socket)
            
            print(f"   📊 Paquete enviado a {sent_count} clientes")
            
            # Limpiar clientes desconectados
            for client in disconnected:
                self.disconnect_client(client)
    
    def broadcast_system_message(self, message, sender_socket=None):
        """Envía un mensaje del sistema a todos los clientes"""
        system_packet = {
            'type': 'SYSTEM',
            'message': message,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        self.broadcast_packet(system_packet, sender_socket)
    
    def disconnect_client(self, client_socket, username=None):
        """Desconecta un cliente del servidor"""
        with self.lock:
            if client_socket in self.clients:
                if username is None:
                    username = self.clients[client_socket]['username']
                
                del self.clients[client_socket]
                
                try:
                    client_socket.close()
                except:
                    pass
                
                print(f"Usuario desconectado: {username}")
                print(f"Clientes conectados: {len(self.clients)}")

                # Notificar a otros clientes
                self.broadcast_system_message(f"{username} ha salido del chat")
    
    def stop(self):
        """Detiene el servidor"""
        print("\n Deteniendo servidor...")
        self.running = False
        
        # Cerrar todas las conexiones
        with self.lock:
            for client_socket in list(self.clients.keys()):
                try:
                    client_socket.close()
                except:
                    pass
            self.clients.clear()
        
        # Cerrar socket del servidor
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        
        print("Servidor detenido")
    
    def get_stats(self):
        """Obtiene estadísticas del servidor"""
        with self.lock:
            return {
                'clients_count': len(self.clients),
                'clients': [info['username'] for info in self.clients.values()]
            }


def main():
    """Función principal"""
    print(""" SERVIDOR
    """)
    
    # Configuración del servidor
    HOST = '0.0.0.0'  # Escucha en todas las interfaces
    PORT = 5000
    
    server = LayerChatServer(HOST, PORT)
    
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n\n Interrupción de teclado detectada")
        server.stop()
    except Exception as e:
        print(f"\nError fatal: {e}")
        server.stop()


if __name__ == "__main__":
    main()