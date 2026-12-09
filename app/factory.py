from typing import Optional
from app.models import (
    Calculation,
    AddCalculation,
    SubtractCalculation,
    MultiplyCalculation,
    DivideCalculation,
    PowerCalculation,
    ModulusCalculation,
)


class CalculationFactory:
    """Factory class responsible for instantiating polymorphic Calculation subclasses."""

    _registry = {
        "Add": AddCalculation,
        "Sub": SubtractCalculation,
        "Subtract": SubtractCalculation,
        "Multiply": MultiplyCalculation,
        "Divide": DivideCalculation,
        "Power": PowerCalculation,
        "Modulus": ModulusCalculation,
    }

    @classmethod
    def create_calculation(
        cls,
        calc_type: str,
        a: float,
        b: float,
        user_id: Optional[int] = None,
    ) -> Calculation:
        """Instantiate the matching Calculation subclass, validate operands, and compute result."""
        calc_cls = cls._registry.get(calc_type)
        if not calc_cls:
            raise ValueError(f"Unsupported calculation type: {calc_type}")

        calc = calc_cls(a=a, b=b, user_id=user_id)
        calc.result = calc.get_result()
        return calc
