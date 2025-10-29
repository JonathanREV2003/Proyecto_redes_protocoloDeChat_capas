# Proyecto_redes - Cliente Chat

## _Presentacion del proyecto_: https://drive.google.com/file/d/1759fJnKQOEhrQxh_YlXPXsivVhsDLnl9/view?usp=sharing 

Este proyecto es un cliente GUI de un protocolo de chat por capas implementado en `Cliente.py`.

Requisitos:
- Python 3.8+
- Virtual environment (recomendado)

Dependencias (listadas en `requirements.txt`):
- pycryptodome
- Pillow

Instrucciones (PowerShell - Windows):

1. Abrir PowerShell y ubicarse en la carpeta del proyecto:

```powershell
cd "C:\Users\YourPC\Documents\Proyecto_redes" (ruta ejemplo)
```

2. Crear el entorno virtual:

```powershell
python -m venv .venv
```

3. Activar el entorno virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Actualizar pip (opcional pero recomendado):

```powershell
python -m pip install --upgrade pip
```

5. Instalar dependencias:

```powershell
pip install -r requirements.txt
```

6. Ejecutar el cliente:

```powershell
python Cliente.py
```
7. Ejecutar el servidor:

```powershell
python Server.py
```

Notas:
- El cliente intenta conectarse por defecto a 127.0.0.1:5000, asegúrate de tener el servidor levantado.
- El servidor usa una clave de cifrado compartida distinta, tendrás que sincronizar la clave `encryption_key` entre cliente y servidor.

-------------------------------------- 

<img width="1190" height="806" alt="image" src="https://github.com/user-attachments/assets/0801cf15-1014-4ae1-b449-90e75166a2a7" />


