# Prediction Engine

## Overview

The Prediction Engine forecasts **remaining useful life (RUL)** and **anomaly scores** for tower components using a multi-model ensemble. Each model captures different aspects of degradation, and uncertainty is explicitly quantified.

## Ensemble Architecture

```mermaid
graph TB
    subgraph "Inputs"
        T[Telemetry<br/>10Hz SCADA Data]
        W[Weather<br/>Wind Speed, Direction]
        D[Defect History<br/>Past Inspection Results]
        A[Age<br/>Hours in Operation]
    end

    subgraph "Models"
        P1[Prophet<br/>Trend + Seasonality]
        P2[XGBoost<br/>Feature Interactions]
        P3[Gaussian Process<br/>Uncertainty Estimation]
    end

    subgraph "Ensemble"
        W1[Weighted Average]
        C[Confidence Calibration]
    end

    subgraph "Outputs"
        RUL[Remaining Useful Life<br/>+ 90% CI]
        ANOM[Anomaly Score<br/>+ Threshold]
        DEG[Degradation Curve]
        MAIN[Maintenance Window<br/>Recommendation]
    end

    T --> P1
    T --> P2
    T --> P3
    W --> P1
    W --> P2
    D --> P1
    D --> P2
    D --> P3
    A --> P1
    A --> P2
    A --> P3

    P1 --> W1
    P2 --> W1
    P3 --> W1

    W1 --> C
    C --> RUL
    C --> ANOM
    C --> DEG
    C --> MAIN
```

## Models

### Prophet (Trend + Seasonality)

- Captures long-term degradation trends and seasonal effects (temperature, humidity)
- Handles missing data and outliers robustly
- 90-day forecast horizon

### XGBoost (Feature Interactions)

- Gradient-boosted trees trained on 47 engineered features
- Captures non-linear interactions between vibration, power output, and weather
- SHAP values for interpretability

### Gaussian Process (Uncertainty)

- Non-parametric Bayesian model
- Provides calibrated uncertainty bounds (90% confidence interval)
- Detects distribution shift (data drift) for retraining triggers

## Prediction API

```python
@app.get("/api/v1/predictions/remaining-life/{tower_id}")
async def get_remaining_useful_life(
    tower_id: UUID,
    horizon_days: int = Query(90, ge=30, le=365),
    confidence_level: float = Query(0.9, ge=0.5, le=0.99),
):
    """Get RUL forecast with uncertainty bounds."""
    forecast = await prediction_engine.forecast(
        tower_id=tower_id,
        horizon_days=horizon_days,
        confidence_level=confidence_level,
    )
    return forecast
```

## Response Format

```json
{
  "tower_id": "tower-003",
  "forecast_horizon_days": 90,
  "remaining_useful_life_days": 187,
  "confidence_interval": [134, 245],
  "health_score": 0.72,
  "degradation_rate": 0.0034,
  "anomaly_score": 0.12,
  "anomaly_threshold": 0.30,
  "is_anomaly": false,
  "recommended_maintenance": "Inspect in 60 days (routine)",
  "feature_importance": {
    "vibration_nacelle_x": 0.32,
    "windspeed_avg_24h": 0.21,
    "power_output_variance": 0.18,
    "operating_hours": 0.15,
    "defect_count_p90": 0.14
  }
}
```

## Anomaly Detection

The engine continuously monitors incoming telemetry for anomalies:

- **Point anomalies**: Sudden spikes in vibration or temperature
- **Contextual anomalies**: Normal values in abnormal conditions (e.g., low power in high wind)
- **Collective anomalies**: Unusual sequence patterns in time series

Anomalies are flagged with severity and routed to the Digital Twin Agent for state update.

## Retraining Trigger

The model ensemble automatically requests retraining when:

1. **Prediction error** exceeds 20% on recent 30-day window
2. **Data drift** detected (PSI > 0.2 on input feature distributions)
3. **New defect types** discovered that lack training data
4. **Seasonal cycle** completes (annual retraining)
