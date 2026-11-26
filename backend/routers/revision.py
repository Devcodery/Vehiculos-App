from datetime import date
from typing import Optional, List
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select, col
from database import get_session
from models import RevisionType, Revision, RevisionProducts, Vehicle, User, Product
from security import get_current_user
from services.audit_logger import log_action

router = APIRouter(prefix="/revisiones", tags=["Revisiones"])


class ProductoUtilizadoIn(BaseModel):
    producto_id: int
    cantidad: int

class RevisionCreateIn(BaseModel):
    vehiculo_id: str
    tipo_revision_id: int
    kilometro_servicio: int
    precio: Optional[float] = None
    nota: Optional[str] = None
    productos_utilizados: List[ProductoUtilizadoIn] = []

class RevisionUpdateIn(BaseModel):
    tipo_revision_id: Optional[int] = None
    kilometro_servicio: Optional[int] = None
    precio: Optional[float] = None
    nota: Optional[str] = None
    fecha: Optional[date] = None
    productos_utilizados: Optional[List[ProductoUtilizadoIn]] = None

class RevisionTypeUpdate(BaseModel):
    nombre: Optional[str] = None
    detalles: Optional[str] = None
    cada_cuantos_Km: Optional[int] = None
    cada_cuantos_Meses: Optional[int] = None


def _get_revision_products(session: Session, revision_id: int) -> list[dict]:
    """Return product details and quantities linked to a revision."""
    products_query = session.exec(
        select(Product, RevisionProducts.cantidad)
        .join(RevisionProducts, col(RevisionProducts.producto_id) == Product.producto_id)
        .where(RevisionProducts.revision_id == revision_id)
    ).all()

    return [
        {
            "producto_id": prod.producto_id,
            "marca": prod.marca,
            "nombre": prod.nombre,
            "referencia": prod.referencia,
            "categoria": prod.categoria,
            "imagen": prod.imagen,
            "tipo_revision_id": prod.tipo_revision_id,
            "cantidad": cantidad,
        }
        for prod, cantidad in products_query
    ]


def _validate_and_aggregate_products(
    session: Session, items: List[ProductoUtilizadoIn]
) -> dict[int, int]:
    """Validate item quantities, sum duplicate producto_id entries, and verify products exist."""
    aggregated: dict[int, int] = {}
    for item in items:
        if item.cantidad < 1:
            raise HTTPException(
                status_code=400,
                detail="La cantidad de cada producto debe ser al menos 1",
            )
        aggregated[item.producto_id] = aggregated.get(item.producto_id, 0) + item.cantidad

    if not aggregated:
        return {}

    existing_ids = set(
        session.exec(
            select(Product.producto_id).where(
                col(Product.producto_id).in_(list(aggregated.keys()))
            )
        ).all()
    )
    for prod_id in aggregated:
        if prod_id not in existing_ids:
            raise HTTPException(status_code=404, detail=f"Producto {prod_id} no encontrado")

    return aggregated


@router.post("/tipos/", response_model=RevisionType)
async def create_revision_type(revision_type: RevisionType,
                               current_user: User = Depends(get_current_user),
                               session: Session = Depends(get_session)):
    revision_type.user_id = current_user.user_id
    session.add(revision_type)
    session.commit()
    session.refresh(revision_type)
    log_action("revisions", "creacion_tipo_servicio", current_user.email, f"Creado tipo de servicio {revision_type.nombre} (Intervalo: {revision_type.cada_cuantos_Km} km)")
    return revision_type

@router.post("/")
async def create_revision(revision_data: RevisionCreateIn,
                          current_user: User = Depends(get_current_user),
                          session: Session = Depends(get_session)):
    
    vehicle = session.exec(
        select(Vehicle).where(Vehicle.matricula == revision_data.vehiculo_id, Vehicle.user_id == current_user.user_id)
    ).first()
    
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehículo no encontrado o acceso denegado")

    rev_type = session.get(RevisionType, revision_data.tipo_revision_id)
    if not rev_type:
        raise HTTPException(status_code=404, detail="Tipo de revisión no encontrado")

    # Validate products before persisting the revision to avoid orphan records on error.
    aggregated_products = _validate_and_aggregate_products(
        session, revision_data.productos_utilizados
    )

    nueva_revision = Revision(
        vehiculo_id=revision_data.vehiculo_id,
        tipo_revision_id=revision_data.tipo_revision_id,
        kilometro_servicio=revision_data.kilometro_servicio,
        precio=revision_data.precio,
        nota=revision_data.nota
    )
    
    session.add(nueva_revision)
    session.flush()

    for prod_id, cantidad in aggregated_products.items():
        link = RevisionProducts(
            revision_id=nueva_revision.revision_id,
            producto_id=prod_id,
            cantidad=cantidad
        )
        session.add(link)

    session.commit()
    session.refresh(nueva_revision)
    
    next_service_km = nueva_revision.kilometro_servicio + rev_type.cada_cuantos_Km
    log_action("revisions", "registro_revision", current_user.email, f"Registrada revisión {nueva_revision.revision_id} para coche {nueva_revision.vehiculo_id} ({rev_type.nombre}) a los {nueva_revision.kilometro_servicio} km")
    
    return {
        "message": "Revisión registrada con éxito",
        "revision_id": nueva_revision.revision_id,
        "reminder": f"Tu próximo/a {rev_type.nombre} debería ser a los {next_service_km} km"
    }

@router.get("/")
async def list_revisions(current_user: User = Depends(get_current_user),
                         session: Session = Depends(get_session)):
    user_vehicles = session.exec(
        select(Vehicle.matricula).where(Vehicle.user_id == current_user.user_id)
    ).all()
    
    if not user_vehicles:
        return []
        
    statement = select(Revision).where(col(Revision.vehiculo_id).in_(user_vehicles))
    revisions = session.exec(statement).all()
    
    result = []
    for rev in revisions:
        rev_data = rev.model_dump()
        rev_type = session.get(RevisionType, rev.tipo_revision_id)
        rev_data["tipo_revision_nombre"] = rev_type.nombre if rev_type else "Mantenimiento"
        rev_data["productos"] = _get_revision_products(session, rev.revision_id)
        result.append(rev_data)
        
    return result

@router.get("/tipos/mis/", response_model=list[RevisionType])
async def list_revision_type(current_user: User = Depends(get_current_user),
                             session: Session = Depends(get_session)):
    statement = select(RevisionType).where(RevisionType.user_id == current_user.user_id)
    revision_type = session.exec(statement).all()
    return revision_type

@router.get("/tipos/", response_model=list[RevisionType])
async def list_all_revision_types(current_user: User = Depends(get_current_user),
                                  session: Session = Depends(get_session)):
    statement = select(RevisionType).where(RevisionType.user_id == current_user.user_id)
    revision_types = session.exec(statement).all()
    return revision_types

@router.patch("/tipos/{tipo_revision_id}", response_model=RevisionType)
async def update_revision_type(tipo_revision_id: int,
                               data: RevisionTypeUpdate,
                               current_user: User = Depends(get_current_user),
                               session: Session = Depends(get_session)):
    db_type = session.exec(
        select(RevisionType).where(RevisionType.tipo_revision_id == tipo_revision_id, RevisionType.user_id == current_user.user_id)
    ).first()
    
    if not db_type:
        raise HTTPException(status_code=404, detail="Tipo de revisión no encontrado o acceso denegado")
        
    update_data = data.model_dump(exclude_unset=True)
    for key, val in update_data.items():
        setattr(db_type, key, val)
        
    session.add(db_type)
    session.commit()
    session.refresh(db_type)
    log_action("revisions", "actualizacion_tipo_servicio", current_user.email, f"Actualizado tipo de servicio {db_type.tipo_revision_id} - {db_type.nombre}")
    return db_type

@router.delete("/tipos/{tipo_revision_id}")
async def delete_revision_type(tipo_revision_id: int,
                               current_user: User = Depends(get_current_user),
                               session: Session = Depends(get_session)):
    db_type = session.exec(
        select(RevisionType).where(RevisionType.tipo_revision_id == tipo_revision_id, RevisionType.user_id == current_user.user_id)
    ).first()
    
    if not db_type:
        raise HTTPException(status_code=404, detail="Tipo de revisión no encontrado o acceso denegado")
        
    session.delete(db_type)
    session.commit()
    log_action("revisions", "eliminacion_tipo_servicio", current_user.email, f"Eliminado tipo de servicio {tipo_revision_id}")
    return {"mensaje": "Tipo de revisión eliminado con éxito"}

@router.patch("/{revision_id}")
async def update_revision(revision_id: int,
                          revision_data: RevisionUpdateIn,
                          current_user: User = Depends(get_current_user),
                          session: Session = Depends(get_session)):
    revision = session.get(Revision, revision_id)
    if not revision:
        raise HTTPException(status_code=404, detail="Revisión no encontrada")
        
    vehicle = session.exec(
        select(Vehicle).where(Vehicle.matricula == revision.vehiculo_id, Vehicle.user_id == current_user.user_id)
    ).first()
    if not vehicle:
        raise HTTPException(status_code=403, detail="Acceso denegado")
        
    if revision_data.tipo_revision_id is not None:
        rev_type = session.get(RevisionType, revision_data.tipo_revision_id)
        if not rev_type:
            raise HTTPException(status_code=404, detail="Tipo de revisión no encontrado")

    # Validate products before mutating the revision or deleting existing product links.
    aggregated_products = (
        _validate_and_aggregate_products(session, revision_data.productos_utilizados)
        if revision_data.productos_utilizados is not None
        else None
    )

    if revision_data.tipo_revision_id is not None:
        revision.tipo_revision_id = revision_data.tipo_revision_id
        
    if revision_data.kilometro_servicio is not None:
        revision.kilometro_servicio = revision_data.kilometro_servicio
        
    if revision_data.precio is not None:
        revision.precio = revision_data.precio
        
    if revision_data.nota is not None:
        revision.nota = revision_data.nota
        
    if revision_data.fecha is not None:
        revision.fecha = revision_data.fecha

    session.add(revision)
    
    if aggregated_products is not None:
        existing_links = session.exec(
            select(RevisionProducts).where(RevisionProducts.revision_id == revision.revision_id)
        ).all()
        for link in existing_links:
            session.delete(link)
        # Flush deletes before inserting new links so identical (revision_id, producto_id) keys do not collide.
        session.flush()
        
        for prod_id, cantidad in aggregated_products.items():
            link = RevisionProducts(
                revision_id=revision.revision_id,
                producto_id=prod_id,
                cantidad=cantidad
            )
            session.add(link)

    session.commit()
    session.refresh(revision)
        
    log_action("revisions", "actualizacion_revision", current_user.email, f"Actualizada revisión {revision.revision_id} para coche {revision.vehiculo_id}")
    
    rev_type = session.get(RevisionType, revision.tipo_revision_id)
    updated_data = revision.model_dump()
    updated_data["tipo_revision_nombre"] = rev_type.nombre if rev_type else "Mantenimiento"
    updated_data["productos"] = _get_revision_products(session, revision.revision_id)
    
    return updated_data

@router.delete("/{revision_id}")
async def delete_revision(revision_id: int,
                          current_user: User = Depends(get_current_user),
                          session: Session = Depends(get_session)):
    revision = session.get(Revision, revision_id)
    if not revision:
        raise HTTPException(status_code=404, detail="Revisión no encontrada")
        
    vehicle = session.exec(
        select(Vehicle).where(Vehicle.matricula == revision.vehiculo_id, Vehicle.user_id == current_user.user_id)
    ).first()
    if not vehicle:
        raise HTTPException(status_code=403, detail="Acceso denegado")
        
    existing_links = session.exec(
        select(RevisionProducts).where(RevisionProducts.revision_id == revision.revision_id)
    ).all()
    for link in existing_links:
        session.delete(link)
        
    session.delete(revision)
    session.commit()
    
    log_action("revisions", "eliminacion_revision", current_user.email, f"Eliminada revisión {revision_id} para coche {revision.vehiculo_id}")
    return {"mensaje": "Revisión eliminada con éxito"}
