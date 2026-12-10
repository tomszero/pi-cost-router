# Router de costos para Pi

**English:** [../README.md](../README.md)

Setup para gastar poco con el agente de código [Pi](https://pi.dev/) sobre [OpenRouter](https://openrouter.ai/). El trabajo de todos los días corre en Muse Ember 1.1. Las skills de planificación van a Kimi K3.1 Pro. Claude Opus 5.5 entra solo si lo pides, o cuando el agente se atasca. Está armado para las [skills AI Hero de Matt Pocock](https://github.com/mattpocock/skills) (MIT).

Revisado contra Pi **1.9.0** (`@earendil-works/pi-coding-agent`) y el catálogo de OpenRouter el **10 de diciembre de 2026**.

## Contenido

- [Inicio rápido](#inicio-rápido)
- [Dónde quedan los archivos](#dónde-quedan-los-archivos)
- [Extensiones](#extensiones)
- [Skills y qué modelo usa cada una](#skills-y-qué-modelo-usa-cada-una)
- [Cómo se elige el modelo](#cómo-se-elige-el-modelo)
- [Costos](#costos)
- [Personalizar](#personalizar)
- [Problemas frecuentes](#problemas-frecuentes)
- [Pruebas](#pruebas)
- [Archivos](#archivos)

## Inicio rápido

Si instalas Pi con npm necesitas Node.js **22.19 o más nuevo**. El instalador de shell puede instalar Node.

### 1. Instalar Pi

macOS o Linux:

```bash
curl -fsSL https://pi.dev/install.sh | sh
```

Es el instalador de la [guía rápida](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/quickstart.md) de Pi 1.9.0. Es interactivo (instalar, reinstalar o desinstalar). La verificación con npm de esta guía no lo fue:

```bash
node -v   # 22.19 o más nuevo
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.9.0
```

`npm view` reportó `1.9.0` como la versión publicada, y `pi --version` imprimió `1.9.0` después de esa instalación. Más adelante se actualiza con `pi update` (npm no fija las dependencias transitivas; el instalador de shell sí).

```bash
pi --version
```

### 2. Clave de OpenRouter y créditos

Crea una clave en [openrouter.ai/keys](https://openrouter.ai/keys). Déjala en el entorno. Pi lee `OPENROUTER_API_KEY` ([providers](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/providers.md)). `/login openrouter` también sirve, y guarda la clave en `~/.pi/agent/auth.json`. El `.gitignore` de este repo ignora `auth.json` y `.env`. No subas ninguno de los dos.

```bash
export OPENROUTER_API_KEY=...    # perfil del shell, no un archivo del repo
```

Los modelos de pago necesitan créditos. Pi 1.9.0 toma el `maxTokens` de cada modelo de chat de OpenRouter del campo de catálogo `top_provider.max_completion_tokens` (`pi-ai`, `providers/openrouter.js`). El 10 de diciembre de 2026 esos topes del catálogo eran 524.288 tokens para Muse Ember 1.1 (gratis), 943.718 para DeepSeek V4.1 Flash 1017, 693.000 para Kimi K3.1 Pro y 128.000 para Opus 5.5. OpenRouter comprueba que tu saldo alcance para pagar esa salida antes de ejecutar la llamada. Con saldo 0, o casi vacío, responde **402** incluso para una respuesta corta. Una prueba en vivo de este router el 9 y 10 de diciembre de 2026 vio `402 … can only afford N tokens`. Dos salidas:

- Carga créditos: [openrouter.ai/settings/credits](https://openrouter.ai/settings/credits). Saldo: `GET https://openrouter.ai/api/v1/credits` ([docs](https://openrouter.ai/docs/api/api-reference/credits/get-remaining-credits.md)).
- Tapa la salida en `models.json` con `maxTokens` en ese modelo (un [model override](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/models-configuration.md) documentado). Ejemplo: `"moonshotai/kimi-k3.1-pro": { "maxTokens": 16384, "compat": { … } }`.

Ponle también un tope de gasto a la clave. Las claves de OpenRouter aceptan `limit` y `limit_reset` en `daily`, `weekly` o `monthly` ([management API keys](https://openrouter.ai/docs/guides/overview/auth/management-api-keys)). Una management key no puede llamar a la API de inferencia. Al llegar al tope, OpenRouter frena esa clave.

Muse Ember 1.1 gratis cuesta $0 y tiene límite de tasa. Este repo no le pone `data_collection: "deny"`. Lee la página del modelo antes de mandar datos que no puedes compartir: [openrouter.ai/meta/muse-ember-1.1:free](https://openrouter.ai/meta/muse-ember-1.1:free).

### 3. Instalar este setup

Los prompts en español (`/barato`, `/atascado`) salen de este directorio:

```bash
git clone https://github.com/tomszero/pi-cost-router.git
cd pi-cost-router
bash es/install.sh
```

`es/install.sh` es ejecutable y resuelve sus archivos desde su propio directorio. También puedes hacer `cd es && bash install.sh`. Copia a `~/.pi/agent` (cámbialo con `PI_CODING_AGENT_DIR`):

| Qué copia | Destino |
|---|---|
| `es/extensions/cost-router.ts` | `~/.pi/agent/extensions/cost-router.ts` |
| El ejemplo subagent de Pi, `index.ts` y `agents.ts`, desde GitHub `main` | `~/.pi/agent/extensions/subagent/` |
| `es/agents/*.md` | `~/.pi/agent/agents/` |
| `es/prompts/*.md` | `~/.pi/agent/prompts/` |
| `es/settings.json`, `es/models.json` | `~/.pi/agent/` **solo si ese archivo no existe** |

Si `settings.json` o `models.json` ya existen, el script avisa y no los toca. Mezcla a mano `defaultProvider`, `defaultModel`, `enabledModels`, `modelThinkingLevels`, `notices` y `costRouter` desde el `settings.json` de este repo, y los overrides `openRouterRouting` de `models.json`.

`bash install.sh` en la raíz instala los prompts en inglés (`/cheap`, `/stuck`). Los dos scripts escriben en el mismo directorio del agente; la segunda corrida reemplaza la extensión, los agentes y los prompts.

### 4. Instalar las skills de AI Hero

Pi descubre skills en `~/.agents/skills/` y en `~/.pi/agent/skills/` ([skills](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/skills.md)). El id de agente `pi` del CLI `skills` instala en `~/.agents/skills/` (global) o `.agents/skills/` (proyecto). Listar el repo con `--agent pi` funcionó el 10 de diciembre de 2026; ese chequeo no ejecutó la instalación contra un directorio home.

```bash
npx skills add mattpocock/skills --skill '*' --agent pi --global --yes
```

Después, una vez por repo, dentro de Pi:

```text
/skill:setup-matt-pocock-skills
```

Esa skill deja el issue tracker, las etiquetas de triage y el layout de docs de dominio que esperan las otras skills de ingeniería.

### 5. Primera corrida

```bash
cd /ruta/de/tu/proyecto
pi
```

`settings.json` pone `defaultProvider` en `router` y `defaultModel` en `auto`, así que una sesión nueva arranca en el modelo virtual **router/auto**. El pie muestra el modelo activo. En Pi:

```text
/router
```

imprime los slugs, los umbrales de error y si el clasificador Jev está prendido (viene **apagado**).

Prueba primero una tarea barata (`corrige el typo del README`). Planificar (`/skill:to-spec`) debe pasar a Kimi. Deja Opus para `/opus` o `#opus`.

## Dónde quedan los archivos

El directorio del agente de Pi es `~/.pi/agent` por defecto. `PI_CODING_AGENT_DIR` lo mueve ([configuration](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/configuration.md)).

| Ruta | Qué deja este setup |
|---|---|
| `~/.pi/agent/extensions/cost-router.ts` | El modelo virtual `router/auto` |
| `~/.pi/agent/extensions/subagent/` | Ejemplo oficial de subagentes (Pi no trae subagentes de serie) |
| `~/.pi/agent/agents/*.md` | Definiciones de subagentes, cada una con su `model:` |
| `~/.pi/agent/prompts/*.md` | `/opus`, `/kimi`, `/barato`, `/atascado` |
| `~/.pi/agent/settings.json` | Modelo por defecto, lista de ciclado, avisos de caché, interruptor de Jev |
| `~/.pi/agent/models.json` | Privacidad y tope de precio de OpenRouter |
| `~/.agents/skills/` | Skills de AI Hero, después del install de arriba |
| `~/.pi/agent/auth.json` | Solo si usaste `/login`. Mejor la variable de entorno |

Si editas un archivo bajo `~/.pi/agent` con Pi abierto, corre `/reload`.

`Ctrl+P` cicla `enabledModels` ([models](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/models.md)). `Shift+Tab` cicla el nivel de pensamiento. `/model` abre el selector.

## Extensiones

Pi carga extensiones desde `~/.pi/agent/extensions/` ([extensions](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/extensions.md)). Un `.ts` suelto puede vivir en ese directorio. Una extensión de varios archivos va en un subdirectorio con `index.ts`.

Estas cinco existen en Pi **v1.9.0**, `packages/coding-agent/examples/extensions/`. Esas rutas respondieron HTTP 200 en ese tag el 10 de diciembre de 2026. Son ejemplos que copias, no paquetes de npm.

### subagent (hace falta)

`es/install.sh` ya baja `index.ts` y `agents.ts` de la rama `main` y copia los `agents/` de este directorio. Cada agente corre en su propio proceso `pi`. Los agentes de muestra del ejemplo no se instalan.

| Agente | Modelo en `agents/*.md` | Para qué |
|---|---|---|
| `explorer` | Muse Ember 1.1, low | Exploración de solo lectura, notas fuera del repo |
| `implementer` | Muse Ember 1.1, low | Un ticket normal |
| `implementer-strong` | Kimi K3.1 Pro, high | Ticket difícil, o uno que ya falló |
| `merger` | DeepSeek V4.1 Flash 1017, low | Merge a la rama de integración |
| `planner` | Kimi K3.1 Pro, high | Plan de solo lectura |
| `reviewer` | Kimi K3.1 Pro, high | Revisión normal |
| `reviewer-opus` | Opus 5.5, high | Diff grande, seguridad, arquitectura, o un bug que sobrevivió varios intentos |

El modelo padre elige agente por su `description`. Para forzar uno, dilo: "usa reviewer-opus". Las skills `implement-spec` y `code-review` de AI Hero hablan de un "implementer subagent" y de un "Skill tool". Los nombres no coinciden exacto con las herramientas de Pi, así que prueba esas dos skills primero en un repo de juguete.

### Opcionales, cópialas tú

`RAW` es Pi v1.9.0. Cambia el tag si mueves Pi.

```bash
RAW=https://raw.githubusercontent.com/earendil-works/pi/v1.9.0/packages/coding-agent/examples/extensions
DEST="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}/extensions"
mkdir -p "$DEST" "$DEST/plan-mode"

# /handoff <objetivo> — resume la sesión en un borrador para un hilo nuevo
curl -fsSL "$RAW/handoff.ts" -o "$DEST/handoff.ts"

# Pide confirmación antes de rm -rf, sudo o chmod/chown 777. En modo no interactivo los bloquea.
curl -fsSL "$RAW/permission-gate.ts" -o "$DEST/permission-gate.ts"

# Checkpoint con git stash en cada turno; /fork puede restaurar ese árbol. Hace falta un repo git.
curl -fsSL "$RAW/git-checkpoint.ts" -o "$DEST/git-checkpoint.ts"

# /plan o --plan o Ctrl+Alt+P — modo de solo lectura, y después ejecuta el plan numerado
curl -fsSL "$RAW/plan-mode/index.ts" -o "$DEST/plan-mode/index.ts"
curl -fsSL "$RAW/plan-mode/utils.ts" -o "$DEST/plan-mode/utils.ts"
```

`examples/extensions/jev-router.ts` de Pi es otro router (OpenAI Codex más la API propia de TypeSafe). Este setup no lo usa. El clasificador opcional de aquí llama a `typesafe/jev-1.14` **por OpenRouter**.

Hay más ejemplos en ese directorio. Para esta guía solo se leyeron los de arriba.

## Skills y qué modelo usa cada una

El frontmatter de una skill no puede fijar `model:`. Pi expande `/skill:nombre` a un mensaje que empieza con `<skill name="nombre" …>`, y esta extensión lee ese nombre. Las descripciones de abajo son el campo `description` de [mattpocock/skills](https://github.com/mattpocock/skills) `main` el 10 de diciembre de 2026. La licencia de esas skills es MIT.

Se invocan con `/skill:nombre` y los argumentos que lleve. Las que ese repo marca como user-invoked traen `disable-model-invocation: true`: las escribes tú.

### Skills de planificación → Kimi K3.1 Pro

Esos nombres son `PLAN_SKILLS` en `extensions/cost-router.ts`.

| Skill | Qué hace |
|---|---|
| `grill-with-docs` | Entrevista que además escribe ADRs y `GLOSSARY.md` |
| `grill-me` | Entrevista un plan hasta resolver cada rama |
| `grilling` | La misma idea, y el modelo puede alcanzarla si dices "grill" |
| `to-spec` | Vuelve la conversación una spec en el issue tracker. Sin entrevista |
| `to-tickets` | Parte un plan o una spec en tickets tracer-bullet con aristas de bloqueo |
| `wayfinder` | Mapa de un trabajo que no cabe en una sesión, como tickets de decisión |
| `domain-modeling` | Afila terminología, `GLOSSARY.md` y ADRs |
| `codebase-design` | Vocabulario de módulos profundos: interfaces, costuras, testabilidad |

### Directo a Opus 5.5

| Skill | Qué hace |
|---|---|
| `improve-codebase-architecture` | Reporte HTML de oportunidades de profundizar, y después un grill de la que elijas |

Vacía `ESCALATE_SKILLS` en `cost-router.ts` si arquitectura no debe subir a Opus sola.

### Cualquier otra skill → Muse

Un nombre de skill que no está en esos dos conjuntos es una elección explícita del ejecutor barato, así que el clasificador Jev no la pisa. Entran:

| Skill | Qué hace |
|---|---|
| `implement` | Construye una spec o tickets, con `/tdd` en las costuras acordadas y `/code-review` antes del commit |
| `implement-spec` | La spec entera en una rama de integración, subagentes implementer en los tickets listos, y después `/code-review` |
| `tdd` | Red-green-refactor |
| `code-review` | Revisión de estándares y de spec, en subagentes en paralelo |
| `diagnosing-bugs` | Lazo de diagnóstico para bugs y regresiones de rendimiento |
| `research` | Notas de fuentes primarias en un Markdown |
| `triage` | Mueve issues por roles de triage |
| `prototype` | Prototipo desechable para una pregunta de diseño |
| `pr` | Escribe el cuerpo de un PR |
| `retro` | Retrospectiva del entorno del agente |
| `wizard` | Wizard bash interactivo para pasos que solo puede hacer una persona |
| `ask-matt` | Qué skill encaja en esta situación |
| `setup-matt-pocock-skills` | Una vez por repo: tracker, etiquetas, layout de docs |
| `handoff` | Documento de handoff para otro agente (la skill, no la extensión) |
| `teach` | Enseña un concepto en este directorio |
| `to-questionnaire` | Cuestionario Markdown para quien puede responder |
| `wait-what` | Vuelve a explicar el último mensaje en lenguaje llano |
| `writing-for-agents` | Skills, `AGENTS.md` y docs que un agente va a leer |

El repo también tiene skills en `in-progress/` y `misc/`. Invocarlas también se queda en Muse hasta que agregues el nombre a un conjunto en `cost-router.ts`.

Pon la etiqueta al final cuando quieras pisar una skill: `/skill:code-review main #opus` va a Opus, porque `#opus` se mira primero. `/skill:to-spec #cheap` sigue yendo a Kimi, porque una skill de planificación se mira antes que `#cheap`.

## Cómo se elige el modelo

`extensions/cost-router.ts` registra el modelo virtual `router/auto` ([virtual models](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/virtual-models.md)). Lo eliges una vez. Cada solicitud se enruta a un modelo real de OpenRouter. El router se queda en ese modelo el resto del turno, porque cambiar a mitad de turno pierde el caché de prompt una vez.

```text
mensaje nuevo del usuario
  ├─ #opus, o la skill improve-codebase-architecture     → Opus
  ├─ #kimi o #plan, o una skill de planificación         → Kimi
  ├─ #exec o #cheap, o cualquier otra skill              → Muse
  └─ sin skill y sin etiqueta
        ├─ Jev apagado (el default), o no es el primer mensaje → Muse
        └─ Jev prendido, primer mensaje de la sesión
              ├─ P(hard) ≥ 0.7        → Opus   (o Kimi si hardTarget es "kimi")
              ├─ P(planning) o P(hard) ≥ 0.5 → Kimi
              └─ si no, o si Jev falla o se vence → Muse

más adelante en el turno
  ├─ compactación o resumen (reason direct)             → Muse
  ├─ reintento, Muse sobrecargado o con rate limit      → DeepSeek
  ├─ reintento, DeepSeek sobrecargado o con rate limit  → Muse
  ├─ 2 errores seguidos de herramientas, en Muse o DeepSeek → Kimi
  └─ 4 errores seguidos de herramientas, si todavía no estás en Opus → Opus
```

Un error de herramienta es un resultado con `isError`. En Pi 1.9.0, `bash` lo marca cuando el exit code no es 0. Un resultado exitoso posterior reinicia la cuenta. El siguiente mensaje tuyo empieza la cuenta de cero y, si ninguna regla dice otra cosa, vuelve a Muse.

### Etiquetas y comandos

La etiqueta tiene que ser una palabra sola (`#opus` al inicio o después de un espacio). La comparación no distingue mayúsculas.

| Escribes | Expansión | Modelo |
|---|---|---|
| `/barato <tarea>` | `<tarea> #exec` | Muse |
| `/kimi <tarea>` | `<tarea> #kimi` | Kimi |
| `/opus <tarea>` | `<tarea> #opus` | Opus |
| `/atascado [qué se intentó]` | Un prompt de "encuentra la causa raíz" que termina en `#opus` | Opus |
| `#plan` en el mensaje | igual que `#kimi` | Kimi |

`/barato` y `/atascado` son los nombres de esta copia en español. La instalación en inglés usa `/cheap` y `/stuck` para las mismas etiquetas.

### Nivel de pensamiento

`/thinking` (o `Shift+Tab`) fija el nivel virtual. El default de `settings.json` es `medium`. El nivel físico depende del rol:

| `/thinking` | Muse o DeepSeek | Kimi | Opus |
|---|---|---|---|
| `low` | minimal | medium | medium |
| `medium` | low | high | high |
| `high` | medium | high | xhigh |

Cualquier otro nivel virtual se trata como `medium`. `modelThinkingLevels` en `settings.json` es el nivel de arranque cuando eliges ese modelo directo, no a través del router.

### Reintento

Con `reason === "retry"`, un error transitorio se queda en el mismo rol, salvo que los dos ejecutores se intercambian. Transitorio quiere decir que el texto del error coincide con `overload`, `rate limit`, `429`, `503`, `529`, `unavailable` o `capacity`. Un reintento que no es transitorio se queda en el modelo que falló.

Si Muse no está en el catálogo, el ejecutor cae a DeepSeek en lugar de lanzar. Cualquier otro slug ausente lanza `cost-router: openrouter/<id> no está en el catálogo`.

### Clasificador Jev opcional

Apagado por defecto (`costRouter.jevClassifier.enabled` es `false` en `settings.json`).

Cuando está prendido, clasifica **solo el primer mensaje de usuario de una sesión**, y solo si no hubo skill ni etiqueta. El clasificador es el modelo de OpenRouter `typesafe/jev-1.14` (modelo de decisión: $0,042 por millón de tokens de entrada, $0 de salida, en el catálogo del 10 de diciembre de 2026). No está en la lista normal de modelos de chat; Pi lo carga como clasificador. Esta llamada usa `OPENROUTER_API_KEY`. El proveedor TypeSafe aparte de Pi usa `TYPESAFE_API_KEY`; esta extensión no.

Jev elige `routine`, `planning` o `hard` con probabilidades. Defaults del código:

| Ajuste | Default | Efecto |
|---|---|---|
| `enabled` | `false` | |
| `model` | `typesafe/jev-1.14` | Slug del clasificador en OpenRouter |
| `timeoutMs` | `4000` | Después se usan las reglas planas (Muse si el mensaje no tiene etiqueta) |
| `hardThreshold` | `0.7` | P(hard) a partir de aquí va a `hardTarget` |
| `planThreshold` | `0.5` | P(planning) o P(hard) a partir de aquí, y por debajo del umbral hard, va a Kimi |
| `hardTarget` | `"opus"` | Pon `"kimi"` si un clasificador no debe gastar dinero de Opus |

Para prenderlo:

```json
"costRouter": { "jevClassifier": { "enabled": true } }
```

o, para un solo shell, `PI_COST_ROUTER_JEV=1`. `PI_COST_ROUTER_JEV=0` lo apaga aunque settings lo tenga prendido. Cualquier otro valor se ignora.

```bash
export PI_COST_ROUTER_LOG="$HOME/cost-router.jsonl"
```

agrega una línea JSON por clasificación (marca de tiempo, probabilidades, rol elegido, latencia, costo, o el error). El timer es `setTimeout` más `AbortController`. No se usa `AbortSignal.timeout`, porque su timer está unref y un proceso corto puede salir antes de que el timeout gane la carrera.

`/router` muestra `ON` u `off`.

## Costos

Precios de catálogo de OpenRouter `GET /api/v1/models` el **10 de diciembre de 2026** (Jev del mismo API con `output_modalities=all`, porque los modelos de decisión no salen en la lista normal). El API reporta USD **por token**. La tabla está en USD **por millón de tokens** (precio de catálogo × 1.000.000). El proveedor que atiende la solicitud puede cobrar otra tarifa. Aquí no se estiman totales por sesión.

| Rol | Slug | Entrada | Salida | Lectura de caché |
|---|---|---|---|---|
| Ejecutar | `meta/muse-ember-1.1:free` | 0 | 0 | no figura |
| Respaldo | `deepseek/deepseek-v4.1-flash-1017` | 0,045 | 0,25 | 0,0025 |
| Planificar | `moonshotai/kimi-k3.1-pro` | 0,253 | 8,10 | 0,18 |
| Escalar | `anthropic/claude-opus-5.5` | 4 | 20 | 0,20 (escritura de caché 5) |
| Clasificador, apagado si no lo prendes | `typesafe/jev-1.14` | 0,042 | 0 | no figura |

En estos números de catálogo, la entrada de Opus es unas 16 veces la de Kimi y la salida unas 2,5 veces. Muse a $0 es el default por eso.

`models.json` configura el routing de OpenRouter en los tres modelos de chat de pago. `data_collection: "deny"` deja fuera a los proveedores que guardan datos o entrenan con ellos (el texto del schema de modelos de Pi). `max_price` es USD por millón de tokens: Kimi tiene tope 3 de entrada / 12 de salida, DeepSeek 0,35 / 1,3. Opus no tiene tope de precio. Muse Ember 1.0 de pago (`meta/muse-ember`) estaba a 0,10 / 0,50 por millón en la misma lectura del catálogo, por si más adelante apuntas `execPrimary` ahí.

Cómo gastar poco, que ya es como está armado este repo:

- Deja Jev apagado hasta que quieras clasificación del primer mensaje.
- Usa `/opus` y `reviewer-opus` a propósito. Un mensaje normal se queda en Muse.
- El router no cambia de modelo dentro de un turno salvo para escalar o para cambiar de ejecutor en un reintento por rate limit, así el caché de prompt aguanta. `notices.cacheMisses` y `notices.compactionCosts` están prendidos en `settings.json` (los defaults de Pi están apagados). `/session` muestra el archivo de la sesión, el uso de tokens, el costo y la próxima decisión de cache warming.
- Tapa la clave (`limit` / `limit_reset`) y, si te sale un 402, tapa `maxTokens`.
- No pongas el `sort` de OpenRouter en `"price"` si no aceptas que un cambio de proveedor tire el caché. La ruta por defecto pondera precio, velocidad y fiabilidad.

## Personalizar

Las reglas están al inicio de `es/extensions/cost-router.ts` (el mismo código que la copia en inglés, con comentarios en español):

| Constante | Rol |
|---|---|
| `MODELS.plan` | Slug de Kimi |
| `MODELS.execPrimary` | Slug de Muse. Si ese id no está, se usa DeepSeek |
| `MODELS.execSecondary` | Slug de DeepSeek |
| `MODELS.escalate` | Slug de Opus |
| `PLAN_SKILLS` | Nombres de skill que van a Kimi |
| `ESCALATE_SKILLS` | Nombres de skill que van a Opus. `new Set()` lo apaga |
| `KIMI_AFTER_ERRORS` | Default `2` |
| `STUCK_AFTER_ERRORS` | Default `4` |
| `LEVELS` | Nivel de pensamiento por rol |
| `JEV_DEFAULTS` | Defaults del clasificador. Settings y `PI_COST_ROUTER_JEV` los pisan |

Edita el archivo en el clon y vuelve a copiarlo:

```bash
bash es/install.sh
```

Eso refresca `cost-router.ts`, `agents/` y `prompts/`. Sigue sin pisar un `settings.json` o `models.json` que ya exista. Después, `/reload` en Pi.

Para cambiar solo el clasificador, edita `costRouter.jevClassifier` en `~/.pi/agent/settings.json` y haz `/reload`. Sin tocar código.

El modelo fijo de cada agente es la línea `model:` de su `agents/*.md`. Aplica cuando la extensión subagent lanza ese agente. Es aparte de `router/auto`.

## Problemas frecuentes

**402, can only afford N tokens.** Los créditos de la clave no cubren la salida máxima que pidió Pi. Carga créditos o pon `maxTokens` en ese modelo dentro de `models.json`. Mira [Clave de OpenRouter y créditos](#2-clave-de-openrouter-y-créditos).

**429 o "rate limit" en Muse gratis.** El router trata ese reintento como transitorio y llama a DeepSeek en esa solicitud. Si pasa todo el tiempo, pon `MODELS.execPrimary` en `deepseek/deepseek-v4.1-flash-1017` o en el Muse de pago `meta/muse-ember`, y vuelve a instalar el archivo de la extensión.

**Política de datos del modelo gratis.** `data_collection: "deny"` está en Kimi, DeepSeek y Opus. Muse gratis queda fuera de ese override. Revisa la página del modelo antes de mandar código de clientes.

**404, no endpoints.** Un filtro `data_collection: "deny"` o `max_price` puede dejar un modelo sin proveedor elegible. Quita ese campo del override de ese modelo.

**`cost-router: openrouter/… no está en el catálogo`.** Falta `OPENROUTER_API_KEY`, o el slug cambió. `pi update --models` refresca el catálogo de Pi. Corrige el slug en `MODELS` si OpenRouter lo renombró.

**¿Qué modelo respondió?** El pie muestra el modelo activo. `/router` muestra los slugs configurados, no la última decisión. `/session` muestra tokens y costo de la sesión. Los mensajes del asistente en el archivo de sesión guardan `provider` y `model`. Las decisiones de Jev son las líneas JSON de `PI_COST_ROUTER_LOG`, y solo si esa variable está definida.

**Jev nunca corre.** Está apagado salvo que `enabled` sea true o `PI_COST_ROUTER_JEV=1`. También se salta cualquier mensaje con skill o `#etiqueta`, cualquier mensaje después del primero, y una sesión reanudada que ya tiene estado del router. Timeout, excepción o un clasificador que no está en el catálogo caen a Muse si el mensaje no tiene etiqueta. `/router` tiene que decir `ON`.

**`settings.json` no se actualizó.** `install.sh` no reemplaza uno que ya existe. Mezcla el bloque `costRouter` a mano.

**No aparecen los subagentes.** Tienen que estar `~/.pi/agent/extensions/subagent/index.ts` y `agents.ts`, y los agentes en `~/.pi/agent/agents/`. Los `.pi/agents/` del proyecto están apagados si no los habilitas; mira el README del ejemplo en el repo de Pi. La extensión, por defecto, solo carga agentes de usuario.

**La skill no hizo nada.** Corre `/skill:nombre`, no el nombre pelado. `/reload` después de instalar skills. `enableSkillCommands` solo afecta el menú; un `/skill:nombre` escrito igual corre.

## Pruebas

Sin red y sin clave:

```bash
npx tsx tests/route-test.ts
npx tsx es/tests/route-test.ts
```

Las dos tienen que imprimir `ALL PASSED`. Cubren reglas de skills y etiquetas, escalada por errores, el respaldo de Muse en un 429, y Jev prendido/apagado, umbrales, timeout y la variable de entorno. `route()` es async. Córralas desde la raíz del repo.

## Archivos

```text
extensions/cost-router.ts   router/auto
settings.json               defaults, con Jev apagado
models.json                 privacidad y precio máximo de OpenRouter
agents/*.md                 modelos de los subagentes
prompts/*.md                /opus /kimi /cheap /stuck   (en es/: /barato /atascado)
install.sh                  copia a ~/.pi/agent
tests/route-test.ts         pruebas de las reglas
es/                         la misma copia, en español
```

La documentación de Pi usada para los comandos de arriba es el árbol v1.9.0: [quickstart](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/quickstart.md), [configuration](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/configuration.md), [extensions](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/extensions.md), [skills](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/skills.md), [models](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/models.md), [providers](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/providers.md).
