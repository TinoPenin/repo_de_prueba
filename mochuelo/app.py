"""Webhook de WhatsApp (formato Cloud API de Meta o 360dialog) para Mochuelo."""
import hashlib
import hmac
import logging
import os
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from flask import Flask, abort, request

from claude_bot import responder

logging.basicConfig(level=logging.INFO)

PROVEEDOR = os.getenv("PROVEEDOR", "meta")  # "meta" o "360dialog"
CLAVE_WEBHOOK = os.environ["CLAVE_WEBHOOK"]  # parte secreta de la URL
SOLO_NUMEROS = {n.strip() for n in os.getenv("SOLO_NUMEROS", "").split(",") if n.strip()}
ACTIVAR_CON = [p.strip().lower() for p in os.getenv(
    "ACTIVAR_CON", "posgrado,especializa,maestr,mochuelo").split(",") if p.strip()]
PAUSA = float(os.getenv("HORAS_PAUSA", "12")) * 3600
MAX_POR_DIA = int(os.getenv("MAX_POR_DIA", "30"))
DIA = 86400

app = Flask(__name__)
cola = ThreadPoolExecutor(max_workers=1)  # de a uno, así se respeta el orden
candado = threading.Lock()
db = sqlite3.connect(os.getenv("BASE_DATOS", "mochuelo.db"), check_same_thread=False)
db.executescript("""
CREATE TABLE IF NOT EXISTS mensajes(numero TEXT, rol TEXT, texto TEXT, hora REAL);
CREATE TABLE IF NOT EXISTS vistos(id TEXT PRIMARY KEY, hora REAL);
CREATE TABLE IF NOT EXISTS pausas(numero TEXT PRIMARY KEY, hasta REAL);
""")


def sql(consulta, *datos):
    with candado, db:
        return db.execute(consulta, datos).fetchall()


def enviar(numero, texto):
    if PROVEEDOR == "360dialog":
        url = "https://waba-v2.360dialog.io/messages"
        cabeceras = {"D360-API-KEY": os.environ["D360_API_KEY"]}
    else:
        version = os.getenv("GRAPH_VERSION", "v23.0")
        url = f"https://graph.facebook.com/{version}/{os.environ['PHONE_NUMBER_ID']}/messages"
        cabeceras = {"Authorization": f"Bearer {os.environ['META_TOKEN']}"}
    r = requests.post(url, headers=cabeceras, timeout=30, json={
        "messaging_product": "whatsapp", "to": numero,
        "type": "text", "text": {"body": texto[:4096]},
    })
    if not r.ok:
        logging.error("No se pudo enviar: %s %s", r.status_code, r.text[:500])
    return r.ok


def pausado(numero):
    return bool(sql("SELECT 1 FROM pausas WHERE numero=? AND hasta>?", numero, time.time()))


def atender(mensaje):
    numero, ahora = mensaje["from"], time.time()
    if SOLO_NUMEROS and numero not in SOLO_NUMEROS:
        return
    if pausado(numero):
        return
    sql("DELETE FROM mensajes WHERE hora<?", ahora - DIA)
    filas = sql("SELECT rol, texto FROM mensajes WHERE numero=? ORDER BY rowid", numero)
    es_texto = mensaje.get("type") == "text"
    texto = mensaje.get("text", {}).get("body", "").strip() if es_texto else ""
    if not filas and ACTIVAR_CON and not any(p in texto.lower() for p in ACTIVAR_CON):
        return  # charla que no es sobre posgrados: la contesta una persona
    if not es_texto:
        enviar(numero, "Por ahora solo puedo leer mensajes de texto 🦉")
        return
    if not texto or sum(rol == "user" for rol, _ in filas) >= MAX_POR_DIA:
        return
    historial = [{"role": r, "content": t} for r, t in filas][-10:]
    while historial and historial[0]["role"] != "user":
        historial.pop(0)
    historial.append({"role": "user", "content": texto[:2000]})
    respuesta = responder(historial)
    if pausado(numero):  # contestaste vos mientras Claude pensaba
        return
    if enviar(numero, respuesta):
        for rol, t in (("user", texto[:2000]), ("assistant", respuesta)):
            sql("INSERT INTO mensajes VALUES (?,?,?,?)", numero, rol, t, ahora)


def seguro(mensaje):
    try:
        atender(mensaje)
    except Exception:
        logging.exception("Error al atender un mensaje")


@app.get("/webhook/<clave>")
def verificar(clave):
    if clave != CLAVE_WEBHOOK or request.args.get("hub.verify_token") != CLAVE_WEBHOOK:
        abort(403)
    return request.args.get("hub.challenge", "")


@app.post("/webhook/<clave>")
def recibir(clave):
    if clave != CLAVE_WEBHOOK:
        abort(403)
    secreto = os.getenv("META_APP_SECRET")
    if PROVEEDOR == "meta":
        if not secreto:
            abort(403)
        firma = "sha256=" + hmac.new(secreto.encode(), request.get_data(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(firma.encode(), request.headers.get("X-Hub-Signature-256", "").encode()):
            abort(403)
    datos = request.get_json(silent=True) or {}
    for entrada in datos.get("entry", []):
        for cambio in entrada.get("changes", []):
            valor = cambio.get("value", {})
            # Coexistencia: lo que escribís desde la app pausa al bot en ese chat.
            for eco in valor.get("message_echoes", []):
                sql("INSERT OR REPLACE INTO pausas VALUES (?,?)", eco["to"], time.time() + PAUSA)
            for mensaje in valor.get("messages", []):
                sql("DELETE FROM vistos WHERE hora<?", time.time() - 7 * DIA)
                if sql("SELECT 1 FROM vistos WHERE id=?", mensaje["id"]):
                    continue
                sql("INSERT OR IGNORE INTO vistos VALUES (?,?)", mensaje["id"], time.time())
                # Meta reintenta: ignorar lo viejo evita contestar historial.
                if time.time() - float(mensaje.get("timestamp", time.time())) < 3600:
                    cola.submit(seguro, mensaje)
    return "ok"
