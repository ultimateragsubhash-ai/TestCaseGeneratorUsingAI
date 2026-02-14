# 🧪 QE Test Case Generator

AI-powered test case generation using RAG (Retrieval-Augmented Generation) with real Jira and Confluence integrations.

## ✨ Features

| Feature | Description |
|---------|-------------|
| **Multi-Source Input** | Manual entry, Jira issues, Confluence pages, File uploads (PDF, DOCX, TXT) |
| **Real API Integrations** | Direct connection to Atlassian Jira & Confluence APIs |
| **RAG-Enhanced Generation** | Uses knowledge base context for better test cases |
| **Streaming Output** | Real-time UI updates as test cases are generated |
| **Comprehensive Coverage** | Automatic generation of Positive, Negative, Boundary, Security tests |
| **Coverage Matrix** | Visual mapping of test coverage to requirements |
| **Approval Workflow** | Draft → Pending → Approved states |
| **Project & Story Management** | Create, edit, delete projects and stories with multi-source input |
| **Test Case CRUD** | Add, edit, delete individual test cases |
| **Export Options** | Excel (with merged cells & colors), CSV, JSON, Clipboard |
| **Styled UI** | Modern dark-themed interface with custom styling |

---

## 🆕 Recent Enhancements

### 📊 Export Functionality
- **Excel Export** with:
  - Merged cells for Test Case ID, Scenario, Expected Result
  - Alternating row colors per test case group
  - Dark blue header with white text
  - Frozen header row
  - Auto-adjusted column widths
  - Professional borders
- **CSV Export** with blank repeated values for clean formatting
- **JSON Export** for developers
- **Clipboard Copy** with tab-separated format
- **Preview** with alternating row colors

### 📝 Story Management
- Multi-source input: Combine Manual + Jira + Confluence + Upload in a single story
- Edit stories with source-by-source modification
- Warning when editing stories with existing test cases
- Success messages after story creation
- Newest stories displayed first

### 🧪 Test Case Management
- Add new test cases manually
- Edit existing test cases (name, type, priority, steps, expected result)
- Delete test cases with confirmation
- Real-time UI updates after modifications

### 📁 Project Management
- Create, edit, delete projects
- Project-level navigation
- Story count and test case statistics

### 🎨 UI/UX Improvements
- Modern dark-themed sidebar
- Custom CSS styling
- Logical navigation flow: App → Projects → Stories → Generate → Dashboard
- Responsive layouts
- Status indicators and badges

### 🤖 AI Configuration
- Multiple LLM models: GPT-4o, GPT-4o-mini, GPT-4-turbo, GPT-4, GPT-3.5-turbo, o1-preview, o1-mini
- Configurable temperature (default: 0 for deterministic output)
- Streaming generation with real-time JSON display

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         STREAMLIT FRONTEND                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │   Projects  │  │   Stories   │  │  Generate   │  │  Dashboard  │    │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘    │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                    ┌────────────┼────────────┐
                    ▼            ▼            ▼
            ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
            │ Jira Client │ │ Confluence  │ │    File     │
            │   (Real)    │ │   (Real)    │ │   Upload    │
            └─────────────┘ └─────────────┘ └─────────────┘
                    │            │            │
                    └────────────┼────────────┘
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         FASTAPI BACKEND                                  │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Document RAG Pipeline                         │   │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐            │   │
│  │  │ Docling │→ │Embedding│→ │Pinecone │→ │   RAG   │            │   │
│  │  │ Parser  │  │ OpenAI  │  │ Vectors │  │ Query   │            │   │
│  │  └─────────┘  └─────────┘  └─────────┘  └─────────┘            │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      TEST CASE GENERATION                                │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  OpenAI GPT-4 with Comprehensive Prompts                        │   │
│  │  • Systematic thinking process (analyze → identify → generate)  │   │
│  │  • Streaming output for real-time UI updates                    │   │
│  │  • Coverage matrix & recommendations                            │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
TC_Generation_App/
├── app/                              # FastAPI Backend (RAG Services)
│   ├── main.py                       # API endpoints
│   ├── config.py                     # Configuration settings
│   ├── logging_config.py             # Logging setup
│   ├── utils.py                      # Utility functions
│   └── services/
│       ├── docling_service.py        # Document parsing & chunking (Docling)
│       ├── embedding_service.py      # OpenAI embeddings
│       ├── vector_service.py         # Pinecone vector storage
│       ├── rag_service.py            # RAG query pipeline
│       ├── cache_service.py          # Document caching
│       ├── local_storage.py          # Local file storage backend
│       └── storage_backend.py        # Storage interface
│
├── streamlit_app/                    # Streamlit Frontend
│   ├── app.py                        # Main entry point
│   ├── config.py                     # Streamlit config
│   ├── pages/
│   │   ├── 1_Projects.py             # Project management
│   │   ├── 2_Stories.py              # Story management (multi-source)
│   │   ├── 3_Generate.py             # Test case generation
│   │   └── 4_Dashboard.py            # Project dashboard
│   ├── services/
│   │   ├── test_generator.py         # Test generation orchestration
│   │   ├── prompts.py                # Comprehensive LLM prompts
│   │   ├── fastapi_client.py         # FastAPI HTTP client
│   │   ├── jira_client.py            # Real Jira API client
│   │   ├── confluence_client.py      # Real Confluence API client
│   │   └── storage.py                # Local JSON storage
│   ├── components/
│   │   ├── results_table.py          # Test case table with CRUD
│   │   ├── approval_banner.py        # Approval workflow UI
│   │   ├── stats_cards.py            # Statistics cards
│   │   └── acceptance_criteria.py    # Coverage visualization
│   └── utils/
│       ├── session.py                # Session state management
│       ├── styles.py                 # Custom CSS styling
│       ├── streaming.py              # Streaming UI helpers
│       └── validators.py             # Input validation
│
├── data/                             # Local data storage
│   ├── uploads/                      # Uploaded documents
│   ├── cached_chunks/                # Processed document cache
│   └── poc_data/                     # JSON storage files
│       ├── projects.json
│       ├── stories.json
│       ├── documents.json
│       └── test_cases.json
│
├── requirements.txt                  # Python dependencies
└── .env                              # Environment variables (create this)
```

---

## 🚀 Quick Start

### 1. Clone & Install Dependencies

```bash
# Clone the repository
git clone <repository-url>
cd TC_Generation_App

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file in the project root:

```env
# ===========================================
# REQUIRED
# ===========================================

# OpenAI API Key (for embeddings & test generation)
OPENAI_API_KEY=sk-your-openai-api-key-here

# Pinecone Configuration (for vector storage)
PINECONE_API_KEY=your-pinecone-api-key-here
PINECONE_ENVIRONMENT=us-east-1-aws
PINECONE_INDEX_NAME=tc-generator

# ===========================================
# OPTIONAL - Jira Integration
# ===========================================
JIRA_URL=https://your-company.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=your-jira-api-token

# ===========================================
# OPTIONAL - Confluence Integration
# ===========================================
CONFLUENCE_URL=https://your-company.atlassian.net
CONFLUENCE_EMAIL=your-email@company.com
CONFLUENCE_API_TOKEN=your-confluence-api-token
```

### 3. Run the Application

**Start both services:**

```bash
# Terminal 1: Start FastAPI backend
.venv\Scripts\activate  # On Windows
uvicorn app.main:app --reload --port 8000

# Terminal 2: Start Streamlit frontend
.venv\Scripts\activate  # On Windows
streamlit run streamlit_app/app.py
```

**Access the application:**
- **Streamlit UI**: http://localhost:8501
- **FastAPI Docs**: http://localhost:8000/docs
- **API Health Check**: http://localhost:8000/health

---

## 🔧 API Keys Setup

### OpenAI API Key
1. Go to: https://platform.openai.com/api-keys
2. Click "Create new secret key"
3. Copy and add to `.env` as `OPENAI_API_KEY`

### Pinecone API Key
1. Go to: https://app.pinecone.io
2. Create a project (or use existing)
3. Go to API Keys → Copy your API key
4. Add to `.env` as `PINECONE_API_KEY`
5. Create an index named `tc-generator` with dimension `1536` and `cosine` metric

### Jira/Confluence API Token
1. Go to: https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. Give it a label and create
4. Copy the token and add to `.env`

---

## 📋 Usage Guide

### Workflow

```
App → Projects → Stories → Generate → Dashboard
```

1. **Create a Project** - Organize your test cases by project
2. **Create Stories** - Add stories from ANY of the 4 input sources:
   - ✍️ Manual Entry
   - 🔗 Jira Import (real-time API)
   - 📄 Confluence Import (real-time API)
   - 📤 Document Upload (PDF, DOCX, TXT, MD)
3. **Generate Test Cases** - Select a story and configure AI to generate tests
4. **Review & Approve** - Review generated test cases and approve them
5. **Export** - Download as Excel, CSV, or JSON

### Input Sources (Stories Page)

| Source | Description |
|--------|-------------|
| **Manual** | Type requirements directly in the text area |
| **Jira** | Enter Jira issue key (e.g., `PROJ-123`) or full URL |
| **Confluence** | Enter page ID or full URL |
| **Upload** | Upload PDF, DOCX, TXT, or MD files |

### Generate Page

The Generate page workflow:
1. **Select Project** - Choose the project
2. **Select Story** - Pick an existing story (created from Stories page)
3. **Configure AI** - Select model and temperature
4. **Generate** - AI determines the appropriate number of test cases based on complexity
5. **Export** - Download results in your preferred format

### Export Options

| Format | Features |
|--------|----------|
| **Excel (.xlsx)** | Merged cells, alternating colors, styled headers, frozen panes |
| **CSV** | Clean format with blank repeated values |
| **JSON** | Full structured data for developers |
| **Clipboard** | Tab-separated for pasting into spreadsheets |

### Test Case Output

The AI generates test cases with:
- **Test Case ID** - Unique identifier (TC-001, TC-002, etc.)
- **Name & Description** - Clear description of what's being tested
- **Test Type** - Positive, Negative, Boundary, Security, Integration
- **Priority** - High, Medium, Low
- **Test Steps** - Detailed step-by-step instructions with expected results
- **Expected Results** - What should happen
- **Test Data** - Sample data to use
- **Coverage Mapping** - Which acceptance criteria it covers

---

## 🔌 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check with service status |
| `/info` | GET | System information |
| `/upload` | POST | Upload and process a document (with optional project_id) |
| `/query/documents` | POST | Query documents using RAG (with namespace isolation) |
| `/documents` | GET | List all uploaded documents |
| `/stats` | GET | Get system statistics |
| `/cache/stats` | GET | Get cache statistics |
| `/cache/clear` | DELETE | Clear document cache |
| `/vectors/clear` | DELETE | Clear Pinecone vectors |

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| **Frontend** | Streamlit, Plotly |
| **Backend** | FastAPI, Uvicorn |
| **AI/ML** | OpenAI GPT-4o, GPT-4, text-embedding-3-small |
| **Vector DB** | Pinecone |
| **Doc Processing** | Docling, docling-core |
| **Integrations** | atlassian-python-api |
| **Storage** | Local JSON (POC) |
| **Export** | Pandas, OpenPyXL |

---

## 📊 Test Generation Process

```
1. INPUT
   ├── Manual requirements
   ├── Jira issue (API fetch)
   ├── Confluence page (API fetch)
   └── Document upload (PDF/DOCX/TXT)
           │
           ▼
2. PROCESSING
   ├── Document parsing (Docling)
   ├── Text chunking (HybridChunker)
   ├── Embedding generation (OpenAI)
   └── Vector storage (Pinecone)
           │
           ▼
3. RAG CONTEXT
   ├── Query embedding
   ├── Similarity search
   └── Context retrieval
           │
           ▼
4. TEST GENERATION (Streaming)
   ├── Systematic analysis
   ├── Coverage planning
   ├── Test case generation
   └── Real-time UI updates
           │
           ▼
5. OUTPUT
   ├── Test cases (Positive/Negative/Boundary/Security)
   ├── Coverage matrix
   ├── Export (Excel/CSV/JSON)
   └── Approval workflow
```

---

## 🚀 Future Enhancements

### 📦 Embedding & Storage Optimization
| # | Enhancement | Description |
|---|-------------|-------------|
| 1 | **Pre-compute Embeddings** | Generate embeddings when story is created (not during test generation) to reduce generation time |
| 2 | **Incremental Embedding Updates** | Only re-embed changed sections when story is edited |

### 🔍 Advanced Retrieval Techniques
| # | Enhancement | Description |
|---|-------------|-------------|
| 3 | **CRAG (Corrective RAG)** | Evaluate retrieval quality and correct if needed. First Fall back with Hybrid Retriever, Second Fall back with Hybrid Retriver + Reranker |
| 4 | **Hybrid Retriever** | Combine Dense (embeddings) + Sparse (BM25) + Reranker |
| 5 | **Parent-Child Chunking** | Precise matching on small chunks, full context from parent |
| 6 | **Multi-Index Strategy** | Separate indexes for requirements, test cases, bug reports |
| 7 | **Project-Level Retrieval** | Combine context from current story + other stories in project |
| 8 | **Contextual Compression** | Compress retrieved context to most relevant parts |
| 9 | **Enhanced Metadata Filtering** | Filter by story type, date, author, tags before vector search |
| 10 | **Dynamic Top-K Selection** | Adjust top_k based on query complexity |

### 💾 Caching & Performance
| # | Enhancement | Description |
|---|-------------|-------------|
| 14 | **Semantic Cache** | Cache similar queries to avoid redundant LLM calls (GPT Cache) |
| 15 | **Tiered Caching (Redis)** | L1: In-memory, L2: Redis, L3: Persistent storage (For Document and other cache) |
| 16 | **Batch Processing** | Process multiple stories/test cases in parallel |

### 🤖 Prompt & Model Optimization (Test different techiniques and fix to a one defined approach)
| # | Enhancement | Description |
|---|-------------|-------------|
| 17 | **Few-Shot Learning** | Include domain-specific examples in prompts |
| 18 | **Chain-of-Thought Prompting** | Step-by-step reasoning for better test coverage |
| 19 | **Strict JSON Output** | Enforce JSON schema validation in prompts |
| 20 | **Model Routing** | Use cheaper models for simple tasks, GPT-4 for complex |
| 21 | **Parallel Generation** | Generate different test types in parallel |
| 22 | **Speculative Decoding** | Draft with small model, verify with large model |

### 📈 Quality & Learning (For fixing a prompt and make LLM to learn from feedback)
| # | Enhancement | Description |
|---|-------------|-------------|
| 23 | **Feedback Loop** | Track user approvals/rejections to improve prompts |
| 24 | **A/B Testing Prompts** | Test different prompt versions for quality |
| 25 | **LLM Quality Scoring** | Use separate LLM to score generated test cases |
| 26 | **Two-Level Approval** | Auto-review by different LLM + Manual review by user |

### 🔗 Integrations
| # | Enhancement | Description |
|---|-------------|-------------|
| 27 | **Project-Level Input Sources** | Add global documents/context at project level |
| 28 | **TestRail Integration** | Push approved test cases directly to TestRail |

### 🔐 Security & User Management
| # | Enhancement | Description |
|---|-------------|-------------|
| 29 | **Login Functionality** | User authentication with session management |
| 30 | **Role-Based Access** | Normal User, Admin, Super Admin roles |

---

## 🐛 Troubleshooting

### FastAPI not starting
```bash
# Check if port 8000 is in use
netstat -ano | findstr :8000

# Try a different port
uvicorn app.main:app --reload --port 8001
```

### Streamlit not connecting to FastAPI
- Ensure FastAPI is running on port 8000
- Check the FastAPI URL in `test_generator.py` (should be `http://127.0.0.1:8000`)

### Pinecone connection issues
- Verify your API key is correct
- Ensure the index exists with correct dimensions (1536)
- Check the environment/region settings (e.g., `us-east-1-aws`)
- Index name must be lowercase with hyphens only (e.g., `tc-generator`)

### Jira/Confluence not working
- Verify the URL format (should include `https://`)
- Check your API token hasn't expired
- Ensure you have access to the issue/page

### Export not working
- Ensure `openpyxl` is installed: `pip install openpyxl`

---

## 📝 Development Notes

### Adding New Features
1. Add services in `streamlit_app/services/`
2. Add UI components in `streamlit_app/components/`
3. Add pages in `streamlit_app/pages/`

### Modifying Prompts
Edit `streamlit_app/services/prompts.py` to customize:
- System prompt (LLM behavior)
- Output schema (JSON structure)
- Coverage requirements

### Adding New LLM Models
Edit `streamlit_app/pages/3_Generate.py`:
- Add model name to the `options` list in the model selectbox
- Adjust temperature defaults if needed

### Running Tests
```bash
pytest tests/ -v
```

---

## 📄 License

For Internal Use Only

---

<div align="center">

🧪 **QE Test Case Generator** • Built with ❤️ using Streamlit + FastAPI + RAG

**Version 1.0.0** | Last Updated: February 2026

</div>
