"""
ChargeGrid Intelligence - PoC (Sprint 2 - GoodWe Challenge)

Dashboard interativo que demonstra, na prática, as 4 soluções propostas
na Sprint 1 (P1-P5), evidenciando os 4 pilares do ChargeGrid:

1. Controle de Demanda  -> Dynamic Load Balancing
2. Protocolos Abertos   -> Gateway Universal OCPP 2.0.1
3. Tarifação e Pagamento -> Plataforma de Billing
4. Inteligência Artificial -> Motor de IA Preditiva

Para executar:
    streamlit run app.py
"""

import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import ai_forecast as ai
from src import billing as bl
from src import data_simulator as ds
from src import demand_balancer as db
from src import ocpp_gateway as gw

# ---------------------------------------------------------------------------
# Configuração geral da página
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="ChargeGrid Intelligence - PoC",
    page_icon="⚡",
    layout="wide",
)

PRIMARY = "#00C2A0"
DARK = "#0B1F33"

st.markdown(
    f"""
    <style>
        .stApp {{ background-color: #F4F8FB; }}
        .cg-header {{
            background-color: {DARK};
            color: white;
            padding: 1.5rem 2rem;
            border-radius: 8px;
            margin-bottom: 1rem;
        }}
        .cg-header h1 {{ color: white; margin-bottom: 0; }}
        .cg-header span {{ color: {PRIMARY}; }}
        .cg-pill {{
            display: inline-block;
            background-color: {PRIMARY};
            color: {DARK};
            font-weight: 600;
            padding: 0.2rem 0.7rem;
            border-radius: 999px;
            font-size: 0.8rem;
            margin-right: 0.4rem;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    f"""
    <div class="cg-header">
        <h1>ChargeGrid <span>Intelligence</span></h1>
        <p>GoodWe Challenge · Sprint 2 · Prova de Conceito</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Dados simulados (cacheados para performance)
# ---------------------------------------------------------------------------


@st.cache_data
def load_chargers(n_chargers: int, seed: int) -> pd.DataFrame:
    return ds.generate_chargers(n_chargers, seed=seed)


@st.cache_data
def load_sessions(seed: int) -> pd.DataFrame:
    return ds.generate_sessions(40, seed=seed)


@st.cache_data
def load_history(seed: int) -> pd.DataFrame:
    return ds.generate_historical_demand(days=21, seed=seed)


@st.cache_resource
def get_forecast_model(history: pd.DataFrame):
    return ai.train_forecast_model(history)


# ---------------------------------------------------------------------------
# Sidebar - parâmetros globais da simulação
# ---------------------------------------------------------------------------

st.sidebar.header("⚙️ Parâmetros da Simulação")

n_chargers = st.sidebar.slider("Número de carregadores ativos", 4, 16, 8)
total_capacity = st.sidebar.slider(
    "Capacidade total disponível (kW)", 20, 150, 80, step=5
)
seed = st.sidebar.number_input("Seed da simulação", min_value=0, value=1, step=1)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "Esses parâmetros simulam, respectivamente, **quantos VEs estão "
    "carregando ao mesmo tempo** e **o limite de potência do "
    "transformador / contrato de demanda** do estacionamento comercial."
)

chargers = load_chargers(n_chargers, seed)
sessions = load_sessions(seed)
history = load_history(seed)

# ---------------------------------------------------------------------------
# Tabs - um por pilar
# ---------------------------------------------------------------------------

tab_overview, tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📋 Visão Geral",
        "🔌 Pilar 1 · Controle de Demanda",
        "🔄 Pilar 2 · Protocolos Abertos",
        "💳 Pilar 3 · Tarifação e Pagamento",
        "🤖 Pilar 4 · IA Preditiva",
    ]
)

# ---------------------------------------------------------------------------
# Visão Geral
# ---------------------------------------------------------------------------

with tab_overview:
    st.subheader("Evolução em relação à Sprint 1")
    st.markdown(
        """
        Na **Sprint 1** propusemos 5 soluções (P1-P5) para os 4 pilares do
        ChargeGrid Intelligence, com base em problemas reais de
        carregamento comercial de VEs. Nesta **Sprint 2**, cada solução foi
        transformada em uma simulação funcional, navegável pelas abas
        acima:
        """
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown("**Pilar 1 — Controle de Demanda**")
        st.caption(
            "Algoritmo de *Dynamic Load Balancing* que distribui a potência "
            "disponível entre os carregadores ativos, priorizando por "
            "nível de bateria e urgência."
        )
    with col2:
        st.markdown("**Pilar 2 — Protocolos Abertos**")
        st.caption(
            "Gateway que traduz mensagens proprietárias de 4 fabricantes "
            "diferentes para o padrão OCPP 2.0.1."
        )
    with col3:
        st.markdown("**Pilar 3 — Tarifação e Pagamento**")
        st.caption(
            "Plataforma de billing com 4 modelos de cobrança e relatório "
            "financeiro em tempo real."
        )
    with col4:
        st.markdown("**Pilar 4 — Inteligência Artificial**")
        st.caption(
            "Modelo de machine learning que prevê a demanda das próximas "
            "24h e antecipa ajustes no Pilar 1."
        )

    st.markdown("---")
    st.subheader("Carregadores ativos nesta simulação")
    st.dataframe(
        chargers[
            ["charger_id", "vendor", "model", "battery_level", "requested_power_kw", "urgency"]
        ],
        use_container_width=True,
        hide_index=True,
    )

# ---------------------------------------------------------------------------
# Pilar 1 - Controle de Demanda
# ---------------------------------------------------------------------------

with tab1:
    st.subheader("Dynamic Load Balancing")
    st.markdown(
        """
        Cada carregador "pede" uma potência (de acordo com o modelo do
        veículo). O algoritmo calcula um **score de prioridade**
        (`(100 - bateria) × urgência`) e distribui a capacidade total
        disponível começando pelos veículos com **bateria mais baixa e
        maior urgência declarada**, exatamente como descrito na proposta
        P1 da Sprint 1.
        """
    )

    balanced = db.balance_load(chargers, total_capacity)
    summary = db.summarize_balance(balanced, total_capacity)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Demanda total solicitada", f"{summary['total_requested_kw']} kW")
    m2.metric("Capacidade disponível", f"{summary['total_capacity_kw']} kW")
    m3.metric("Sobrecarga evitada", f"{summary['overload_kw']} kW")
    m4.metric("Utilização da capacidade", f"{summary['utilization_pct']}%")

    fig = go.Figure()
    fig.add_bar(
        name="Solicitado",
        x=balanced["charger_id"],
        y=balanced["requested_power_kw"],
        marker_color="#CBD5E1",
    )
    fig.add_bar(
        name="Alocado (após balanceamento)",
        x=balanced["charger_id"],
        y=balanced["allocated_power_kw"],
        marker_color=PRIMARY,
    )
    fig.update_layout(
        barmode="overlay",
        title="Potência solicitada vs. alocada por carregador",
        yaxis_title="kW",
        legend=dict(orientation="h", y=1.15),
    )
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("##### Detalhamento por carregador")
    st.dataframe(
        balanced[
            [
                "charger_id",
                "vendor",
                "battery_level",
                "urgency",
                "priority_score",
                "requested_power_kw",
                "allocated_power_kw",
                "attendance_pct",
                "limited",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

    if summary["n_limited"] > 0:
        st.warning(
            f"{summary['n_limited']} carregador(es) tiveram a potência "
            "limitada para respeitar a capacidade total disponível — "
            "esses veículos continuam carregando, porém em menor "
            "potência, até que outros terminem e liberem capacidade."
        )
    else:
        st.success(
            "A capacidade disponível atende 100% da demanda solicitada — "
            "nenhum carregador precisou ser limitado."
        )

    st.markdown("---")
    st.markdown("##### Curva diária: demanda bruta vs. demanda com balanceamento")
    st.caption(
        "Mesma curva de demanda apresentada na Sprint 1 (pico ~18h). A "
        "linha tracejada mostra o que aconteceria sem controle de "
        "demanda (picos podem exceder a capacidade do transformador); a "
        "linha contínua mostra o efeito do load balancing limitando o "
        "consumo à capacidade contratada."
    )

    today_curve = history.tail(24).reset_index(drop=True)
    balanced_curve = db.apply_balancing_to_curve(
        today_curve["demand_kw"], total_capacity
    )

    fig2 = go.Figure()
    fig2.add_trace(
        go.Scatter(
            x=today_curve["hour"],
            y=today_curve["demand_kw"],
            name="Demanda bruta (sem balanceamento)",
            line=dict(color="#CBD5E1", dash="dash"),
        )
    )
    fig2.add_trace(
        go.Scatter(
            x=today_curve["hour"],
            y=balanced_curve,
            name="Com Dynamic Load Balancing",
            line=dict(color=PRIMARY, width=3),
        )
    )
    fig2.add_hline(
        y=total_capacity,
        line_dash="dot",
        line_color="#EF4444",
        annotation_text="Capacidade contratada",
    )
    fig2.update_layout(
        xaxis_title="Hora do dia", yaxis_title="kW", legend=dict(orientation="h", y=1.15)
    )
    st.plotly_chart(fig2, use_container_width=True)

# ---------------------------------------------------------------------------
# Pilar 2 - Protocolos Abertos
# ---------------------------------------------------------------------------

with tab2:
    st.subheader("Gateway Universal OCPP 2.0.1")
    st.markdown(
        """
        Cada fabricante de carregador (GoodWe, ABB, Schneider, Wallbox)
        envia mensagens em um **formato proprietário diferente** — campos,
        unidades e códigos de status não são compatíveis entre si (P2 -
        Falta de Padronização, identificado na Sprint 1).

        O **Gateway Universal** traduz qualquer um desses formatos para o
        padrão **OCPP 2.0.1**, que o sistema central do ChargeGrid
        entende de forma unificada, garantindo **100% de compatibilidade**
        independentemente do fabricante.
        """
    )

    balanced_for_gw = db.balance_load(chargers, total_capacity)

    selected_id = st.selectbox(
        "Selecione um carregador para ver a tradução em tempo real:",
        balanced_for_gw["charger_id"],
    )
    row = balanced_for_gw[balanced_for_gw["charger_id"] == selected_id].iloc[0]

    raw_message = gw.generate_raw_message(row)
    ocpp_messages = gw.translate_to_ocpp(raw_message, row["vendor"])

    col_raw, col_ocpp = st.columns(2)
    with col_raw:
        st.markdown(f"##### 📥 Mensagem nativa — {row['vendor']} ({row['model']})")
        st.caption("Formato proprietário, como enviado pelo equipamento.")
        st.json(raw_message)

    with col_ocpp:
        st.markdown("##### 📤 Traduzido para OCPP 2.0.1")
        st.caption("Formato padronizado, enviado ao sistema central (Central System).")
        st.json(ocpp_messages["status_notification"])
        st.json(ocpp_messages["meter_values"])

    st.markdown("---")
    st.markdown("##### Mapa de status: proprietário → OCPP 2.0.1")
    status_map_rows = []
    for vendor, mapping in gw.STATUS_MAPS.items():
        for native_status, ocpp_status in mapping.items():
            status_map_rows.append(
                {"Fabricante": vendor, "Status Nativo": str(native_status), "Status OCPP": ocpp_status}
            )
    st.dataframe(pd.DataFrame(status_map_rows), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("##### Outros protocolos integrados ao ecossistema")
    proto_col1, proto_col2, proto_col3 = st.columns(3)
    proto_col1.info("**ISO 15118** — Plug & Charge: autenticação automática veículo-carregador.")
    proto_col2.info("**MQTT** — telemetria leve em tempo real entre carregadores e a nuvem.")
    proto_col3.info("**OCPI** — roaming entre diferentes redes de recarga (interoperabilidade entre operadores).")

# ---------------------------------------------------------------------------
# Pilar 3 - Tarifação e Pagamento
# ---------------------------------------------------------------------------

with tab3:
    st.subheader("Plataforma de Billing")
    st.markdown(
        "Cada sessão de recarga concluída pode ser cobrada por **4 "
        "modelos diferentes** (P3 da Sprint 1). Escolha um modelo para ver "
        "o relatório financeiro recalculado em tempo real."
    )

    model_labels = {
        "kwh": "Por kWh consumido",
        "time": "Por tempo de sessão",
        "dynamic": "Tarifa dinâmica (ponta/fora de ponta)",
        "subscription": "Assinatura mensal",
    }
    model_key = st.radio(
        "Modelo de tarifação:",
        list(model_labels.keys()),
        format_func=lambda k: model_labels[k],
        horizontal=True,
    )

    report = bl.generate_billing_report(sessions, model_key)
    summary = bl.summarize_billing(report, model_key)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Sessões no período", summary["n_sessions"])
    m2.metric("Energia total", f"{summary['total_energy_kwh']} kWh")
    m3.metric("Receita total", f"R$ {summary['total_revenue_brl']:,.2f}")
    m4.metric("Ticket médio", f"R$ {summary['avg_revenue_per_session_brl']:,.2f}")

    if model_key == "dynamic":
        st.caption(
            "Tarifa dinâmica: 17h-20h (ponta) ×1.45, 11h-16h (intermediário) "
            "×1.0, demais horários (fora de ponta) ×0.75 sobre a tarifa "
            "base de R$ 2,20/kWh — incentiva recargas fora do horário de "
            "pico, alinhado ao Pilar 1."
        )
    if model_key == "subscription":
        st.caption(
            f"Plano mensal de R$ {bl.SUBSCRIPTION_MONTHLY:.2f}, incluindo até "
            f"{bl.SUBSCRIPTION_INCLUDED_SESSIONS} sessões. A receita "
            "considera o número de assinaturas necessárias para cobrir "
            "as sessões simuladas."
        )

    st.markdown("##### Sessões de recarga")
    cols_to_show = [
        "session_id",
        "charger_id",
        "start_hour",
        "duration_min",
        "energy_kwh",
        "payment_method",
        "cost_brl",
    ]
    if "dynamic_multiplier" in report.columns:
        cols_to_show.insert(-1, "dynamic_multiplier")
    st.dataframe(report[cols_to_show], use_container_width=True, hide_index=True)

    st.markdown("---")
    col_rev, col_pay = st.columns(2)

    with col_rev:
        st.markdown("##### Comparativo de receita entre modelos")
        comparison = []
        for k, label in model_labels.items():
            rep = bl.generate_billing_report(sessions, k)
            s = bl.summarize_billing(rep, k)
            comparison.append({"Modelo": label, "Receita (R$)": s["total_revenue_brl"]})
        comp_df = pd.DataFrame(comparison)
        fig_comp = px.bar(
            comp_df, x="Modelo", y="Receita (R$)", color="Modelo",
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        fig_comp.update_layout(showlegend=False)
        st.plotly_chart(fig_comp, use_container_width=True)

    with col_pay:
        st.markdown("##### Distribuição de meios de pagamento")
        pay_dist = bl.payment_method_distribution(sessions)
        fig_pay = px.pie(pay_dist, names="payment_method", values="pct", hole=0.45)
        st.plotly_chart(fig_pay, use_container_width=True)

# ---------------------------------------------------------------------------
# Pilar 4 - Inteligência Artificial
# ---------------------------------------------------------------------------

with tab4:
    st.subheader("Motor de IA Preditiva")
    st.markdown(
        """
        Um modelo de **machine learning (Random Forest)** é treinado com
        21 dias de histórico simulado de demanda (kW por hora,
        diferenciando dias de semana e fins de semana) e prevê a curva de
        demanda das próximas 24h.

        Essa previsão alimenta o **Pilar 1**: se o modelo prever uma
        demanda acima da capacidade contratada em determinado horário, o
        sistema pode **antecipar o load balancing** antes do pico ocorrer.
        """
    )

    st.markdown("##### Histórico de demanda usado para treinar o modelo")
    fig_hist = px.line(
        history, x="timestamp", y="demand_kw", title="Demanda horária — últimos 21 dias"
    )
    fig_hist.update_traces(line_color=PRIMARY)
    st.plotly_chart(fig_hist, use_container_width=True)

    model = get_forecast_model(history)
    eval_metrics = ai.evaluate_model(model, history)

    e1, e2, e3 = st.columns(3)
    e1.metric("Erro médio (MAE)", f"{eval_metrics['mae_kw']} kW")
    e2.metric("Demanda média histórica", f"{eval_metrics['mean_demand_kw']} kW")
    e3.metric("Erro relativo", f"{eval_metrics['mae_pct']}%")

    weekday_names = {
        0: "Segunda-feira", 1: "Terça-feira", 2: "Quarta-feira", 3: "Quinta-feira",
        4: "Sexta-feira", 5: "Sábado", 6: "Domingo",
    }
    weekday = st.selectbox(
        "Prever demanda para qual dia da semana?",
        list(weekday_names.keys()),
        format_func=lambda d: weekday_names[d],
        index=2,
    )

    predicted = ai.predict_next_day(model, weekday)
    checked = ai.proactive_capacity_check(predicted, total_capacity)

    fig_pred = go.Figure()
    fig_pred.add_trace(
        go.Scatter(
            x=checked["hour"], y=checked["predicted_demand_kw"],
            name="Demanda prevista", line=dict(color=PRIMARY, width=3),
        )
    )
    fig_pred.add_hline(
        y=total_capacity, line_dash="dot", line_color="#EF4444",
        annotation_text="Capacidade contratada",
    )
    overload_hours = checked[checked["action_needed"]]
    if not overload_hours.empty:
        fig_pred.add_trace(
            go.Scatter(
                x=overload_hours["hour"], y=overload_hours["predicted_demand_kw"],
                mode="markers", marker=dict(color="#EF4444", size=10),
                name="Risco de sobrecarga",
            )
        )
    fig_pred.update_layout(
        title=f"Previsão de demanda — {weekday_names[weekday]}",
        xaxis_title="Hora do dia", yaxis_title="kW",
        legend=dict(orientation="h", y=1.15),
    )
    st.plotly_chart(fig_pred, use_container_width=True)

    if not overload_hours.empty:
        st.error(
            f"⚠️ Ação preditiva recomendada: nos horários "
            f"{', '.join(str(h) + 'h' for h in overload_hours['hour'])}, "
            "o modelo prevê demanda acima da capacidade contratada. "
            "O sistema deve acionar o Pilar 1 (Dynamic Load Balancing) "
            "de forma proativa nesses horários."
        )
    else:
        st.success(
            "Nenhum horário com previsão de sobrecarga para o dia "
            "selecionado, dada a capacidade contratada atual."
        )

    with st.expander("Ver tabela completa da previsão"):
        st.dataframe(checked, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# Rodapé
# ---------------------------------------------------------------------------

st.markdown("---")
st.caption(
    "ChargeGrid Intelligence · GoodWe Challenge · FIAP · 2026 · "
    "Sprint 2 — Prova de Conceito e Organização do Projeto"
)
