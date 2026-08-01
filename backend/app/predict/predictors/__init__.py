"""Predictor registry — model-agnostic abstraction layer for ML models."""

from app.predict.predictors.base import BasePredictor, PredictorMetadata, PredictorResult
from app.predict.predictors.catboost_predictor import CatBoostPredictor
from app.predict.predictors.factory import PredictorFactory, get_predictor
from app.predict.predictors.hybrid_predictor import HybridPredictor
from app.predict.predictors.lightgbm_predictor import LightGBMPredictor
from app.predict.predictors.lstm_predictor import LSTMPredictor
from app.predict.predictors.random_forest_predictor import RandomForestPredictor
from app.predict.predictors.statistical import StatisticalPredictor
from app.predict.predictors.time_series_predictor import TimeSeriesPredictor
from app.predict.predictors.transformer_predictor import TransformerPredictor
from app.predict.predictors.xgboost_predictor import XGBoostPredictor

__all__ = [
    "BasePredictor",
    "CatBoostPredictor",
    "HybridPredictor",
    "LSTMPredictor",
    "LightGBMPredictor",
    "PredictorFactory",
    "PredictorMetadata",
    "PredictorResult",
    "RandomForestPredictor",
    "StatisticalPredictor",
    "TimeSeriesPredictor",
    "TransformerPredictor",
    "XGBoostPredictor",
    "get_predictor",
]
