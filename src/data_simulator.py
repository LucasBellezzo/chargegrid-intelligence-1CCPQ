"""
Gerador de dados simulados para a PoC do ChargeGrid Intelligence.

Tudo aqui é sintético, mas com fundamento técnico:
- a curva de demanda diária segue o formato apresentado na Sprint 1
  (baixa durante a madrugada, picos no fim da tarde / início da noite,
  como esperado em estacionamentos comerciais e shoppings);
- os perfis de veículo (nível de bateria, potência solicitada, urgência)
  representam cenários reais de um ponto de recarga comercial com
  múltiplos usuários simultâneos.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Carregadores / veículos conectados (Pilar 1 - Controle de Demanda)
# ---------------------------------------------------------------------------

VENDORS = ["GoodWe", "ABB", "Schneider", "Wallbox"]

CHARGER_MODELS = {
    "GoodWe": "HC-22kW",
    "ABB": "Terra AC",
    "Schneider": "EVlink Pro",
    "Wallbox": "Commander 2",
}


def generate_chargers(n_chargers: int = 8, seed: int | None = None) -> pd.DataFrame:
    """Gera um conjunto de carregadores com VEs conectados.

    Cada linha representa um ponto de recarga ativo com:
    - nível de bateria do veículo conectado (0-100%)
    - potência máxima solicitada (kW)
    - urgência declarada pelo usuário no app (1 = baixa, 3 = alta)
    - fabricante / protocolo nativo do equipamento
    """
    rng = np.random.default_rng(seed)

    chargers = []
    for i in range(n_chargers):
        vendor = rng.choice(VENDORS)
        chargers.append(
            {
                "charger_id": f"EST-{i + 1:02d}",
                "vendor": vendor,
                "model": CHARGER_MODELS[vendor],
                "battery_level": int(rng.integers(10, 95)),
                "requested_power_kw": float(rng.choice([7.4, 11, 22, 30])),
                "urgency": int(rng.integers(1, 4)),
                "connected": True,
            }
        )
    return pd.DataFrame(chargers)


# ---------------------------------------------------------------------------
# Demanda histórica (Pilar 4 - IA / Previsão de demanda)
# ---------------------------------------------------------------------------

def _daily_demand_curve(hours: np.ndarray) -> np.ndarray:
    """Curva-base de demanda (kW) ao longo de um dia.

    Modelada como soma de duas gaussianas: um pico de manhã (chegada de
    veículos no trabalho/estacionamento) e um pico maior no fim da tarde
    (saída + horário de maior movimento), refletindo o gráfico
    "Demanda por Horário" da Sprint 1 (pico ~18h, próximo de 90 kW).
    """
    morning_peak = 55 * np.exp(-((hours - 9) ** 2) / (2 * 2.0 ** 2))
    evening_peak = 90 * np.exp(-((hours - 18) ** 2) / (2 * 2.5 ** 2))
    base_load = 8 + 4 * np.sin((hours - 6) / 24 * 2 * np.pi)
    return np.clip(base_load + morning_peak + evening_peak, 0, None)


def generate_historical_demand(days: int = 21, seed: int | None = 42) -> pd.DataFrame:
    """Gera série horária de demanda (kW) para os últimos `days` dias.

    Inclui ruído aleatório e uma leve diferença de comportamento em fins
    de semana (menor demanda), para dar ao modelo de IA algo realista
    para aprender.
    """
    rng = np.random.default_rng(seed)

    end = pd.Timestamp.now().floor("h")
    start = end - pd.Timedelta(days=days) + pd.Timedelta(hours=1)
    timestamps = pd.date_range(start=start, end=end, freq="h")

    hours = timestamps.hour.values
    weekday = timestamps.dayofweek.values  # 0=segunda ... 6=domingo

    demand = _daily_demand_curve(hours)

    # fins de semana têm ~30% menos demanda (menos veículos comerciais)
    weekend_factor = np.where(weekday >= 5, 0.7, 1.0)
    demand = demand * weekend_factor

    # ruído gaussiano + variação proporcional
    noise = rng.normal(0, 4, size=len(demand))
    demand = np.clip(demand + noise, 0, None)

    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "hour": hours,
            "weekday": weekday,
            "demand_kw": demand.round(2),
        }
    )


# ---------------------------------------------------------------------------
# Sessões de recarga (Pilar 3 - Tarifação e Pagamento)
# ---------------------------------------------------------------------------

PAYMENT_METHODS = ["App Mobile", "Cartão RFID", "Cartão Crédito", "Pix / QR Code"]
PAYMENT_WEIGHTS = [0.35, 0.25, 0.25, 0.15]  # conforme distribuição da Sprint 1


def generate_sessions(n_sessions: int = 40, seed: int | None = 7) -> pd.DataFrame:
    """Gera sessões de recarga concluídas para o módulo de billing."""
    rng = np.random.default_rng(seed)

    sessions = []
    for i in range(n_sessions):
        start_hour = int(rng.integers(6, 21))
        duration_min = int(rng.integers(20, 120))
        energy_kwh = round(rng.uniform(5, 40), 1)
        sessions.append(
            {
                "session_id": f"S{i + 1:04d}",
                "charger_id": f"EST-{rng.integers(1, 9):02d}",
                "start_hour": start_hour,
                "duration_min": duration_min,
                "energy_kwh": energy_kwh,
                "payment_method": rng.choice(PAYMENT_METHODS, p=PAYMENT_WEIGHTS),
            }
        )
    return pd.DataFrame(sessions)
