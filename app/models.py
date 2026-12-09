from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class User(Base):
    """SQLAlchemy ORM model representing an application user."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)

    calculations = relationship(
        "Calculation",
        back_populates="owner",
        cascade="all, delete-orphan",
    )


class Calculation(Base):
    """Base SQLAlchemy ORM model for polymorphic arithmetic calculations."""

    __tablename__ = "calculations"

    id = Column(Integer, primary_key=True, index=True)
    a = Column(Float, nullable=False)
    b = Column(Float, nullable=False)
    type = Column(String, nullable=False)
    result = Column(Float, nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="calculations")

    __mapper_args__ = {
        "polymorphic_identity": "calculation",
        "polymorphic_on": type,
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.result is None and self.a is not None and self.b is not None:
            try:
                self.result = self.get_result()
            except ValueError:
                pass

    def get_result(self) -> float:
        """Compute the arithmetic result for this calculation."""
        raise NotImplementedError("Subclasses must implement get_result()")

    def compute(self) -> float:
        """Alias for get_result()."""
        return self.get_result()


class AddCalculation(Calculation):
    """Polymorphic calculation subclass for addition."""

    __mapper_args__ = {
        "polymorphic_identity": "Add",
    }

    def get_result(self) -> float:
        return self.a + self.b


class SubtractCalculation(Calculation):
    """Polymorphic calculation subclass for subtraction."""

    __mapper_args__ = {
        "polymorphic_identity": "Sub",
    }

    def get_result(self) -> float:
        return self.a - self.b


SubCalculation = SubtractCalculation


class MultiplyCalculation(Calculation):
    """Polymorphic calculation subclass for multiplication."""

    __mapper_args__ = {
        "polymorphic_identity": "Multiply",
    }

    def get_result(self) -> float:
        return self.a * self.b


class DivideCalculation(Calculation):
    """Polymorphic calculation subclass for division."""

    __mapper_args__ = {
        "polymorphic_identity": "Divide",
    }

    def get_result(self) -> float:
        if self.b == 0:
            raise ValueError("Division by zero is not allowed")
        return self.a / self.b


class PowerCalculation(Calculation):
    """Polymorphic calculation subclass for exponentiation."""

    __mapper_args__ = {
        "polymorphic_identity": "Power",
    }

    def get_result(self) -> float:
        if abs(self.b) > 1000:
            raise ValueError("Exponent is too large")
        return float(self.a ** self.b)


class ModulusCalculation(Calculation):
    """Polymorphic calculation subclass for modulus."""

    __mapper_args__ = {
        "polymorphic_identity": "Modulus",
    }

    def get_result(self) -> float:
        if self.b == 0:
            raise ValueError("Modulus by zero is not allowed")
        return self.a % self.b
