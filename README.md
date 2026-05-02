# Talking Music with Eddie

*[Leer en español](README.es.md)*

A real-time voice AI agent named **Eddie**, your music conversation partner and casual English-speaking buddy. Eddie is a mid-40s music nerd who lived through the Seattle grunge era. You bring a topic, he digs up genuinely interesting deep-cuts about it (via web research), and you have a podcast-style conversation in English. Along the way, he gently helps you sharpen your spoken English without ever turning into a teacher.

Built on:

- [Pipecat](https://docs.pipecat.ai/) for the voice pipeline
- [Amazon Nova Sonic](https://docs.aws.amazon.com/nova/latest/userguide/speech-bidirection.html) (via Bedrock) for speech-to-speech
- [Amazon Nova Micro](https://docs.aws.amazon.com/nova/) (via Bedrock) for re-ranking search results
- [Exa](https://exa.ai) for neural web search that surfaces non-obvious content

## How it works

```
You tell Eddie a topic
        |
        v
He says something like "hold on, let me pull a few things on that"
and calls the research_music_topic tool
        |
        v
Exa searches the web (filtering out Wikipedia and other surface-level sources)
        |
        v
Nova Micro re-ranks the highlights and picks the 2-3 most interesting
        |
        v
Eddie picks the juiciest one, shares it with his own take, and asks you a question
```

## Prerequisites

- **Python 3.12**
- **AWS account** with [Amazon Bedrock](https://aws.amazon.com/bedrock/) configured (see [AWS Setup](#aws-setup))
- **Exa account** (free tier covers 1,000 searches/month, no credit card required)
- A modern web browser (Chrome or Firefox)

## AWS Setup

Three things must be set up. Skipping any of them causes the bot to fail mid-conversation.

### 1. Enable Nova Sonic AND Nova Micro in Bedrock

Model access is opt-in per region.

1. Go to the [AWS Console](https://console.aws.amazon.com/) and switch to a [supported region](#3-use-a-supported-region) (for example, `us-east-1`).
2. Open **Amazon Bedrock**, then **Model access** in the left sidebar.
3. Click **Modify model access**.
4. Enable **Amazon Nova Sonic** (or Nova 2 Sonic) AND **Amazon Nova Micro**.
5. Submit. Approval is usually instant.

### 2. Create an IAM user with Bedrock permissions

Attach this policy to the user (or role):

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

> **Important:** `bedrock:InvokeModelWithBidirectionalStream` is the action that powers Nova Sonic's bidirectional streaming. Without it, the agent connects but fails as soon as you start speaking.

Generate an access key (**IAM**, **Users**, your user, **Security credentials**, **Create access key**, **CLI**) and copy the values into your `.env`.

### 3. Use a supported region

Both models must be available in the same region.

| Region | ID |
|---|---|
| US East (N. Virginia) | `us-east-1` |
| US West (Oregon) | `us-west-2` |
| Asia Pacific (Tokyo) | `ap-northeast-1` |

## Exa Setup

1. Sign up at [exa.ai](https://exa.ai) (email only, no credit card).
2. Go to [dashboard.exa.ai/api-keys](https://dashboard.exa.ai/api-keys) and create a key.
3. Paste it into your `.env` as `EXA_API_KEY`.

The free tier includes 1,000 searches per month, which is plenty for personal podcast use.

## Quick Start

```bash
# 1. Clone
git clone <repository-url>
cd talking-music-with-eddie

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate    # Linux / macOS
# .venv\Scripts\activate     # Windows

# 3. Install
pip install -e ".[dev]"

# 4. Configure credentials
cp .env.example .env
# Edit .env and fill in AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION, EXA_API_KEY

# 5. Run
python -m voice_agent.bot
```

Open <http://localhost:7860/client> and start talking. Eddie will greet you and ask what you want to dig into.

## Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `AWS_ACCESS_KEY_ID` | Yes |  | AWS access key for Bedrock |
| `AWS_SECRET_ACCESS_KEY` | Yes |  | AWS secret key for Bedrock |
| `AWS_REGION` | Yes | `us-east-1` | See [Supported Regions](#3-use-a-supported-region) |
| `EXA_API_KEY` | Yes |  | Exa API key for web research |
| `VOICE` | No | `matthew` | One of: `matthew`, `tiffany`, `amy` |
| `SYSTEM_INSTRUCTION` | No | *(file or built-in default)* | Override Eddie's persona |
| `LOG_LEVEL` | No | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |

Eddie's persona lives in [`system_instruction.txt`](system_instruction.txt). Edit that file to change his personality, conversation style, or favorite bands.

## Project Structure

```
talking-music-with-eddie/
├── src/voice_agent/
│   ├── bot.py            # Entry point that wires everything together
│   ├── config.py         # Env-var loading and validation
│   ├── services.py       # Nova Sonic service factory
│   ├── functions.py      # research_music_topic tool (Exa + Nova Micro)
│   ├── pipeline.py       # Pipecat pipeline builder
│   └── transport.py      # WebRTC / Daily transport factory
├── tests/                # Unit and integration tests
├── system_instruction.txt
├── .env.example
├── pyproject.toml
└── README.md
```

## How the research tool works

When you bring up a topic, Eddie calls `research_music_topic(topic)`. Internally:

1. **Exa neural search** with a query template that asks for "non-obvious essays, fan analyses, archived interviews, behind-the-scenes anecdotes." Excludes Wikipedia, AllMusic, Rolling Stone, and other surface-level sources. Returns 6 results with highlighted excerpts.
2. **Nova Micro re-rank** receives the 6 highlights and picks the 2-3 most genuinely interesting ones, written as concise spoken sentences. The prompt explicitly tells it to discard anything trivial or already widely known.
3. The result is returned to Nova Sonic, which then hilas it into the conversation following Eddie's persona.

The whole round-trip takes about 3 seconds, which is why Eddie's prompt instructs him to say "hold on, let me pull a few things on that" before invoking the tool.

## Cost estimate

For casual personal use (a few hours per month):

| Service | Free tier | Estimated cost |
|---|---|---|
| Amazon Nova Sonic | None (AWS credits cover it if you have them) | ~$3-6 / hour of conversation |
| Amazon Nova Micro | None (AWS credits cover it if you have them) | A few cents per month |
| Exa | 1,000 searches / month | $0 / month |

If you're using AWS promotional credits that apply to Bedrock, the AWS portion is covered until your credits expire.

## Development

```bash
# Run tests
pytest

# Verbose
pytest -v
```

## License

MIT
