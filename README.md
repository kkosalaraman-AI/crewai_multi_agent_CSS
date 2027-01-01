# CrewAI Multi-Agent Customer Support System

**Social Eagle — GenAI Architect Course | Week 4, Day 5**

A Python-based customer support assistant that combines PDF-based Retrieval-Augmented Generation (RAG) and web search using three CrewAI agents. The application generates two independent answers to a customer query and records the query and both responses in Google Sheets.

## Objective

Implement a multi-agent workflow with custom tools, sequential tasks, controlled context sharing, and reliable output logging.

## Features

- PDF-based RAG using LangChain, OpenAI embeddings and FAISS.
- Independent web search using SerperDevTool.
- Three agents and three tasks orchestrated by CrewAI.
- Custom RAG and Google Sheets logging tools using the `@tool` decorator.
- Google Sheets authentication using OAuth 2.0.
- Direct task-output mapping to avoid swapped or rewritten responses.
- Verbose execution and separate final responses in the terminal.

## Architecture

```mermaid
flowchart TD
    Q[Customer query] --> R[RAG Agent]
    R --> T1[Custom RAG Tool]
    T1 --> KB[(PDF knowledge base / FAISS)]
    T1 --> A[RAG Response]
    A -->|Next sequential task| W[Web Search Agent]
    Q -. Original query .-> W
    W --> T2[SerperDevTool]
    T2 --> B[Web Search Response]
    A --> L[Logging Agent]
    B --> L
    Q -. Original query .-> L
    L --> T3[Custom Google Sheets Logging Tool]
    T3 --> GS[(Google Sheets)]
    A --> O[Final terminal responses]
    B --> O
    T3 --> O
```

The agents run in the order **RAG Agent → Web Search Agent → Logging Agent**. The Web Search Task uses `context=[]` to avoid inheriting the RAG answer. The logging tool reads the two original task outputs directly instead of asking an LLM to reconstruct them.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Agent orchestration | CrewAI 1.15.56 |
| Web search | CrewAI Tools / Serper API |
| LLM | OpenAI GPT-4o-mini |
| RAG framework | LangChain |
| PDF loader | PyPDFLoader |
| Text splitter | RecursiveCharacterTextSplitter |
| Embedding model | OpenAI text-embedding-3-small |
| Vector store | FAISS |
| Logging | Google Sheets / gspread |
| Authentication | Google OAuth 2.0 Desktop Client |
| Environment variables | python-dotenv |

## Project Structure

```text
crewai_customer_support/
├── customer_support.py
├── requirements.txt
├── .gitignore
├── .env.example
├── README.md
├── data/
│   └── customer_support.pdf   # Supply your own authorized PDF
├── .env                      # Local API keys
├── credentials.json          # Local OAuth client credentials
├── authorized_user.json      # Generated after authentication
└── venv312/                  # Local virtual environment
```

The PDF, virtual environment, API keys, OAuth credentials and authentication token are local-only files and are not intended for the public repository.

## Setup and Installation

### 1. Set up Python

From the project directory, open Windows Command Prompt or the VS Code terminal:

```cmd
py -3.12 -m venv venv312
venv312\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure API keys

Copy the example environment file:

```cmd
copy .env.example .env
```

Set your own API keys:

```env
OPENAI_API_KEY=your_openai_api_key
SERPER_API_KEY=your_serper_api_key
```

The LLM and embedding model names are defined directly in the Python script.

### 3. Provide the PDF knowledge base

Create the `data` folder if necessary and place a text-based customer support PDF at:

```text
data/customer_support.pdf
```

Use a document you own or have permission to process. The project was tested using a 35-page hotel RFP support document, which produced 75 text chunks. That document is not included in the public repository.

### 4. Configure Google Sheets

Create a spreadsheet named **Customer Support Logs** and rename the worksheet tab to **Support Logs**.

Add these headers in the first row:

| A | B | C |
|---|---|---|
| Customer Query | RAG Response | Web Search Response |

Copy the spreadsheet ID from the URL (between `/d/` and `/edit`).

Configure `GOOGLE_SHEET_ID` in the `.env` file with your own spreadsheet ID.

### 5. Configure Google OAuth 2.0

1. Create or select a Google Cloud project and enable the Google Sheets API.
2. Configure Google Auth Platform branding and audience.
3. If the application uses External testing mode, add your Google account as a test user.
4. Configure the Google Sheets read/write scope: `https://www.googleapis.com/auth/spreadsheets`.
5. Create an OAuth client of type **Desktop app**.
6. Download its JSON credentials, rename the file to `credentials.json`, and place it in the project root.
7. On the first execution, authorize the application in your browser. On success, gspread saves the token in `authorized_user.json`.

The Sheets scope permits read/write access to spreadsheets associated with the authorized account. The script targets the configured spreadsheet ID only. Review the permissions before granting consent.

## Run the Application

```cmd
python customer_support.py
```

Enter a customer query when prompted.

The application will:

1. Load the PDF, split the text into chunks, generate embeddings and build the in-memory FAISS vector store.
2. Run the RAG Agent to retrieve relevant document content and generate an answer.
3. Run the Web Search Agent to generate an independently sourced response.
4. Run the Logging Agent to append the query and both exact task responses to Google Sheets.
5. Display the RAG answer, web search answer and logging confirmation in the terminal.

## Sample Test Queries

For a hotel RFP knowledge base:

- What is a hotel RFP in corporate travel?
- How do I clone an existing RFP in Sabre Hotel RFP?

Adapt the queries to your own PDF.

## Functional Testing

The following scenarios were validated during development:

| Test | Result |
|---|---|
| PDF loading: 35 pages and 75 chunks | Passed |
| FAISS similarity search | Passed |
| Serper web search | Passed |
| Google OAuth authorization and Sheets connectivity | Passed |
| Custom logging tool with a test record | Passed |
| Three-agent sequential execution | Passed |
| Correct RAG and web response column mapping | Passed |
| Independent web answer when product-specific sources were unavailable | Passed |

## Challenges, Corrections and Learnings

| Challenge | Correction | Learning |
|---|---|---|
| Service account key creation was blocked by organizational policy | Switched to Google OAuth 2.0 without disabling the policy | Alternative authentication approaches |
| OAuth returned Error 403 during authorization | Added the Google account as an authorized test user | Consent and access control |
| RAG and web answers were swapped in Google Sheets | Used `rag_task.output.raw` and `web_search_task.output.raw` for deterministic mapping | Use Python for precise data handling |
| Web Search Agent reused information from the RAG response | Set `context=[]` on the Web Search Task and strengthened source-grounding instructions | Sequential execution does not require context sharing |

## Security and Limitations

- Never commit API keys, OAuth credentials or authorization tokens.
- Do not publish proprietary PDFs, private spreadsheet IDs, confidential customer queries or screenshots containing sensitive information.
- Use only authorized documents and non-confidential queries. The workflow uses external OpenAI and Serper APIs.
- The FAISS index is rebuilt on each startup, which incurs embedding API usage.
- Web answers are generated from search results; source relevance and answer accuracy should be checked.
- The PDF loader relies on extractable text; scanned PDFs may need OCR.
- This is a learning-oriented local application, not a production customer support system.

## Key Takeaway

Use AI agents for retrieval, reasoning and response generation, and deterministic Python logic for accurate data mapping and logging.

## Author

**Kosalaraman K**  
GenAI Architect Course — Week 4, Day 5 Assignment
