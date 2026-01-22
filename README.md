# Novitas V2 - AI Health Concierge Platform

A modern health concierge platform with AI-powered chat, proactive health recommendations, and provider search. Built with FastAPI (Python) backend and React (TypeScript) frontend.

## Features

- **AI Health Assistant** - Chat with an AI assistant about your health questions (streaming responses)
- **Personalized Feed** - Proactive health recommendations from multiple scanners:
  - Price Arbitrage Scanner - Find cheaper providers and generic alternatives
  - Benefit Discovery Scanner - Discover unused insurance benefits
  - Error Detection Scanner - Detect billing errors and overcharges
  - Preventive Care Scanner - Recommend preventive care based on health profile
- **Provider Search** - Search real healthcare providers via NPPES NPI Registry
- **User Authentication** - Secure JWT-based authentication

## Tech Stack

**Backend:**
- Python 3.11+
- FastAPI
- MongoDB (via Beanie ODM)
- HuggingFace Inference API (LLM)

**Frontend:**
- React 19
- TypeScript
- Vite
- React Router

## Prerequisites

- **Python 3.11+** - [Download](https://www.python.org/downloads/)
- **Node.js 18+** - [Download](https://nodejs.org/)
- **MongoDB** - [Install locally](https://www.mongodb.com/docs/manual/installation/) or use [MongoDB Atlas](https://www.mongodb.com/atlas)
- **HuggingFace Account** - [Sign up](https://huggingface.co/join) for API token

## Quick Start

### 1. Clone and Setup Environment

```bash
# Clone the repository
git clone <repo-url>
cd novitas-v2

# Create environment file
cp .env.example .env
```

### 2. Configure Environment Variables

Edit `.env` and add your credentials:

```bash
# MongoDB (local default)
MONGODB_URI=mongodb://localhost:27017
MONGODB_DATABASE=novitas

# HuggingFace token (required for AI chat)
# Get yours at: https://huggingface.co/settings/tokens
HF_TOKEN=hf_your_token_here
```

### 3. Start MongoDB

```bash
# macOS (Homebrew)
brew services start mongodb-community

# Or run directly
mongod --dbpath /path/to/data
```

### 4. Install and Run Backend

```bash
# Install Python dependencies
pip install -e ".[dev]"

# Run the API server (serves both API and frontend)
uvicorn src.novitas.api.main:app --reload --port 8001
```

### 5. Install and Build Frontend

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Build for production (required for backend to serve it)
npm run build

# Go back to root
cd ..
```

### 6. Access the App

Open [http://localhost:8001](http://localhost:8001) in your browser.

**Demo Login:**
- Email: `demo@novitas.health`
- Password: `demo123`

## Development Mode

For active frontend development with hot reload:

**Terminal 1 - Backend:**
```bash
uvicorn src.novitas.api.main:app --reload --port 8001
```

**Terminal 2 - Frontend (dev server):**
```bash
cd frontend
npm run dev
```

The Vite dev server runs on port 5173 and proxies API requests to the backend.

## Project Structure

```
novitas-v2/
├── src/novitas/           # Python backend
│   ├── api/               # FastAPI application
│   │   ├── main.py        # App entry point
│   │   └── routes/        # API route handlers
│   ├── auth/              # Authentication (JWT)
│   ├── chat/              # AI chat functionality
│   ├── feed/              # Recommendation feed
│   ├── integrations/      # External APIs (HuggingFace, NPI)
│   ├── scanners/          # Health recommendation scanners
│   └── models.py          # Pydantic data models
├── frontend/              # React frontend
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── contexts/      # React contexts (Auth, Chat, Toast)
│   │   ├── services/      # API client functions
│   │   ├── types/         # TypeScript types
│   │   └── views/         # Page components
│   └── package.json
├── tests/                 # Python tests
├── .env.example           # Environment template
└── pyproject.toml         # Python project config
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/auth/register` | POST | Register new user |
| `/auth/login` | POST | Login, get JWT token |
| `/auth/me` | GET | Get current user |
| `/feed/{user_id}` | GET | Get recommendation cards |
| `/chat/stream` | POST | Send message, stream response |
| `/chat/sessions` | GET | List chat sessions |
| `/chat/sessions/{id}` | GET | Get session with messages |
| `/chat/sessions/{id}` | DELETE | Delete a session |
| `/providers/search` | GET | Search NPI provider registry |

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src/novitas

# Run specific test file
pytest tests/test_api.py
```

## Troubleshooting

**MongoDB connection failed:**
- Ensure MongoDB is running: `brew services list` (macOS)
- Check connection string in `.env`

**AI chat returns demo responses:**
- Verify `HF_TOKEN` is set in `.env`
- Get a token from [HuggingFace Settings](https://huggingface.co/settings/tokens)

**Frontend not loading:**
- Make sure you ran `npm run build` in the frontend directory
- Check that `frontend/dist/` exists

**Port already in use:**
- Kill existing process: `lsof -ti:8001 | xargs kill -9`
- Or use a different port: `--port 8002`

## Contributing

1. Create a feature branch: `git checkout -b feature/my-feature`
2. Make your changes
3. Run tests: `pytest`
4. Build frontend: `cd frontend && npm run build`
5. Commit and push
6. Open a pull request
