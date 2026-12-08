from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Header, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import jwt

from app.database import engine, Base, get_db
from app.factory import CalculationFactory
from app.models import User, Calculation
from app.schemas import (
    UserCreate,
    UserRead,
    UserAuthResponse,
    UserLogin,
    CalculationCreate,
    CalculationUpdate,
    CalculationRead,
)
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)

Base.metadata.create_all(bind=engine)

app = FastAPI()

Path("static").mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")


def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid token",
        )
    token = authorization.split(" ", 1)[1]
    try:
        payload = decode_access_token(token)
        user_id = payload.get("user_id")
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return db_user


@app.get("/")
def read_root():
    return {"status": "running"}


@app.get("/register.html")
def serve_register_page():
    return FileResponse("static/register.html")


@app.get("/login.html")
def serve_login_page():
    return FileResponse("static/login.html")


@app.get("/calculations.html")
def serve_calculations_page():
    return FileResponse("static/calculations.html")


@app.post("/register", response_model=UserAuthResponse, status_code=status.HTTP_201_CREATED)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    if len(user.password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters",
        )

    username_value = user.username if user.username else user.email

    existing_user = db.query(User).filter(
        (User.username == username_value) | (User.email == user.email)
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered",
        )

    db_user = User(
        username=username_value,
        email=user.email,
        password_hash=hash_password(user.password),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    token = create_access_token({"sub": db_user.email, "user_id": db_user.id})
    return {
        "id": db_user.id,
        "username": db_user.username,
        "email": db_user.email,
        "access_token": token,
        "token_type": "bearer",
    }


@app.post("/login")
def login_user(user: UserLogin, db: Session = Depends(get_db)):
    db_user = None
    if user.email:
        db_user = db.query(User).filter(User.email == user.email).first()
    elif user.username:
        db_user = db.query(User).filter(User.username == user.username).first()

    if not db_user or not verify_password(user.password, db_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token({"sub": db_user.email, "user_id": db_user.id})
    return {
        "access_token": token,
        "token_type": "bearer",
        "message": "Login successful",
        "user_id": db_user.id,
        "username": db_user.username,
        "email": db_user.email,
    }


@app.post("/users/register", response_model=UserAuthResponse, status_code=status.HTTP_201_CREATED)
def register_user_alias(user: UserCreate, db: Session = Depends(get_db)):
    return register_user(user, db)


@app.post("/users/login")
def login_user_alias(user: UserLogin, db: Session = Depends(get_db)):
    return login_user(user, db)


@app.get("/users/me", response_model=UserRead)
def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user


@app.post("/users/", response_model=UserAuthResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    return register_user(user, db)


@app.get("/users/{user_id}", response_model=UserRead)
def read_user(user_id: int, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return db_user


@app.get("/calculations", response_model=List[CalculationRead])
def browse_calculations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Calculation).filter(Calculation.user_id == current_user.id).all()


@app.get("/calculations/{calc_id}", response_model=CalculationRead)
def read_calculation(
    calc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_calc = db.query(Calculation).filter(Calculation.id == calc_id).first()
    if not db_calc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calculation not found",
        )
    if db_calc.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this calculation",
        )
    return db_calc


@app.post("/calculations", response_model=CalculationRead, status_code=status.HTTP_201_CREATED)
def add_calculation(
    calc: CalculationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        db_calc = CalculationFactory.create_calculation(
            calc_type=calc.type.value,
            a=calc.a,
            b=calc.b,
            user_id=current_user.id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    db.add(db_calc)
    db.commit()
    db.refresh(db_calc)
    return db_calc


@app.put("/calculations/{calc_id}", response_model=CalculationRead)
def edit_calculation(
    calc_id: int,
    calc_update: CalculationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_calc = db.query(Calculation).filter(Calculation.id == calc_id).first()
    if not db_calc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calculation not found",
        )
    if db_calc.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this calculation",
        )

    new_a = calc_update.a if calc_update.a is not None else db_calc.a
    new_b = calc_update.b if calc_update.b is not None else db_calc.b
    new_type = calc_update.type.value if calc_update.type is not None else db_calc.type

    try:
        temp_calc = CalculationFactory.create_calculation(new_type, new_a, new_b)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    db.query(Calculation).filter(Calculation.id == calc_id).update({
        "a": new_a,
        "b": new_b,
        "type": new_type,
        "result": temp_calc.result,
    })
    db.commit()
    db.expire_all()
    return db.query(Calculation).filter(Calculation.id == calc_id).first()


@app.patch("/calculations/{calc_id}", response_model=CalculationRead)
def patch_calculation(
    calc_id: int,
    calc_update: CalculationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return edit_calculation(calc_id, calc_update, db, current_user)


@app.delete("/calculations/{calc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_calculation(
    calc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_calc = db.query(Calculation).filter(Calculation.id == calc_id).first()
    if not db_calc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calculation not found",
        )
    if db_calc.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this calculation",
        )
    db.delete(db_calc)
    db.commit()
    return None
