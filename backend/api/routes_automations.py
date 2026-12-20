"""Rotas REST do Piloto Automático (Automações Pontuais de Vídeos, Novelas IA, Posts de Imagem e Biblioteca)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from backend.core.automations import (
    AUTOMATION_MODES,
    AUTOMATION_PRESETS,
    automation_runner,
    create_automation_rule,
    delete_automation_rule,
    load_automations,
    update_automation_rule,
)

router = APIRouter(prefix="/api/automations", tags=["automations"])


@router.get("")
def list_automations() -> dict[str, Any]:
    return {
        "rules": load_automations(),
        "modes": AUTOMATION_MODES,
        "presets": AUTOMATION_PRESETS,
        "runner": automation_runner.status(),
    }


@router.post("")
def create_automation(body: dict[str, Any]) -> dict[str, Any]:
    try:
        rule = create_automation_rule(body or {})
        return {"rule": rule, "rules": load_automations()}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/{rule_id}")
def edit_automation(rule_id: str, body: dict[str, Any]) -> dict[str, Any]:
    try:
        rule = update_automation_rule(rule_id, body or {})
        return {"rule": rule, "rules": load_automations()}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{rule_id}")
def remove_automation(rule_id: str) -> dict[str, Any]:
    rules = delete_automation_rule(rule_id)
    return {"rules": rules}


@router.post("/{rule_id}/run-now")
def run_automation_now(rule_id: str) -> dict[str, Any]:
    try:
        runner = automation_runner.trigger_run(rule_id, trigger_source="manual")
        return {"runner": runner, "rules": load_automations()}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
