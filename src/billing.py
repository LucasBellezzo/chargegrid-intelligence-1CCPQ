"""
Pilar 3 - Tarifação e Pagamento
Plataforma de Billing (Sprint 1 - P3).

Implementa os 4 modelos de cobrança apresentados na Sprint 1:

- "kwh": tarifa por energia consumida (R$/kWh) - mais justo e preciso
- "time": tarifa por tempo de sessão (R$/min)
- "subscription": assinatura mensal fixa para usuários frequentes
- "dynamic": tarifa dinâmica por kWh, variando conforme o horário
  (ponta / fora de ponta), incentivando recargas fora do pico

Os valores usados são ilustrativos, mas compatíveis com a ordem de
grandeza de tarifas de recarga comercial no Brasil.
"""

from __future__ import annotations

import pandas as pd

# Tarifas base (R$)
KWH_RATE = 2.20            # R$ por kWh
TIME_RATE_PER_MIN = 0.45   # R$ por minuto
SUBSCRIPTION_MONTHLY = 199.0  # R$/mês (inclui N sessões, cobrança simplificada)
SUBSCRIPTION_INCLUDED_SESSIONS = 10  # sessões inclusas no plano

# Tarifa dinâmica: multiplicador sobre o KWH_RATE conforme horário
PEAK_HOURS = set(range(17, 21))      # 17h-20h59 -> ponta
MID_HOURS = set(range(11, 17))       # 11h-16h59 -> intermediário
OFF_PEAK_MULTIPLIER = 0.75
MID_MULTIPLIER = 1.0
PEAK_MULTIPLIER = 1.45


def _dynamic_multiplier(hour: int) -> float:
    if hour in PEAK_HOURS:
        return PEAK_MULTIPLIER
    if hour in MID_HOURS:
        return MID_MULTIPLIER
    return OFF_PEAK_MULTIPLIER


def calculate_session_cost(session: pd.Series, model: str) -> float:
    """Calcula o custo (R$) de uma sessão de recarga conforme o modelo."""
    if model == "kwh":
        return round(session["energy_kwh"] * KWH_RATE, 2)

    if model == "time":
        return round(session["duration_min"] * TIME_RATE_PER_MIN, 2)

    if model == "dynamic":
        mult = _dynamic_multiplier(int(session["start_hour"]))
        return round(session["energy_kwh"] * KWH_RATE * mult, 2)

    if model == "subscription":
        # custo marginal por sessão dentro do plano = 0
        # (o relatório soma a mensalidade separadamente)
        return 0.0

    raise ValueError(f"Modelo de tarifação desconhecido: {model}")


def generate_billing_report(sessions: pd.DataFrame, model: str) -> pd.DataFrame:
    """Adiciona a coluna `cost_brl` calculada conforme o modelo escolhido."""
    df = sessions.copy()
    df["tariff_model"] = model
    df["cost_brl"] = df.apply(lambda row: calculate_session_cost(row, model), axis=1)

    if model == "dynamic":
        df["dynamic_multiplier"] = df["start_hour"].apply(_dynamic_multiplier)

    return df


def summarize_billing(df: pd.DataFrame, model: str) -> dict:
    """Retorna métricas-resumo do relatório financeiro."""
    n_sessions = len(df)
    total_energy = float(df["energy_kwh"].sum())
    total_revenue = float(df["cost_brl"].sum())

    if model == "subscription":
        # número de "assinaturas" necessárias para cobrir as sessões
        n_subscriptions = max(1, -(-n_sessions // SUBSCRIPTION_INCLUDED_SESSIONS))
        total_revenue = round(n_subscriptions * SUBSCRIPTION_MONTHLY, 2)

    avg_per_session = round(total_revenue / n_sessions, 2) if n_sessions else 0.0

    return {
        "model": model,
        "n_sessions": n_sessions,
        "total_energy_kwh": round(total_energy, 1),
        "total_revenue_brl": round(total_revenue, 2),
        "avg_revenue_per_session_brl": avg_per_session,
        "revenue_per_kwh_brl": round(total_revenue / total_energy, 2)
        if total_energy
        else 0.0,
    }


def payment_method_distribution(sessions: pd.DataFrame) -> pd.DataFrame:
    """Distribuição percentual dos meios de pagamento usados."""
    counts = (sessions["payment_method"].value_counts(normalize=True) * 100).round(1)
    df = counts.reset_index()
    df.columns = ["payment_method", "pct"]
    return df
