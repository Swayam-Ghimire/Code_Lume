# CodeLume - Complete Architecture Overview

## 📋 Project Summary

**CodeLume** is a full-stack, web-based Python code visualizer that:

- Accepts source code from users
- Validates syntax in real-time
- Simulates execution step-by-step with variable state tracking
- Provides natural-language explanations for each execution step
- Estimates Big-O time complexity
- Supports multiple programming languages (Python, Java)
- Integrates with multiple LLM providers for AI-powered insights
- Features WebSocket-driven execution with interactive breakpoints and user input
- Maintains user authentication and analysis history

---

## 🏗️ Project Structure

```
Code-Lume-Fast Api/
├── backend/                          # FastAPI Python Backend
│   ├── app/
│   │   ├── api/                     # API Routes & WebSocket handlers
│   │   │   ├── auth.py              # Authentication endpoints (login, register, refresh)
│   │   │   ├── code.py              # Code analysis endpoints
│   │   │   ├── ws.py                # WebSocket execution endpoint
│   │   │   └── deps.py              # Dependency injection & route guards
│   │   ├── core/                    # Core configuration & infrastructure
│   │   │   ├── config.py            # Environment variables & settings
│   │   │   ├── database.py          # SQLAlchemy setup, session management
│   │   │   ├── security.py          # JWT token creation/validation, password hashing
│   │   │   └── __init__.py
│   │   ├── models/                  # SQLAlchemy ORM models
│   │   │   ├── user.py              # User model (id, email, hashed_password, name)
│   │   │   ├── analysis.py          # Analysis model (code, language, trace, status)
│   │   │   ├── ai_response.py       # AI response model (explanation, provider, tokens)
│   │   │   └── __init__.py
│   │   ├── repositories/            # Data access layer
│   │   │   ├── user_repo.py         # User CRUD operations
│   │   │   ├── analysis_repo.py     # Analysis history & filtering
│   │   │   └── __init__.py
│   │   ├── schemas/                 # Pydantic request/response schemas
│   │   │   ├── user.py              # UserCreate, UserResponse
│   │   │   ├── code.py              # CodeAnalyzeRequest, CodeAnalyzeResponse
│   │   │   ├── analysis.py          # AnalysisCreate, AnalysisResponse
│   │   │   └── __init__.py
│   │   ├── services/                # Business logic layer
│   │   │   ├── analysis_service.py  # Orchestrates code analysis, complexity, explanation
│   │   │   ├── ai_service.py        # LLM provider factory & response formatting
│   │   │   └── __init__.py
│   │   ├── languages/               # Multi-language support with language-specific modules
│   │   │   ├── base.py              # LanguageAdapter base class (abstract interface)
│   │   │   ├── registry.py          # Language registry (Python, Java)
│   │   │   ├── python/
│   │   │   │   ├── adapter.py       # Python language adapter
│   │   │   │   ├── simulator.py     # AST-based step-by-step execution engine
│   │   │   │   ├── complexity.py    # Big-O estimation for Python
│   │   │   │   ├── explainer.py     # Natural-language step explanations
│   │   │   │   └── __init__.py
│   │   │   ├── java/
│   │   │   │   ├── adapter.py       # Java language adapter
│   │   │   │   ├── simulator.py     # Java AST-based execution engine
│   │   │   │   ├── complexity.py    # Big-O estimation for Java
│   │   │   │   ├── explainer.py     # Natural-language explanations
│   │   │   │   └── __init__.py
│   │   │   ├── javascript/          # (Placeholder for future implementation)
│   │   │   └── __init__.py
│   │   ├── llm/                     # LLM provider abstraction layer
│   │   │   ├── base.py              # LLMProvider base class (abstract interface)
│   │   │   ├── factory.py           # Provider factory pattern (returns correct provider)
│   │   │   ├── prompt_templates.py  # Prompt templates for various analysis types
│   │   │   ├── providers/
│   │   │   │   ├── anthropic_provider.py   # Claude/Anthropic integration
│   │   │   │   ├── openai_provider.py      # OpenAI GPT integration
│   │   │   │   ├── ollama_provider.py      # Local Ollama integration
│   │   │   │   ├── xai_provider.py         # xAI Grok integration
│   │   │   │   └── __init__.py
│   │   │   └── __init__.py
│   │   ├── engine/                  # (Legacy - execution logic moved to language adapters)
│   │   ├── main.py                  # FastAPI app initialization & route registration
│   │   └── __init__.py
│   ├── alembic/                     # Database migration management
│   │   ├── versions/                # Migration scripts
│   │   ├── env.py                   # Alembic configuration
│   │   ├── script.py.mako           # Migration template
│   │   └── alembic.ini              # Alembic settings
│   ├── tests/                       # Pytest test suite
│   ├── .env.example                 # Environment variables template
│   ├── .env                         # Environment variables (production)
│   ├── requirements.txt             # Python dependencies
│   ├── pytest.ini                   # Pytest configuration
│   ├── codelume.db                  # SQLite database
│   └── venv/                        # Python virtual environment
├── frontend/                        # Vue 3 + Vite Frontend
│   ├── src/
│   │   ├── api.js                   # Axios HTTP & WebSocket client
│   │   ├── App.vue                  # Root component
│   │   ├── main.js                  # Vue app initialization
│   │   ├── style.css                # Global styles
│   │   ├── components/              # Reusable Vue components
│   │   │   ├── MonacoEditor.vue    # Monaco editor for code input
│   │   │   ├── ExecutionPlayback.vue # Step-by-step execution UI
│   │   │   └── InputModal.vue       # User input modal for interactive execution
│   │   ├── composables/             # Vue 3 Composition API utilities
│   │   │   └── useWebSocketAnalyzer.js # WebSocket connection & event handling
│   │   ├── views/                   # Page-level components
│   │   │   ├── LoginView.vue        # User login
│   │   │   ├── RegisterView.vue     # User registration
│   │   │   ├── DashboardView.vue    # Main code editor & analysis interface
│   │   │   └── HistoryView.vue      # User's past analyses
│   │   └── router/
│   │       └── index.js             # Vue Router setup & route definitions
│   ├── public/                      # Static assets
│   ├── node_modules/                # npm dependencies
│   ├── package.json                 # Frontend dependencies & scripts
│   ├── vite.config.js               # Vite bundler configuration
│   ├── api.js                       # (Deprecated - use src/api.js)
│   └── index.html                   # Entry HTML file
├── Documentation/
│   ├── Phase1_Doc.md - Phase10_AI_Integration.md  # Development phase documentation
│   ├── CODELUME_ARCHITECTURE_AND_LLM_GUIDE.md   # Detailed architecture & extension guide
│   ├── README.md                    # Setup & quick start guide
│   └── ARCHITECTURE_OVERVIEW.md     # This file - high-level project structure
├── .gitignore                       # Git ignore rules
└── .git/                            # Git repository metadata

```

---

## 🔌 Technology Stack

### Backend

| Layer                | Technology              | Purpose                                |
| -------------------- | ----------------------- | -------------------------------------- |
| **Web Framework**    | FastAPI                 | RESTful API & WebSocket server         |
| **Database**         | SQLite + SQLAlchemy ORM | Persistent user & analysis storage     |
| **Migrations**       | Alembic                 | Schema versioning & database evolution |
| **Authentication**   | JWT + bcrypt            | Stateless user authentication          |
| **Validation**       | Pydantic                | Request/response schema validation     |
| **Execution Engine** | Python AST              | Step-by-step code simulation           |
| **Java Support**     | javalang                | Java AST parsing & execution           |
| **Testing**          | pytest                  | Unit & integration tests               |
| **Server**           | Uvicorn                 | ASGI server                            |
| **LLM Integration**  | httpx                   | HTTP client for LLM API calls          |

### Frontend

| Layer                | Technology    | Purpose                            |
| -------------------- | ------------- | ---------------------------------- |
| **Framework**        | Vue 3         | Reactive UI framework              |
| **State Management** | Pinia         | Centralized state store            |
| **Routing**          | Vue Router    | Client-side routing                |
| **Editor**           | Monaco Editor | Code syntax highlighting & editing |
| **HTTP Client**      | Axios         | REST API communication             |
| **Build Tool**       | Vite          | Fast module bundling & HMR         |
| **Styling**          | CSS 3         | Component styling                  |

---

## 📊 Data Model

### Users Table

```
users
├── id (PK)
├── email (UNIQUE)
├── hashed_password
├── name
├── created_at
└── updated_at
```

### Analyses Table

```
analyses
├── id (PK)
├── user_id (FK → users)
├── code (TEXT)
├── language (enum: python, java)
├── execution_trace (JSON)
├── big_o_estimate (TEXT)
├── status (enum: success, error, pending)
├── error_message (nullable)
├── created_at
└── updated_at
```

### AI Responses Table

```
ai_responses
├── id (PK)
├── analysis_id (FK → analyses)
├── provider (enum: anthropic, openai, ollama, xai)
├── explanation (TEXT)
├── tokens_used
├── cost_estimate
├── response_time_ms
├── prompt_type (VARCHAR)
├── created_at
└── updated_at
```

### Learning Curriculum Tables

```
languages
├── id (PK)
├── name
├── slug (UNIQUE)
├── description
├── icon
└── order_index

phases
├── id (PK)
├── language_id (FK → languages)
├── name
├── slug
├── level_order
└── description

topics
├── id (PK)
├── phase_id (FK → phases)
├── title
├── slug (UNIQUE)
├── content
├── syntax_example
├── live_example
├── challenge_desc
├── challenge_start
├── challenge_out
├── quiz_code
├── quiz_answer
├── difficulty
└── order_index

user_progress
├── id (PK)
├── user_id (FK → users)
├── topic_id (FK → topics)
└── completed_at
```

---

## 🔄 Request/Response Flow

### Code Analysis Flow (HTTP)

```
User Input Code
     ↓
[Frontend: DashboardView.vue]
     ↓
POST /api/analyze (Code, Language, UserID)
     ↓
[Backend: code.py route]
     ↓
analysis_service.analyze_code()
     ↓
language_adapter.simulate() → execution_trace
language_adapter.estimate_complexity() → big_o
ai_service.get_explanation() → ai_response
     ↓
Analysis stored in DB
     ↓
Response: {trace, complexity, explanation}
     ↓
[Frontend: ExecutionPlayback.vue]
     ↓
Display step-by-step execution
```

### WebSocket Interactive Execution Flow

```
User starts execution with input() call
     ↓
WebSocket connection opened
     ↓
/ws/{analysis_id}
     ↓
[Backend: ws.py route]
     ↓
Real-time step simulation
     ↓
Pause at input() → send "WAITING_FOR_INPUT"
     ↓
[Frontend: InputModal.vue shows input prompt]
     ↓
User submits input via WebSocket
     ↓
[Backend: Resume execution with input value]
     ↓
Continue simulation → send "STEP_UPDATE"
     ↓
[Frontend: Update playback UI]
     ↓
Execution complete → send "EXECUTION_COMPLETE"
```

### Authentication Flow

```
Register: email + password
     ↓
POST /api/register
     ↓
Hash password with bcrypt
     ↓
Store user in DB
     ↓

Login: email + password
     ↓
POST /api/login
     ↓
Verify bcrypt hash
     ↓
Generate JWT token
     ↓
Client stores token in localStorage
     ↓

Protected requests:
     ↓
Include Authorization: Bearer <token>
     ↓
deps.py validates & extracts user from token
     ↓
Route executes with authenticated user
```

---

## 🧩 Core Components Explained

### 1. Language Adapter Pattern

Each language has a standardized adapter following the `LanguageAdapter` base class:

```python
class LanguageAdapter(ABC):
    def validate(code: str) -> bool
    def simulate(code: str, **kwargs) -> ExecutionTrace
    def estimate_complexity(code: str) -> str
    def explain_step(step: Step) -> str
```

**Benefits:**

- Easy to add new languages (JavaScript, C++, Go, etc.)
- Consistent interface across languages
- Encapsulates language-specific logic

### 2. LLM Provider Factory Pattern

The `ai_service.py` uses the factory pattern to select the correct LLM:

```python
class LLMProvider(ABC):
    def generate(prompt: str) -> str

# Implementations: AnthropicProvider, OpenAIProvider, OllamaProvider, XAIProvider
```

**Supported Providers:**

- **Anthropic (Claude)** - High-quality multi-language model
- **OpenAI (GPT)** - Industry-standard LLM
- **Ollama** - Local, free, privacy-preserving inference
- **xAI (Grok)** - Alternative proprietary model

**Configuration:**

```bash
# .env file
LLM_PROVIDER=anthropic  # or openai, ollama, xai
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
OLLAMA_BASE_URL=http://localhost:11434
XAI_API_KEY=...
```

### 3. WebSocket Architecture

Located in `api/ws.py`:

- **Real-time execution** - Updates UI every step
- **Breakpoints** - Pause execution at specific lines
- **Interactive input** - Handle `input()` calls
- **Bidirectional communication** - Efficient server-client messaging

### 4. Repositories (Data Access)

- `user_repo.py` - User CRUD, auth lookup
- `analysis_repo.py` - Analysis history, filtering, aggregation

**Benefits:**

- Decouples business logic from database queries
- Easier testing (mock repositories)
- Centralized query logic

### 5. Services (Business Logic)

- `analysis_service.py` - Orchestrates code analysis pipeline
- `ai_service.py` - LLM provider selection & response handling

### 6. Execution Engine Details (Python)

#### Simulator (`languages/python/simulator.py`)

- Parses code into AST (Abstract Syntax Tree)
- Walks the AST node-by-node
- Maintains execution state: variables, call stack, environment
- Generates trace: each step includes code line, variable changes, output

**Supported Constructs:**

- Variables & assignments
- Loops (for, while) with state tracking
- Conditionals (if/elif/else)
- Function definitions & calls
- List, dict, set, string operations
- List/dict/set comprehensions
- Classes & object-oriented programming
- Generators & yield statements
- try/except error handling
- print() & input() statements

#### Complexity Estimation (`languages/python/complexity.py`)

- Analyzes loop nesting depth
- Detects recursive calls
- Estimates Big-O: O(1), O(n), O(n²), O(2ⁿ), O(log n), etc.
- Provides reasoning

#### Explainer (`languages/python/explainer.py`)

- Converts each step into natural language
- Explains variable changes, outputs, control flow decisions

### 7. Frontend Architecture

#### Router (`router/index.js`)

```javascript
/login - LoginView (public)
/register - RegisterView (public)
/dashboard - DashboardView (protected)
/history - HistoryView (protected)
```

#### State Management (Pinia)

- Auth store: JWT token, current user
- Analysis store: Current analysis, execution trace, playback state

#### Components

- **MonacoEditor** - Syntax-highlighted code input
- **ExecutionPlayback** - Step-by-step playback controls & visualization
- **InputModal** - Interactive input during WebSocket execution

#### API Client (`api.js`)

- Centralized Axios instance with interceptors
- Automatic JWT injection in headers
- Error handling & token refresh

---

## 🔐 Security Features

1. **JWT Authentication**
   - Tokens issued on login
   - Stored in localStorage (frontend)
   - Validated on protected routes (backend)
   - Auto-refresh on expiry

2. **Password Security**
   - Bcrypt hashing with salt
   - Never stored in plaintext

3. **CORS**
   - Whitelist trusted origins
   - Configurable in `config.py`

4. **Code Validation**
   - AST parsing validates syntax
   - Prevents arbitrary code execution
   - Sandboxed simulation environment

5. **Database Security**
   - User IDs in JWT tied to analyses
   - Users can only view their own analyses
   - SQL injection prevention via SQLAlchemy ORM

---

## 🚀 Key Workflows

### Adding a New Language

**Status**: Currently only **Python** is fully supported. Java has partial support.

1. **Create language folder**: `backend/app/languages/newlang/`
2. **Implement adapter**:
   ```python
   # adapter.py
   class NewLangAdapter(LanguageAdapter):
       def validate(code): ...
       def simulate(code): ...
       def estimate_complexity(code): ...
       def explain_step(step): ...
   ```
3. **Register in registry**: `languages/registry.py`
4. **Test with frontend**: Dropdown will auto-include new language

**Note**: JavaScript is NOT currently supported, despite earlier planning.

### Adding LLM Provider

1. **Create provider class**:
   ```python
   # llm/providers/newprovider_provider.py
   class NewProviderProvider(LLMProvider):
       def generate(prompt): ...
   ```
2. **Register in factory**: `llm/factory.py`
3. **Add environment variable**: `.env` + `.env.example`
4. **Test with analysis endpoint**

### Database Migrations

1. **Schema change** in `models/`
2. **Generate migration**:
   ```bash
   alembic revision --autogenerate -m "description"
   ```
3. **Review & apply**:
   ```bash
   alembic upgrade head
   ```

---

## 📈 Development Phases Summary

| Phase | Focus                                  | Status      |
| ----- | -------------------------------------- | ----------- |
| 1     | Environment & DB Setup                 | ✅ Complete |
| 2     | Core Execution Engine                  | ✅ Complete |
| 3     | API & Backend Logic                    | ✅ Complete |
| 4     | Frontend UI                            | ✅ Complete |
| 5     | Integration & Polish                   | ✅ Complete |
| 6     | Engine Expansion (OOP, Comprehensions) | ✅ Complete |
| 7     | Bug Fixes & UI Polish                  | ✅ Complete |
| 8     | WebSocket & Interactive Execution      | ✅ Complete |
| 9     | Multi-Language Support Foundation      | ✅ Complete |
| 10    | AI Integration & Provider Factory      | ✅ Complete |
| 11    | Learning Curriculum Data Foundation    | ✅ Complete |

---

## 🛠️ Development Setup

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

**Access:**

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- API Docs: `http://localhost:8000/docs`

---

## 📝 Environment Variables

**Backend (`.env`)**

```
DATABASE_URL=sqlite:///codelume.db
JWT_SECRET=your-secret-key
JWT_ALGORITHM=HS256
CORS_ORIGINS=["http://localhost:5173"]
APP_NAME=CodeLume
APP_VERSION=1.0.0
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

**Frontend (implicit, uses API on localhost:8000)**

---

## 📚 Additional Resources

- **Detailed Architecture**: See `CODELUME_ARCHITECTURE_AND_LLM_GUIDE.md`
- **Phase Documentation**: `Phase1_Doc.md` through `Phase10_AI_Integration.md`
- **Setup Guide**: `README.md`
- **API Documentation**: Visit `http://localhost:8000/docs` (Swagger UI)

---

## 🎯 Next Steps for Extension

1. **Add JavaScript/TypeScript Support** - Implement JS adapter with Acorn parser
2. **Enhance UI** - Dark mode, code themes, export results
3. **Advanced Analytics** - Code complexity metrics, performance insights
4. **Collaboration** - Share analyses, live code session pairs
5. **Mobile App** - React Native or Flutter wrapper
6. **Advanced LLM Features** - Fine-tuning, custom prompts, batch processing

---

**Last Updated**: June 7, 2026  
**Project**: CodeLume - Full-Stack Code Visualizer  
**Repository**: Swayam-Ghimire/Code_Lume
