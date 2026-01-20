# Novitas V2 - Proactive Health Engine

The Intelligence Layer of the Novitas Health Concierge platform. This module implements background scanners that proactively analyze user health data to generate personalized recommendations.

## Features

- **💰 Price Arbitrage Scanner** - Find cheaper providers and generic alternatives
- **🎁 Benefit Discovery Scanner** - Discover unused insurance benefits
- **⚠️ Error Detection Scanner** - Detect billing errors and overcharges
- **📅 Preventive Care Scanner** - Recommend preventive care based on health profile

## Real Data Integrations

- **NPPES NPI Registry API** - Real healthcare provider data (no auth required)
- **CMS Marketplace API** - Insurance plan and benefits data

## Quick Start

```bash
# Install dependencies
pip install -e ".[dev]"

# Run API server
uvicorn src.novitas.api.main:app --reload

# Run tests
pytest
```

## API Endpoints

- `GET /feed/{user_id}` - Get recommendation cards from all scanners
- `GET /providers/search` - Search NPI registry for providers
- `GET /health` - Health check endpoint

## Project Structure

```
src/novitas/
├── models.py           # Pydantic data models
├── scanners/           # Background scanners
├── integrations/       # External API clients
├── data/               # Fake data generators
└── api/                # FastAPI application
```
