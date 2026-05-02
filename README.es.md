# Talking Music with Eddie

*[Read in English](README.md)*

Un agente de voz en tiempo real llamado **Eddie**, tu compañero de conversación sobre música y casual English-speaking buddy. Eddie es un nerd de la música de unos 40 años aprox (a.k.a un sabio) que vivió la era del grunge en Seattle. Tú le traes un tema, él busca datos genuinamente interesantes (mediante búsqueda web), y tienen una conversación tipo podcast en inglés. En el camino, te ayuda a mejorar tu inglés hablado sin volverse profesor en ningún momento.

Construido con:

- [Pipecat](https://docs.pipecat.ai/) para el pipeline de voz
- [Amazon Nova Sonic](https://docs.aws.amazon.com/nova/latest/userguide/speech-bidirection.html) (vía Bedrock) para voz a voz
- [Amazon Nova Micro](https://docs.aws.amazon.com/nova/) (vía Bedrock) para re-rankear los resultados de búsqueda
- [Exa](https://exa.ai) para búsqueda web semántica que encuentra contenido no obvio

## Cómo funciona

```
Le dices un tema a Eddie
        |
        v
Él dice algo tipo "hold on, let me pull a few things on that"
y llama a la tool research_music_topic
        |
        v
Exa busca en la web (filtrando Wikipedia y otras fuentes superficiales)
        |
        v
Nova Micro re-rankea los highlights y elige los 2-3 más interesantes
        |
        v
Eddie agarra el dato más jugoso, lo cuenta con su opinión, y te hace una pregunta
```

## Requisitos previos

- **Python 3.12**
- **Cuenta de AWS** con [Amazon Bedrock](https://aws.amazon.com/bedrock/) configurado (ver [Configuración de AWS](#configuración-de-aws))
- **Cuenta de Exa** (free tier cubre 1.000 búsquedas/mes, no pide tarjeta)
- Un navegador moderno (Chrome o Firefox)

## Configuración de AWS

Hay tres cosas que se deben configurar. Saltarse alguna hace que el bot falle a mitad de la conversación.

### 1. Habilitar Nova Sonic Y Nova Micro en Bedrock

El acceso a los modelos es opt-in por región.

1. Ve a la [Consola de AWS](https://console.aws.amazon.com/) y cambia a una [región soportada](#3-usar-una-región-soportada) (por ejemplo, `us-east-1`).
2. Abre **Amazon Bedrock**, luego **Model access** en la barra lateral izquierda.
3. Haz clic en **Modify model access**.
4. Habilita **Amazon Nova Sonic** (o Nova 2 Sonic) Y **Amazon Nova Micro**.
5. Confirma. La aprobación es generalmente instantánea.

### 2. Crear un usuario IAM con permisos de Bedrock

Asigna esta política al usuario (o rol):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithBidirectionalStream"
      ],
      "Resource": [
        "arn:aws:bedrock:*::foundation-model/amazon.nova-2-sonic-v1:0",
        "arn:aws:bedrock:*::foundation-model/amazon.nova-micro-v1:0"
      ]
    }
  ]
}
```

> **Importante:** `bedrock:InvokeModelWithBidirectionalStream` es la acción que habilita el streaming bidireccional de Nova Sonic. Sin ella, el agente conecta pero falla apenas comienzas a hablar.

Genera una access key (**IAM**, **Users**, tu usuario, **Security credentials**, **Create access key**, **CLI**) y copia los valores en tu `.env`.

### 3. Usar una región soportada

Ambos modelos deben estar disponibles en la misma región.

| Región | ID |
|---|---|
| US East (N. Virginia) | `us-east-1` |
| US West (Oregon) | `us-west-2` |
| Asia Pacific (Tokyo) | `ap-northeast-1` |

## Configuración de Exa

1. Regístrate en [exa.ai](https://exa.ai) (solo email, no pide tarjeta).
2. Ve a [dashboard.exa.ai/api-keys](https://dashboard.exa.ai/api-keys) y crea una key.
3. Pégala en tu `.env` como `EXA_API_KEY`.

El free tier incluye 1.000 búsquedas por mes, suficiente para uso personal de podcast.

## Inicio rápido

```bash
# 1. Clonar
git clone <repository-url>
cd talking-music-with-eddie

# 2. Crear y activar un entorno virtual
python -m venv .venv
source .venv/bin/activate    # Linux / macOS
# .venv\Scripts\activate     # Windows

# 3. Instalar
pip install -e ".[dev]"

# 4. Configurar credenciales
cp .env.example .env
# Edita .env y completa AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION, EXA_API_KEY

# 5. Ejecutar
python -m voice_agent.bot
```

Abre <http://localhost:7860/client> y comienza a hablar. Eddie te saluda y te pregunta sobre qué quieres conversar.

## Configuración

| Variable | Requerida | Default | Descripción |
|---|---|---|---|
| `AWS_ACCESS_KEY_ID` | Sí |  | Access key de AWS para Bedrock |
| `AWS_SECRET_ACCESS_KEY` | Sí |  | Secret key de AWS para Bedrock |
| `AWS_REGION` | Sí | `us-east-1` | Ver [Regiones soportadas](#3-usar-una-región-soportada) |
| `EXA_API_KEY` | Sí |  | API key de Exa para búsqueda web |
| `VOICE` | No | `matthew` | Una de: `matthew`, `tiffany`, `amy` |
| `SYSTEM_INSTRUCTION` | No | *(archivo o default interno)* | Sobreescribir el persona de Eddie |
| `LOG_LEVEL` | No | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |

El persona de Eddie vive en [`system_instruction.txt`](system_instruction.txt). Edita ese archivo para cambiar su personalidad, estilo de conversación o bandas favoritas.

## Estructura del proyecto

```
talking-music-with-eddie/
├── src/voice_agent/
│   ├── bot.py            # Punto de entrada que conecta todo
│   ├── config.py         # Carga y validación de variables de entorno
│   ├── services.py       # Factory del servicio Nova Sonic
│   ├── functions.py      # Tool research_music_topic (Exa + Nova Micro)
│   ├── pipeline.py       # Constructor del pipeline de Pipecat
│   └── transport.py      # Factory de transporte (WebRTC / Daily)
├── tests/                # Tests unitarios y de integración
├── system_instruction.txt
├── .env.example
├── pyproject.toml
└── README.md
```

## Cómo funciona la tool de research

Cuando le mencionas un tema, Eddie llama a `research_music_topic(topic)`. Internamente:

1. **Exa neural search** con un template de query que pide "ensayos no obvios, análisis de fans, entrevistas archivadas, anécdotas detrás de escena." Excluye Wikipedia, AllMusic, Rolling Stone y otras fuentes superficiales. Devuelve 6 resultados con extractos resaltados.
2. **Nova Micro re-rank** recibe los 6 highlights y elige los 2-3 más genuinamente interesantes, escritos como oraciones habladas concisas. El prompt le dice explícitamente que descarte cualquier cosa trivial o ampliamente conocida.
3. El resultado se devuelve a Nova Sonic, que lo hila en la conversación siguiendo el persona de Eddie.

El round-trip total tarda unos 3 segundos, por eso el prompt de Eddie le indica que diga "hold on, let me pull a few things on that" antes de invocar la tool.

## Estimación de costos

Para uso personal casual (algunas horas por mes):

| Servicio | Free tier | Costo estimado |
|---|---|---|
| Amazon Nova Sonic | Ninguno (los créditos AWS lo cubren si tienes) | ~$3-6 / hora de conversación |
| Amazon Nova Micro | Ninguno (los créditos AWS lo cubren si tienes) | Centavos por mes |
| Exa | 1.000 búsquedas / mes | $0 / mes |

Si tienes créditos promocionales de AWS que apliquen a Bedrock, la parte de AWS está cubierta hasta que se venzan.

## Desarrollo

```bash
# Ejecutar tests
pytest

# Modo verbose
pytest -v
```

## Licencia

MIT
