"""
Pilar 2 - Protocolos Abertos / Interoperabilidade
Gateway Universal OCPP (Sprint 1 - P2).

Simula o problema real: cada fabricante de carregador expõe um formato de
mensagem proprietário e diferente. O gateway traduz qualquer um desses
formatos para mensagens no padrão OCPP 2.0.1, que é o que o sistema
central do ChargeGrid entende.

Aqui simulamos 4 formatos "proprietários" (um por fabricante usado na
PoC) e a tradução para duas mensagens OCPP 2.0.1 amplamente usadas:

- StatusNotification: informa o status de um conector/EVSE
- MeterValues: informa leituras de energia/potência (telemetria)

Isso evidencia, na prática, o conceito de middleware/gateway descrito na
Sprint 1, sem depender de hardware real.
"""

from __future__ import annotations

from datetime import datetime, timezone
import pandas as pd


# ---------------------------------------------------------------------------
# Mapas de status proprietários -> status OCPP 2.0.1
# ---------------------------------------------------------------------------

STATUS_MAPS = {
    "GoodWe": {"CHARGING": "Occupied", "IDLE": "Available", "ERROR": "Faulted"},
    "ABB": {1: "Occupied", 0: "Available", -1: "Faulted"},
    "Schneider": {"busy": "Occupied", "free": "Available", "fault": "Faulted"},
    "Wallbox": {"CHARGE": "Occupied", "READY": "Available", "FAIL": "Faulted"},
}


def generate_raw_message(charger: pd.Series) -> dict:
    """Gera a mensagem "nativa" (formato proprietário) de um fabricante.

    Cada fabricante usa nomes de campo, unidades e códigos de status
    diferentes - é exatamente esse o problema (P2 - Falta de
    Padronização) que o gateway resolve.
    """
    vendor = charger["vendor"]
    power_kw = charger.get("allocated_power_kw", charger["requested_power_kw"])
    energy_wh = power_kw * 1000

    if vendor == "GoodWe":
        return {
            "device_id": charger["charger_id"],
            "soc_percent": charger["battery_level"],
            "power_kw": round(power_kw, 2),
            "state": "CHARGING" if power_kw > 0 else "IDLE",
        }

    if vendor == "ABB":
        return {
            "evse": charger["charger_id"],
            "status_code": 1 if power_kw > 0 else 0,
            "energy_wh": round(energy_wh, 1),
            "battery_pct": charger["battery_level"],
        }

    if vendor == "Schneider":
        return {
            "id": charger["charger_id"],
            "charging_state": "busy" if power_kw > 0 else "free",
            "power_w": round(power_kw * 1000, 1),
            "soc": charger["battery_level"],
        }

    if vendor == "Wallbox":
        return {
            "serial": charger["charger_id"],
            "charge_status": "CHARGE" if power_kw > 0 else "READY",
            "kw": round(power_kw, 2),
            "battery": charger["battery_level"],
        }

    raise ValueError(f"Fabricante não suportado: {vendor}")


def translate_to_ocpp(raw_message: dict, vendor: str) -> dict:
    """Traduz uma mensagem proprietária para mensagens OCPP 2.0.1.

    Retorna um dicionário com duas mensagens OCPP simuladas:
    StatusNotification e MeterValues, no formato JSON que seria enviado
    via WebSocket para o Central System.
    """
    timestamp = datetime.now(timezone.utc).isoformat()

    if vendor == "GoodWe":
        evse_id = raw_message["device_id"]
        ocpp_status = STATUS_MAPS["GoodWe"][raw_message["state"]]
        power_kw = raw_message["power_kw"]
        soc = raw_message["soc_percent"]

    elif vendor == "ABB":
        evse_id = raw_message["evse"]
        ocpp_status = STATUS_MAPS["ABB"][raw_message["status_code"]]
        power_kw = raw_message["energy_wh"] / 1000
        soc = raw_message["battery_pct"]

    elif vendor == "Schneider":
        evse_id = raw_message["id"]
        ocpp_status = STATUS_MAPS["Schneider"][raw_message["charging_state"]]
        power_kw = raw_message["power_w"] / 1000
        soc = raw_message["soc"]

    elif vendor == "Wallbox":
        evse_id = raw_message["serial"]
        ocpp_status = STATUS_MAPS["Wallbox"][raw_message["charge_status"]]
        power_kw = raw_message["kw"]
        soc = raw_message["battery"]

    else:
        raise ValueError(f"Fabricante não suportado: {vendor}")

    status_notification = {
        "messageType": "StatusNotification",
        "ocppVersion": "2.0.1",
        "payload": {
            "timestamp": timestamp,
            "connectorStatus": ocpp_status,
            "evseId": evse_id,
            "connectorId": 1,
        },
    }

    meter_values = {
        "messageType": "MeterValues",
        "ocppVersion": "2.0.1",
        "payload": {
            "evseId": evse_id,
            "timestamp": timestamp,
            "sampledValue": [
                {"measurand": "Power.Active.Import", "unit": "kW", "value": round(power_kw, 2)},
                {"measurand": "SoC", "unit": "Percent", "value": soc},
            ],
        },
    }

    return {"status_notification": status_notification, "meter_values": meter_values}
