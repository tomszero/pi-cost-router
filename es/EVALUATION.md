# Evaluación del enrutamiento

Dos evaluaciones offline de cómo este router elige Muse, DeepSeek, Kimi u Opus. **La que manda es v2.** El empate de v1 entre reglas de palabras clave y Jev no se sostuvo en prompts nuevos.

Los archivos crudos están en [`eval/`](../eval/). El informe de referencia es [`eval/v2/results-v2.md`](../eval/v2/results-v2.md). Resumen en inglés: [../EVALUATION.md](../EVALUATION.md).

## Qué se comparó

La etiqueta significa "el modelo más barato que muy probablemente terminaría la tarea sin un reintento". `muse` y `deepseek` son el mismo nivel de capacidad (una elección lateral). `kimi` está arriba. `opus` está arriba de Kimi. La exactitud estricta tiene que coincidir con la etiqueta única. La laxa también acepta el conjunto `acceptable` del ítem.

| Conjunto | Prompts | Cómo se escribieron | Estrategias |
|---|---|---|---|
| v1 | 43 | Los escribió la misma persona que escribió las reglas de palabras clave y la rúbrica | Ajustadas a esos prompts y después congeladas |
| v2 | 100, apartados | Los redactó otro modelo a partir de especificaciones de ranura, después de congelar las estrategias. El solapamiento máximo de texto con v1 es 0.55 en una frase genérica | Copias byte a byte en `eval/v2/frozen/`, con hash antes de que existiera cualquier prompt de v2 |

Etiquetas de v2: las del autor, más un segundo etiquetador a ciegas (Kimi K3.1 Pro, solo la rúbrica y el ítem) en los 100, y Opus 5.5 en los 12 ítems donde importaba. El acuerdo exacto con Kimi fue 91/100 (kappa de Cohen 0.85). Los dos aplican la misma rúbrica, así que el acuerdo mide qué tan clara es la rúbrica, no si la política es la correcta.

## Resultado principal

v1, n=43, exactitud estricta. Reglas e Jev quedaron dentro del ruido del otro:

| Estrategia | Estricta |
|---|---|
| Reglas enviadas (solo skills y etiquetas), Jev apagado | 44% |
| Jev de 3 vías enviado, solo el primer mensaje | 63% |
| Reglas de palabras clave | 91% |
| Jev de 4 vías, skills/etiquetas pisan (b4) | 95% |

v2, n=100, etiquetas del autor, corrida 1 de Jev. Los intervalos de Wilson son de unos ±9 puntos.

| Estrategia | Estricta | Laxa | Sub-enrutados (laxo) | Opus innecesario (estricto) |
|---|---|---|---|---|
| Reglas enviadas, Jev apagado | 61% | 78% | 19 | 0 |
| Jev de 3 vías enviado, solo el primer mensaje | 66% | 80% | 13 | 7 |
| Reglas de palabras clave (el sistema del 91% en v1) | **60%** | 71% | 10 | 3 |
| Jev de 4 vías, skills/etiquetas pisan (b4) | **90%** | **97%** | 0 | 3 |
| Jev de 4 vías, solo el mensaje, sin tamaño de contexto (b3) | 91% | 97% | 2 | 4 |

En los 91 ítems en que los dos etiquetadores coincidieron, b4 quedó en 93% estricta / 99% laxa. Una prueba pareada de reglas contra b4 fue significativa (b4 acertó y las reglas fallaron en 33 ítems; al revés, en 3).

Las reglas de palabras clave bajaron de 91% en los prompts junto a los que se escribieron a 60% en prompts apartados. Palabras comunes (`secret`, `customer`, `password`, `spec`, `design`, `across`) disparaban la regla equivocada. El prompt congelado de 4 vías de Jev no.

Otros resultados que el router ahora sigue:

- Pasarle a Jev el tamaño del contexto no ayudó (solo el mensaje fue igual de preciso, y algunas preguntas de solo lectura en sesiones largas subieron de nivel cuando se incluía el tamaño).
- El prompt viejo de 3 vías (`routine` / `planning` / `hard`) mandaba tareas grandes y comunes a Opus.
- Hace falta que skills y etiquetas pisen a Jev: sin eso, `improve-codebase-architecture` iba a Kimi.
- Jev respondió 800 llamadas con 0 fallos y una latencia mediana de unos 150 ms.
- Clasificar los mensajes siguientes importaba (42 de 100). La evaluación le dio a Jev un resumen de una línea de la sesión en esos casos. Este repo clasifica solo el texto del mensaje. Un resumen es una mejora posible; no se ablacionó.

Ajustes posteriores de palabras clave, calibrados sobre estos mismos 100 ítems, llegaron a 77% estricta para las reglas y 91% para b4 más una regex de privacidad más estrecha. Esos números son optimistas. No son motivo para enviar una política de palabras clave.

## Qué hace el router con esto

Jev queda **apagado** salvo que `costRouter.jevClassifier.enabled` sea true o `PI_COST_ROUTER_JEV=1`.

Cuando está prendido, el código es la estrategia b4 con dos diferencias deliberadas respecto del scorer congelado, las dos pedidas en la recomendación de v2:

1. El clasificador ve solo el mensaje. Sin tamaño de contexto y sin resumen de sesión.
2. Una regla estrecha de privacidad fuerza el slug de pago de DeepSeek ante una clave en vivo pegada, la frase "real customer data" / "real user data", o un export de producción. No coincide con `STRIPE_WEBHOOK_SECRET`, `CustomerAccount` ni la palabra `password`. Las skills y etiquetas explícitas (`#kimi`, `#opus`, `/cheap`) siguen ganando.

Muse sigue siendo el default. Dos errores seguidos de herramientas siguen subiendo un ejecutor barato a Kimi, y cuatro lo suben a Opus. Si Jev falla o se vence el tiempo, el mensaje va a Muse y esa escalada sigue aplicando. El detalle está en la sección de selección de modelo de [README.md](README.md).

## Límites

- Las etiquetas son un juicio. El autor marcó 31 de 100 ítems de v2 como límite.
- Los prompts son sintéticos. Los ítems dignos de Opus nombran el problema con más claridad de la que tendría un mensaje real. Siete ítems Opus y siete DeepSeek son pocos para una afirmación por clase.
- Los criterios de 4 vías son la rúbrica vuelta a decir. Una ablación con criterios genéricos perdió unos 8 puntos estrictos, así que el texto del prompt es parte del comportamiento.
- Nadie midió si Muse, Kimi u Opus resolvían de verdad las tareas. La etiqueta es "un modelo barato alcanzaría", no una nota de calidad.
- Las cifras de costo de los informes crudos son estimaciones. Dejan afuera el costo de rehacer el trabajo después de un sub-enrutado, y por eso "siempre Muse" se ve barato.
- El resumen de una línea que v2 usó en los mensajes siguientes no es lo que manda la extensión.

## Volver a correrla

Los scripts leen `OPENROUTER_API_KEY` del entorno y no la escriben. No pongas la clave en un archivo de este repo.

v1, desde `eval/`:

```bash
export OPENROUTER_API_KEY=...
python3 run_jev.py run1
python3 run_jev.py run2
python3 score.py
```

v2, desde `eval/v2/` (el cliente y las estrategias congeladas siguen con hash; `verify_freeze.sh` los revisa):

```bash
export OPENROUTER_API_KEY=...
python3 frozen/run_jev.py run1
python3 score_v2.py
bash verify_freeze.sh
```

`score_v2.py` reescribe `results_frozen_format.md` desde el scorer congelado. El informe narrativo es `results-v2.md`.

Para puntuar tu propio tráfico, registra las clasificaciones con `PI_COST_ROUTER_LOG` (una línea JSON por llamada) y arma un `dataset.json` con la misma forma que `eval/v2/dataset.json`: `id`, `prompt`, `skill`, `position` (`first` o `follow-up`), `ctx_tokens`, `target`, `acceptable`, `est_requests`, `est_out_tokens`. Apunta una copia del scorer a ese archivo. Etiqueta antes de mirar la elección del router. Hace falta una muestra nueva antes de tomar como evidencia cualquier regla ajustada sobre v2.
