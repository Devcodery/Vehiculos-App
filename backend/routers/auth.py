from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select
from database import get_session
from models import User
from security import verificar_password, create_access_token
from services.audit_logger import log_action, get_client_ip

router = APIRouter(prefix="/auth", tags=["Autenticación"])

@router.post("/token")
async def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    client_ip = get_client_ip(request)
    statement = select(User).where(User.email == form_data.username)
    user = session.exec(statement).first()
    
    if not user:
        log_action("auth", "login_fallido", form_data.username, "Intento de inicio de sesión con usuario inexistente", ip=client_ip)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales invalidas")
    
    if not verificar_password(form_data.password, user.password_hash):
        log_action("auth", "login_fallido", user.email, "Intento de inicio de sesión con contraseña incorrecta", ip=client_ip)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales invalidas")
    
    access_token = create_access_token(data={"sub": user.email, "id": user.user_id})
    log_action("auth", "inicio_sesion", user.email, f"Usuario {user.nombre} inició sesión correctamente", ip=client_ip)
    
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "user_data": {
            "id": user.user_id,
            "email": user.email,
            "nombre": user.nombre,
            "rol": user.rol
        }
    }
