"""
Pilar 1 - Controle de Demanda
Algoritmo de Dynamic Load Balancing.

Recebe os carregadores ativos (cada um pedindo uma potência) e uma
capacidade total disponível (limite do transformador / contrato de
demanda) e devolve uma alocação de potência por carregador que:

1. nunca excede a capacidade total disponível;
2. prioriza veículos com bateria mais baixa e maior urgência declarada
   pelo usuário (conforme proposto na Sprint 1 - P1: Dynamic Load
   Balancing);
3. tenta atender ao máximo a demanda de cada carregador antes de passar
   para o próximo, respeitando a prioridade.

Esse é um algoritmo "greedy por prioridade", que é simples, determinístico
e fácil de explicar/demonstrar - adequado para uma PoC.
"""

from __future__ import annotations

import pandas as pd


def compute_priority(df: pd.DataFrame) -> pd.Series:
    """Calcula um score de prioridade por carregador.

    score = (100 - nível_bateria) * peso_urgência

    Quanto menor a bateria e maior a urgência, maior o score e antes o
    carregador é atendido.
    """
    return (100 - df["battery_level"]) * df["urgency"]


def balance_load(chargers: pd.DataFrame, total_capacity_kw: float) -> pd.DataFrame:
    """Aplica o load balancing dinâmico sobre os carregadores ativos.

    Retorna uma cópia do dataframe com colunas adicionais:
    - priority_score
    - allocated_power_kw
    - attendance_pct (quanto da potência solicitada foi atendida)
    - limited (True se o carregador recebeu menos do que pediu)
    """
    df = chargers.copy()
    df["priority_score"] = compute_priority(df)
    df = df.sort_values("priority_score", ascending=False).reset_index(drop=True)

    remaining = float(total_capacity_kw)
    allocated = []
    for _, row in df.iterrows():
        give = min(row["requested_power_kw"], remaining)
        give = max(give, 0.0)
        allocated.append(round(give, 2))
        remaining -= give

    df["allocated_power_kw"] = allocated
    df["attendance_pct"] = (
        df["allocated_power_kw"] / df["requested_power_kw"] * 100
    ).round(1)
    df["limited"] = df["allocated_power_kw"] < df["requested_power_kw"]

    return df


def summarize_balance(df: pd.DataFrame, total_capacity_kw: float) -> dict:
    """Retorna métricas-resumo do resultado do balanceamento."""
    total_requested = float(df["requested_power_kw"].sum())
    total_allocated = float(df["allocated_power_kw"].sum())
    overload = max(0.0, total_requested - total_capacity_kw)

    return {
        "total_requested_kw": round(total_requested, 2),
        "total_allocated_kw": round(total_allocated, 2),
        "total_capacity_kw": float(total_capacity_kw),
        "overload_kw": round(overload, 2),
        "n_limited": int(df["limited"].sum()),
        "utilization_pct": round(total_allocated / total_capacity_kw * 100, 1)
        if total_capacity_kw > 0
        else 0.0,
    }


def apply_balancing_to_curve(
    demand_kw: pd.Series, total_capacity_kw: float
) -> pd.Series:
    """Aplica um "cap" de capacidade a uma curva de demanda agregada.

    Usado para comparar a curva "sem balanceamento" (demanda bruta, que
    pode ultrapassar a capacidade do transformador) com a curva "com
    balanceamento" (demanda nunca excede o limite, o excedente é
    redistribuído/postergado).
    """
    capped = demand_kw.clip(upper=total_capacity_kw)
    return capped.round(2)
