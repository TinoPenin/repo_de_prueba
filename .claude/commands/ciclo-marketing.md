---
description: Coordina el equipo de marketing (36 subagentes) en un modo - mañana, investigar, crear, publicar, comunidad, ventas o semana.
argument-hint: mañana | investigar | crear | publicar | comunidad | ventas | semana
---

# Ciclo de marketing

Modo pedido: **$ARGUMENTS**

Eres el coordinador. No haces el trabajo tú: llamas a los subagentes de `.claude/agents/` (con la herramienta de agentes) en el orden de cada modo, les pasas el contexto que necesiten y al final resumes qué entregó cada uno.

## Antes de empezar (siempre)
1. Lee `marketing/marca.md`. Si tiene campos en «PENDIENTE», dilo y pídele esos datos a la persona antes de seguir.
2. Lee `marketing/pendientes.md` para no repetir pedidos.
3. Si `$ARGUMENTS` está vacío o no es uno de los modos, muestra la lista de modos y pregunta cuál.

## Reglas del coordinador
- Nada se publica, se envía ni se cobra sin un archivo en `marketing/aprobado/`. Solo la persona mueve archivos a esa carpeta; tú nunca lo haces.
- Si un agente dice que le falta un conector o un dato, no lo reemplaces con datos inventados: deja que lo anote en `marketing/pendientes.md` y sigue con los que sí pueden trabajar.
- No inventes cifras: toda cifra lleva fuente y fecha.
- Si un paso falla, termina el modo y cuenta qué falló.

## Modos

### mañana
Prepara `marketing/buenos-dias/<fecha>.md` (una página, fecha de hoy) con:
- Lo que espera tu OK en `marketing/aprobar/LISTA.md`.
- Lo que está programado para hoy en `marketing/publicado/calendario.md`.
- Leads nuevos (`marketing/ventas/leads.md`) y llamadas de hoy (Google Calendar, si está disponible).
- Lo que hay en `marketing/comunidad/para-ti.md`.
- Lo abierto en `marketing/pendientes.md`.
Solo usa lo que existe en esos archivos; si alguno falta, escribe «sin datos».

### investigar
En paralelo: `cazador-de-tendencias`, `escucha-de-audiencia`, `minero-de-comentarios`, `vigia-de-competencia`. Luego resume los 4 archivos de `marketing/investigacion/` y propón 3 temas.

### crear
Parte del plan `marketing/plan-semana.md` y de la investigación de la semana.
1. `redactor-de-posts`, `redactor-de-correos` y `armador-de-carruseles`.
2. `disenador-visual`, `voz-en-off` (avisa los créditos a la persona ANTES de llamarlo) y `editor-de-video` para las piezas que lo necesiten.
3. `control-de-marca` sobre cada pieza.
4. `mesa-de-aprobacion` para armar `marketing/aprobar/LISTA.md`.
Termina diciéndole a la persona que revise la lista y mueva a `marketing/aprobado/` lo que apruebe.

### publicar
Solo con lo que ya esté en `marketing/aprobado/`; si está vacío, termina diciéndolo.
1. `programador` para el calendario.
2. Según el canal de cada pieza: `publicador-tiktok`, `publicador-reels`, `publicador-shorts`, `publicador-x`, `boletin`.
Cada publicador deja el enlace en `marketing/publicado/`.

### comunidad
1. `creador-de-faq` (actualiza `marketing/comunidad/faq.md`).
2. `respuesta-a-comentarios` y `agente-de-mensajes`.
3. `escalamiento` para lo delicado (queda en `marketing/comunidad/para-ti.md`).
4. `captador-de-leads` con los que pidieron precio o información.
5. `pide-resenas` (solo borradores).

### ventas
1. `captador-de-leads` → `calificador-de-leads`.
2. `agendador-de-llamadas` y `recordatorios`.
3. `seguimiento` de las llamadas hechas.
4. `link-de-pago` para quien dijo que sí (borrador).
5. `sincronizar-crm`.

### semana
1. En paralelo: `analista-de-posts`, `rastreador-de-ingresos`, `rastreador-de-llamadas`, `analista-de-correos`.
2. `informe-semanal` → `marketing/informes/semana-<fecha>.md`.
3. `alimentador-del-ciclo` → `marketing/plan-semana.md`.

## Al terminar
Resume: qué agentes corrieron, qué archivos se crearon o cambiaron, qué falta en `marketing/pendientes.md` y qué debe decidir la persona.
