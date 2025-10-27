import json
from typing import Any, Dict, Tuple


def _clamp(value: float, minimum: float, maximum: float) -> float:
    if value < minimum:
        return minimum
    if value > maximum:
        return maximum
    return value


def compute_biological_age(payload: Dict[str, Any]) -> Tuple[float, Dict[str, float]]:
    """
    Estimate biological age using a simple, interpretable heuristic model.

    Required fields in payload:
      - age: chronological age in years (0-120)

    Optional fields (all numeric unless noted):
      - bmi (kg/m^2), resting_hr (bpm), systolic_bp (mmHg), vo2max (ml/kg/min)
      - sleep_hours (hours/night), steps_per_day (count), smoker (bool)

    This is a non-clinical, educational estimate only.
    """

    if "age" not in payload:
        raise ValueError("Missing required field: age")

    try:
        age = float(payload["age"])
    except (TypeError, ValueError):
        raise ValueError("Field 'age' must be a number")

    if not (0 <= age <= 120):
        raise ValueError("Field 'age' must be between 0 and 120")

    bmi = payload.get("bmi")
    resting_hr = payload.get("resting_hr")
    systolic_bp = payload.get("systolic_bp")
    vo2max = payload.get("vo2max")
    sleep_hours = payload.get("sleep_hours")
    steps_per_day = payload.get("steps_per_day")
    smoker = payload.get("smoker")

    delta_total = 0.0
    breakdown: Dict[str, float] = {}

    # BMI: ideal ~22; 0.4 years per unit away, capped at 10 years
    if bmi is not None:
        try:
            bmi = float(bmi)
            bmi_pen = _clamp(abs(bmi - 22.0) * 0.4, 0.0, 10.0)
            breakdown["bmi_years"] = round(bmi_pen, 2)
            delta_total += bmi_pen
        except (TypeError, ValueError):
            raise ValueError("Field 'bmi' must be a number")

    # Resting heart rate: ideal ~60 bpm; 0.1 years per bpm away, cap 8
    if resting_hr is not None:
        try:
            resting_hr = float(resting_hr)
            rhr_pen = _clamp(abs(resting_hr - 60.0) * 0.1, 0.0, 8.0)
            breakdown["resting_hr_years"] = round(rhr_pen, 2)
            delta_total += rhr_pen
        except (TypeError, ValueError):
            raise ValueError("Field 'resting_hr' must be a number")

    # Systolic BP: ideal ~110 mmHg; 0.05 years per mmHg away, cap 6
    if systolic_bp is not None:
        try:
            systolic_bp = float(systolic_bp)
            sbp_pen = _clamp(abs(systolic_bp - 110.0) * 0.05, 0.0, 6.0)
            breakdown["systolic_bp_years"] = round(sbp_pen, 2)
            delta_total += sbp_pen
        except (TypeError, ValueError):
            raise ValueError("Field 'systolic_bp' must be a number")

    # VO2max: ideal ~40 ml/kg/min; deficit adds 0.3y per unit below; surplus subtracts 0.15y per unit above
    if vo2max is not None:
        try:
            vo2max = float(vo2max)
            if vo2max < 40.0:
                vo2_pen = _clamp((40.0 - vo2max) * 0.3, 0.0, 9.0)
                breakdown["vo2max_years"] = round(vo2_pen, 2)
                delta_total += vo2_pen
            else:
                vo2_benefit = _clamp((vo2max - 40.0) * 0.15, 0.0, 5.0)
                breakdown["vo2max_years"] = round(-vo2_benefit, 2)
                delta_total -= vo2_benefit
        except (TypeError, ValueError):
            raise ValueError("Field 'vo2max' must be a number")

    # Sleep: ideal ~7.5 hours; 0.8 years per hour away, cap 4
    if sleep_hours is not None:
        try:
            sleep_hours = float(sleep_hours)
            sleep_pen = _clamp(abs(sleep_hours - 7.5) * 0.8, 0.0, 4.0)
            breakdown["sleep_years"] = round(sleep_pen, 2)
            delta_total += sleep_pen
        except (TypeError, ValueError):
            raise ValueError("Field 'sleep_hours' must be a number")

    # Steps per day: benefit if >= 8000, small penalty if very low
    if steps_per_day is not None:
        try:
            steps_per_day = float(steps_per_day)
            if steps_per_day >= 8000:
                benefit = _clamp(((steps_per_day - 8000.0) / 2000.0) * 1.5, 0.0, 5.0)
                breakdown["steps_years"] = round(-benefit, 2)
                delta_total -= benefit
            elif steps_per_day < 5000:
                penalty = _clamp(((5000.0 - steps_per_day) / 1000.0) * 0.6, 0.0, 3.0)
                breakdown["steps_years"] = round(penalty, 2)
                delta_total += penalty
            else:
                breakdown["steps_years"] = 0.0
        except (TypeError, ValueError):
            raise ValueError("Field 'steps_per_day' must be a number")

    # Smoking: fixed +5 years if true
    if smoker is not None:
        if isinstance(smoker, bool):
            if smoker:
                breakdown["smoker_years"] = 5.0
                delta_total += 5.0
            else:
                breakdown["smoker_years"] = 0.0
        elif isinstance(smoker, str):
            smoker_lower = smoker.strip().lower()
            if smoker_lower in {"true", "1", "yes", "y"}:
                breakdown["smoker_years"] = 5.0
                delta_total += 5.0
            elif smoker_lower in {"false", "0", "no", "n"}:
                breakdown["smoker_years"] = 0.0
            else:
                raise ValueError("Field 'smoker' must be boolean-like (true/false)")
        else:
            raise ValueError("Field 'smoker' must be a boolean")

    bio_age = round(_clamp(age + delta_total, 0.0, 130.0), 1)
    breakdown["delta_years_total"] = round(delta_total, 2)

    return bio_age, breakdown


def _ok_response(body: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def _error_response(status: int, message: str) -> Dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"error": message}),
    }


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """AWS Lambda handler compatible with API Gateway proxy events."""
    try:
        if isinstance(event, dict) and "body" in event:
            body = event.get("body")
            payload = json.loads(body) if isinstance(body, str) else (body or {})
        else:
            payload = event if isinstance(event, dict) else {}

        bio_age, breakdown = compute_biological_age(payload)
        response = {
            "biological_age": bio_age,
            "chronological_age": float(payload["age"]),
            "breakdown": breakdown,
        }
        return _ok_response(response)
    except ValueError as ve:
        return _error_response(400, str(ve))
    except Exception:
        # Avoid leaking internals in responses
        return _error_response(500, "Internal server error")


