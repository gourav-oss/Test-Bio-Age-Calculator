## Biological Age Calculator - AWS SAM (Python)

This project provides a minimal AWS SAM application with a Python Lambda function that estimates an educational (non-clinical) "biological age" from a few health and lifestyle metrics.

### Prerequisites

- AWS SAM CLI installed
- AWS account and credentials configured (`aws configure`)
- Docker (optional, recommended for `sam local`)

### Project Structure

```
.
├── template.yaml            # SAM template
├── src/
│   ├── app.py               # Lambda handler + calculator
│   └── requirements.txt     # Runtime deps (empty)
├── tests/
│   └── unit/test_app.py     # Unit tests (pytest)
├── events/event.json        # Sample API Gateway event
└── README.md
```

### Build

```bash
sam build
```

### Local invoke (one-off)

```bash
sam local invoke BioAgeFunction --event events/event.json
```

### Local API

```bash
sam local start-api
# In another terminal:
curl -sS -X POST http://127.0.0.1:3000/bio-age \
  -H "Content-Type: application/json" \
  -d '{
        "age": 38,
        "bmi": 26.1,
        "resting_hr": 68,
        "systolic_bp": 118,
        "vo2max": 36,
        "sleep_hours": 7.0,
        "steps_per_day": 7000,
        "smoker": false
      }'
```

### Deploy

```bash
sam deploy --guided
```

Follow the prompts the first time. Subsequent deploys can use `sam deploy`.

### Request Payload

POST `/bio-age` expects JSON:

```json
{
  "age": 38,
  "bmi": 26.1,
  "resting_hr": 68,
  "systolic_bp": 118,
  "vo2max": 36,
  "sleep_hours": 7.0,
  "steps_per_day": 7000,
  "smoker": false
}
```

- **age** is required (0-120). Others are optional.
- Response includes `biological_age`, `chronological_age`, and a `breakdown` with per-metric year deltas.

### Notes

- The calculator is a simple heuristic model for educational use only and not medical advice.

