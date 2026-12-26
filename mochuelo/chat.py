"""Probar a Mochuelo en la terminal, sin WhatsApp."""
from claude_bot import responder

historial = []
print("Escribí tu consulta (vacío para salir).")
while texto := input("\nVos: ").strip():
    historial.append({"role": "user", "content": texto})
    respuesta = responder(historial)
    historial.append({"role": "assistant", "content": respuesta})
    print(f"\nMochuelo: {respuesta}")
