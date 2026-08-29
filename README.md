# 🚀 DevFlow AI — AI-Powered SDLC Assistant

> An AI-powered platform that helps software teams manage the Software Development Lifecycle — from requirements and planning to coding, testing, code review, and documentation.

## ✨ Features

* 📝 **Requirement Generation** — Convert ideas into structured requirements and user stories.
* 📊 **UML Generation** — Generate system and sequence diagrams from requirements.
* 🏃 **Sprint Planning** — Automatically organize user stories into development sprints.
* 💻 **AI Code Generation** — Generate backend APIs and React components.
* 🧪 **Test Generation** — Create test cases from requirements and source code.
* 🔍 **AI Code Review** — Analyze GitHub pull requests for bugs, security issues, and code quality.
* 📚 **Documentation** — Generate technical and API documentation.
* 🧠 **RAG Knowledge Base** — Chat with project documents, code, GitHub repositories, and Slack conversations.

## 🏗️ Architecture

```text
React + TypeScript
        ↓
     FastAPI
        ↓
 ┌──────┼────────┐
 ↓      ↓        ↓
PostgreSQL Qdrant AI Agents
              ↓
        OpenAI / Gemini
              ↓
       RAG + LLM Workflows
```

## 🛠️ Tech Stack

| Category       | Technologies                    |
| -------------- | ------------------------------- |
| Frontend       | React, TypeScript, Tailwind CSS |
| Backend        | Python, FastAPI                 |
| Database       | PostgreSQL                      |
| Vector DB      | Qdrant                          |
| AI             | OpenAI / Gemini, LangChain      |
| Authentication | JWT, OAuth 2.0                  |
| Integrations   | GitHub, Slack                   |
| Deployment     | Docker, AWS, Vercel             |

## 🧠 RAG Workflow

```text
Documents / GitHub / Slack
          ↓
     Chunking + Embeddings
          ↓
        Qdrant
          ↓
    Semantic Retrieval
          ↓
       LLM + Context
          ↓
     Grounded Answer
```

## 🚀 Getting Started

```bash
git clone https://github.com/your-username/devflow-ai.git
cd devflow-ai
docker compose up --build
```

Create a `.env` file with your API keys:

```env
DATABASE_URL=your_database_url
QDRANT_URL=your_qdrant_url
OPENAI_API_KEY=your_api_key
GEMINI_API_KEY=your_api_key
JWT_SECRET=your_secret
```

API documentation:

```text
http://localhost:8000/docs
```

## 🎯 Goal

DevFlow AI aims to bring **AI-assisted software engineering into one platform**, combining LLMs, RAG, AI agents, developer tools, and modern full-stack architecture.

## 👨‍💻 Author

**Rajdeep Rathore**
B.Tech CSE | AI/ML & Full-Stack Development

⭐ If you find this project useful, consider starring the repository.
