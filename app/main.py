from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.database import engine, Base, SessionLocal
from app.models import User
from app.auth import get_password_hash
from app.routers import auth, admin, vacancies, applications, websocket
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            admin_user = db.query(User).filter(User.email == "admin@hrportal.local").first()
            if not admin_user:
                admin = User(
                    email="admin@hrportal.local",
                    hashed_password=get_password_hash("admin123"),
                    role="admin"
                )
                db.add(admin)
                db.commit()
                logger.info("Admin user created: admin@hrportal.local / admin123")
            else:
                logger.info("Admin user already exists")
        except Exception as e:
            logger.error(f"Error seeding admin: {e}")
            db.rollback()
        finally:
            db.close()
    except Exception as e:
        logger.warning(f"Database initialization skipped (likely tests or DB not ready): {e}")
    yield


app = FastAPI(
    title="HR-портал компании",
    description="Система автоматизации процесса найма. Учебный проект по разработке клиент-серверных приложений.",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(vacancies.router)
app.include_router(applications.router)
app.include_router(websocket.router)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def root():
    return {
        "message": "HR-портал API",
        "docs": "/docs",
        "redoc": "/redoc",
        "frontend": "/static/index.html"
    }
