"""Lo que Mochuelo sabe y cómo le pregunta a Claude."""
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import anthropic

AQUI = Path(__file__).parent
MODELO = os.getenv("MODELO", "claude-haiku-5-5")
DERIVACION = ("Ahora no puedo responderte 🦉. Escribí a posgrado@humanas.unlpam.edu.ar "
              "o llamá al 02954 451661.")
SISTEMA = "\n\n".join(
    (AQUI / nombre).read_text(encoding="utf-8")
    for nombre in ("instrucciones.md", "conocimiento.md")
)

_cliente = None


def responder(historial):
    """historial: lista de {"role", "content"} que empieza en 'user'."""
    global _cliente
    try:
        if _cliente is None:
            _cliente = anthropic.Anthropic(timeout=60.0)
        hoy = datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y")
        r = _cliente.messages.create(
            model=MODELO,
            max_tokens=4000,
            output_config={"effort": "low"},
            system=[
                {"type": "text", "text": SISTEMA, "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": f"La fecha de hoy en Argentina es {hoy}."},
            ],
            messages=historial,
        )
    except anthropic.AnthropicError:
        logging.exception("Error al consultar a Claude")
        return DERIVACION
    if r.stop_reason != "end_turn":
        logging.warning("Respuesta descartada: stop_reason=%s", r.stop_reason)
        return DERIVACION
    texto = "".join(b.text for b in r.content if b.type == "text").strip()
    return texto or DERIVACION
