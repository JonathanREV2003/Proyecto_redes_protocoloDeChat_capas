import socket
import threading
import json
import time
import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk, filedialog
from datetime import datetime
import hashlib
import zlib
import base64
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
import os
from PIL import Image, ImageTk
import io


class LayerChatClient:
    """Cliente del protocolo Chat con GUI"""
    
    def __init__(self, master):
        self.master = master
        self.master.title("Chat Protocol - Cliente")
        self.master.geometry("1200x800")
        self.master.configure(bg='#1a1a2e')
        
        # Variables
        self.socket = None
        self.connected = False
        self.username = tk.StringVar()
        self.server_host = tk.StringVar(value='127.0.0.1')
        self.server_port = tk.StringVar(value='5000')
        
        # Clave de encriptación (compartida entre todos los clientes)
        # En un sistema real, esto se negociaría de forma segura
        self.encryption_key = b'LayerChatKey1234567890123456ABCD'  # 32 bytes
        
        # Contadores
        self.sequence_number = 0
        self.session_id = hashlib.md5(str(time.time()).encode()).hexdigest()[:8]
        
        # Crear interfaz
        self.create_gui()
        
        # Hilo de recepción
        self.receive_thread = None
    
    def create_gui(self):
        """Crea la interfaz gráfica"""
        
        # Frame de conexión
        conn_frame = tk.Frame(self.master, bg='#16213e', padx=10, pady=10)
        conn_frame.pack(fill='x', padx=10, pady=10)
        
        tk.Label(conn_frame, text="Usuario:", bg='#16213e', fg='white', font=('Arial', 10, 'bold')).grid(row=0, column=0, padx=5)
        tk.Entry(conn_frame, textvariable=self.username, width=15, font=('Arial', 10)).grid(row=0, column=1, padx=5)
        
        tk.Label(conn_frame, text="Servidor:", bg='#16213e', fg='white', font=('Arial', 10, 'bold')).grid(row=0, column=2, padx=5)
        tk.Entry(conn_frame, textvariable=self.server_host, width=15, font=('Arial', 10)).grid(row=0, column=3, padx=5)
        
        tk.Label(conn_frame, text="Puerto:", bg='#16213e', fg='white', font=('Arial', 10, 'bold')).grid(row=0, column=4, padx=5)
        tk.Entry(conn_frame, textvariable=self.server_port, width=8, font=('Arial', 10)).grid(row=0, column=5, padx=5)
        
        self.connect_btn = tk.Button(conn_frame, text="Conectar", command=self.connect_to_server,
                                     bg='#0f4c75', fg='white', font=('Arial', 10, 'bold'),
                                     padx=20, pady=5)
        self.connect_btn.grid(row=0, column=6, padx=10)
        
        # Frame principal con 3 columnas
        main_frame = tk.Frame(self.master, bg='#1a1a2e')
        main_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Columna 1: Capas
        layers_frame = tk.LabelFrame(main_frame, text="Capas del Protocolo", 
                                     bg='#16213e', fg='white', font=('Arial', 11, 'bold'),
                                     padx=10, pady=10)
        layers_frame.grid(row=0, column=0, sticky='nsew', padx=5)
        
        self.layer_labels = {}
        layers = [
            (5, "Aplicación", "#9b59b6"),
            (4, "Presentación", "#3498db"),
            (3, "Sesión", "#2ecc71"),
            (2, "Transporte", "#f39c12"),
            (1, "Red", "#e74c3c")
        ]
        
        for i, (num, name, color) in enumerate(layers):
            frame = tk.Frame(layers_frame, bg=color, padx=10, pady=8)
            frame.pack(fill='x', pady=3)
            
            label = tk.Label(frame, text=f"Capa {num}: {name}", 
                           bg=color, fg='white', font=('Arial', 10, 'bold'))
            label.pack()
            
            self.layer_labels[num] = frame
        
        # Columna 2: Logs de capas
        logs_frame = tk.LabelFrame(main_frame, text="Registro de Procesamiento", 
                                   bg='#16213e', fg='white', font=('Arial', 11, 'bold'),
                                   padx=10, pady=10)
        logs_frame.grid(row=0, column=1, sticky='nsew', padx=5)
        
        self.layer_logs = scrolledtext.ScrolledText(logs_frame, width=50, height=25,
                                                    bg='#0f1419', fg='#00ff00',
                                                    font=('Courier', 9),
                                                    wrap=tk.WORD)
        self.layer_logs.pack(fill='both', expand=True)
        
        # Columna 3: Chat
        chat_frame = tk.LabelFrame(main_frame, text="Chat", 
                                   bg='#16213e', fg='white', font=('Arial', 11, 'bold'),
                                   padx=10, pady=10)
        chat_frame.grid(row=0, column=2, sticky='nsew', padx=5)
        
        self.chat_area = scrolledtext.ScrolledText(chat_frame, width=40, height=20,
                                                   bg='#0f1419', fg='white',
                                                   font=('Arial', 10),
                                                   wrap=tk.WORD)
        self.chat_area.pack(fill='both', expand=True, pady=(0, 10))
        
        # Entrada de mensaje
        msg_frame = tk.Frame(chat_frame, bg='#16213e')
        msg_frame.pack(fill='x')
        
        self.message_entry = tk.Entry(msg_frame, font=('Arial', 10))
        self.message_entry.pack(side='left', fill='x', expand=True, padx=(0, 5))
        self.message_entry.bind('<Return>', lambda e: self.send_message())
        
        # Botón para enviar imagen
        self.image_btn = tk.Button(msg_frame, text="📷", command=self.send_image,
                                  bg='#9b59b6', fg='white', font=('Arial', 12, 'bold'),
                                  padx=10, state='disabled', width=3)
        self.image_btn.pack(side='right', padx=(0, 5))
        
        self.send_btn = tk.Button(msg_frame, text="Enviar", command=self.send_message,
                                 bg='#0f4c75', fg='white', font=('Arial', 10, 'bold'),
                                 padx=15, state='disabled')
        self.send_btn.pack(side='right')
        
        # Configurar grid weights
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=2)
        main_frame.grid_columnconfigure(2, weight=2)
        main_frame.grid_rowconfigure(0, weight=1)
        
        # Barra de estado
        self.status_bar = tk.Label(self.master, text="⚫ Desconectado", 
                                   bg='#e74c3c', fg='white', 
                                   font=('Arial', 10, 'bold'),
                                   pady=5)
        self.status_bar.pack(fill='x', side='bottom')
    
    def log_layer(self, layer_num, message, direction='send'):
        """Registra actividad en una capa"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        arrow = "" if direction == 'send' else ""
        
        log_msg = f"[{timestamp}] {arrow} CAPA {layer_num}: {message}\n"
        
        self.layer_logs.insert(tk.END, log_msg)
        self.layer_logs.see(tk.END)
        
        # Highlight capa
        if layer_num in self.layer_labels:
            self.highlight_layer(layer_num)
    
    def highlight_layer(self, layer_num):
        """Resalta una capa temporalmente"""
        if layer_num in self.layer_labels:
            frame = self.layer_labels[layer_num]
            original_color = frame.cget('bg')
            
            # Hacer más brillante
            frame.configure(relief='raised', borderwidth=3)
            
            # Volver a normal después de 500ms
            self.master.after(500, lambda: frame.configure(relief='flat', borderwidth=0))
    
    def connect_to_server(self):
        """Conecta al servidor"""
        if self.connected:
            self.disconnect_from_server()
            return
        
        username = self.username.get().strip()
        if not username:
            messagebox.showerror("Error", "Por favor ingresa tu nombre de usuario")
            return
        
        host = self.server_host.get().strip()
        try:
            port = int(self.server_port.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Puerto inválido")
            return
        
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((host, port))
            
            # Enviar handshake
            handshake = {'username': username}
            self.socket.send(json.dumps(handshake).encode('utf-8'))
            
            # Recibir confirmación
            response = json.loads(self.socket.recv(4096).decode('utf-8'))
            
            self.connected = True
            self.status_bar.config(text=f"Conectado como {username}", bg='#2ecc71')
            self.connect_btn.config(text="Desconectar", bg='#e74c3c')
            self.send_btn.config(state='normal')
            self.image_btn.config(state='normal')
            
            self.add_chat_message("SISTEMA", response['message'], '#2ecc71')
            
            # Iniciar hilo de recepción
            self.receive_thread = threading.Thread(target=self.receive_messages, daemon=True)
            self.receive_thread.start()
            
        except Exception as e:
            messagebox.showerror("Error de Conexión", f"No se pudo conectar al servidor:\n{e}")
            self.socket = None
    
    def disconnect_from_server(self):
        """Desconecta del servidor"""
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        
        self.connected = False
        self.socket = None
        self.status_bar.config(text="Desconectado", bg='#e74c3c')
        self.connect_btn.config(text="Conectar", bg='#0f4c75')
        self.send_btn.config(state='disabled')
        self.image_btn.config(state='disabled')
        
        self.add_chat_message("SISTEMA", "Desconectado del servidor", '#e74c3c')
    
    def send_message(self):
        """Envía un mensaje a través del protocolo de capas"""
        if not self.connected:
            return
        
        message = self.message_entry.get().strip()
        if not message:
            return
        
        self.message_entry.delete(0, tk.END)
        
        try:
            # Simular procesamiento por capas
            self.log_layer(5, f"Mensaje: '{message}'", 'send')
            time.sleep(0.2)
            
            # Capa 5: Aplicación
            app_data = {
                'type': 'MSG',
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'username': self.username.get(),
                'content': message
            }
            
            # Capa 4: Presentación (comprimir y encriptar)
            self.log_layer(4, f"Comprimiendo y encriptando...", 'send')
            json_data = json.dumps(app_data)
            compressed = zlib.compress(json_data.encode())
            
            cipher = AES.new(self.encryption_key, AES.MODE_EAX)
            ciphertext, tag = cipher.encrypt_and_digest(compressed)
            
            pres_data = {
                'encryption': 'AES-256',
                'nonce': base64.b64encode(cipher.nonce).decode(),
                'tag': base64.b64encode(tag).decode(),
                'ciphertext': base64.b64encode(ciphertext).decode()
            }
            time.sleep(0.2)
            
            # Capa 3: Sesión
            self.sequence_number += 1
            self.log_layer(3, f"Session ID: {self.session_id}, Seq: {self.sequence_number}", 'send')
            sess_data = {
                'session_id': self.session_id,
                'sequence': self.sequence_number,
                'data': pres_data
            }
            time.sleep(0.2)
            
            # Capa 2: Transporte
            self.log_layer(2, f"Puerto: 5000->5001, Fragmento: 1/1", 'send')
            trans_data = {
                'src_port': 5000,
                'dst_port': 5001,
                'data': sess_data
            }
            time.sleep(0.2)
            
            # Capa 1: Red
            src_ip = self.socket.getsockname()[0]
            self.log_layer(1, f"IP: {src_ip} -> Servidor", 'send')
            network_packet = {
                'type': 'MESSAGE',
                'layer': 'NETWORK',
                'src_ip': src_ip,
                'dst_ip': self.server_host.get(),
                'data': trans_data
            }
            
            # Enviar al servidor
            self.socket.send((json.dumps(network_packet) + "\n").encode('utf-8'))
            
            # Agregar mensaje al chat
            self.add_chat_message(self.username.get(), message, '#3498db')
            
        except Exception as e:
            messagebox.showerror("Error", f"Error enviando mensaje:\n{e}")
            self.disconnect_from_server()
    
    def receive_messages(self):
        """Recibe mensajes del servidor usando buffer con delimitador"""
        buffer = ""
        while self.connected:
            try:
                data = self.socket.recv(1024).decode('utf-8')
                if not data:
                    break

                buffer += data

                while "\n" in buffer:  # Hay un paquete completo
                    packet_str, buffer = buffer.split("\n", 1)
                    try:
                        packet = json.loads(packet_str)

                        if packet.get('type') == 'SYSTEM':
                            self.add_chat_message("SISTEMA", packet['message'], '#f39c12')

                        elif packet.get('type') == 'MESSAGE':
                            self.process_received_message(packet)

                        elif packet.get('type') == 'IMAGE':
                            self.process_received_image(packet)

                    except json.JSONDecodeError:
                        # Si un paquete vino incompleto, seguimos esperando
                        continue

            except Exception as e:
                print(f"Error recibiendo: {e}")
                continue

        if self.connected:
            self.master.after(0, self.disconnect_from_server)

    def process_received_message(self, packet):
        """Procesa un mensaje recibido (desencapsulación)"""
        try:
            # Simular desencapsulación por capas
            self.log_layer(1, "Paquete recibido", 'receive')
            time.sleep(0.2)
            
            self.log_layer(2, "Fragmentos reensamblados", 'receive')
            time.sleep(0.2)
            
            self.log_layer(3, "Sesión validada", 'receive')
            time.sleep(0.2)
            
            # Extraer datos de presentación
            trans_data = packet.get('data', {})
            sess_data = trans_data.get('data', {})
            pres_data = sess_data.get('data', {})
            
            # Desencriptar
            self.log_layer(4, "Desencriptando y descomprimiendo...", 'receive')
            ciphertext = base64.b64decode(pres_data['ciphertext'])
            nonce = base64.b64decode(pres_data['nonce'])
            tag = base64.b64decode(pres_data['tag'])
            
            cipher = AES.new(self.encryption_key, AES.MODE_EAX, nonce=nonce)
            compressed = cipher.decrypt_and_verify(ciphertext, tag)
            json_data = zlib.decompress(compressed).decode()
            app_data = json.loads(json_data)
            time.sleep(0.2)
            
            self.log_layer(5, f"Mensaje de {app_data['username']}", 'receive')
            
            # Mostrar en chat
            self.add_chat_message(app_data['username'], app_data['content'], '#9b59b6')
            
        except Exception as e:
            print(f"Error procesando mensaje: {e}")
    
    def add_chat_message(self, username, message, color):
        """Agrega un mensaje al área de chat"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        
        self.chat_area.insert(tk.END, f"[{timestamp}] ", 'time')
        self.chat_area.insert(tk.END, f"{username}: ", 'username')
        self.chat_area.insert(tk.END, f"{message}\n")
        
        self.chat_area.tag_config('time', foreground='#95a5a6')
        self.chat_area.tag_config('username', foreground=color, font=('Arial', 10, 'bold'))
        
        self.chat_area.see(tk.END)
    
    def send_image(self):
        """Abre diálogo para seleccionar y enviar imagen"""
        if not self.connected:
            return
        
        # Abrir diálogo de selección de archivo
        file_path = filedialog.askopenfilename(
            title="Seleccionar imagen",
            filetypes=[
                ("Imágenes", "*.png *.jpg *.jpeg *.gif *.bmp"),
                ("PNG", "*.png"),
                ("JPEG", "*.jpg *.jpeg"),
                ("GIF", "*.gif"),
                ("Todos", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            # Validar tamaño del archivo (máximo 5MB)
            file_size = os.path.getsize(file_path)
            if file_size > 5 * 1024 * 1024:  # 5MB
                messagebox.showerror("Error", "La imagen es muy grande. Máximo 5MB.")
                return
            
            # Abrir y redimensionar imagen si es muy grande
            with Image.open(file_path) as img:
                # Convertir a RGB si es necesario
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Redimensionar si es muy grande (máximo 800x600)
                max_size = (800, 600)
                if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
                    img.thumbnail(max_size, Image.Resampling.LANCZOS)
                
                # Convertir a bytes
                img_buffer = io.BytesIO()
                img.save(img_buffer, format='JPEG', quality=85)
                img_bytes = img_buffer.getvalue()
            
            filename = os.path.basename(file_path)
            
            # Enviar imagen a través del protocolo de capas
            self.send_image_packet(img_bytes, filename)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error procesando imagen:\n{e}")
    
    def send_image_packet(self, img_bytes, filename):
        """Envía imagen a través del protocolo de capas"""
        try:
            # Simular procesamiento por capas
            self.log_layer(5, f"Imagen: {filename} ({len(img_bytes)} bytes)", 'send')
            time.sleep(0.2)
            
            # Capa 5: Aplicación
            app_data = {
                'type': 'IMAGE',
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'username': self.username.get(),
                'filename': filename,
                'image_data': base64.b64encode(img_bytes).decode(),
                'size': len(img_bytes)
            }
            
            # Capa 4: Presentación (comprimir y encriptar)
            self.log_layer(4, f"Comprimiendo imagen {filename}...", 'send')
            json_data = json.dumps(app_data)
            compressed = zlib.compress(json_data.encode())
            
            cipher = AES.new(self.encryption_key, AES.MODE_EAX)
            ciphertext, tag = cipher.encrypt_and_digest(compressed)

            pres_data = {
                'encryption': 'AES-256',
                'nonce': base64.b64encode(cipher.nonce).decode(),
                'tag': base64.b64encode(tag).decode(),
                'ciphertext': base64.b64encode(ciphertext).decode()
            }
            time.sleep(0.2)
            
            # Capa 3: Sesión
            self.sequence_number += 1
            self.log_layer(3, f"Session ID: {self.session_id}, Seq: {self.sequence_number}", 'send')
            sess_data = {
                'session_id': self.session_id,
                'sequence': self.sequence_number,
                'data': pres_data
            }
            time.sleep(0.2)
            
            # Capa 2: Transporte
            self.log_layer(2, f"Puerto: 5000->5001, Imagen fragmentada", 'send')
            trans_data = {
                'src_port': 5000,
                'dst_port': 5001,
                'data': sess_data
            }
            time.sleep(0.2)
            
            # Capa 1: Red
            src_ip = self.socket.getsockname()[0]
            self.log_layer(1, f"IP: {src_ip} -> Servidor", 'send')
            network_packet = {
                'type': 'IMAGE',
                'layer': 'NETWORK',
                'src_ip': src_ip,
                'dst_ip': self.server_host.get(),
                'data': trans_data
            }
            
            # Enviar al servidor
            self.socket.send((json.dumps(network_packet) + "\n").encode('utf-8'))
            
            # Mostrar confirmación en chat
            self.add_chat_message(self.username.get(), f"📷 Imagen enviada: {filename}", '#e67e22')
            
        except Exception as e:
            messagebox.showerror("Error", f"Error enviando imagen:\n{e}")
    
    def process_received_image(self, packet):
        """Procesa una imagen recibida"""
        try:
            # Desencapsular igual que los mensajes
            self.log_layer(1, "Imagen recibida", 'receive')
            time.sleep(0.2)
            
            self.log_layer(2, "Fragmentos de imagen reensamblados", 'receive')
            time.sleep(0.2)
            
            self.log_layer(3, "Sesión de imagen validada", 'receive')
            time.sleep(0.2)
            
            # Extraer datos
            trans_data = packet.get('data', {})
            sess_data = trans_data.get('data', {})
            pres_data = sess_data.get('data', {})
            
            # Desencriptar
            self.log_layer(4, "Desencriptando imagen...", 'receive')
            ciphertext = base64.b64decode(pres_data['ciphertext'])
            nonce = base64.b64decode(pres_data['nonce'])
            tag = base64.b64decode(pres_data['tag'])
            
            cipher = AES.new(self.encryption_key, AES.MODE_EAX, nonce=nonce)
            compressed = cipher.decrypt_and_verify(ciphertext, tag)
            json_data = zlib.decompress(compressed).decode()
            app_data = json.loads(json_data)
            time.sleep(0.2)
            
            self.log_layer(5, f"Imagen de {app_data['username']}: {app_data['filename']}", 'receive')
            
            # Mostrar imagen en chat
            self.display_image_in_chat(app_data)
            
        except Exception as e:
            print(f"Error procesando imagen: {e}")
    
    def display_image_in_chat(self, app_data):
        """Muestra una imagen en el área de chat"""
        try:
            username = app_data['username']
            filename = app_data['filename']
            img_data = base64.b64decode(app_data['image_data'])
            
            # Crear ventana emergente para mostrar imagen
            img_window = tk.Toplevel(self.master)
            img_window.title(f"Imagen de {username}: {filename}")
            img_window.configure(bg='#1a1a2e')
            
            # Cargar imagen
            img = Image.open(io.BytesIO(img_data))
            
            # Redimensionar para mostrar (máximo 600x400)
            display_size = (600, 400)
            img.thumbnail(display_size, Image.Resampling.LANCZOS)
            
            photo = ImageTk.PhotoImage(img)
            
            # Mostrar imagen
            img_label = tk.Label(img_window, image=photo, bg='#1a1a2e')
            img_label.pack(padx=20, pady=20)
            
            # Información de la imagen
            info_label = tk.Label(img_window, 
                                text=f"De: {username}\nArchivo: {filename}\nTamaño: {app_data['size']} bytes",
                                bg='#1a1a2e', fg='white', font=('Arial', 10))
            info_label.pack(pady=(0, 20))
            
            # Botón cerrar
            close_btn = tk.Button(img_window, text="Cerrar", command=img_window.destroy,
                                bg='#e74c3c', fg='white', font=('Arial', 10, 'bold'))
            close_btn.pack(pady=(0, 20))
            
            # Mantener referencia de la imagen
            img_window.photo = photo
            
            # Centrar ventana
            img_window.update_idletasks()
            x = (img_window.winfo_screenwidth() // 2) - (img_window.winfo_width() // 2)
            y = (img_window.winfo_screenheight() // 2) - (img_window.winfo_height() // 2)
            img_window.geometry(f"+{x}+{y}")
            
            # Agregar mensaje en chat
            self.add_chat_message(username, f"📷 {filename} (Click para ver)", '#e67e22')
            
        except Exception as e:
            print(f"Error mostrando imagen: {e}")
            # Mensaje de fallback
            self.add_chat_message(app_data['username'], 
                                f"📷 Imagen: {app_data['filename']} (Error mostrando)", '#e74c3c')


def main():
    """Función principal"""
    root = tk.Tk()
    app = LayerChatClient(root)
    root.mainloop()


if __name__ == "__main__":
    main()