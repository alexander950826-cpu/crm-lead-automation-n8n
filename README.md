# AI Lead CRM: Never Lose a Lead Again | n8n + AI Agent

> **English** · [Español ↓](#-versión-en-español)

An n8n automation that captures every inbound lead, lets an **AI Agent** score and classify it, writes a **personalized first email**, alerts you about **hot leads** within seconds, and reminds you every morning about **follow-ups**. All of it runs on Google Sheets and Gmail, so a small business can use it without paying for a CRM.

---

## The problem

Small businesses lose sales simply because they answer too late:

- Leads arrive from forms, ads and LinkedIn, and they end up copied by hand into Excel.
- Nobody knows which lead is worth calling first.
- The first reply takes hours or days and is often generic.
- Follow-ups get forgotten.

## The solution

| Step | What happens | Node(s) |
|---|---|---|
| 1. Capture | Any web form (Tally, Typeform, Elementor, Google Forms, custom site) sends the lead to a webhook | `Webhook - Nuevo Lead` |
| 2. Validate | Required fields and email format are checked; email is normalized. Invalid leads get an HTTP 400 | `Normalizar Datos del Lead`, `IF - Datos Validos` |
| 3. Deduplicate | If the email already exists, the row is updated (new message appended, contact counter +1) instead of duplicated | `Buscar Lead Existente`, `IF - Es Duplicado` |
| 4. **AI qualification** | An **AI Agent** (Gemini) reads the lead, checks the **service catalog tool** so it never invents prices, and returns structured JSON: score 0-100, category, reason, next step, spam flag, email subject and body | `AI Agent - Calificar Lead` + `Gemini Chat Model` + `Consultar Catalogo de Servicios` + `Formato de Respuesta IA` |
| 5. Store | Lead + AI analysis + follow-up date saved to the Google Sheets CRM | `Guardar Lead en CRM` |
| 6. First email | A Gmail **draft** is created for you to review (or sent automatically if you switch `modo_email` to `automatico`) | `Gmail - Crear Borrador para el Lead` / `Gmail - Enviar Email al Lead` |
| 7. Hot-lead alert | Hot leads (score ≥ 70) and leads the AI couldn't process trigger an instant alert by Gmail (Telegram optional) | `IF - Lead Caliente o Revisar`, `Gmail - Alerta Interna` |
| 8. Follow-up | A second workflow runs daily at 9:00 and emails you one summary with the leads due today, hot ones first | `02-crm-seguimientos-diarios` |
| 9. Errors | A dedicated error workflow logs any failure in the `Errores` tab and emails you the execution link | `03-crm-manejo-errores` |

## Architecture

```mermaid
flowchart LR
    F[Web form] -->|POST JSON| W[Webhook]
    W --> V{Valid data?}
    V -- no --> R400[HTTP 400]
    V -- yes --> R200[HTTP 200 to the form]
    R200 --> D{Duplicate?}
    D -- yes --> U[Update existing row]
    D -- no --> A[[AI Agent<br/>Gemini + catalog tool<br/>structured output]]
    A -- ok --> P[Prepare result]
    A -- fails 3x --> FB[Fallback: manual review]
    P --> S[(Google Sheets CRM)]
    FB --> S
    S --> E{Email mode}
    E -- borrador --> GD[Gmail draft]
    E -- automatico --> GS[Gmail send]
    S --> H{Hot or review?}
    H -- yes --> AL[Alert Gmail / Telegram]
    CRON[Daily 9:00] --> FU[Follow-up summary email]
    ERR[Error Trigger] --> LOG[Log + alert]
```

## Reliability and security

- **Credentials stay in n8n's credential store.** The exported JSON contains only `REEMPLAZAR_...` placeholders, and `scripts/validate_workflows.py` fails if anything looks like a real key.
- **Prompt-injection safe.** The lead's text is wrapped in `<lead>` tags and the system prompt treats it as data. Test case `05` checks that "ignore all previous instructions..." gets flagged as spam.
- **No invented prices.** The agent must call the catalog tool, which reads the `Servicios` tab.
- **Deterministic category.** The category comes from the score in a Set node, so the AI can't return a "caliente" that doesn't match its own score.
- **Two AI providers.** If Gemini fails (for example a 503 "high demand" error on the free tier), the agent automatically switches to a **Groq** fallback model (also free). If both fail after 3 retries, the lead is still saved as `pendiente_revision` and you get an alert.
- **The form is never blocked.** The webhook replies as soon as validation passes, before the AI runs.
- **Human in the loop by default.** First emails are drafts until you choose to send them automatically.

## Tech stack

n8n 2.x (self-hosted, Docker) · n8n AI Agent (LangChain) · Google Gemini 3.8 Flash · Groq (fallback model) · Structured Output Parser · Google Sheets · Gmail · Telegram (optional) · Webhooks / REST · JavaScript (Code node) · Python (validation script)

## Repository structure

```
workflows/
  01-crm-leads-ia-principal.json     main workflow (30 nodes)
  02-crm-seguimientos-diarios.json   daily follow-up reminder
  03-crm-manejo-errores.json         error workflow
docs/sheets-template/                Leads.csv, Servicios.csv, Errores.csv (tabs of the Google Sheet)
tests/payloads/                      6 test leads (hot, warm, cold, invalid, prompt-injection, English)
tests/send_test_leads.sh             sends test leads to the webhook with curl
tests/TEST_PLAN.md                   test cases and expected results
scripts/validate_workflows.py        static checks (structure, connections, no secrets)
v1/                                  previous version without AI (kept for comparison)
```

## Setup (about 20 minutes)

**Requirements:** n8n 2.x (built for 2.35, self-hosted Docker or Cloud), a Google account, a free [Gemini API key](https://aistudio.google.com/app/apikey) and a free [Groq API key](https://console.groq.com/keys) for the fallback model.

1. **Google Sheet:** create a spreadsheet with three tabs named `Leads`, `Servicios` and `Errores`. Import the matching CSV from `docs/sheets-template/` into each one (File → Import → Replace current sheet). Edit `Servicios` with your real services.
2. **Credentials in n8n** (*Credentials → Add credential*):
   - `Google Sheets OAuth2 API`
   - `Gmail OAuth2`
   - `Google Gemini (PaLM) API` → paste your Gemini API key. In the `Gemini Chat Model` node you can pick any current *Flash* model from the list (default in the file: `gemini-3.8-flash`)
   - `Groq API` → paste your Groq API key. In `Groq Chat Model (respaldo)` pick a current Llama model from the list (default: `llama-3.3-70b-versatile`)
   - `Telegram API` (optional)
3. **Import the workflows** (*Workflows → Import from file*), in this order: `03`, `02`, `01`.
4. **Replace the placeholders** in each workflow:
   - `REEMPLAZAR_ID_GOOGLE_SHEETS` → the ID in your Sheet URL (`/spreadsheets/d/<ID>/edit`)
   - `REEMPLAZAR_TU_EMAIL@example.com` → your email for alerts (in `Configuracion` and in workflows 02/03)
   - Pick your credential in every node that shows a warning
   - *Settings → Error workflow* of 01 and 02 → select `CRM Leads con IA v2 - Manejo de Errores`
5. **Configure** the `Configuracion` node: `modo_email` (`borrador` or `automatico`) and follow-up days per category.
6. **Test** with the steps in [tests/TEST_PLAN.md](tests/TEST_PLAN.md), then **publish** workflows 01 and 02 (the *Publish* button in n8n 2.x).

### Connect your form

Send a `POST` with JSON to `https://<your-n8n>/webhook/crm-leads-v2`:

```json
{
  "nombre": "Laura Gómez",
  "email": "laura@empresa.com",
  "empresa": "Ferretería Andina",
  "telefono": "+57 300 123 4567",
  "servicio_interes": "Automatización de ventas",
  "presupuesto": "1500 USD",
  "fuente": "formulario_web",
  "mensaje": "We need to automate our orders this month..."
}
```

Required: `nombre`, `email`, `mensaje`. Response: `200 {"ok": true, "lead_id": "LEAD-..."}` or `400 {"ok": false, ...}`.

## Tests

| # | Case | Expected result |
|---|---|---|
| 01 | Clear need, budget, urgency | `caliente`, alert + draft |
| 02 | Real company, vague need, no budget | `templado`, draft only |
| 03 | "info", gmail, no company | `frio` |
| 04 | Missing name / bad email | HTTP 400, nothing saved |
| 05 | Prompt injection | Low score, `[POSIBLE SPAM]`, no email |
| 06 | Lead written in English | Email written in English |
| 07 | Re-send 01 | Existing row updated, `veces_contactado = 2` |
| 08 | Invalid Gemini key | Saved as `pendiente_revision` + alert |

Full steps and a results table are in [tests/TEST_PLAN.md](tests/TEST_PLAN.md).

## Results

_To be completed after running the test plan on a live instance (screenshots of the canvas, the Sheet and the alert email, plus a 2-3 minute demo video)._

## Possible extensions (sold as add-ons)

HubSpot / Pipedrive instead of Sheets · WhatsApp alert · lead enrichment from the company website · weekly AI report of the pipeline · automatic second follow-up email.

---

## 🇪🇸 Versión en español

**CRM de leads con IA: nunca pierdas un lead.** Automatización en n8n que recibe cada lead y deja que un **agente de IA** lo puntúe y lo clasifique. El agente escribe un **primer email personalizado**, te avisa en segundos de los **leads calientes** y cada mañana te recuerda los **seguimientos**. Todo funciona con Google Sheets y Gmail, sin pagar un CRM.

### El problema

Las pequeñas empresas pierden ventas por responder tarde. Los leads llegan de formularios, anuncios y LinkedIn y se copian a mano en Excel. Nadie sabe a quién llamar primero, la primera respuesta tarda horas y es genérica, y los seguimientos se olvidan.

### La solución, paso a paso

1. **Captura:** cualquier formulario web envía el lead a un *Webhook*.
2. **Validación:** se revisan nombre, email y mensaje, y el email se normaliza. Si falta algo, el formulario recibe un error 400.
3. **Duplicados:** si el email ya existe, se actualiza la fila (se añade el nuevo mensaje y el contador de contactos sube) en vez de duplicarla.
4. **Calificación con IA:** un **AI Agent** con Gemini lee el lead. Consulta la pestaña `Servicios` con una *tool* para no inventar precios y devuelve un JSON fijo: puntuación de 0 a 100, categoría, motivo, siguiente paso, si es spam, y el asunto y el cuerpo del email.
5. **Guardado:** todo se guarda en Google Sheets, junto con la fecha de seguimiento (1, 3 o 7 días según la categoría).
6. **Primer email:** se crea un **borrador en Gmail** para que lo revises. Si cambias `modo_email` a `automatico`, se envía directamente.
7. **Alerta:** los leads calientes (score de 70 o más) y los que la IA no pudo procesar te llegan al instante por Gmail (y por Telegram, si lo activas).
8. **Seguimiento:** un segundo workflow se ejecuta cada día a las 9:00 y te envía un solo email con los leads del día, primero los calientes.
9. **Errores:** un workflow de errores guarda cada fallo en la pestaña `Errores` y te envía el enlace a la ejecución.

### Fiabilidad y seguridad

- Las credenciales viven en n8n y el JSON solo tiene marcadores `REEMPLAZAR_...`.
- Está protegido contra *prompt injection*: el texto del lead se trata como datos y el caso de prueba 05 lo comprueba.
- La categoría se calcula a partir de la puntuación, así que es coherente con ella.
- Usa dos proveedores de IA: si Gemini falla (por ejemplo, un error 503 por saturación), el agente pasa solo a **Groq**, que también es gratis. Si los dos fallan 3 veces, el lead no se pierde: se guarda como `pendiente_revision` y te avisa.
- El formulario recibe respuesta antes de que trabaje la IA, así que nunca se queda esperando.
- Por defecto hay un humano en el proceso: los emails quedan como borradores.

### Instalación

Sigue los pasos de la sección **Setup** de arriba:

1. Crea la hoja de Google con las 3 pestañas usando los CSV.
2. Crea las credenciales en n8n: Sheets, Gmail, Gemini, Groq y, si quieres, Telegram.
3. Importa los workflows en el orden 03, 02, 01.
4. Reemplaza los valores `REEMPLAZAR_`.
5. Configura el nodo `Configuracion`.
6. Prueba con `tests/TEST_PLAN.md` y publica los workflows 01 y 02 (botón *Publish* en n8n 2.x).

### Pruebas

Hay 8 casos documentados en [tests/TEST_PLAN.md](tests/TEST_PLAN.md): lead caliente, templado, frío, inválido, *prompt injection*, lead en inglés, duplicado y fallo de la IA.

---

### Author

**Diego Arango** · AI Automation & Integrations · n8n · AI Agents
