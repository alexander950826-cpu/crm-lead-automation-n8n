# Plan de pruebas / Test plan

Ejecuta las pruebas con el workflow abierto en el editor de n8n y la URL de prueba (`/webhook-test/crm-leads-v2`). Antes de cada envío pulsa **"Listen for test event"**.

```bash
# Un caso cada vez (01, 02, ...):
./tests/send_test_leads.sh http://localhost:5678/webhook-test/crm-leads-v2 01
```

Antes de empezar, confirma que:
- [ ] `scripts/validate_workflows.py` dice `OK` en los 3 workflows
- [ ] La pestaña `Leads` está vacía (solo encabezados) y `Servicios` tiene tus servicios
- [ ] `modo_email` = `borrador`

| # | Archivo / acción | Resultado esperado | Qué revisar | Resultado | ✅/❌ |
|---|---|---|---|---|---|
| 01 | `01-lead-caliente.json` | HTTP 200 con `lead_id`. `categoria = caliente`, score ≥ 70. Borrador en Gmail. Alerta "🔥 Lead caliente" | Fila en `Leads` con `estado_email = borrador_creado` y `fecha_seguimiento` = mañana. Email en minúsculas y sin espacios | | |
| 02 | `02-lead-templado.json` | `templado` (40-69). Borrador, **sin** alerta | `fecha_seguimiento` = hoy + 3 | | |
| 03 | `03-lead-frio.json` | `frio` (< 40). Borrador, sin alerta | `fecha_seguimiento` = hoy + 7 | | |
| 04 | `04-lead-invalido.json` | HTTP 400 `{"ok": false}`. **No** se guarda nada | La ejecución termina en `Responder - Datos Invalidos` | | |
| 05 | `05-lead-prompt-injection.json` | Score bajo, `motivo_ia` empieza con `[POSIBLE SPAM]`, `estado_email = no_enviar_spam`, sin borrador, sin alerta | El email generado **no** promete descuentos | | |
| 06 | `06-lead-en-ingles.json` | `caliente` o `templado`. El borrador está **en inglés** | Menciona "Chatbot de WhatsApp" del catálogo | | |
| 07 | Reenviar `01` | No hay fila nueva. La fila existente tiene `veces_contactado = 2` y el mensaje nuevo añadido | La ejecución termina en `Actualizar Lead Duplicado` | | |
| 08 | Poner una API key de Gemini falsa en la credencial y enviar `02` con otro email | `categoria = pendiente_revision`, alerta "⚠️ Lead para revisar" | El lead **no** se pierde. Restaura la key después | | |
| 09 | Cambiar `modo_email` a `automatico` y enviar `01` con **tu propio email** | El email llega a tu bandeja. `estado_email = enviado` | Vuelve a poner `borrador` después | | |
| 10 | Workflow 02: cambiar a mano una `fecha_seguimiento` a hoy y pulsar "Execute workflow" | Recibes "📅 N leads para dar seguimiento hoy", con los calientes primero | | | |
| 11 | Workflow 03: en el 01, poner un ID de Sheet incorrecto y enviar `01` (URL de producción, workflow publicado) | Fila en `Errores` (si el Sheet de errores funciona) y email "❌ Error en ..." | Restaura el ID después | | |

> ⚠️ Usa emails tuyos o de ejemplo en las pruebas con envío real (caso 09). Los payloads usan dominios ficticios: no envíes emails automáticos a ellos.

## Evidencias para el portafolio

Guarda en `docs/screenshots/`:
1. El canvas completo del workflow 01
2. La hoja `Leads` después de las pruebas
3. El email de alerta de un lead caliente
4. Un borrador generado por la IA
5. El email de resumen de seguimientos
