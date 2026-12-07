from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.schemas import VacancyCreate, VacancyUpdate, VacancyOut
from app.crud import (
    create_vacancy, get_vacancy, get_vacancies, get_vacancies_by_hr,
    update_vacancy, delete_vacancy
)
from app.auth import get_current_user, require_role
from app.models import User

router = APIRouter(prefix="/vacancies", tags=["vacancies"])


@router.get("/", response_model=List[VacancyOut])
def list_vacancies(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return get_vacancies(db, skip=skip, limit=limit)


@router.get("/my", response_model=List[VacancyOut])
def list_my_vacancies(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("hr"))
):
    return get_vacancies_by_hr(db, current_user.id)


@router.post("/", response_model=VacancyOut, status_code=status.HTTP_201_CREATED)
def create_new_vacancy(
    vacancy: VacancyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("hr"))
):
    return create_vacancy(db, vacancy, current_user.id)


@router.get("/{vacancy_id}", response_model=VacancyOut)
def get_one_vacancy(vacancy_id: int, db: Session = Depends(get_db)):
    vacancy = get_vacancy(db, vacancy_id)
    if not vacancy:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return vacancy


@router.put("/{vacancy_id}", response_model=VacancyOut)
def update_existing_vacancy(
    vacancy_id: int,
    vacancy_update: VacancyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("hr"))
):
    vacancy = get_vacancy(db, vacancy_id)
    if not vacancy:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    if vacancy.hr_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to edit this vacancy")
    updated = update_vacancy(db, vacancy_id, vacancy_update)
    return updated


@router.delete("/{vacancy_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_existing_vacancy(
    vacancy_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("hr"))
):
    vacancy = get_vacancy(db, vacancy_id)
    if not vacancy:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    if vacancy.hr_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this vacancy")
    delete_vacancy(db, vacancy_id)
    return None
