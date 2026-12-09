from typing import Optional
from app.models import Calculation


class CalculationFactory:
    """Factory class responsible for validating operands and instantiating Calculation models."""

    @staticmethod
    def create_calculation(
        calc_type: str,
        a: float,
        b: float,
        user_id: Optional[int] = None,
    ) -> Calculation:
        """Compute the result for supported arithmetic operations and return a Calculation ORM instance."""
        if calc_type == "Add":
            result = a + b
        elif calc_type == "Sub":
            result = a - b
        elif calc_type == "Multiply":
            result = a * b
        elif calc_type == "Divide":
            if b == 0:
                raise ValueError("Division by zero is not allowed")
            result = a / b
        elif calc_type == "Power":
            if abs(b) > 1000:
                raise ValueError("Exponent is too large")
            result = float(a ** b)
        elif calc_type == "Modulus":
            if b == 0:
                raise ValueError("Modulus by zero is not allowed")
            result = a % b
        else:
            raise ValueError(f"Invalid calculation type: {calc_type}")

        return Calculation(
            a=a,
            b=b,
            type=calc_type,
            result=result,
            user_id=user_id,
        )
