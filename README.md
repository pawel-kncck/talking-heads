# Talking Heads

Turn codebases into podcasts. Talking Heads generates two-host conversational podcast episodes from code repositories using AI.

Point it at a repo, describe what you want covered, and get a 5-10 minute MP3 automatically uploaded to your Google Drive.

## How It Works

```
Code Repository + Focus Prompt
        │
        ▼
   Repo Analysis (extract relevant code)
        │
        ▼
   Script Generation (Claude API → two-host conversation)
        │
        ▼
   Audio Synthesis (OpenAI TTS → two distinct voices)
        │
        ▼
   MP3 Upload (Google Drive)
```

## Usage

### CLI

```bash
# Generate a podcast about a specific feature
talking-heads --repo /path/to/repo --prompt "explain the authentication flow"

# From a GitHub URL
talking-heads --repo https://github.com/user/repo --prompt "how does the caching layer work"
```

### API

```bash
# Trigger generation
curl -X POST http://localhost:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{"repo": "/path/to/repo", "prompt": "explain the authentication flow"}'

# Check status
curl http://localhost:8000/api/status/{job_id}
```

## Setup

### Prerequisites

- Python 3.11+
- ffmpeg (`brew install ffmpeg` on macOS)
- API keys: Anthropic (Claude), OpenAI (TTS)
- Google Drive API credentials (OAuth2)

### Installation

```bash
pip install talking-heads
```

### Configuration

Create `~/.talking-heads/config.yaml`:

```yaml
tts:
  provider: openai
  openai_voice_a: onyx    # Host A
  openai_voice_b: nova    # Host B

google_drive:
  folder_id: "your-folder-id"

episode:
  target_duration: 7       # minutes

api_keys:
  anthropic: ${ANTHROPIC_API_KEY}
  openai: ${OPENAI_API_KEY}
```

Or set environment variables:

```bash
export ANTHROPIC_API_KEY=sk-...
export OPENAI_API_KEY=sk-...
```

## Tech Stack

- **Script generation:** Claude API (Anthropic)
- **Text-to-speech:** OpenAI TTS
- **Audio processing:** pydub + ffmpeg
- **CLI:** Click
- **API:** FastAPI
- **Upload:** Google Drive API v3

## Project Structure

```
talking-heads/
├── docs/
│   └── PRD.md              # Product requirements
├── src/
│   └── talking_heads/
│       ├── analyzer/       # Codebase analysis
│       ├── script/         # Script generation (Claude)
│       ├── tts/            # Text-to-speech synthesis
│       ├── upload/         # Google Drive upload
│       ├── api/            # FastAPI HTTP API
│       └── cli/            # CLI interface
├── config.example.yaml
└── README.md
```

## Roadmap

- [x] PRD and project setup
- [ ] Repo analyzer
- [ ] Script generator (Claude API)
- [ ] TTS engine (OpenAI)
- [ ] Audio merge pipeline
- [ ] Google Drive upload
- [ ] CLI interface
- [ ] HTTP API
- [ ] Additional podcast formats (single narrator, interview)
- [ ] More input types (PDFs, URLs, PR diffs)
- [ ] Web application
- [ ] Multi-language support

## License

MIT
