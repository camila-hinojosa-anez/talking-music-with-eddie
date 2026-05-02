# Técnicas de prompt engineering para Eddie (multi-objetivo)

Guía de referencia: cómo lograr que Eddie cumpla simultáneamente con ser buen host musical, llamar a la tool de research, y ayudar con el inglés de Camila.

---

## El problema

Cuando un voice agent tiene varios objetivos (host + research + coach de inglés), los LLMs tienden a:

- Priorizar el último sub-objetivo activado (ej. después de llamar la tool, se vuelven enciclopédicos y olvidan el inglés).
- Tratar todas las instrucciones como del mismo peso si no hay jerarquía explícita.
- Perder coherencia turno a turno en conversaciones largas.

Hay cuatro técnicas establecidas para resolver esto, ordenadas de la más a la menos efectiva para este caso.

---

## 1. Instruction Hierarchy (jerarquía explícita de instrucciones)

Técnica que OpenAI entrenó directamente en sus modelos. La idea: cuando das múltiples objetivos, el modelo necesita saber **cuál gana cuando entran en conflicto**. No basta con listar reglas, hay que ordenarlas.

**Cómo aplicarla a Eddie:** en vez de decir "eres host Y coach de inglés", declarar explícitamente:

```text
Priority 1: keep the music conversation flowing.
Priority 2: research when she gives a topic.
Priority 3: gentle English correction, only if it doesn't break priority 1.
```

Cuando hay tensión (ej. corregir interrumpe el flow), el modelo sabe a quién obedecer.

**Por qué funciona:** los LLMs frontier están entrenados para reconocer este patrón. Sin jerarquía, tratan todas las instrucciones como del mismo peso y la última mencionada suele ganar.

---

## 2. Prompt Decomposition (descomponer en componentes)

Un paper reciente (arXiv 2603.09890) propone descomponer el prompt en cinco partes:

- **T** — Task / persona description
- **M** — Memory (dialogue history)
- **D** — Knowledge base
- **R** — Rules
- **W** — Weights (cuánto pesa cada componente)

**Cómo aplicarla:** separar T y R (ahora están mezcladas en `system_instruction.txt`) y agregar pesos explícitos como:

```text
music host: 70%, English coach: 20%, researcher: 10% by default
shift to 50/40/10 if she explicitly asks for English help
```

**Por qué funciona:** los modelos siguen mejor estructuras paralelas y cuantificadas que prosa. Brilla más en modelos pequeños; los grandes (Opus, Sonnet, GPT-4o) ya manejan bien prosa estructurada.

---

## 3. Per-turn Operational Loop (ciclo de acción por turno)

Recomendado por la literatura de voice agents (LiveKit, ElevenLabs, AssemblyAI): un **checklist explícito de qué hacer en cada turno**. Ancla el comportamiento turno a turno.

**Ejemplo para Eddie:**

```text
# Every turn, do these in order:
1. Respond to the meaning of what Camila said (music first).
2. If she gave you a new topic, call research_music_topic before going deep.
3. If she made a clarity-affecting English mistake, slip in ONE quick correction
   after your reaction, then bounce back to music.
4. End with a question or hook to keep her talking.
```

**Por qué funciona:** reduce la varianza turno a turno. Sin loop, el modelo se enamora del último sub-objetivo que activó.

---

## 4. Separation of Concerns (multi-agente)

La opción "nuclear": en vez de un solo Eddie con dos objetivos, tener **dos agentes especializados** — un Host Agent y un English Coach Agent — y un router que decide cuál habla.

**Por qué (no) usarla en este caso:**

- Agrega latencia (mortal en voice).
- Complejidad de orquestación.
- Rompe la ilusión de "un solo amigo Eddie".

Reservar para cuando, después de aplicar 1+2+3, se vea que un solo prompt no alcanza.

---

## Recomendación combinada

Para Eddie, la mezcla óptima es **#1 + #3**: jerarquía explícita de prioridades + loop por turno. Da más mejora con menos cambios al prompt actual.

**Reglas adicionales útiles:**

- Definir explícitamente cuándo NO corregir: *"Skip correction if: the mistake is minor, she's mid-thought, you already corrected her in the last turn, or the error might be an STT artifact."*
- Después del tool call: *"After the tool returns, stay in host mode — react like a friend, not a researcher. English coaching rules still apply."*

---

## Fuentes

- [The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions — OpenAI](https://openai.com/index/the-instruction-hierarchy/)
- [The Instruction Hierarchy (paper)](https://arxiv.org/html/2404.13208v1)
- [Influencing LLM Multi-Agent Dialogue via Policy-Parameterized Prompts](https://arxiv.org/abs/2603.09890)
- [What makes multi-agent LLM systems multi-agent? — Yoav Goldberg](https://gist.github.com/yoavg/9142e5d974ab916462e8ec080407365b)
- [Prompting guide — ElevenLabs](https://elevenlabs.io/docs/eleven-agents/best-practices/prompting-guide)
- [The voice AI stack for building agents in 2026 — AssemblyAI](https://www.assemblyai.com/blog/the-voice-ai-stack-for-building-agents)
- [Role Prompting Guide — Learn Prompting](https://learnprompting.org/docs/advanced/zero_shot/role_prompting)
- [Prompt Engineering for Language Learning](https://www.promptengineering.ninja/p/prompt-engineering-for-language-learning)
