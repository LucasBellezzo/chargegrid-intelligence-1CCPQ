"""
Pilar 4 - Inteligência Artificial
Motor de IA Preditiva (Sprint 1 - P5).

Implementa a "Previsão de Demanda" descrita na Sprint 1: um modelo de
machine learning analisa o histórico de consumo (séries temporais por
hora/dia da semana) e prevê a curva de demanda das próximas 24h.

Para a PoC usamos um RandomForestRegressor (scikit-learn), treinado com
features cíclicas de hora do dia e dia da semana - suficiente para
capturar o padrão "pico de manhã + pico maior no fim da tarde" e a
diferença entre dias de semana e fins de semana, sem exigir grandes
volumes de dados.

A previsão alimenta o Pilar 1 (Controle de Demanda): se o modelo prevê
um pico acima da capacidade contratada em determinado horário, o sistema
pode antecipar o load balancing (P5 -> P1), conforme descrito na Sprint 1.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error


def _build_features(hours: np.ndarray, weekdays: np.ndarray) -> np.ndarray:
    """Converte hora/dia-da-semana em features cíclicas para o modelo."""
    hour_sin = np.sin(2 * np.pi * hours / 24)
    hour_cos = np.cos(2 * np.pi * hours / 24)
    is_weekend = (weekdays >= 5).astype(float)
    return np.column_stack([hours, hour_sin, hour_cos, weekdays, is_weekend])


def train_forecast_model(historical: pd.DataFrame, seed: int = 42):
    """Treina o modelo de previsão de demanda a partir do histórico."""
    X = _build_features(historical["hour"].values, historical["weekday"].values)
    y = historical["demand_kw"].values

    model = RandomForestRegressor(
        n_estimators=150, max_depth=8, random_state=seed
    )
    model.fit(X, y)
    return model


def predict_next_day(model, weekday: int) -> pd.DataFrame:
    """Prevê a curva de demanda (24h) para um dia da semana específico."""
    hours = np.arange(24)
    weekdays = np.full(24, weekday)
    X = _build_features(hours, weekdays)
    preds = model.predict(X)

    return pd.DataFrame({"hour": hours, "predicted_demand_kw": preds.round(2)})


def evaluate_model(model, historical: pd.DataFrame) -> dict:
    """Avalia o modelo no próprio histórico (MAE em kW)."""
    X = _build_features(historical["hour"].values, historical["weekday"].values)
    y_true = historical["demand_kw"].values
    y_pred = model.predict(X)

    mae = mean_absolute_error(y_true, y_pred)
    return {
        "mae_kw": round(float(mae), 2),
        "mean_demand_kw": round(float(y_true.mean()), 2),
        "mae_pct": round(float(mae / y_true.mean() * 100), 1),
    }


def proactive_capacity_check(
    predicted: pd.DataFrame, total_capacity_kw: float
) -> pd.DataFrame:
    """Compara a previsão de demanda com a capacidade contratada.

    Sinaliza horários em que o sistema deve antecipar o load balancing
    (Pilar 1) por prever uma demanda acima da capacidade disponível.
    """
    df = predicted.copy()
    df["capacity_kw"] = total_capacity_kw
    df["expected_overload_kw"] = (
        df["predicted_demand_kw"] - total_capacity_kw
    ).clip(lower=0).round(2)
    df["action_needed"] = df["expected_overload_kw"] > 0
    return df
