# Phase 10: Real AI Integration — CodeLume

This document summarizes the architecture, setup, and usage of the AI Insights integration built during Phase 10.

## 🏗️ Architecture Overview

The system uses a **Factory Pattern** to decouple the backend service layer from specific AI vendors. This means the core analysis pipeline doesn't care whether you're using OpenAI, Anthropic, or an open-source model running locally — they all share the exact same interface.

All vendor-specific logic is isolated inside `backend/app/llm/providers/`.

### Supported Providers
1. **OpenAI**: Supports GPT models (and is 100% compatible with API aggregators like **OpenRouter** or **Azure OpenAI**).
2. **Anthropic**: Supports the Claude 3 family using their specific Messages API.
3. **xAI (Grok)**: Supports Grok using an OpenAI-compatible interface.
4. **Ollama**: Supports local, offline, fully-private inference with zero API keys required (e.g., `codellama`, `llama3`).

**Zero Heavy SDKs:** All LLM communication is done directly via standard HTTP requests (`httpx`). This prevents massive dependency bloat from vendor-specific libraries.

---

## ⚙️ How to Configure AI Providers

By default, if no provider is configured, the system degrades gracefully. To activate AI Insights, configure your `backend/.env` file.

### Option A: Local / Free Offline AI (Ollama)
1. Install [Ollama](https://ollama.com/) on your machine.
2. Open your terminal and download a coding model:
   ```bash
   ollama pull codellama
   ```
3. Update `backend/.env`:
   ```dotenv
   LLM_PROVIDER=ollama
   LLM_MODEL=codellama
   OLLAMA_BASE_URL=http://localhost:11434
   ```

### Option B: OpenRouter (Access to 100+ Models)
Because OpenRouter uses the OpenAI API standard, you can use the built-in OpenAI provider by simply changing the Base URL.
Update `backend/.env`:
```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-or-v1-YOUR_OPENROUTER_KEY
OPENAI_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=anthropic/claude-3.5-sonnet
```

### Option C: Official OpenAI
```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-YOUR_OPENAI_KEY
LLM_MODEL=gpt-4o-mini
```

---

## 🐛 Frontend Integration & JWT Expiry

### The `POST /code/ai-explain` Endpoint
Unlike basic code execution which streams over WebSockets, the AI explanation generation is heavy and takes several seconds. Therefore:
1. The WebSocket handles raw code execution.
2. Upon successful execution, the frontend automatically fires an HTTP `POST` request to `/code/ai-explain` to fetch the summary if "AI Insights" is toggled **ON**.

### Strict Session Expiration
During Phase 12, we also implemented strict JWT token expiration checking on the frontend routing level.
- Tokens issued by the backend last exactly 24 hours.
- `localStorage` remembers the token, but **the Vue router decodes the JWT explicitly** (`isTokenExpired()` in `router/index.js`).
- If you start the app and your token is older than 24 hours, the frontend safely wipes the local state and forces an immediate redirect to the Login screen.
