import hashlib
import hmac
import json
import os
import time

os.environ.update(CLAVE_WEBHOOK="clave", META_APP_SECRET="secreto", BASE_DATOS=":memory:")

import app as bot  # noqa: E402

enviados = []
bot.responder = lambda historial: f"respuesta {len(historial)}"
bot.enviar = lambda numero, texto: enviados.append((numero, texto)) or True
cliente = bot.app.test_client()


def mandar(valor, firma=None):
    cuerpo = json.dumps({"entry": [{"changes": [{"value": valor}]}]}).encode()
    firma = firma or "sha256=" + hmac.new(b"secreto", cuerpo, hashlib.sha256).hexdigest()
    r = cliente.post("/webhook/clave", data=cuerpo, content_type="application/json",
                     headers={"X-Hub-Signature-256": firma})
    bot.cola.submit(lambda: None).result()
    return r.status_code


def mensaje(i, numero, texto):
    return {"messages": [{"id": i, "from": numero, "type": "text",
                          "timestamp": str(int(time.time())), "text": {"body": texto}}]}


def test_flujo():
    assert mandar(mensaje("1", "a", "hola, info de la maestría")) == 200
    assert mandar(mensaje("1", "a", "hola, info de la maestría")) == 200  # repetido
    assert mandar(mensaje("2", "a", "¿y cuánto sale?")) == 200
    assert enviados == [("a", "respuesta 1"), ("a", "respuesta 3")]


def test_no_contesta_charlas_ajenas():
    antes = len(enviados)
    mandar(mensaje("3", "b", "¿comemos hoy?"))
    assert len(enviados) == antes


def test_pausa_cuando_contesta_una_persona():
    antes = len(enviados)
    mandar({"message_echoes": [{"to": "a"}]})
    mandar(mensaje("4", "a", "gracias"))
    assert len(enviados) == antes


def test_rechaza_firma_falsa():
    assert mandar(mensaje("5", "c", "posgrado"), firma="sha256=no") == 403


def test_verificacion():
    r = cliente.get("/webhook/clave?hub.verify_token=clave&hub.challenge=123")
    assert r.data == b"123"
    assert cliente.get("/webhook/otra").status_code == 403
