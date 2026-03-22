# Armenian Voice AI Support Agent 🇦🇲

An end-to-end Voice AI customer support agent for Armenian banks, built with the open-source LiveKit framework. The agent understands and speaks Armenian, and can answer questions about **Credits**, **Deposits**, and **Branch Locations** for three major Armenian banks.

---

## Architecture Overview

```
User Voice Input
      │
      ▼
┌─────────────┐
│  Silero VAD │  ← Detects when user starts/stops speaking
└─────────────┘
      │
      ▼
┌─────────────┐
│ OpenAI STT  │  ← Transcribes Armenian speech (Whisper, language="hy")
│  Whisper    │
└─────────────┘
      │
      ▼
┌─────────────────────┐
│   GPT-4o-mini LLM   │  ← Generates response using scraped bank knowledge base
│  + Bank Knowledge   │
└─────────────────────┘
      │
      ▼
┌─────────────┐
│  OpenAI TTS │  ← Converts response to speech
└─────────────┘
      │
      ▼
  Agent Audio Output
```

All components are orchestrated by the **LiveKit Agents framework (open-source, self-hosted)** via Docker.

---

## Model Choices & Justification

### STT — OpenAI Whisper (`language="hy"`)
Whisper was chosen for its multilingual support and direct Armenian (`hy`) language code. While Armenian STT is a known challenge for all models, Whisper provides the most accessible integration with the LiveKit plugins ecosystem. A context prompt is passed to guide transcription toward banking vocabulary.

**Known limitation:** Whisper occasionally garbles Armenian phonemes, particularly for proper nouns like bank names. Production deployment should consider Google Cloud Speech-to-Text (`hy-AM`) for significantly better accuracy.

### LLM — GPT-4o-mini
Chosen for:
- Strong multilingual understanding including Armenian
- Cost-efficient for a customer support use case
- Fast enough for conversational latency
- Reliable instruction-following for guardrails (refusing off-topic questions)

GPT-4o-mini outperforms smaller models on Armenian language tasks while keeping costs low — estimated well under $5 for testing as required.

### TTS — OpenAI TTS (`voice="alloy"`)
Used for simplicity and direct LiveKit plugin support. 

**Known limitation:** OpenAI TTS does not have a native Armenian voice, so Armenian text is read with approximate phonetics. For production, Google Cloud TTS with the `hy-AM` voice would provide natural Armenian speech output.

### VAD — Silero VAD
Industry-standard, lightweight voice activity detection. Works reliably offline and integrates natively with LiveKit Agents.

---

## Knowledge Base Design

### Data Sources
Bank data is scraped from the official websites of three Armenian banks:
- **ACBA Bank** — `acba.am`
- **Ameriabank** — `ameriabank.am`
- **Evoca Bank** — `evocabank.am`

### Topics Covered
For each bank, data is scraped for:
- **Credits** — loan products, types, conditions
- **Deposits** — deposit products, interest rates, terms
- **Branches** — addresses, working hours

### Retrieval Strategy
Given the limited scope (3 banks × 3 topics), the entire scraped knowledge base (~68,000 characters) is loaded as a single string and injected directly into the LLM system prompt on every request. This approach:
- Eliminates retrieval latency
- Ensures no relevant information is missed
- Is simple to maintain and debug
- Scales acceptably for this use case

For a larger deployment (10+ banks), a vector database (e.g. ChromaDB) would be recommended.

### Scalability
Adding a new bank requires only:
1. Adding a config entry in `scrapers/config.py`
2. Running `python -m scrapers.run` to scrape and save data
3. Restarting the agent — it auto-loads all JSON files in `knowledge_base/`

---

## Guardrails

The agent strictly refuses to answer questions outside the three permitted topics. The system prompt includes:
- Explicit topic boundaries (credits, deposits, branches only)
- Armenian keyword matching to detect relevant queries
- Instructions to politely decline in Armenian for off-topic requests
- Bank name fuzzy matching to handle STT transcription errors

---

## Project Structure

```
armenian-bank-agent/
├── agent.py                 # Main LiveKit agent pipeline
├── knowledge/
│   ├── __init__.py
│   └── loader.py            # Loads and formats knowledge base
├── knowledge_base/
│   ├── acba.json            # Scraped ACBA Bank data
│   ├── ameriabank.json      # Scraped Ameriabank data
│   └── evoca.json           # Scraped Evoca Bank data
├── scrapers/
│   ├── config.py            # Bank URLs configuration
│   ├── scrape.py            # Scraper logic (requests + Playwright)
│   └── run.py               # Scraper entry point
├── .env.example             # Environment variables template
├── requirements.txt         # Python dependencies
└── README.md
```

---

## Setup Instructions

### Prerequisites
- Python 3.9+
- Docker
- OpenAI API key

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd armenian-bank-agent
```

### 2. Create and activate virtual environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
playwright install chromium
```

### 4. Set up environment variables
```bash
cp .env.example .env
```

Edit `.env` and fill in your values:
```
LIVEKIT_URL=ws://localhost:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
OPENAI_API_KEY=your_openai_api_key_here
```

### 5. (Optional) Re-scrape bank data
The repository includes pre-scraped data. To refresh:
```bash
python -m scrapers.run
```

### 6. Start the LiveKit server
```bash
docker run --rm -p 7880:7880 -p 7881:7881 -p 7882:7882/udp \
  livekit/livekit-server --dev --bind 0.0.0.0
```

### 7. Start the agent
```bash
python agent.py dev
```

---

## Testing the Agent

### Generate a room token
```bash
python -c "
from livekit.api import AccessToken, VideoGrants
token = AccessToken('devkey', 'secret') \
    .with_identity('user') \
    .with_grants(VideoGrants(room_join=True, room='my-room')) \
    .to_jwt()
print(token)
"
```

### Connect via browser
1. Go to [https://agents-playground.livekit.io/](https://agents-playground.livekit.io/)
2. Click **Connect → Manual**
3. Enter URL: `ws://localhost:7880`
4. Paste the generated token
5. Click Connect and allow microphone access

### Sample questions to ask (in Armenian)
- "ACBA բանկի վարկերի մասին պատմիր" (Tell me about ACBA bank loans)
- "Եվոկա բանկի ավանդների տոկոսադրույքը" (Evoca bank deposit rates)
- "Ամերիաբանկի մասնաճյուղերը Երևանում" (Ameriabank branches in Yerevan)

---

## Known Limitations

| Issue | Cause | Recommended Fix |
|-------|-------|-----------------|
| Armenian STT errors | Whisper has limited Armenian training data | Google Cloud STT (`hy-AM`) |
| Non-Armenian TTS pronunciation | OpenAI TTS has no native Armenian voice | Google Cloud TTS (`hy-AM`) |
| Response latency (5-10s) | 3 sequential API calls per turn | Streaming STT + TTS pipeline |
| Some bank pages not scraped | JavaScript-rendered content / Cloudflare protection | Playwright with stealth mode |

---

## Requirements

```
livekit-agents
livekit-plugins-openai
livekit-plugins-silero
requests
beautifulsoup4
lxml
playwright
python-dotenv
```