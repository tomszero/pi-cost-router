# Pi + OpenRouter: setup para gastar poco (Kimi planifica, Muse/DeepSeek ejecutan, Opus solo si hace falta)

Probado con Pi 1.9.0 (`@earendil-works/pi-coding-agent`) el 9-dic-2026, hora de Caracas. Qué se probó y qué no, al final.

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

Si ya tenías `settings.json`, mezcla a mano: `defaultProvider: "router"`, `defaultModel: "auto"`, `enabledModels` y `modelThinkingLevels` de `settings.json`. `Ctrl+P` cicla entre los 5 modelos de `enabledModels`; `/model` y `/scoped-models` también.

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

## Controles de costo

1. **Límite en la clave de OpenRouter.** Las claves tienen `limit` y `limit_reset` (`daily`, `weekly` o `monthly`); al llegar al límite OpenRouter responde 402. Se crean/editan por API con una *management key* ([docs](https://openrouter.ai/docs/guides/overview/auth/management-api-keys), [límites](https://openrouter.ai/docs/api-reference/limits)):
   ```bash
   curl https://openrouter.ai/api/v1/keys -H "Authorization: Bearer $OPENROUTER_MANAGEMENT_KEY" \
     -H "Content-Type: application/json" -d '{"name":"pi","limit":20,"limit_reset":"monthly"}'
   ```
   (Crear la clave desde el panel también debería permitir fijar el límite; no lo verifiqué.) Revisa lo que queda con `GET https://openrouter.ai/api/v1/key`.
2. **Caché.** Opus cobra 0,20 por M de lectura de caché frente a 4 de entrada normal. Por eso el router no cambia de modelo dentro de un turno, y Pi envía cabeceras de afinidad de sesión a OpenRouter por defecto. Activadas en `settings.json`: avisos de fallos de caché y de costo de compactación (`notices`). Pi además "calienta" cachés (`cacheWarming: "idle"` por defecto) cuando el modelo declara vida de caché.
3. **`/session`** en Pi para ver costo por modelo; si Opus aparece mucho, afina las reglas.
4. Proveedores: no usé `:floor`/`:nitro` ni `sort: "price"` a propósito. Por defecto OpenRouter pondera precio efectivo (incluye tasa de caché), velocidad y fiabilidad; forzar el más barato puede cambiar de proveedor entre turnos y perder caché. Si quieres lo más barato igual, ponle `"sort": "price"` en `openRouterRouting` ([doc](https://openrouter.ai/docs/guides/routing/provider-selection)).

## Alternativa sin extensión: Auto Router de OpenRouter

`openrouter/auto-code` (y `openrouter/auto`) elige modelo y esfuerzo por solicitud; se limita con `allowed_models` y `cost_tier`, que también se guardan en la página Routing de tu cuenta ([doc](https://openrouter.ai/docs/guides/routing/routers/auto-router)). Aparece en el catálogo de OpenRouter, pero **no lo probé en Pi** ni sé si Pi puede enviar el plugin por solicitud; y no te deja decir "Kimi para planificar, Opus solo si lo pido". Por eso elegí el router propio.

## Qué se verificó y qué no

Verificado en Pi 1.9.0 real, con clave falsa (la solicitud llega a OpenRouter y devuelve 401, que alcanza para ver qué modelo se eligió):
- `settings.json` y `models.json` validan contra los esquemas oficiales de Pi.
- La extensión carga, `router/auto` aparece en la lista de modelos, y arranca como modelo predeterminado desde `settings.json`.
- Mensaje normal → Muse; `/skill:to-spec` → Kimi; `/skill:implement` → Muse; `/skill:improve-codebase-architecture`, `/opus`, `/atascado` → Opus; `/kimi` → Kimi; `/barato` → Muse. Niveles de razonamiento por rol correctos.
- Los 4 slugs existen en el catálogo de Pi y aceptan los sufijos (`…:free:low` se interpreta como `:free` + nivel `low`).
- `install.sh` copia todo, la extensión `subagent` se carga y registra la herramienta `subagent`. Las reglas de escalada por errores se probaron con una prueba unitaria (`tests/route-test.ts`).

No verificado (necesita tu clave real):
- Respuestas reales de los modelos, calidad de Muse gratis con tool calling y su tope de tasa.
- Que 2 y 4 errores seguidos sea un buen umbral; que un `bash` con exit ≠ 0 cuente como error de herramienta se ve en el código de Pi (`bash.ts` lanza error) pero no lo corrí en vivo.
- Que las skills de `implement-spec`/`code-review` de AI Hero usen bien los agentes de `agents/` (usan "Skill tool" y subagentes de Claude Code; Pi lee la skill con `read`). Prueba primero en un repo de juguete.
- `data_collection: "deny"` y `max_price` en los tres modelos (campos válidos en el esquema de Pi y en la doc de OpenRouter, sin solicitud real).
- Precios cambian: revisa https://openrouter.ai/models antes de fiarte.

## Archivos

```
settings.json              modelo por defecto, modelos de Ctrl+P, avisos de caché
models.json                routing de OpenRouter por modelo (privacidad y precio máximo)
extensions/cost-router.ts  el router (modelo virtual router/auto)
agents/*.md                agentes para la extensión subagent (cada uno con su modelo)
prompts/*.md               /opus /kimi /barato /atascado
install.sh                 copia todo a ~/.pi/agent
tests/route-test.ts        prueba de las reglas del router (npx tsx tests/route-test.ts)
```

Fuentes de Pi (repo `earendil-works/pi`, rama main al 9-dic-2026): `docs/virtual-models.md`, `docs/extensions.md`, `docs/settings.md`, `docs/models-configuration.md`, `docs/providers.md`, `examples/extensions/jev-router.ts`, `examples/extensions/subagent/`.
