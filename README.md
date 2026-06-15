# ChargeGrid Intelligence — Sprint 2 (GoodWe Challenge)

> Prova de Conceito (PoC) e organização do projeto — evolução da proposta apresentada na Sprint 1.

## 1. Sobre o projeto

O **ChargeGrid Intelligence** é um sistema integrado de carregamento inteligente de veículos elétricos (VEs) para ambientes **comerciais**, proposto como expansão do portfólio da GoodWe. Ele combina quatro pilares:

| Pilar | Descrição |
|---|---|
| **1. Controle de Demanda** | Balanceamento dinâmico da carga elétrica entre múltiplos carregadores, evitando sobrecargas. |
| **2. Protocolos Abertos** | Interoperabilidade entre fabricantes via OCPP 2.0.1, ISO 15118, MQTT e OCPI. |
| **3. Tarifação e Pagamento** | Modelos flexíveis de cobrança (kWh, tempo, assinatura, dinâmica) e múltiplos meios de pagamento. |
| **4. Inteligência Artificial** | Previsão de demanda, manutenção preditiva e otimização energética com machine learning. |

A análise completa do problema (GoodWe, contexto residencial vs. comercial, os 4 pilares, problemas identificados e propostas de solução P1–P5) está documentada na Sprint 1, disponível em [`docs/ChargeGrid_Sprint1.pdf`](docs/ChargeGrid_Sprint1.pdf).

## 2. O que muda nesta Sprint (evolução em relação à Sprint 1)

Na Sprint 1, as 5 soluções (P1–P5) foram propostas em nível conceitual. Nesta Sprint 2, cada solução foi transformada em uma **simulação funcional**, reunida em um único **dashboard interativo (Streamlit)**:

- **P1 — Dynamic Load Balancing**: algoritmo implementado e funcionando, distribuindo potência entre carregadores simulados por prioridade (bateria + urgência), respeitando um limite de capacidade configurável.
- **P2 — Gateway Universal OCPP**: simulação de 4 fabricantes diferentes, cada um com formato proprietário de mensagem, traduzidos em tempo real para mensagens OCPP 2.0.1 (`StatusNotification`, `MeterValues`).
- **P3 — Plataforma de Billing**: cálculo de cobrança em 4 modelos tarifários sobre sessões de recarga simuladas, com relatório financeiro e distribuição de meios de pagamento.
- **P5 — Motor de IA Preditiva**: modelo de Random Forest treinado sobre 21 dias de demanda simulada, prevendo a curva de demanda das próximas 24h e sinalizando horários de risco de sobrecarga — retroalimentando o Pilar 1.

## 3. Arquitetura / fluxo do sistema

```mermaid
flowchart TD
    subgraph Simulacao["Dados Simulados"]
        A[Carregadores ativos<br/>bateria, potencia, urgencia, fabricante]
        B[Historico de demanda<br/>21 dias, por hora]
        C[Sessoes de recarga<br/>energia, duracao, pagamento]
    end

    subgraph Pilares["Nucleo ChargeGrid Intelligence"]
        P1[Pilar 1<br/>Dynamic Load Balancing]
        P2[Pilar 2<br/>Gateway OCPP 2.0.1]
        P3[Pilar 3<br/>Plataforma de Billing]
        P4[Pilar 4<br/>Motor de IA Preditiva]
    end

    A --> P1
    A --> P2
    C --> P3
    B --> P4

    P4 -- "previsao de sobrecarga<br/>(acao proativa)" --> P1
    P1 -- "potencia alocada<br/>por carregador" --> P2

    P1 --> D[Dashboard Streamlit]
    P2 --> D
    P3 --> D
    P4 --> D
```

### Estrutura de pastas

```
chargegrid-intelligence-sprint2/
├── app.py                     # Dashboard Streamlit (interface principal)
├── requirements.txt           # Dependencias do projeto
├── src/
│   ├── data_simulator.py       # Geracao de dados sinteticos (carregadores, sessoes, historico)
│   ├── demand_balancer.py       # Pilar 1 - algoritmo de load balancing
│   ├── ocpp_gateway.py           # Pilar 2 - traducao de protocolos para OCPP 2.0.1
│   ├── billing.py                 # Pilar 3 - modelos de tarifacao
│   └── ai_forecast.py             # Pilar 4 - previsao de demanda (machine learning)
└── docs/
    └── ChargeGrid_Sprint1.pdf      # Material da Sprint 1 (pesquisa, problemas e solucoes)
```

## 4. Como executar a PoC

Pré-requisitos: Python 3.10+

```bash
# 1. Clonar o repositorio
git clone https://github.com/Lucas_Bellezz0/chargegrid-intelligence-sprint2.git
cd chargegrid-intelligence-sprint2

# 2. (Opcional) criar um ambiente virtual
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Instalar as dependencias
pip install -r requirements.txt

# 4. Executar o dashboard
streamlit run app.py
```

O dashboard abrirá no navegador (geralmente em `http://localhost:8501`), com uma aba para cada pilar e controles na barra lateral para ajustar o número de carregadores ativos e a capacidade total disponível.

## 5. Fundamento técnico da simulação

Os dados são sintéticos, mas modelados com fundamento técnico:

- A **curva de demanda diária** segue o padrão apresentado na Sprint 1 (pico de manhã e pico maior no fim da tarde, próximo de 90 kW às 18h), com diferenciação entre dias de semana e fins de semana.
- O **algoritmo de balanceamento** é um *greedy por prioridade*: `score = (100 - bateria) × urgência`, atendendo primeiro os veículos com bateria mais baixa e maior urgência declarada, dentro do limite de capacidade.
- A **tradução de protocolos** mapeia campos e códigos de status de 4 formatos proprietários distintos (GoodWe, ABB, Schneider, Wallbox) para o padrão **OCPP 2.0.1** (`StatusNotification` e `MeterValues`).
- Os **modelos de tarifação** usam valores de referência compatíveis com tarifas reais de recarga comercial no Brasil (R$/kWh, R$/min, assinatura mensal, tarifa dinâmica por horário de ponta).
- O **modelo preditivo** é um `RandomForestRegressor` (scikit-learn) treinado com features cíclicas de hora do dia e dia da semana, avaliado por erro médio absoluto (MAE) sobre o próprio histórico.

## 6. Equipe — EVORTEX

| Nome | RM |
|---|---|
| Lucas Bellezzo Figueiredo | RM569734 |
| Maria Luiza Vieira de Freitas | RM571535 |
| Giovanna Ferreira Almeida | RM571822 |
| Matheus Arruda Camara Soares | RM571594 |
| Matheus Sabino da Silva Guedes | RM572907 |

## 7. Links do projeto

- **Vídeo (YouTube, não listado):** _a adicionar_
- **Quadro Kanban:** _a adicionar_

---
GoodWe Challenge · Sprint 2 · FIAP · 2026
