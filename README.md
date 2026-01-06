# SEO/GEO Agents for Claude Code

4 specialized AI agents for SEO workflow automation, designed to work with Claude Code.

## Agents

| Agent | Icon | Purpose |
|-------|------|---------|
| **Data Agent** | 📊 | Extract data from GSC, GA4, SE Ranking |
| **Analysis Agent** | 🔍 | Analyze trends, opportunities, issues |
| **Validation Agent** | ✓ | Cross-verify data, cannibalization check |
| **GEO Agent** | 🎯 | AI presence tracking (ChatGPT, Perplexity, Gemini) |

> **Note**: GEO = Generative Engine Optimization (NOT geographic data)

## Quick Install

```bash
git clone https://github.com/YOUR_USERNAME/seo-agents.git
cd seo-agents
chmod +x install.sh
./install.sh
```

## Manual Install

1. Copy `python_agents/` contents to `~/seo-agents/`
2. Copy `claude_skills/*.md` to `~/.claude/agents/`
3. Install dependencies: `pip3 install google-api-python-client google-analytics-data requests beautifulsoup4`
4. Configure credentials in `~/seo-agents/base_agent.py`

## Configuration

Edit `~/seo-agents/base_agent.py` to set your credentials:

```python
# Google Service Account (for GSC and GA4)
GSC_CREDENTIALS_PATH = "/path/to/your/service-account.json"

# SE Ranking API Keys
SE_RANKING_DATA_API_KEY = "your-data-api-key"
SE_RANKING_PROJECT_API_KEY = "your-project-api-key"
```

### Adding Your Clients

Add your clients to the `PROPERTY_MAP` dictionary:

```python
PROPERTY_MAP = {
    "your-client": "https://your-client-domain.com/",
    # Add more clients...
}
```

And to `SE_RANKING_PROJECTS`:

```python
SE_RANKING_PROJECTS = {
    "your-client-domain.com": {"id": 12345678, "keywords": 50},
    # Add more projects...
}
```

## Usage

### CLI Commands

```bash
# List available clients
python3 ~/seo-agents/base_agent.py --list

# Fetch data
python3 ~/seo-agents/data_agent.py CLIENT 2025-01-01 2025-01-31

# Validate data
python3 ~/seo-agents/validation_agent.py CLIENT 2025-01-01 2025-01-31

# Analyze for opportunities
python3 ~/seo-agents/analysis_agent.py CLIENT 2025-01-01 2025-01-31

# GEO check (AI presence)
python3 ~/seo-agents/geo_agent.py CLIENT
```

### In Claude Code Conversations

Just use natural language - the agents will be invoked automatically:

| Say This | Agent Triggered |
|----------|-----------------|
| "Fetch data for [client]" | Data Agent |
| "Validate [client] data" | Validation Agent |
| "Find opportunities for [client]" | Analysis Agent |
| "Check AI presence for [client]" | GEO Agent |

## Agent Details

### 📊 Data Agent

Extracts data from:
- **GSC**: Clicks, impressions, CTR, positions, queries, pages
- **GA4**: Users, sessions, organic traffic, channel breakdown
- **SE Ranking**: Keywords, visibility, positions, trends

```bash
python3 ~/seo-agents/data_agent.py CLIENT START END --source gsc
python3 ~/seo-agents/data_agent.py CLIENT START END --source ga4
python3 ~/seo-agents/data_agent.py CLIENT START END --source seranking
python3 ~/seo-agents/data_agent.py CLIENT START END --output report.json
```

### ✓ Validation Agent

Validates through:
- Cross-source validation (GSC ↔ GA4 ↔ SE Ranking)
- Cannibalization detection
- Brand position validation
- 5-point data validation protocol

```bash
python3 ~/seo-agents/validation_agent.py CLIENT START END
python3 ~/seo-agents/validation_agent.py CLIENT START END --output validation.json
```

### 🔍 Analysis Agent

Identifies:
- **Trends**: Traffic, position, visibility changes
- **Opportunities**: Quick wins (pos 4-20), CTR improvements
- **Issues**: Position drops, traffic anomalies

```bash
python3 ~/seo-agents/analysis_agent.py CLIENT START END
python3 ~/seo-agents/analysis_agent.py CLIENT START END --compare-previous
python3 ~/seo-agents/analysis_agent.py CLIENT START END --opportunities
```

### 🎯 GEO Agent

Tracks AI presence in:
- ChatGPT (OpenAI)
- Perplexity (AI search)
- Gemini (Google AI)

```bash
python3 ~/seo-agents/geo_agent.py CLIENT
python3 ~/seo-agents/geo_agent.py CLIENT --platforms chatgpt,perplexity
python3 ~/seo-agents/geo_agent.py CLIENT --keywords "industry,keywords"
python3 ~/seo-agents/geo_agent.py CLIENT --competitors "competitor1,competitor2"
```

## File Structure

```
seo-agents/
├── python_agents/
│   ├── __init__.py
│   ├── base_agent.py      # Shared utilities, credentials
│   ├── data_agent.py      # GSC/GA4/SE Ranking extraction
│   ├── validation_agent.py # Data validation
│   ├── analysis_agent.py  # Trends & opportunities
│   └── geo_agent.py       # AI presence tracking
├── claude_skills/
│   ├── seo-data-agent.md
│   ├── seo-validation-agent.md
│   ├── seo-analysis-agent.md
│   └── seo-geo-agent.md
├── install.sh
└── README.md
```

## Requirements

- Python 3.8+
- Claude Code CLI
- API Access:
  - Google Search Console (service account)
  - Google Analytics 4 (same service account)
  - SE Ranking (Project API + Data API keys)

## License

MIT License - Feel free to modify and use for your SEO workflows.

## Credits

Created for SEO workflow automation with Claude Code.
