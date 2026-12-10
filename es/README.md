# Pi + OpenRouter: setup para gastar poco (Kimi planifica, Muse/DeepSeek ejecutan, Opus solo si hace falta)

Probado con Pi 1.9.0 (`@earendil-works/pi-coding-agent`) el 9 y 10-dic-2026, hora de Caracas, incluyendo llamadas reales a OpenRouter. Qué se probó y qué no, al final. La versión en inglés está en la raíz del repo ([`../README.md`](../README.md)).

## Cómo funciona la selección automática

Pi **no** permite poner `model:` en el frontmatter de una skill ni de un prompt template (solo `name`, `description`, `disable-model-invocation`, etc.; ver [skills.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) y [prompt-templates.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/prompt-templates.md)). Lo que sí tiene Pi es **modelos virtuales** ([virtual-models.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/virtual-models.md)): una extensión registra un modelo que tú eliges una vez, y que decide el modelo real en cada solicitud.

`extensions/cost-router.ts` registra `router/auto` con estas reglas:

| Situación | Modelo |
|---|---|
| Mensaje normal, `/skill:implement`, `tdd`, `diagnosing-bugs`, `code-review`, `research`… | **Muse Ember 1.1** (barato, por defecto) |
| `/skill:grill-with-docs`, `grill-me`, `grilling`, `to-spec`, `to-tickets`, `wayfinder`, `domain-modeling`, `codebase-design`, o `#kimi` en el mensaje | **Kimi K3.1 Pro** |
| `/skill:improve-codebase-architecture`, o `#opus` en el mensaje | **Claude Opus 5.5** |
| 2 errores seguidos de herramientas en el mismo turno (ej. tests que fallan) | sube a **Kimi** |
| 4 errores seguidos | sube a **Opus** para el resto de ese turno; el siguiente mensaje tuyo vuelve a empezar barato |
| Muse falla por sobrecarga o límite de tasa (reintento) | **DeepSeek V4.1 Flash 1017** como respaldo |
| Compactación y resúmenes | Muse |
| *(opcional, apagado por defecto)* primer mensaje de una sesión sin skill ni `#etiqueta`, clasificado por Jev | Muse / Kimi / Opus, ver [abajo](#opcional-clasificador-del-primer-mensaje-jev) |

Atajos (prompt templates): `/opus <tarea>`, `/kimi <tarea>`, `/barato <tarea>`, `/atascado [qué probaste]`. Con skills, pon la etiqueta al final: `/skill:code-review main #opus`.
`/router` muestra las reglas activas. Para cambiar skills, umbrales o modelos, edita las constantes al inicio de `cost-router.ts`.

Dentro de un turno el router no cambia de modelo (salvo escalar), porque cambiar de modelo pierde el caché de prompt una vez (según virtual-models.md). El nivel de razonamiento va por rol: Muse `low`, Kimi y Opus `high` con `/thinking` en `medium` (el `low`/`high` de `/thinking` lo baja/sube). Muse Ember 1.1 tiene razonamiento obligatorio con esfuerzo `max` por defecto en OpenRouter, por eso se fuerza a `low`.

### Subagentes (para `implement-spec` y `code-review`)
Pi no trae subagentes de serie; hay una extensión de ejemplo oficial (`examples/extensions/subagent`) donde cada agente `.md` lleva su `model:`. En `agents/`:

| Agente | Modelo | Para qué |
|---|---|---|
| `explorer` | Muse | explorar y dejar notas |
| `implementer` | Muse | un ticket normal |
| `implementer-strong` | Kimi | ticket difícil o que ya falló |
| `merger` | DeepSeek | merges a la rama de integración |
| `planner` | Kimi | planes (solo lectura) |
| `reviewer` | Kimi | revisión normal |
| `reviewer-opus` | **Opus** | solo diffs grandes, seguridad, arquitectura, bug que sobrevivió varios intentos |

El modelo elige agente por su `description`. Si quieres forzarlo, dilo: "usa reviewer-opus". Las skills de AI Hero hablan de "implementer subagent", "exploration subagent", "merger subagent" y "Skill tool"; el nombre del agente no coincide exacto, así que **esto es lo menos probado** (ver abajo).

## Instalar

```bash
# 1) Pi (requiere Node 22.19+ si usas npm)
curl -fsSL https://pi.dev/install.sh | sh        # o: npm i -g --ignore-scripts @earendil-works/pi-coding-agent

# 2) Clave de OpenRouter (solo variable de entorno, nunca en archivos)
export OPENROUTER_API_KEY=...                     # ponla en tu ~/.zshrc o ~/.bashrc

# 3) Este setup
bash install.sh      # copia a ~/.pi/agent; no pisa settings.json ni models.json si ya existen

# 4) Skills de AI Hero
npx skills@latest add mattpocock/skills -a pi     # incluye setup-matt-pocock-skills
# luego, una vez por repo, en Pi:  /setup-matt-pocock-skills

pi        # arranca ya en router/auto
```

Si ya tenías `settings.json`, mezcla a mano: `defaultProvider: "router"`, `defaultModel: "auto"`, `enabledModels`, `modelThinkingLevels` y `costRouter` de `settings.json`. `Ctrl+P` cicla entre los 5 modelos de `enabledModels`; `/model` y `/scoped-models` también.

## Modelos, precios y por qué

Slugs y precios leídos de la API de OpenRouter (https://openrouter.ai/api/v1/models) el 9-dic-2026. Los precios por millón de tokens (entrada / salida) son el precio base del modelo; el proveedor que atiende cada solicitud puede cobrar distinto.

| Rol | Slug en Pi (`openrouter/…`) | USD/M entrada / salida | Por qué |
|---|---|---|---|
| Ejecutar | `meta/muse-ember-1.1:free` | 0 / 0 (con límite de tasa) | Salió el 8-dic. En la prueba de Bito: 70,5 % en sesiones largas a **USD 0,13** por sesión, el mejor en rastrear código (95,5 %). Débil en planificar (67,0 %) y en escribir el arreglo (58,5 %) |
| Respaldo | `deepseek/deepseek-v4.1-flash-1017` | 0,045 / 0,25 base (por proveedor 0,02/0,2 hasta 0,6/2,4) | En Bito salió peor y más lento que Muse: 64,9 %, USD 0,44, 18,9 min por sesión; implementar 46,2 % |
| Planificar | `moonshotai/kimi-k3.1-pro` | 0,253 / 8,1 base (otros proveedores 2/10; Moonshot `highspeed` 4/20) | Tu preferencia; fuerte en agentes según lo que viste antes |
| Escalar | `anthropic/claude-opus-5.5` | 4 / 20 (lectura de caché 0,20) | En Bito: 84,1 % y 83,2 % en implementar, a **USD 5,40** por sesión larga (unas 40 veces Muse) |

Costo por sesión, solo lo que está publicado:
- Bito, sesión agéntica larga: Muse 1.1 **USD 0,13**; DeepSeek 1017 USD 0,44; Opus 5.5 USD 5,40. Fuente: https://bito.ai/blog/best-cheap-model-for-coding-muse-ember-1-1-hydrogen-deepseek-terra-haiku/
- OpenRouter, mediana de una sesión de 10–49 turnos en Claude Code: Opus 5.5 USD 1,33; Sonnet 5.5 USD 0,53. Pi sale en esa tabla pero sin costo de sesión publicado. Fuente: https://openrouter.ai/blog/insights/ai-coding-agents/
- **No encontré** un costo por sesión publicado para Kimi K3.1 Pro. Mídelo tú con `/session` (Pi muestra el costo por modelo físico).

**Muse gratis:** en OpenRouter solo existe `meta/muse-ember-1.1:free` (proveedores Google Vertex y Meta); no hay slug de pago de 1.1 todavía. Los modelos gratis tienen límite de tasa y no verifiqué su política de datos: no le pases código de clientes sin revisarla. Si Muse se limita demasiado, cambia `execPrimary` en `cost-router.ts` a `deepseek/deepseek-v4.1-flash-1017` o a `meta/muse-ember` (versión 1.0 de pago, 0,10 / 0,50). `models.json` pone `data_collection: "deny"` a Kimi, DeepSeek y Opus (OpenRouter solo usa proveedores que no guardan datos) y topes `max_price` en Kimi (3 / 12) y DeepSeek (0,35 / 1,3) para evitar los proveedores "rápidos" más caros. Si algún modelo da error 404 "no endpoints", quita `data_collection` de ese modelo.

## Cuándo sube a Opus

Automático: solo con `/skill:improve-codebase-architecture` o con 4 errores seguidos de herramientas en un turno. Manual: `#opus`, `/opus`, `/atascado`, o el agente `reviewer-opus` para revisiones grandes. Si prefieres que arquitectura **no** suba sola, vacía `ESCALATE_SKILLS` en `cost-router.ts`.

## Opcional: clasificador del primer mensaje (Jev)

Apagado por defecto. Si lo activas, el **primer mensaje de usuario de una sesión** lo clasifica **Jev 1.14** de TypeSafe (slug de OpenRouter `typesafe/jev-1.14`, USD 0,042 por M de tokens de entrada, sin cargo por salida; es un modelo de "decisión", así que solo aparece en `GET /api/v1/models?output_modalities=all`, no en la lista normal). Jev responde una pregunta: ¿el pedido es `routine`, `planning` o `hard`?, con una probabilidad para cada una. Luego:

| Jev dice | Va a |
|---|---|
| `hard` con P ≥ `hardThreshold` (0,7) | Opus (o Kimi si `hardTarget` es `"kimi"`) |
| `planning` con P ≥ `planThreshold` (0,5), o `hard` por debajo del umbral pero ≥ 0,5 | Kimi |
| cualquier otra cosa | Muse |

Lo que siempre gana (ni siquiera se llama a Jev): una skill (`/skill:…`), cualquier etiqueta `#opus`/`#kimi`/`#plan`/`#exec` (o sea, también `/opus`, `/kimi`, `/barato`, `/atascado`), y la escalada por errores más adelante en el turno. Jev solo mira el primer mensaje; los siguientes usan las reglas simples. Si Jev da error, tarda más de `timeoutMs` (4000 por defecto) o no está en el catálogo, se usan las reglas simples como si estuviera apagado.

Se activa en `settings.json` (todos los campos son opcionales):

```json
"costRouter": {
  "jevClassifier": { "enabled": true, "timeoutMs": 4000, "hardThreshold": 0.7, "planThreshold": 0.5, "hardTarget": "opus" }
}
```

o por ejecución con `PI_COST_ROUTER_JEV=1` (`0` lo fuerza apagado). `PI_COST_ROUTER_LOG=/ruta/jev.jsonl` agrega una línea JSON por clasificación (tipo, probabilidades, latencia, costo, rol) para afinar. `/router` muestra si está activo.

Medido el 10-dic-2026 con la clave real (8 primeros mensajes de ejemplo; la llamada al modelo de destino se interceptó para no facturar nada más):

| Primer mensaje | Jev | P(routine/planning/hard) | Latencia | Costo de Jev | Ruta |
|---|---|---|---|---|---|
| Rename the variable foo to bar in utils.ts | routine | 1 / 0 / 0 | 194 ms | $0,0000183 | Muse |
| Fix the typo in the README heading | routine | 1 / 0 / 0 | 171 ms | $0,0000182 | Muse |
| Add a unit test for the parseDate helper | routine | 1 / 0 / 0 | 162 ms | $0,0000183 | Muse |
| Where is the retry logic for failed HTTP requests implemented? | routine | 1 / 0 / 0 | 213 ms | $0,0000184 | Muse |
| Help me design the architecture for a multi-tenant billing system and break it into tickets | planning | 0 / 1 / 0 | 190 ms | $0,0000186 | Kimi |
| Plan the migration of our monolith to services: compare strangler-fig vs big-bang and propose phases | planning | 0 / 0,99 / 0,01 | 145 ms | $0,0000189 | Kimi |
| Intermittent deadlock under load in our connection pool; threads hang after a failover. Find the root cause. | hard | 0 / 0 / 1 | 161 ms | $0,0000191 | Opus |
| Audit our JWT refresh-token rotation for race conditions and token replay vulnerabilities, then propose a fix | hard | 0 / 0,01 / 0,99 | 197 ms | $0,0000187 | Opus |

(Los mensajes de prueba están en inglés a propósito; Jev también entiende español, pero no lo medí.) Una segunda corrida de los mismos 8 dio las mismas 8 etiquetas (latencia de 145 a 253 ms entre ambas corridas). El costo es de unos USD 0,00002 por sesión. Es una muestra chica escrita a mano: demuestra que la tubería funciona y que las etiquetas fueron razonables, no que Jev acierte con tus mensajes reales. Revisa `PI_COST_ROUTER_LOG` durante una semana antes de fiarte de `hard → Opus`; con `"hardTarget": "kimi"` un clasificador nunca gasta Opus.

## Controles de costo

1. **Límite en la clave de OpenRouter.** Las claves tienen `limit` y `limit_reset` (`daily`, `weekly` o `monthly`); al llegar al límite OpenRouter responde 402. Se crean/editan por API con una *management key* ([docs](https://openrouter.ai/docs/guides/overview/auth/management-api-keys), [límites](https://openrouter.ai/docs/api-reference/limits)):
   ```bash
   curl https://openrouter.ai/api/v1/keys -H "Authorization: Bearer $OPENROUTER_MANAGEMENT_KEY" \
     -H "Content-Type: application/json" -d '{"name":"pi","limit":20,"limit_reset":"monthly"}'
   ```
   (Crear la clave desde el panel también debería permitir fijar el límite; no lo verifiqué.) Revisa lo que queda con `GET https://openrouter.ai/api/v1/key`.
2. **Caché.** Opus cobra 0,20 por M de lectura de caché frente a 4 de entrada normal. Por eso el router no cambia de modelo dentro de un turno, y Pi envía cabeceras de afinidad de sesión a OpenRouter por defecto. Activadas en `settings.json`: avisos de fallos de caché y de costo de compactación (`notices`). Pi además "calienta" cachés (`cacheWarming: "idle"` por defecto) cuando el modelo declara vida de caché.
3. **Tope de tokens de salida.** Pi le pide a OpenRouter el límite de salida completo de cada modelo (131.072 tokens en Kimi) y OpenRouter comprueba que tu *saldo de créditos* alcance para pagar esa cantidad de tokens antes de ejecutar la solicitud. Con una clave con saldo de sobra no se nota; en una cuenta casi vacía Kimi/DeepSeek/Opus fallan con `402 … can only afford N tokens` incluso para una respuesta de una palabra. Si pasa, o si quieres un techo duro, agrega `"maxTokens"` al modelo en `models.json`, por ejemplo `"moonshotai/kimi-k3.1-pro": { "maxTokens": 16384, "compat": { … } }` (`maxTokens` es un campo documentado de `modelOverrides`; funcionó en las pruebas en vivo).
4. **`/session`** en Pi para ver costo por modelo; si Opus aparece mucho, afina las reglas.
5. Proveedores: no usé `:floor`/`:nitro` ni `sort: "price"` a propósito. Por defecto OpenRouter pondera precio efectivo (incluye tasa de caché), velocidad y fiabilidad; forzar el más barato puede cambiar de proveedor entre turnos y perder caché. Si quieres lo más barato igual, ponle `"sort": "price"` en `openRouterRouting` ([doc](https://openrouter.ai/docs/guides/routing/provider-selection)).

## Alternativa sin extensión: Auto Router de OpenRouter

`openrouter/auto-code` (y `openrouter/auto`) elige modelo y esfuerzo por solicitud; se limita con `allowed_models` y `cost_tier`, que también se guardan en la página Routing de tu cuenta ([doc](https://openrouter.ai/docs/guides/routing/routers/auto-router)). Aparece en el catálogo de OpenRouter, pero **no lo probé en Pi** ni sé si Pi puede enviar el plugin por solicitud; y no te deja decir "Kimi para planificar, Opus solo si lo pido". Por eso elegí el router propio.

## Qué se verificó y qué no

**En vivo, con una clave real de OpenRouter (10-dic-2026), Pi 1.9.0 real en un `HOME` aparte:**

| Ruta | Resultado | Modelo que respondió |
|---|---|---|
| Mensaje normal | OK | `meta/muse-ember-1.1:free` |
| `/skill:implement` | OK | `meta/muse-ember-1.1:free` |
| `/barato …` | OK | `meta/muse-ember-1.1:free` |
| `#kimi` | OK | `moonshotai/kimi-k3.1-pro` |
| `/skill:to-spec` | OK | `moonshotai/kimi-k3.1-pro` |
| `#opus` (una sola llamada mínima) | OK | `anthropic/claude-opus-5.5` |
| Respaldo cuando Muse devuelve 429 | OK | respondió `deepseek/deepseek-v4.1-flash-1017` después del 429 de Muse |
| Escalada por errores: 4 `bash` que fallan | OK | Muse ×2, luego Kimi ×2, luego Opus para la respuesta final |
| Clasificador Jev (8 mensajes, ver arriba) | OK | ruta según la tabla |
| Jev apagado por defecto / reglas explícitas ganan / timeout / slug desconocido | OK | se usan las reglas; sin llamada a Jev o con respaldo |

- Slugs y precios releídos de `GET /api/v1/models` el 10-dic: sin cambios (Muse 1.1 sigue siendo solo `:free`).
- `openRouterRouting` se envía como el campo `provider` y OpenRouter lo aceptó (visto en la red: `{"data_collection":"deny","max_price":{…}}`).
- El respaldo por límite de tasa de Muse se probó con un proxy local que devuelve un 429 de apariencia real solo para el modelo Muse y reenvía todo lo demás a OpenRouter; no agoté las 50 solicitudes diarias del cupo gratis para provocarlo de verdad.
- La prueba unitaria `tests/route-test.ts` (31 casos, sin red): todas pasan. `settings.json` y `models.json` validan contra los esquemas de Pi.
- `install.sh` copia todo, y la extensión `subagent` carga y registra la herramienta `subagent`.

No verificado:
- La calidad real de Muse gratis en sesiones largas con herramientas, y su límite diario en la práctica.
- Si 2 y 4 errores seguidos son buenos umbrales (funcionan mecánicamente).
- Que las skills `implement-spec`/`code-review` de AI Hero usen bien los agentes de `agents/` (usan "Skill tool" y subagentes de Claude Code; Pi lee la skill con `read`). Prueba primero en un repo de juguete.
- Que las etiquetas de Jev se sostengan con tus primeros mensajes reales (ver arriba).
- Los precios cambian: revisa https://openrouter.ai/models antes de fiarte.

## Archivos

```
settings.json              modelo por defecto, modelos de Ctrl+P, avisos de caché, interruptor costRouter.jevClassifier
models.json                routing de OpenRouter por modelo (privacidad y precio máximo)
extensions/cost-router.ts  el router (modelo virtual router/auto)
agents/*.md                agentes para la extensión subagent (cada uno con su modelo)
prompts/*.md               /opus /kimi /barato /atascado
install.sh                 copia todo a ~/.pi/agent
tests/route-test.ts        prueba de las reglas del router, incluido Jev (npx tsx tests/route-test.ts)
```

Fuentes de Pi (repo `earendil-works/pi`, rama main al 9-dic-2026): `docs/virtual-models.md`, `docs/extensions.md`, `docs/settings.md`, `docs/models-configuration.md`, `docs/providers.md`, `examples/extensions/jev-router.ts`, `examples/extensions/subagent/`.
