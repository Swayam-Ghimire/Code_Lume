# CodeLume - Context for Claude & AI Development

**Project**: CodeLume - Full-Stack Python Code Visualizer  
**Repository**: Swayam-Ghimire/Code_Lume  
**Last Updated**: June 10, 2026

---

## 🎯 What is CodeLume?

CodeLume is a web-based code visualization tool that:

- Takes source code as input (Python, Java)
- Parses and validates syntax in real-time
- Simulates step-by-step execution with variable state tracking
- Provides natural language explanations for each step
- Estimates Big-O time complexity
- Integrates with multiple LLM providers (Anthropic, OpenAI, Ollama, xAI)
- Features WebSocket-based interactive execution with breakpoints and user input
- Maintains user accounts with analysis history

**Key insight**: This is NOT just a code executor—it's a _step-through debugger_ that tracks and explains every variable change, loop iteration, and control flow decision.

---

## 🏗️ Architecture at a Glance

```
┌─────────────────────────────────────────────────────────────┐
│                      Vue 3 Frontend                          │
│  (Monaco Editor, Execution Playback, WebSocket UI)          │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP + WebSocket
┌──────────────────────▼──────────────────────────────────────┐
│                      FastAPI Backend                         │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ API Routes (auth, code, ws)                            │ │
│  │  └─ Depends on Services & Repositories                 │ │
│  ├────────────────────────────────────────────────────────┤ │
│  │ Services: analysis_service, ai_service                 │ │
│  │  └─ Orchestrate execution, complexity, AI explain      │ │
│  ├────────────────────────────────────────────────────────┤ │
│  │ Language Adapters (Python, Java)           │ │
│  │  ├─ simulator.py: AST walk → execution trace           │ │
│  │  ├─ complexity.py: Big-O estimation                    │ │
│  │  ├─ explainer.py: Natural language generation          │ │
│  │  └─ adapter.py: Interface implementation               │ │
│  ├────────────────────────────────────────────────────────┤ │
│  │ LLM Providers (Factory Pattern)                         │ │
│  │  ├─ anthropic_provider.py (Claude)                     │ │
│  │  ├─ openai_provider.py (GPT)                           │ │
│  │  ├─ ollama_provider.py (Local inference)               │ │
│  │  └─ xai_provider.py (Grok)                             │ │
│  ├────────────────────────────────────────────────────────┤ │
│  │ Database (SQLAlchemy ORM + SQLite)                     │ │
│  │  ├─ users, analyses, ai_responses                      │ │
│  │  └─ Migrations managed by Alembic                      │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## 📂 Key Files & Their Responsibilities

### Backend Core Files

**`backend/app/main.py`** (39 lines)

- FastAPI app initialization
- CORS configuration
- Router registration (auth, code, ws)
- Health check endpoint

**`backend/app/api/code.py`** (Entry point for code analysis)

- `GET /code/languages` - List supported languages
- `POST /code/validate` - Real-time syntax validation
- `POST /code/analyze` - Full code analysis with persistence
- `GET /code/analyses` - User's past analyses
- `GET /code/analyses/{id}` - Retrieve specific analysis
- Routes depend on:
  - `analysis_service` (orchestration)
  - `analysis_repo` (database access)
  - `get_current_user` (auth guard)

**`backend/app/api/ws.py`** (WebSocket handler)

- `/ws/{analysis_id}` - Real-time execution endpoint
- Handles step-by-step simulation with user input
- Sends `STEP_UPDATE`, `WAITING_FOR_INPUT`, `EXECUTION_COMPLETE` events
- Receives user input, resumes execution

**`backend/app/api/deps.py`** (Dependency injection)

- `get_db()` - Database session provider
- `get_current_user()` - JWT token validation & user extraction
- Route guards for protected endpoints

**`backend/app/api/auth.py`** (User authentication)

- `POST /auth/register` - User registration with bcrypt
- `POST /auth/login` - Login, returns JWT
- `POST /auth/refresh` - Token refresh

---

### Language Execution Layer

**`backend/app/languages/base.py`** (Abstract base class)

```python
class LanguageAdapter(ABC):
    def validate(code: str) -> bool
    def simulate(code: str) -> ExecutionTrace
    def estimate_complexity(code: str) -> str
    def explain_step(step: Step) -> str
```

All language modules implement this interface.

**`backend/app/languages/registry.py`** (Language registration)

- `get_adapter(language: str)` - Returns the appropriate adapter
- `is_supported(language: str)` - Checks if language is available
- `list_languages()` - Returns all registered languages

**`backend/app/languages/python/simulator.py`** (Core execution engine)

- `simulate(source: str) -> List[Step]` - Main entry point
- Parses Python code into AST
- Walks AST node-by-node, tracking variable state
- Generates a trace of steps with:
  - `line`: Line number
  - `code`: Source code line
  - `variables`: Snapshot of all variables
  - `output`: Captured print() output
  - `explanation`: Natural language description
- Supported constructs:
  - Assignments, arithmetic, string operations
  - for/while loops (bounded by MAX_LOOP_ITERATIONS=200)
  - if/elif/else conditionals
  - Function definitions & calls
  - List/dict/set/generator comprehensions
  - Classes & OOP (basic)
  - try/except error handling
  - print() & input() statements
  - Built-in methods (append, pop, keys, values, etc.)

**Key Classes in Simulator:**

- `_SimObject` - Represents user-defined class instances
- `ExecutionState` - Tracks variables, call stack, output buffer
- `Step` - Single execution step (line, variables, explanation)

**`backend/app/languages/python/complexity.py`** (Big-O estimation)

- Analyzes loop nesting depth
- Detects recursive calls
- Returns Big-O estimate: O(1), O(n), O(n²), O(2ⁿ), O(log n), O(n log n)
- Provides reasoning text

**`backend/app/languages/python/explainer.py`** (Step explanations)

- Takes a Step and generates natural language description
- Converts variable changes to prose
- Explains control flow decisions
- Used by both synchronous analysis and WebSocket flows

**`backend/app/languages/java/`** & **`javascript/`** (Future extensions)

- Java: Uses `javalang` parser, similar structure to Python
- JavaScript: Placeholder for future implementation

---

### AI Integration Layer

**`backend/app/llm/factory.py`** (Provider selection)

```python
def get_llm_provider() -> LLMProvider:
    provider_name = settings.LLM_PROVIDER
    # Returns: AnthropicProvider | OpenAIProvider | OllamaProvider | XAIProvider
```

Uses environment variable to select provider at startup.

**`backend/app/llm/base.py`** (Abstract LLM interface)

```python
class LLMProvider(ABC):
    async def generate(prompt: str) -> str
```

**`backend/app/llm/providers/`** (Implementations)

- **anthropic_provider.py** - Uses `anthropic` SDK for Claude
- **openai_provider.py** - Uses OpenAI SDK or compatible (e.g., OpenRouter)
- **ollama_provider.py** - Local inference via HTTP calls to Ollama
- **xai_provider.py** - xAI Grok via HTTP calls

**`backend/app/llm/prompt_templates.py`** (Prompt generation)

- Templates for:
  - Code explanation (what does this code do?)
  - Step explanation (what happened in this step?)
  - Complexity estimation (why is this O(n²)?)
  - Bug detection (any issues with this code?)

**`backend/app/services/ai_service.py`** (AI orchestration)

- `generate_ai_explanation(code, trace, analysis_type)` - Main entry point
- Selects provider, constructs prompt, calls LLM
- Handles errors gracefully (returns empty if LLM unavailable)
- Stores response in database for history

---

### Data & Business Logic

**`backend/app/models/`** (SQLAlchemy ORM)

- **user.py** - User(id, email, hashed_password, name, created_at, updated_at)
- **analysis.py** - Analysis(id, user_id, code, language, execution_trace, big_o, status, error_message)
- **ai_response.py** - AIResponse(id, analysis_id, provider, explanation, tokens_used, response_time_ms)

**`backend/app/repositories/`** (Data access layer)

- **user_repo.py** - User CRUD, authentication lookups
- **analysis_repo.py** - Analysis CRUD, filtering by user, pagination

**`backend/app/services/`** (Business logic orchestration)

- **analysis_service.py**
  - `validate_syntax(code, language)` - Calls language adapter
  - `analyze_code(code, language, user)` - Orchestrates: simulate → estimate_complexity → explain → persist
  - Handles error cases gracefully
- **ai_service.py**
  - `get_provider_status()` - Returns which LLM is configured
  - `generate_ai_explanation(code, trace)` - Calls LLM provider

**`backend/app/schemas/`** (Pydantic request/response models)

- **code.py** - CodeInput, ValidationResult, AnalyzeInput, AnalyzeResult
- **user.py** - UserCreate, UserLogin, TokenResponse
- **analysis.py** - AnalysisCreate, AnalysisOut

**`backend/app/core/`** (Configuration & infrastructure)

- **config.py** - Settings class (loads from .env)
  - LLM_PROVIDER, ANTHROPIC_API_KEY, OPENAI_API_KEY, etc.
  - DATABASE_URL, JWT_SECRET, CORS_ORIGINS
- **database.py** - SQLAlchemy engine, session, Base class
- **security.py** - JWT token creation/validation, password hashing

---

### Frontend Key Files

**`frontend/src/api.js`** (HTTP/WebSocket client)

- Axios instance with JWT interceptor
- Methods for:
  - `login(email, password)` → JWT token
  - `register(email, name, password)` → User
  - `analyzeCode(code, language)` → Analysis result
  - `getAnalyses()` → User's past analyses
  - `executeWithWebSocket(code)` → WebSocket connection
- Auto-injects `Authorization: Bearer <token>` header

**`frontend/src/router/index.js`** (Vue Router)

- Public routes: `/login`, `/register`
- Protected routes: `/dashboard`, `/history`
- Route guards: Check JWT before allowing access

**`frontend/src/components/MonacoEditor.vue`** (Code editor)

- Syntax-highlighted code input using Monaco Editor
- Language selection dropdown (populated from `/code/languages`)
- Real-time validation as user types (debounced 500ms)
- Submit button to trigger analysis

**`frontend/src/components/ExecutionPlayback.vue`** (Execution visualization)

- Step-by-step playback controls (play, pause, next, previous)
- Displays current step:
  - Source code line
  - Variable state snapshot
  - Output captured from print()
  - Natural language explanation
- Timeline slider to jump to specific step
- Big-O estimate display

**`frontend/src/components/InputModal.vue`** (Interactive input)

- Modal that appears when execution reaches `input()` call
- Text input field
- Submit button that sends input via WebSocket

**`frontend/src/composables/useWebSocketAnalyzer.js`** (WebSocket logic)

- Establishes WebSocket connection to `/ws/{analysis_id}`
- Listens for events: `STEP_UPDATE`, `WAITING_FOR_INPUT`, `EXECUTION_COMPLETE`
- Sends user input when available
- Updates playback state in real-time

**`frontend/src/views/`** (Page-level components)

- **DashboardView.vue** - Main editor & analysis interface
  - Includes MonacoEditor, ExecutionPlayback, InputModal
- **HistoryView.vue** - List of past analyses
- **LoginView.vue** - Login form
- **RegisterView.vue** - Registration form

---

## 🔄 Execution Flow (HTTP Analysis)

**IMPORTANT**: Step explanations are **NOT AI-powered**. They are rule-based and instant.

```
1. User types Python code in MonacoEditor
   → Frontend emits "code-changed" event (debounced 500ms)

2. MonacoEditor calls POST /code/validate
   → Backend: analysis_service.validate_syntax()
   → Response: {valid: true/false, error?: string}

3. User clicks "Analyze" button
   → Frontend: POST /code/analyze with code & language & ai_mode?
   → Backend router receives request, authenticates user

4. Backend: analysis_service.analyze_code()
   a) Get language adapter
   b) Call adapter.simulate(code)
      → Walks AST, generates execution trace
      → Each step includes explanation from explainer.py (RULE-BASED, NOT AI)
      → Example: "Assigned 5 to i" (deterministic text, no AI)
   c) Call adapter.estimate_complexity(code)
      → Analyzes loops, returns Big-O
   d) Persist to database:
      - Analysis row with trace (including rule-based explanations) & big_o
   e) IF ai_mode=true, call ai_service.generate_ai_explanation()
      → This explains the ENTIRE TRACE at once (batch)
      → This is SEPARATE from step explanations
      → Creates a high-level summary, not per-step explanations
      → Example: "This sorts an array using bubble sort, making it O(n²)"
   f) Optionally, persist AIResponse row

5. Backend returns: {
     trace: [{line, code, variables, explanation: "rule-based", ...}],
     big_o: "O(n)",
     overall_ai_explanation: "..." (if ai_mode=true)
   }

6. Frontend: ExecutionPlayback receives response
   → Renders playback controls & step visualization
   → Shows rule-based explanations for each step
   → Shows overall AI explanation at top/bottom (if provided)

7. User interacts with playback UI
   → Clicks "next step" → UI updates to next step in trace
```

**Current Limitation**: 
- Each step has a rule-based explanation (generic, deterministic)
- Overall code explanation is AI-powered (but single summary, not per-step)
- AI does NOT explain individual steps

**Future Improvement**: Integrate AI for intelligent per-step explanations (see AI_INTEGRATION_IMPROVEMENTS.md)

---

## 🔄 WebSocket Flow (Interactive Execution)

```
1. Code reaches input() call during simulation
   → Server pauses execution, sends WAITING_FOR_INPUT event

2. Frontend: InputModal displays with input prompt

3. User types input & clicks Submit
   → Frontend sends input via WebSocket

4. Backend: Resume simulation with input value
   → Replace input() result with user's value
   → Continue execution

5. Server sends STEP_UPDATE events as simulation progresses
   → Each event contains step snapshot

6. Execution completes
   → Server sends EXECUTION_COMPLETE event
   → Frontend closes WebSocket, shows final trace
```

---

## 🔐 Authentication Flow

```
Registration:
  Frontend: POST /auth/register {email, name, password}
  → Backend: Hash password, create User, return success

Login:
  Frontend: POST /auth/login {email, password}
  → Backend: Verify bcrypt hash, generate JWT, return token
  → Frontend: Store token in localStorage

Protected Request:
  Frontend: Include Authorization: Bearer <token> header
  → Backend: deps.get_current_user() validates token
  → If valid, extract user_id from token payload
  → If expired or invalid, return 401 Unauthorized
```

---

## 🎯 Key Design Patterns

### 1. Language Adapter Pattern

**Problem**: Support multiple programming languages with different parsers/syntax.  
**Solution**: Abstract `LanguageAdapter` base class. Each language implements:

- `validate()` - Syntax validation
- `simulate()` - Step-by-step execution
- `estimate_complexity()` - Big-O analysis
- `explain_step()` - Natural language

**Benefits**: Easy to add new languages (just implement the interface).

### 2. LLM Provider Factory Pattern

**Problem**: Support multiple LLM providers (Anthropic, OpenAI, Ollama, xAI) with different APIs.  
**Solution**: Abstract `LLMProvider` base class. Each provider implements `generate(prompt)`.  
Factory function selects provider based on environment variable.

**Benefits**: Swap providers by changing `.env` variable. Easy to add new providers.

### 3. Repository Pattern

**Problem**: Decouple business logic from database queries.  
**Solution**: Repository classes (`UserRepo`, `AnalysisRepo`) encapsulate all database operations.

**Benefits**: Testable (mock repos), centralized queries, easier to refactor.

### 4. Service Layer Pattern

**Problem**: Business logic should be independent of HTTP routes.  
**Solution**: Services (`analysis_service`, `ai_service`) contain orchestration logic. Routes depend on services.

**Benefits**: Reusable in WebSocket handlers, batch jobs, etc.

---

## 🛠️ Common Tasks & How To Do Them

### Adding a New Language

1. **Create adapter directory**:

   ```
   backend/app/languages/newlang/
   ├── adapter.py
   ├── simulator.py
   ├── complexity.py
   ├── explainer.py
   └── __init__.py
   ```

2. **Implement base class**:

   ```python
   # adapter.py
   from app.languages.base import LanguageAdapter

   class NewLangAdapter(LanguageAdapter):
       def validate(self, code: str) -> bool:
           # Parse code, return True if valid

       def simulate(self, code: str) -> list[dict]:
           # Return list of step dicts

       def estimate_complexity(self, code: str) -> str:
           # Return Big-O string

       def explain_step(self, step: dict) -> str:
           # Return natural language explanation
   ```

3. **Register in registry**:

   ```python
   # languages/registry.py
   LANGUAGE_ADAPTERS = {
       "python": PythonAdapter(),
       "java": JavaAdapter(),
       "newlang": NewLangAdapter(),  # Add this
   }
   ```

4. **Frontend will auto-detect** language via `/code/languages` endpoint.

### Adding a New LLM Provider

1. **Create provider file**:

   ```python
   # llm/providers/newprovider_provider.py
   from app.llm.base import LLMProvider

   class NewProviderProvider(LLMProvider):
       async def generate(self, prompt: str) -> str:
           # Make API call to new provider
           # Return generated text
   ```

2. **Register in factory**:

   ```python
   # llm/factory.py
   def get_llm_provider() -> LLMProvider:
       if settings.LLM_PROVIDER == "newprovider":
           return NewProviderProvider()
       # ... other providers
   ```

3. **Add environment variables**:

   ```bash
   # .env
   LLM_PROVIDER=newprovider
   NEWPROVIDER_API_KEY=...
   ```

4. **Update `.env.example`** for documentation.

### Running the Full Stack Locally

```bash
# Backend
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Then visit `http://localhost:5173` in browser.

---

## 📊 Database Schema (Simple Version)

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    email VARCHAR UNIQUE NOT NULL,
    hashed_password VARCHAR NOT NULL,
    name VARCHAR,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE analyses (
    id INTEGER PRIMARY KEY,
    user_id INTEGER FOREIGN KEY REFERENCES users(id),
    code TEXT NOT NULL,
    language VARCHAR NOT NULL,
    execution_trace JSON NOT NULL,  -- Contains steps with RULE-BASED explanations
    big_o_estimate VARCHAR,
    status VARCHAR,  -- success, error, pending
    error_message VARCHAR,
    ai_enabled BOOLEAN,  -- Whether AI explanation was generated
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE ai_responses (
    id INTEGER PRIMARY KEY,
    analysis_id INTEGER FOREIGN KEY REFERENCES analyses(id),
    provider VARCHAR,
    explanation TEXT,
    tokens_used INTEGER,
    response_time_ms INTEGER,
    prompt_type VARCHAR, -- e.g., 'trace', 'concept_detect'
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE languages (
    id INTEGER PRIMARY KEY,
    name VARCHAR,
    slug VARCHAR UNIQUE,
    description TEXT,
    icon VARCHAR,
    order_index INTEGER
);

CREATE TABLE phases (
    id INTEGER PRIMARY KEY,
    language_id INTEGER FOREIGN KEY REFERENCES languages(id),
    name VARCHAR,
    slug VARCHAR,
    level_order INTEGER,
    description TEXT
);

CREATE TABLE topics (
    id INTEGER PRIMARY KEY,
    phase_id INTEGER FOREIGN KEY REFERENCES phases(id),
    title VARCHAR,
    slug VARCHAR UNIQUE,
    content TEXT,
    syntax_example TEXT,
    live_example TEXT,
    challenge_desc TEXT,
    challenge_start TEXT,
    challenge_out TEXT,
    quiz_code TEXT,
    quiz_answer TEXT,
    difficulty VARCHAR,
    order_index INTEGER
);

CREATE TABLE user_progress (
    id INTEGER PRIMARY KEY,
    user_id INTEGER FOREIGN KEY REFERENCES users(id),
    topic_id INTEGER FOREIGN KEY REFERENCES topics(id),
    completed_at TIMESTAMP
);
```

**Important**: 
- `execution_trace` JSON contains rule-based step explanations
- `ai_responses` table contains a SINGLE overall explanation, not per-step

---

## ⚙️ Configuration (Environment Variables)

**Backend `.env`**:

```bash
# App
APP_NAME=CodeLume
APP_VERSION=1.0.0
DEBUG=True

# Database
DATABASE_URL=sqlite:///./codelume.db

# JWT
SECRET_KEY=your-super-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# CORS
CORS_ORIGINS=["http://localhost:5173", "http://localhost:3000"]

# LLM Provider (one of: anthropic, openai, xai, ollama, or leave empty)
LLM_PROVIDER=anthropic

# Provider-specific keys
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
XAI_API_KEY=...
OLLAMA_BASE_URL=http://localhost:11434
```

---

## 🐛 Debugging Tips

1. **Backend logs**: Run with `--reload` flag, watch console output
2. **Frontend logs**: Browser DevTools Console
3. **WebSocket debugging**: Use DevTools → Network tab → WS filter
4. **Database inspection**: Use SQLite browser, or `sqlite3 backend/codelume.db`
5. **API testing**: Visit `http://localhost:8000/docs` for Swagger UI

---

## 📈 Development Phases

| Phase | Focus                                          | Status |
| ----- | ---------------------------------------------- | ------ |
| 1-5   | Basic setup, execution engine, API, frontend   | ✅     |
| 6     | Advanced Python features (OOP, comprehensions) | ✅     |
| 7     | Bug fixes & UI polish                          | ✅     |
| 8     | WebSocket interactivity                        | ✅     |
| 9     | Multi-language foundation (Java, etc.)         | ✅     |
| 10    | LLM provider factory & integration             | ✅     |
| 11    | CodeLume Learning Curriculum Data Foundation   | ✅     |

---


## 📖 External References

- **FastAPI**: https://fastapi.tiangolo.com
- **SQLAlchemy**: https://www.sqlalchemy.org
- **Vue 3**: https://vuejs.org
- **Monaco Editor**: https://microsoft.github.io/monaco-editor
- **Alembic**: https://alembic.sqlalchemy.org
- **JWT**: https://jwt.io

---

## 📝 Notes for Developers

- **Code is heavily commented** - Explanations for each major section
- **Tests are available** - Located in `backend/tests/`
- **Database migrations are tracked** - Use `alembic` for schema changes
- **LLM calls are optional** - App works fine without them (graceful fallback)
- **WebSocket is asynchronous** - Handles real-time step updates efficiently
- **Performance is optimized** - Loop iteration caps, string truncation, collection size limits

---

**Created**: June 7, 2026  
**For**: AI assistants, new developers, system documentation  
**Questions?**: Refer to `CODELUME_ARCHITECTURE_AND_LLM_GUIDE.md` for deeper details
