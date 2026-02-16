# AI-Powered Test Platform - Backend

A comprehensive, production-ready online test/exam platform built with FastAPI, PostgreSQL, Redis, and WebSockets.

## 🚀 Features

### Core Features
- **User Authentication**: JWT access + refresh tokens, secure password hashing
- **Test Management**: Create, edit, publish tests with flexible timing windows  
- **Question Management**: Multiple choice & text questions, drag-drop reordering
- **Real-time Sessions**: Live exam sessions with WebSocket support
- **Automatic Scoring**: Intelligent answer evaluation with configurable tolerances
- **Session Control**: Pause/resume, extra time, force end capabilities
- **Autosave**: Real-time answer persistence in Redis cache

### Advanced Features  
- **WebSocket Real-time**: Live session monitoring, cheat detection alerts
- **Background Jobs**: Email notifications, analytics updates, session cleanup
- **Caching**: Redis for session state, rate limiting, and performance
- **Analytics**: Test performance metrics and detailed reporting
- **Scalable Architecture**: Modular design ready for microservices migration

### Security & Performance
- **Rate Limiting**: Configurable limits on login and AI endpoints
- **Input Validation**: Comprehensive request validation and sanitization  
- **SQL Injection Prevention**: Parameterized queries and ORM protection
- **Token Blacklisting**: Secure logout with token invalidation
- **Horizontal Scaling**: Stateless design with shared data stores

## 🏗️ Architecture

### Modular Monolith Design
```
app/
├── main.py              # FastAPI application entry point
├── core/                # Core functionality (config, security, auth)
├── db/                  # Database models and connection management
├── modules/             # Feature modules (auth, tests, sessions, etc.)
├── services/            # Business logic layer  
├── repositories/        # Data access layer
├── workers/             # Background task workers
└── utils/               # Shared utilities and helpers
```

### Technology Stack
- **Backend**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL with SQLModel/SQLAlchemy
- **Cache**: Redis for sessions and performance
- **Task Queue**: Dramatiq for background jobs
- **WebSockets**: FastAPI WebSocket support
- **Authentication**: JWT with bcrypt password hashing

## 📊 Database Schema

### Core Tables
- **users**: User accounts with authentication
- **tests**: Test configurations and settings
- **questions**: Question content with options and answers
- **exam_sessions**: Live session tracking with state management
- **submissions**: Completed submissions with scores
- **analytics**: Test performance metrics

### Key Features
- UUID primary keys throughout
- Proper foreign key relationships with cascade rules
- JSONB fields for flexible data storage (answers, options)
- Comprehensive indexing for performance

## 🔌 API Endpoints

### Authentication (`/api/auth`)
- `POST /register` - User registration
- `POST /login` - User authentication  
- `POST /refresh` - Token refresh
- `POST /logout` - Secure logout
- `GET /me` - Current user profile

### Test Management (`/api/tests`)
- `POST /` - Create new test
- `GET /my` - Get user's tests
- `GET /public/{slug}` - Get public test info
- `PUT /{test_id}` - Update test
- `POST /{test_id}/publish` - Publish test
- `DELETE /{test_id}` - Delete test

### Questions (`/api/questions`)
- `POST /tests/{test_id}` - Add question to test
- `GET /tests/{test_id}` - Get test questions
- `PUT /{question_id}` - Update question
- `POST /tests/{test_id}/reorder` - Reorder questions
- `DELETE /{question_id}` - Delete question

### Exam Sessions (`/api/sessions`)
- `POST /start` - Start exam session
- `GET /{session_id}/status` - Get session status
- `POST /{session_id}/autosave` - Autosave answers
- `POST /{session_id}/submit` - Submit session
- `POST /{session_id}/submit-complete` - Complete submission with scoring
- `POST /{session_id}/control` - Session control (admin)
- `POST /{session_id}/extra-time` - Add extra time (admin)

### Submissions (`/api/submissions`)
- `GET /my` - Get user submissions
- `GET /{submission_id}` - Get detailed results
- `GET /session/{session_id}` - Get submission by session
- `GET /test/{test_id}` - Get test submissions (creator)

### WebSocket Endpoints (`/ws`)
- `/session/{session_id}` - Live session connection
- `/monitor/{test_id}` - Test monitoring connection

## ⚡ Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 12+
- Redis 7+

### Local Development
1. **Clone and setup**:
   ```bash
   git clone <repository>
   cd backend
   python -m venv venv
   source venv/bin/activate  # Or `venv\Scripts\activate` on Windows
   pip install -r requirements.txt
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your database and Redis URLs
   ```

3. **Run services**:
   ```bash
   # Start database and Redis (using Docker)
   docker run -d --name postgres -p 5432:5432 -e POSTGRES_PASSWORD=password postgres:15
   docker run -d --name redis -p 6379:6379 redis:7-alpine
   
   # Start the application
   uvicorn app.main:app --reload
   
   # Start background worker (separate terminal)
   dramatiq app.workers.tasks
   ```

### Docker Deployment
```bash
# Development with hot reload
docker-compose up

# Production deployment  
docker-compose --profile production up
```

## 🔧 Configuration

### Environment Variables
Key configuration options in `.env`:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/testdb

# Security  
SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=30

# Redis
REDIS_URL=redis://localhost:6379

# Email (optional)
SMTP_HOST=smtp.gmail.com
SMTP_USERNAME=your-email@example.com
SMTP_PASSWORD=your-app-password

# AI Integration (optional)
OPENAI_API_KEY=your-openai-key
```

## 📈 Scaling & Production

### Horizontal Scaling
- **Stateless Design**: No server-side state storage
- **Shared Data Stores**: PostgreSQL and Redis clusters
- **Load Balancing**: Nginx configuration included
- **Container Ready**: Full Docker support

### Performance Optimizations
- **Redis Caching**: Session state and frequent queries
- **Connection Pooling**: Async database connections  
- **Background Tasks**: Non-blocking email and analytics
- **Efficient Queries**: Optimized database access patterns

### Monitoring & Health Checks
- `/health` - Comprehensive service health
- `/api/info` - API documentation and status
- Structured logging throughout
- Error tracking and metrics

## 🛡️ Security Features

- **JWT Authentication** with refresh token rotation
- **Password Hashing** using bcrypt
- **Rate Limiting** on sensitive endpoints  
- **Input Validation** and sanitization
- **CORS Protection** with configurable origins
- **SQL Injection Prevention** via parameterized queries
- **Token Blacklisting** for secure logout

## 🎯 Use Cases

### Educational Institutions
- **Online Exams**: Secure, timed examinations  
- **Quizzes & Assessments**: Quick knowledge checks
- **Practice Tests**: Self-paced learning tools

### Corporate Training
- **Skill Assessments**: Employee capability testing
- **Certification Tests**: Professional development
- **Onboarding Quizzes**: New hire evaluations

### General Testing
- **Surveys & Polls**: Opinion gathering
- **Trivia Games**: Entertainment platforms
- **Interview Screening**: Candidate evaluation

## 🚀 Future Enhancements

- **AI Question Generation**: OpenAI/Claude integration
- **Advanced Analytics**: Detailed performance insights
- **Mobile Apps**: React Native/Flutter clients  
- **Video Monitoring**: Webcam proctoring
- **Multi-language Support**: Internationalization
- **Microservices Migration**: Service decomposition

## 📚 API Documentation

Once running, visit:
- **Interactive Docs**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`  
- **OpenAPI Spec**: `http://localhost:8000/openapi.json`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

---

**Built with ❤️ for seamless online testing experiences**