# Talking Heads — Product Requirements Document

## Overview

Talking Heads is a tool that generates two-host conversational podcasts from code repositories using AI. Users point it at a codebase, describe the feature or area they want covered, and Talking Heads produces a 5-10 minute MP3 episode with two AI hosts discussing the topic — then uploads it to a pre-configured Google Drive destination.

## Problem Statement

Understanding codebases is time-consuming. Reading through source code, architecture docs, and PRs demands focused screen time. Developers, tech leads, and stakeholders need a way to absorb codebase knowledge passively — during commutes, workouts, or downtime — without sitting at a screen.

## Target Users

- Developers onboarding onto new codebases
- Tech leads reviewing features across multiple repos
- Stakeholders who want to understand technical implementations without reading code
- Anyone who prefers audio learning over reading

## Core Requirements

### Input

| Input | Description | Priority |
|-------|-------------|----------|
| Code repository | Local path to a git repository | P0 |
| Focus prompt | Natural language description of the feature/area to cover (e.g., "explain the authentication flow") | P0 |
| Web URLs / articles | Fetch and analyze web content | P1 (future) |
| PDF / Markdown docs | Parse and analyze documents | P1 (future) |
| PR number / diff | Generate episode about specific changes | P1 (future) |

### Output

| Output | Description | Priority |
|--------|-------------|----------|
| MP3 audio file | 5-10 minute two-host conversational podcast | P0 |
| Google Drive upload | Auto-upload to pre-configured destination folder | P0 |
| Episode metadata | Title, description, show notes | P1 (future) |

### Architecture

The system must be **API-first** — the core logic is exposed as a callable API so that other applications can trigger podcast generation programmatically. The CLI is a thin wrapper around this API.

```
┌─────────┐     ┌─────────────┐     ┌──────────────────┐     ┌─────────┐     ┌──────────────┐
│  CLI /  │────>│ Talking Heads │────>│ Script Generator │────>│   TTS   │────>│ Google Drive │
│  API    │     │   Core API   │     │  (Claude API)   │     │ Engine  │     │   Uploader   │
└─────────┘     └──────────────┘     └─────────────────┘     └─────────┘     └──────────────┘
                       │
                       v
                ┌─────────────┐
                │  Repo       │
                │  Analyzer   │
                └─────────────┘
```

### Components

#### 1. Repo Analyzer
- Clones or reads a local git repository
- Builds a structural map of the codebase (file tree, key files, dependencies)
- Extracts relevant code snippets based on the user's focus prompt
- Filters and ranks files/functions by relevance to the requested topic

#### 2. Script Generator (Claude API)
- Takes the analyzed code context + user's focus prompt
- Generates a natural two-host conversational script
- Host A: The "explainer" — knowledgeable, walks through the topic
- Host B: The "curious one" — asks clarifying questions, makes analogies, reacts
- Script targets 5-10 minutes of speaking time (~1000-1500 words)
- Includes natural conversational elements: reactions, transitions, summaries

#### 3. TTS Engine
- Converts the generated script into audio
- Uses two distinct voices (one per host)
- Primary option: **OpenAI TTS** (good quality-to-price ratio, ~$15/1M chars)
- Fallback option: **Google Cloud TTS** (generous free tier)
- Merges individual voice segments into a single MP3 file

#### 4. Google Drive Uploader
- Authenticates via OAuth2 or service account
- Uploads the final MP3 to a pre-configured folder
- Destination folder is set once in configuration

#### 5. CLI Interface
- Simple command-line interface wrapping the core API

```bash
# Basic usage
talking-heads --repo /path/to/repo --prompt "explain the authentication flow"

# With repo URL
talking-heads --repo https://github.com/user/repo --prompt "how does the caching layer work"
```

#### 6. HTTP API
- RESTful API for programmatic access from other applications
- Endpoints for triggering generation, checking status, and retrieving results

```
POST /api/generate
  body: { repo: string, prompt: string }
  response: { job_id: string }

GET /api/status/:job_id
  response: { status: "processing" | "done" | "error", url?: string }
```

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.11+ |
| Script generation | Claude API (Anthropic SDK) |
| Text-to-speech | OpenAI TTS API |
| Audio processing | pydub / ffmpeg |
| Google Drive | Google Drive API v3 (OAuth2) |
| CLI framework | Click |
| API framework | FastAPI |
| Configuration | YAML config file |

## Configuration

```yaml
# ~/.talking-heads/config.yaml
tts:
  provider: openai        # openai | google
  openai_voice_a: onyx    # host A voice
  openai_voice_b: nova    # host B voice

google_drive:
  folder_id: "1a2b3c..."  # destination folder ID

episode:
  target_duration: 7       # minutes (5-10 range)
  language: en

api_keys:
  anthropic: ${ANTHROPIC_API_KEY}
  openai: ${OPENAI_API_KEY}
```

## Pipeline Flow

1. **Input** — User provides repo path + focus prompt via CLI or API
2. **Analyze** — Repo Analyzer scans the codebase, extracts relevant context
3. **Generate script** — Claude API produces a two-host conversation script
4. **Synthesize audio** — TTS engine converts each host's lines to speech
5. **Merge** — Audio segments are combined into a single MP3
6. **Upload** — Final MP3 is uploaded to Google Drive
7. **Output** — User receives confirmation + Google Drive link

## Non-Goals (v1)

- No web UI (CLI and API only)
- No episode metadata or show notes
- No multi-language support
- No podcast RSS feed generation
- No real-time streaming
- No user accounts or multi-tenancy

## Future Iterations

| Feature | Description |
|---------|-------------|
| Additional formats | Single narrator, interview-style, Q&A |
| More input types | PDFs, web URLs, Markdown docs, PR diffs |
| Web application | Browser-based UI for non-technical users |
| Multi-language | Polish and other languages |
| Metadata generation | Episode titles, descriptions, show notes |
| RSS feed | Auto-generate podcast feed for podcast apps |
| Scheduling | Automated periodic episodes (e.g., weekly repo digest) |

## Success Metrics

- End-to-end generation completes in under 5 minutes
- Generated audio sounds natural and conversational
- Script accurately covers the requested codebase topic
- Upload to Google Drive works reliably

## Constraints

- API costs should stay reasonable (~$0.10-0.50 per episode)
- Must work on macOS and Linux
- Requires ffmpeg installed locally for audio processing
