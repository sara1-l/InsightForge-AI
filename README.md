# 🚀 InsightForge AI
### AI-Powered Research & Knowledge Intelligence Platform

InsightForge AI is a full-stack AI-powered research assistant designed to help students, researchers, and professionals discover, analyze, compare, and understand information from multiple documents and online research sources.

Unlike traditional "Chat with PDF" applications, InsightForge AI provides a complete research workspace featuring Retrieval-Augmented Generation (RAG), semantic search, OCR, AI-powered report generation, research discovery, autonomous AI agents, explainability, and analytics.

---

## 📌 Problem Statement

Researchers often spend significant time searching for relevant papers, extracting information, comparing multiple documents, identifying research gaps, and preparing literature reviews.

InsightForge AI simplifies this workflow by providing a unified AI-powered platform that can:

- Discover research papers and technical resources.
- Analyze multiple documents simultaneously.
- Perform semantic search across uploaded knowledge.
- Generate AI-powered reports and literature reviews.
- Explain AI responses using citations and confidence scores.
- Organize research in a collaborative workspace.

---

# ✨ Key Features

## 📂 Research Workspace

- User Authentication
- Project Management
- Research Workspace
- Document Organization
- Notes
- Bookmarks
- Tags
- Reading Progress

---

## 📄 Document Intelligence

Supports:

- PDF
- DOCX
- TXT
- CSV
- XLSX
- OCR-based scanned PDFs

Features:

- OCR Extraction
- Metadata Extraction
- Table Extraction
- Multi-document Processing
- Automatic Chunking
- Embedding Generation

---

## 🔍 AI Search & Retrieval

- Semantic Search
- Vector Search (pgvector)
- Retrieval-Augmented Generation (RAG)
- Multi-document Retrieval
- Context-aware Search
- Citation-based Answers

---

## 🤖 AI Research Assistant

- AI Research Chat
- Multi-document Question Answering
- AI Research Agent
- Cross-document Analysis
- Methodology Extraction
- Research Gap Detection
- Trend Analysis
- Future Scope Suggestions

---

## 🌍 Research Discovery

Discover information from:

- Semantic Scholar
- CORE
- GitHub
- Crossref
- arXiv
- News Sources

Import discovered resources directly into projects.

---

## 📑 AI Report Generation

Generate:

- Research Reports
- Literature Reviews
- Executive Summaries
- AI Insights
- Comparative Reports

Export:

- PDF
- DOCX

---

## 📊 AI Analytics

- Project Analytics
- AI Usage Statistics
- Retrieval Metrics
- Document Health
- Confidence Scores
- Project Timeline

---

## 🛡 AI Explainability

Every AI response includes:

- Confidence Score
- Evidence Strength
- Citation Coverage
- Source Inspector
- Retrieval Information
- Hallucination Warning
- Trust Panel

---

## 🛠 Developer Tools

- Debug Console
- Retrieval Visualization
- AI Pipeline Viewer
- Performance Metrics
- Token Usage
- Cost Estimation

---

# 🏗 Tech Stack

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- React Router
- React Query
- Framer Motion
- Recharts
- shadcn/ui

### Backend

- FastAPI
- Python
- SQLAlchemy
- Alembic
- Pydantic

### Database

- PostgreSQL
- pgvector

### AI & NLP

- OpenRouter
- Sentence Transformers
- LangChain
- OCR
- RAG
- Semantic Search

### Document Processing

- PyMuPDF
- pdfplumber
- python-docx
- pandas
- openpyxl
- OCR Engine

---

# 🏛 System Architecture

```
                    User
                      │
             React + Vite Frontend
                      │
             FastAPI REST Backend
                      │
    ┌─────────────────┼─────────────────┐
    │                 │                 │
 Authentication   AI Services     Discovery APIs
    │                 │                 │
 OCR → Extraction → Chunking → Embeddings
                      │
                PostgreSQL + pgvector
                      │
               Semantic Retrieval
                      │
                 OpenRouter LLM
                      │
               AI Generated Response
```

---

# 📸 Screenshots

> Add screenshots here

- Landing Page
- Dashboard
- Upload Documents
- Semantic Search
- Research Chat
- Research Discovery
- AI Reports
- AI Analytics
- AI Agent
- Explainability Panel

---

# 📁 Project Structure

```
InsightForge-AI

├── backend
├── frontend
├── docs
├── storage
├── docker-compose.yml
├── README.md
└── .env.example
```

---

# 🚀 Installation

## Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/InsightForge-AI.git

cd InsightForge-AI
```

---

## Backend

```bash
cd backend

python -m venv .venv

source .venv/bin/activate
# Windows:
# .venv\Scripts\activate

pip install -r requirements.txt
```

---

## Frontend

```bash
cd frontend

npm install

npm run dev
```

---

## Environment Variables

Create `.env`

Example:

```env
DATABASE_URL=

OPENROUTER_API_KEY=

JWT_SECRET_KEY=

SEMANTIC_SCHOLAR_API_KEY=

CORE_API_KEY=

NEWS_API_KEY=

GITHUB_API_TOKEN=
```

---

# 🧠 AI Workflow

```
Upload Documents

↓

OCR & Extraction

↓

Chunking

↓

Embedding Generation

↓

Vector Storage

↓

Semantic Retrieval

↓

LLM (OpenRouter)

↓

Grounded AI Response

↓

Explainability & Citations
```

---

# 🎯 Learning Outcomes

This project demonstrates practical implementation of:

- Retrieval-Augmented Generation (RAG)
- Semantic Search
- Vector Databases
- OCR
- LLM Integration
- AI Agents
- Prompt Engineering
- Explainable AI (XAI)
- Full Stack Development
- REST API Development
- React + FastAPI Architecture

---

# 🔮 Future Enhancements

- Team Collaboration
- Live Research Sessions
- Cloud Deployment
- Multi-language Support
- Custom LLM Selection
- AI Presentation Generator
- Mobile Application

---

# 👩‍💻 Author

**Sara Bakalkar**

Engineering Student (Artificial Intelligence & Machine Learning)

---

# 📜 License

This project is developed for educational and research purposes.

---

# ⭐ Acknowledgements

Special thanks to the open-source community and the developers of:

- React
- FastAPI
- PostgreSQL
- pgvector
- OpenRouter
- Semantic Scholar
- CORE
- LangChain
