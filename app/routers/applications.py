from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.schemas import ApplicationOut, ApplicationStatusUpdate
from app.models import User, Application
from app.crud import (
    create_application, get_application, get_applications_by_candidate,
    get_applications_by_vacancy, update_application_status, get_vacancy
)
from app.auth import get_current_user, require_role
from app.models import User
from app.websocket_manager import manager
import asyncio

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post("/apply/{vacancy_id}", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
async def apply_to_vacancy(
    vacancy_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("candidate"))
):
    vacancy = get_vacancy(db, vacancy_id)
    if not vacancy:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    existing = db.query(Application).filter(
        Application.vacancy_id == vacancy_id,
        Application.candidate_id == current_user.id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already applied to this vacancy")
    application = create_application(db, vacancy_id, current_user.id)
    message = {
        "type": "new_application",
        "application_id": application.id,
        "vacancy_id": vacancy_id,
        "vacancy_title": vacancy.title,
        "candidate_email": current_user.email,
        "message": f"Новый отклик на вакансию '{vacancy.title}' от {current_user.email}"
    }
    await manager.send_personal_message(message, vacancy.hr_id)
    return application


@router.get("/my", response_model=List[ApplicationOut])
def list_my_applications(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("candidate"))
):
    return get_applications_by_candidate(db, current_user.id)


@router.get("/vacancy/{vacancy_id}", response_model=List[ApplicationOut])
def list_applications_for_vacancy(
    vacancy_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("hr"))
):
    vacancy = get_vacancy(db, vacancy_id)
    if not vacancy:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    if vacancy.hr_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view applications for this vacancy")
    return get_applications_by_vacancy(db, vacancy_id)


@router.put("/{application_id}/status", response_model=ApplicationOut)
async def change_application_status(
    application_id: int,
    status_update: ApplicationStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("hr"))
):
    application = get_application(db, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    vacancy = get_vacancy(db, application.vacancy_id)
    if vacancy.hr_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to change status of this application")
    updated = update_application_status(db, application_id, status_update)
    message = {
        "type": "status_change",
        "application_id": application_id,
        "vacancy_id": application.vacancy_id,
        "new_status": status_update.status,
        "message": f"Статус вашего отклика на вакансию '{vacancy.title}' изменён на '{status_update.status}'"
    }
    await manager.send_personal_message(message, application.candidate_id)
    return updated
