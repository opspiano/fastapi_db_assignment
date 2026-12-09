from collections import Counter
import logging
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
    UserUpdate,
    PasswordChange,
    UserRead,
    UserAuthResponse,
    UserLogin,
    CalculationCreate,
    CalculationUpdate,
    CalculationRead,
    CalculationStats,
)
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("fastapi_calculator")

Base.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI Calculator & User Management API")

Path("static").mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")


def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> User:
    """Decode the Bearer JWT token from the Authorization header and return the authenticated User."""
    if not authorization or not authorization.startswith("Bearer "):
        logger.warning("Unauthorized access attempt: missing or malformed Bearer header")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid token",
        )
    token = authorization.split(" ", 1)[1]
    try:
        payload = decode_access_token(token)
        user_id = payload.get("user_id")
    except jwt.PyJWTError as exc:
        logger.warning("JWT verification failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        logger.warning("JWT referenced non-existent user_id=%s", user_id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return db_user


@app.get("/")
def read_root():
    """Health check endpoint."""
    return {"status": "running"}


@app.get("/register.html")
def serve_register_page():
    """Serve the user registration front-end page."""
    return FileResponse("static/register.html")


@app.get("/login.html")
def serve_login_page():
    """Serve the user login front-end page."""
    return FileResponse("static/login.html")


@app.get("/calculations.html")
def serve_calculations_page():
    """Serve the calculation BREAD and statistics dashboard page."""
    return FileResponse("static/calculations.html")


@app.get("/profile.html")
def serve_profile_page():
    """Serve the user profile and password management page."""
    return FileResponse("static/profile.html")


@app.post("/register", response_model=UserAuthResponse, status_code=status.HTTP_201_CREATED)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    """Validate input, hash password with bcrypt, persist new user, and return a signed JWT."""
    if len(user.password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters",
        )

    username_value = user.username.strip() if user.username else user.email

    existing_user = db.query(User).filter(
        (User.username == username_value) | (User.email == user.email)
    ).first()
    if existing_user:
        logger.info("Registration rejected due to duplicate email/username: %s", user.email)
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
    logger.info("New user registered: id=%s email=%s", db_user.id, db_user.email)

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
    """Authenticate user credentials and issue a JWT token."""
    db_user = None
    if user.email:
        db_user = db.query(User).filter(User.email == user.email).first()
    elif user.username:
        db_user = db.query(User).filter(User.username == user.username).first()

    if not db_user or not verify_password(user.password, db_user.password_hash):
        logger.warning("Failed login attempt for email=%s username=%s", user.email, user.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    logger.info("User logged in: id=%s email=%s", db_user.id, db_user.email)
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
    """Alias route for user registration."""
    return register_user(user, db)


@app.post("/users/login")
def login_user_alias(user: UserLogin, db: Session = Depends(get_db)):
    """Alias route for user login."""
    return login_user(user, db)


@app.get("/users/me", response_model=UserRead)
def read_current_user(current_user: User = Depends(get_current_user)):
    """Return the profile of the currently authenticated user."""
    return current_user


@app.put("/users/me", response_model=UserRead)
def update_current_user(
    profile_update: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update the authenticated user's username or email after checking uniqueness."""
    if profile_update.username is not None:
        cleaned_username = profile_update.username.strip()
        if not cleaned_username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username cannot be empty",
            )
        duplicate_username = (
            db.query(User)
            .filter(User.username == cleaned_username, User.id != current_user.id)
            .first()
        )
        if duplicate_username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username or email already in use",
            )
        current_user.username = cleaned_username

    if profile_update.email is not None:
        duplicate_email = (
            db.query(User)
            .filter(User.email == profile_update.email, User.id != current_user.id)
            .first()
        )
        if duplicate_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username or email already in use",
            )
        current_user.email = profile_update.email

    db.commit()
    db.refresh(current_user)
    logger.info("User profile updated: id=%s", current_user.id)
    return current_user


@app.post("/users/change-password")
def change_current_user_password(
    payload: PasswordChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Verify the current password and update the user's password hash."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    if len(payload.new_password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 6 characters",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from current password",
        )

    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    logger.info("User password changed: id=%s", current_user.id)
    return {"message": "Password updated successfully"}


@app.post("/users/", response_model=UserAuthResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Create user endpoint compatible with legacy user tests."""
    return register_user(user, db)


@app.get("/users/{user_id}", response_model=UserRead)
def read_user(user_id: int, db: Session = Depends(get_db)):
    """Retrieve a user record by ID."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return db_user


@app.get("/calculations/stats", response_model=CalculationStats)
def get_calculation_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compute usage summary statistics for calculations owned by the current user."""
    records = db.query(Calculation).filter(Calculation.user_id == current_user.id).all()
    total = len(records)
    if total == 0:
        return CalculationStats(
            total_calculations=0,
            average_a=0.0,
            average_b=0.0,
            average_result=0.0,
            most_used_operation=None,
        )

    avg_a = round(sum(item.a for item in records) / total, 2)
    avg_b = round(sum(item.b for item in records) / total, 2)
    avg_result = round(sum(item.result for item in records) / total, 2)
    op_counts = Counter(item.type for item in records)
    most_used = op_counts.most_common(1)[0][0]

    return CalculationStats(
        total_calculations=total,
        average_a=avg_a,
        average_b=avg_b,
        average_result=avg_result,
        most_used_operation=most_used,
    )


@app.get("/calculations", response_model=List[CalculationRead])
def browse_calculations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Browse all calculations belonging to the authenticated user."""
    return db.query(Calculation).filter(Calculation.user_id == current_user.id).all()


@app.get("/calculations/{calc_id}", response_model=CalculationRead)
def read_calculation(
    calc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Read a specific calculation by ID after verifying user ownership."""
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
    """Create and persist a new calculation for the authenticated user."""
    try:
        db_calc = CalculationFactory.create_calculation(
            calc_type=calc.type.value,
            a=calc.a,
            b=calc.b,
            user_id=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    db.add(db_calc)
    db.commit()
    db.refresh(db_calc)
    logger.info("Calculation created: id=%s type=%s user_id=%s", db_calc.id, db_calc.type, current_user.id)
    return db_calc


@app.put("/calculations/{calc_id}", response_model=CalculationRead)
def edit_calculation(
    calc_id: int,
    calc_update: CalculationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update operands or operation type of an existing calculation owned by the user."""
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
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    db.query(Calculation).filter(Calculation.id == calc_id).update({
        "a": new_a,
        "b": new_b,
        "type": new_type,
        "result": temp_calc.result,
    })
    db.commit()
    db.expire_all()
    logger.info("Calculation updated: id=%s user_id=%s", calc_id, current_user.id)
    return db.query(Calculation).filter(Calculation.id == calc_id).first()


@app.patch("/calculations/{calc_id}", response_model=CalculationRead)
def patch_calculation(
    calc_id: int,
    calc_update: CalculationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Partially update an existing calculation."""
    return edit_calculation(calc_id, calc_update, db, current_user)


@app.delete("/calculations/{calc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_calculation(
    calc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a specific calculation owned by the authenticated user."""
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
    logger.info("Calculation deleted: id=%s user_id=%s", calc_id, current_user.id)
    return None
