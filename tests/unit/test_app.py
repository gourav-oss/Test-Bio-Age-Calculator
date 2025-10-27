import json
import sys
from pathlib import Path

# Ensure the function source directory is importable
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
sys.path.append(str(SRC))

from app import compute_biological_age, lambda_handler  # type: ignore


def test_compute_biological_age_smoker_penalty():
    payload_non_smoker = {"age": 40, "smoker": False}
    payload_smoker = {"age": 40, "smoker": True}

    age_non_smoker, _ = compute_biological_age(payload_non_smoker)
    age_smoker, _ = compute_biological_age(payload_smoker)

    assert age_smoker == age_non_smoker + 5.0


def test_lambda_handler_minimal_payload_returns_200():
    event = {
        "resource": "/bio-age",
        "path": "/bio-age",
        "httpMethod": "POST",
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"age": 35, "bmi": 23.5}),
        "isBase64Encoded": False,
    }

    response = lambda_handler(event, None)
    assert response["statusCode"] == 200
    body = json.loads(response["body"])  # type: ignore
    assert "biological_age" in body
    assert body["chronological_age"] == 35.0


def test_lambda_handler_invalid_age_returns_400():
    event = {"body": json.dumps({"age": -2})}
    response = lambda_handler(event, None)
    assert response["statusCode"] == 400
    body = json.loads(response["body"])  # type: ignore
    assert "error" in body

