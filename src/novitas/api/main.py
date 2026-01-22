"""FastAPI application for the Novitas Intelligence Layer.

This API exposes endpoints for:
- Generating health feed recommendations
- Searching healthcare providers via NPI Registry
- Testing the intelligence layer
- Web dashboard for visualizing recommendations
- User authentication and management
- Chat interface with LLM
"""

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from typing import Optional
import logging

from .errors import NovitasError

logger = logging.getLogger(__name__)
from datetime import datetime

from ..models import RecommendationCard, Provider, User
from ..scanners import (
    PriceArbitrageScanner,
    BenefitDiscoveryScanner,
    ErrorDetectionScanner,
    PreventiveCareScanner,
)
from ..integrations.npi_registry import NPIRegistryClient
from ..data.generators import generate_sample_user, generate_user
from ..db import init_db, close_db
from ..auth import auth_router
from ..chat import chat_router
from ..health import health_router


# Paths for web assets
WEB_DIR = Path(__file__).parent.parent / "web"
TEMPLATES_DIR = WEB_DIR / "templates"
STATIC_DIR = WEB_DIR / "static"

# React frontend build directory
FRONTEND_BUILD = Path(__file__).parent.parent.parent.parent / "frontend" / "dist"


# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle - MongoDB init and cleanup."""
    # Startup
    await init_db()
    print("✓ MongoDB connected")
    yield
    # Shutdown
    await close_db()
    print("✓ MongoDB disconnected")


# Initialize FastAPI app
app = FastAPI(
    title="Novitas V2 Intelligence Layer",
    description="Proactive Health Engine - Background scanners and recommendations",
    version="0.1.0",
    lifespan=lifespan,
)

# Include routers
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(health_router)

# Mount static files (legacy web dashboard)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Mount React frontend assets if build exists
if FRONTEND_BUILD.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_BUILD / "assets")), name="frontend-assets")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Exception Handlers
# ============================================================================

@app.exception_handler(NovitasError)
async def novitas_error_handler(request: Request, exc: NovitasError):
    """Handle all custom Novitas errors with structured responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": exc.message,
            "details": exc.details,
        }
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions with logging."""
    logger.exception("Unhandled exception: %s", exc)
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_ERROR",
            "message": "An unexpected error occurred",
        }
    )

# Initialize scanners
scanners = [
    PriceArbitrageScanner(),
    BenefitDiscoveryScanner(),
    ErrorDetectionScanner(),
    PreventiveCareScanner(),
]

# In-memory user store for demo purposes
# In production, this would be a database
users_db: dict[str, User] = {}


# ============================================================================
# Web Dashboard
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    """Serve the main web dashboard (React SPA or legacy)."""
    # Prefer React frontend if build exists
    if FRONTEND_BUILD.exists():
        index_file = FRONTEND_BUILD / "index.html"
        if index_file.exists():
            return FileResponse(index_file)

    # Fall back to legacy dashboard
    html_file = TEMPLATES_DIR / "index.html"
    return HTMLResponse(content=html_file.read_text())


# ============================================================================
# Health Check
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "0.1.0",
        "timestamp": datetime.utcnow().isoformat(),
        "scanners": [s.name for s in scanners],
    }


# ============================================================================
# Feed Endpoints
# ============================================================================

@app.get("/feed/{user_id}", response_model=list[RecommendationCard])
async def get_user_feed(user_id: str):
    """
    Get recommendation cards for a user's health feed.
    
    Runs all background scanners and returns personalized recommendations.
    """
    # Get or create user
    if user_id == "sample-user-1" or user_id == "test":
        user = generate_sample_user()
    elif user_id in users_db:
        user = users_db[user_id]
    else:
        # Generate a new user
        user = generate_user(user_id=user_id)
        users_db[user_id] = user
    
    # Run all scanners
    all_cards = []
    for scanner in scanners:
        try:
            cards = await scanner.scan(user)
            all_cards.extend(cards)
        except Exception as e:
            # Log error but continue with other scanners
            print(f"Error in {scanner.name}: {e}")
    
    # Sort by priority (urgent first) then by savings potential
    priority_order = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
    all_cards.sort(
        key=lambda c: (
            priority_order.get(c.priority.value, 4),
            -(c.potential_savings or 0)
        )
    )
    
    return all_cards


@app.get("/feed/{user_id}/scanner/{scanner_name}", response_model=list[RecommendationCard])
async def get_scanner_results(user_id: str, scanner_name: str):
    """
    Get recommendations from a specific scanner.
    
    Scanner names: price_arbitrage, benefit_discovery, error_detection, preventive_care
    """
    # Map scanner names to instances
    scanner_map = {
        "price_arbitrage": PriceArbitrageScanner(),
        "benefit_discovery": BenefitDiscoveryScanner(),
        "error_detection": ErrorDetectionScanner(),
        "preventive_care": PreventiveCareScanner(),
    }
    
    if scanner_name not in scanner_map:
        raise HTTPException(
            status_code=404,
            detail=f"Scanner '{scanner_name}' not found. Available: {list(scanner_map.keys())}"
        )
    
    # Get user
    if user_id == "sample-user-1" or user_id == "test":
        user = generate_sample_user()
    elif user_id in users_db:
        user = users_db[user_id]
    else:
        user = generate_user(user_id=user_id)
        users_db[user_id] = user
    
    # Run specific scanner
    scanner = scanner_map[scanner_name]
    return await scanner.scan(user)


# ============================================================================
# Provider Search Endpoints
# ============================================================================

@app.get("/providers/search", response_model=list[Provider])
async def search_providers(
    specialty: Optional[str] = Query(None, description="Specialty to search for (e.g., 'Orthopedic')"),
    city: Optional[str] = Query(None, description="City to filter by"),
    state: Optional[str] = Query(None, description="Two-letter state code (e.g., 'CA')"),
    postal_code: Optional[str] = Query(None, description="ZIP code"),
    first_name: Optional[str] = Query(None, description="Provider first name"),
    last_name: Optional[str] = Query(None, description="Provider last name"),
    limit: int = Query(20, ge=1, le=200, description="Maximum results to return"),
):
    """
    Search for healthcare providers using the NPI Registry.
    
    This uses real data from the CMS NPPES NPI Registry API.
    """
    async with NPIRegistryClient() as client:
        return await client.search_providers(
            taxonomy_description=specialty,
            city=city,
            state=state,
            postal_code=postal_code,
            first_name=first_name,
            last_name=last_name,
            limit=limit,
        )


@app.get("/providers/{npi}", response_model=Provider)
async def get_provider(npi: str):
    """
    Get a specific provider by NPI number.
    """
    async with NPIRegistryClient() as client:
        provider = await client.get_provider_by_npi(npi)
        
    if not provider:
        raise HTTPException(status_code=404, detail=f"Provider with NPI {npi} not found")
    
    return provider


# ============================================================================
# User Endpoints (for demo/testing)
# ============================================================================

@app.post("/users/sample")
async def create_sample_user():
    """Create and return a sample user for testing."""
    user = generate_sample_user()
    users_db[user.user_id] = user
    return {
        "user_id": user.user_id,
        "name": f"{user.first_name} {user.last_name}",
        "age": user.age,
        "insurance": user.insurance.plan_name if user.insurance else None,
        "conditions": len(user.medical_record.conditions),
        "medications": len(user.medical_record.medications),
        "claims": len(user.claims_history),
    }


@app.get("/users/{user_id}")
async def get_user_summary(user_id: str):
    """Get a summary of user data."""
    if user_id == "sample-user-1" or user_id == "test":
        user = generate_sample_user()
    elif user_id in users_db:
        user = users_db[user_id]
    else:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    
    return {
        "user_id": user.user_id,
        "name": f"{user.first_name} {user.last_name}",
        "age": user.age,
        "gender": user.gender.value,
        "zip_code": user.zip_code,
        "insurance": {
            "plan_name": user.insurance.plan_name if user.insurance else None,
            "carrier": user.insurance.carrier if user.insurance else None,
            "deductible_met": user.insurance.deductible_met if user.insurance else 0,
            "benefits_count": len(user.insurance.benefits) if user.insurance else 0,
        },
        "medical_record": {
            "conditions": len(user.medical_record.conditions),
            "medications": len(user.medical_record.medications),
            "allergies": len(user.medical_record.allergies),
            "last_physical": (
                user.medical_record.last_physical_date.isoformat()
                if user.medical_record.last_physical_date else None
            ),
        },
        "claims_count": len(user.claims_history),
    }


# ============================================================================
# Demo/Test Endpoints
# ============================================================================

@app.get("/demo")
async def demo():
    """
    Quick demo endpoint that runs all scanners on a sample user
    and returns the feed with explanations.
    """
    user = generate_sample_user()
    
    # Run all scanners and collect all cards
    results = {}
    all_cards = []
    for scanner in scanners:
        cards = await scanner.scan(user)
        all_cards.extend(cards)
        results[scanner.name] = {
            "count": len(cards),
            "cards": [
                {
                    "title": card.title,
                    "priority": card.priority.value,
                    "potential_savings": card.potential_savings,
                }
                for card in cards
            ]
        }
    
    # Calculate totals from already collected cards
    total_cards = len(all_cards)
    total_savings = sum(card.potential_savings or 0 for card in all_cards)
    
    return {
        "user": f"{user.first_name} {user.last_name} ({user.age}yo)",
        "total_recommendations": total_cards,
        "total_potential_savings": f"${total_savings:.2f}",
        "by_scanner": results,
    }


# ============================================================================
# React SPA Serving
# ============================================================================

# Define API route prefixes that should NOT be served by React SPA
API_PREFIXES = ("/auth", "/chat", "/health", "/feed", "/providers", "/users",
                "/demo", "/static", "/assets", "/api")


@app.get("/{path:path}")
async def serve_react_app(path: str):
    """
    Serve React SPA for client-side routing.

    All non-API routes will serve the React app's index.html,
    allowing React Router to handle the routing client-side.
    """
    # Check if React build exists
    if not FRONTEND_BUILD.exists():
        # Fall back to legacy dashboard
        html_file = TEMPLATES_DIR / "index.html"
        if html_file.exists():
            return HTMLResponse(content=html_file.read_text())
        raise HTTPException(status_code=404, detail="Frontend not found")

    # Serve static files from React build if they exist
    static_file = FRONTEND_BUILD / path
    if static_file.exists() and static_file.is_file():
        return FileResponse(static_file)

    # For all other routes, serve the React app's index.html
    # This allows React Router to handle client-side routing
    index_file = FRONTEND_BUILD / "index.html"
    if index_file.exists():
        return FileResponse(index_file)

    raise HTTPException(status_code=404, detail="Page not found")
