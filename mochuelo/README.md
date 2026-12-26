# Mochuelo en WhatsApp

Responde consultas de los posgrados de Humanas (UNLPam) con Claude.

Antes de empezar, poné en esta carpeta `instrucciones.md` y `conocimiento.md`. No están en GitHub porque este repositorio es público.

## 1. Probar sin WhatsApp

```bash
cd mochuelo
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=tu_clave   # se crea en platform.claude.com
python3 chat.py
```

## 2. Publicarlo
1. Subilo a un servidor con dirección https y disco persistente.
2. Copiá `.env.example` como `.env`, completalo y cargalo con `. ./.env`.
3. Arrancalo con **un solo proceso**: `gunicorn -w 1 --threads 4 -b 0.0.0.0:8000 app:app`

## 3. Conectar WhatsApp
1. Con tu proveedor, activá **coexistencia** (la app sigue funcionando).
2. Webhook: `https://TU-SERVIDOR/webhook/TU_CLAVE_WEBHOOK` (el token de verificación es la misma clave).
3. Suscribí los eventos `messages` y `smb_message_echoes`.
4. Empezá con `SOLO_NUMEROS` puesto en un teléfono de prueba.

## Cómo se comporta
- Empieza a responder solo si el mensaje menciona posgrado, especialización, maestría o Mochuelo (`ACTIVAR_CON`).
  Después sigue esa charla durante 24 horas.
- Si contestás desde la app, se calla 12 horas en ese chat (`HORAS_PAUSA`).
- Máximo 30 respuestas por persona cada 24 horas (`MAX_POR_DIA`).
- Para cambiar lo que sabe, editá `instrucciones.md` o `conocimiento.md` y reiniciá.

## Antes de usarlo con público
- Los mensajes se guardan 24 horas en `mochuelo.db` y se envían a Anthropic para generar la respuesta.
  Avisalo y pedí autorización a la Facultad.
- Funciona con la API de Cloud de Meta y con 360dialog. Otros proveedores (por ejemplo YCloud) usan
  otro formato y hay que adaptar el código.
