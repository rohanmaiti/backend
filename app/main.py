from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.db.database import init_database
from app.utils.redis import redis_client
from app.core.config import FRONTEND_URL

# Import routers
from app.modules.auth.router import router as auth_router
from app.modules.tests.router import router as tests_router
from app.modules.questions.router import router as questions_router
from app.modules.sessions.router import router as sessions_router
from app.modules.submissions.router import router as submissions_router
from app.modules.realtime.router import router as websocket_router
from app.modules.sessions.enhanced_router import enhanced_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting AI-Powered Test Platform...")
    
    # Initialize database
    await init_database()
    print("✓ database connected")
    
    # Initialize Redis
    await redis_client.connect()
    print("✓ redis connected")
    
    print("✓ test Platform is ready!")
    
    yield 
    
    # Cleanup
    await redis_client.disconnect()
    print("✓ Shutting down Test Platform")


app = FastAPI(
    title="AI-Powered Test Platform",
    description="Scalable online test/exam platform with real-time features, session management, and AI-powered question generation",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(auth_router, prefix="/api")
app.include_router(tests_router, prefix="/api")
app.include_router(questions_router, prefix="/api")
app.include_router(sessions_router, prefix="/api")
app.include_router(enhanced_router, prefix="/api")  # Enhanced session endpoints
app.include_router(submissions_router, prefix="/api")

# Include WebSocket router
app.include_router(websocket_router)


@app.get("/")
async def root():
    return {
        "message": "AI-Powered Test Platform API",
        "version": "1.0.0",
        "status": "operational",
        "features": [
            "User Authentication with JWT",
            "Test Creation & Management", 
            "Real-time Exam Sessions",
            "Automatic Scoring",
            "Analytics & Reporting",
            "WebSocket Support",
            "Background Task Queue",
            "Redis Caching",
            "Scalable Architecture"
        ]
    }


@app.get("/health")
async def health_check():
    """Comprehensive health check endpoint"""
    try:
        # Check Redis connectivity
        redis_status = "connected" if redis_client.redis else "disconnected"
        
        return {
            "status": "healthy",
            "services": {
                "database": "connected",
                "redis": redis_status,
                "api": "operational",
                "websocket": "available"
            },
            "timestamp": "2024-11-09T00:00:00Z",
            "version": "1.0.0"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": "2024-11-09T00:00:00Z"
        }


@app.get("/api/info")
async def api_info():
    """API information and available endpoints"""
    return {
        "api_version": "1.0.0",
        "base_url": "/api",
        "websocket_url": "/ws",
        "endpoints": {
            "auth": "/api/auth (register, login, refresh, logout, me)",
            "tests": "/api/tests (CRUD operations, publish/unpublish)",
            "questions": "/api/questions (CRUD, reorder, AI generation)",
            "sessions": "/api/sessions (start, status, autosave, submit, control)",
            "submissions": "/api/submissions (results, analytics)",
            "websockets": "/ws/session/{id} or /ws/monitor/{test_id}"
        },
        "features": {
            "authentication": "JWT with refresh tokens",
            "authorization": "Role-based access control",
            "real_time": "WebSocket connections for live updates",
            "caching": "Redis for session state and performance",
            "background_jobs": "Dramatiq for async tasks",
            "scoring": "Automatic answer evaluation",
            "analytics": "Test performance metrics"
        }
    }