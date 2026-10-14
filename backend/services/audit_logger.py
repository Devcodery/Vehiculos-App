import os
from datetime import datetime

from fastapi import Request

LOGS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "logs"))

def get_client_ip(request: Request) -> str:
    """Extrae la IP real del cliente respetando cabeceras de proxy inverso (X-Forwarded-For, X-Real-IP)."""
    # 1. Cabecera X-Forwarded-For (si hay proxy intermedio, el primer valor es el cliente original)
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    
    # 2. Cabecera X-Real-IP
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()
    
    # 3. Socket TCP directo
    if request.client and request.client.host:
        return request.client.host
        
    return "N/A"

def log_action(categoria: str, accion: str, usuario_email: str, detalles: str, ip: str = "N/A"):
    os.makedirs(LOGS_DIR, exist_ok=True)
    filename = os.path.join(LOGS_DIR, f"{categoria}.log")
    
    LIMIT_BYTES = 200 * 1024 * 1024
    if os.path.exists(filename) and os.path.getsize(filename) >= LIMIT_BYTES:
        try:
            os.remove(filename)
        except Exception as e:
            print(f"[Audit Logger] Error al borrar log excedido: {str(e)}")
            
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{now_str}] [{ip}] [{usuario_email}] {accion.upper()}: {detalles}\n"
    
    try:
        with open(filename, "a", encoding="utf-8") as f:
            f.write(log_line)
    except Exception as e:
        print(f"[Audit Logger] Error al escribir en log {categoria}: {str(e)}")
