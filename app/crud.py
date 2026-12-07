from sqlalchemy.orm import Session
from app.models import User, Vacancy, Application
from app.schemas import UserCreate, VacancyCreate, VacancyUpdate, ApplicationStatusUpdate
from app.auth import get_password_hash
from typing import List, Optional


def create_user(db: Session, user: UserCreate, role: str) -> User:
    hashed_password = get_password_hash(user.password)
    db_user = User(email=user.email, hashed_password=hashed_password, role=role)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def get_users_by_role(db: Session, role: str) -> List[User]:
    return db.query(User).filter(User.role == role).all()


def create_vacancy(db: Session, vacancy: VacancyCreate, hr_id: int) -> Vacancy:
    db_vacancy = Vacancy(title=vacancy.title, description=vacancy.description, hr_id=hr_id)
    db.add(db_vacancy)
    db.commit()
    db.refresh(db_vacancy)
    return db_vacancy


def get_vacancy(db: Session, vacancy_id: int) -> Optional[Vacancy]:
    return db.query(Vacancy).filter(Vacancy.id == vacancy_id).first()


def get_vacancies(db: Session, skip: int = 0, limit: int = 100) -> List[Vacancy]:
    return db.query(Vacancy).offset(skip).limit(limit).all()


def get_vacancies_by_hr(db: Session, hr_id: int) -> List[Vacancy]:
    return db.query(Vacancy).filter(Vacancy.hr_id == hr_id).all()


def update_vacancy(db: Session, vacancy_id: int, vacancy_update: VacancyUpdate) -> Optional[Vacancy]:
    db_vacancy = get_vacancy(db, vacancy_id)
    if db_vacancy:
        db_vacancy.title = vacancy_update.title
        db_vacancy.description = vacancy_update.description
        db.commit()
        db.refresh(db_vacancy)
    return db_vacancy


def delete_vacancy(db: Session, vacancy_id: int) -> bool:
    db_vacancy = get_vacancy(db, vacancy_id)
    if not db_vacancy:
        return False
    db.query(Application).filter(Application.vacancy_id == vacancy_id).delete()
    db.delete(db_vacancy)
    db.commit()
    return True


def create_application(db: Session, vacancy_id: int, candidate_id: int) -> Application:
    existing = db.query(Application).filter(
        Application.vacancy_id == vacancy_id,
        Application.candidate_id == candidate_id
    ).first()
    if existing:
        return existing
    db_app = Application(vacancy_id=vacancy_id, candidate_id=candidate_id, status="pending")
    db.add(db_app)
    db.commit()
    db.refresh(db_app)
    return db_app


def get_application(db: Session, application_id: int) -> Optional[Application]:
    return db.query(Application).filter(Application.id == application_id).first()


def get_applications_by_candidate(db: Session, candidate_id: int) -> List[Application]:
    return db.query(Application).filter(Application.candidate_id == candidate_id).all()


def get_applications_by_vacancy(db: Session, vacancy_id: int) -> List[Application]:
    return db.query(Application).filter(Application.vacancy_id == vacancy_id).all()


def update_application_status(db: Session, application_id: int, status_update: ApplicationStatusUpdate) -> Optional[Application]:
    db_app = get_application(db, application_id)
    if db_app:
        db_app.status = status_update.status
        db.commit()
        db.refresh(db_app)
    return db_app
