# Forensic Email Retrieval System

An AI-powered system that converts natural language queries into Gmail API searches via n8n workflow automation. Type a query like *"Find all emails from Google about security in February 2026"* and get back matching emails as downloadable `.eml` files in a ZIP archive.

## How It Works

```
Natural Language Query
    → FastAPI backend
    → OpenAI GPT-4o-mini parses intent (sender, dates, keywords, etc.)
    → Gmail search query built in Python
    → Sent to n8n webhook
    → n8n triggers Gmail API search
    → Results returned to FastAPI
    → Displayed in web UI + downloadable as .eml ZIP
```

**Example queries:**
- *"Find all emails from April 2026"*
- *"Show emails from WSJ in the last week"*
- *"Retrieve every email mentioning tariffs or trade from WSJ between Feb and Mar 2026"*
- *"Find emails from Google Cloud about security in Feb 2026"*

## Tech Stack

- **Backend:** Python 3.12, FastAPI, Pydantic
- **AI:** OpenAI GPT-4o-mini (function calling for structured output)
- **Automation:** n8n (self-hosted, Gmail API integration)
- **Frontend:** Single-page HTML/CSS/JS (no framework)
- **Infrastructure:** Docker Compose

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- An [OpenAI API key](https://platform.openai.com/api-keys)
- A Gmail account

## Setup Guide

### Step 1: Clone and Configure Environment

```bash
git clone https://github.com/YOUR_USERNAME/n8n-project.git
cd n8n-project

# Create your environment file
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-actual-openai-api-key
N8N_WEBHOOK_URL=http://n8n:5678/webhook/email-retrieval
```

### Step 2: Start Docker Containers

```bash
docker-compose up --build
```

This starts two services:
- **n8n** at [http://localhost:5678](http://localhost:5678) (workflow automation)
- **FastAPI app** at [http://localhost:8000](http://localhost:8000) (backend + frontend)

Wait until you see both services are up in the terminal output.

### Step 3: Create Google Cloud OAuth2 Credentials

You need OAuth2 credentials so n8n can access Gmail on your behalf.

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select an existing one)
3. Go to **APIs & Services → Library** and enable the **Gmail API**
4. Go to **APIs & Services → OAuth consent screen**:
   - Choose **External** user type
   - Fill in the app name (anything, e.g. "Email Retrieval")
   - Add your email as a **test user** (required since the app is in testing mode)
   - Under **Scopes**, add `https://www.googleapis.com/auth/gmail.readonly`
5. Go to **APIs & Services → Credentials**:
   - Click **Create Credentials → OAuth client ID**
   - Application type: **Web application**
   - Under **Authorized redirect URIs**, add:
     ```
     http://localhost:5678/rest/oauth2-credential/callback
     ```
   - Click **Create** and copy the **Client ID** and **Client Secret**

### Step 4: Configure n8n Workflow

1. Open [http://localhost:5678](http://localhost:5678) in your browser
2. Create an n8n account (first time only — this is local, stays on your machine)
3. Import the workflow:
   - Click the **three dots menu** (top right) → **Import from file**
   - Select `n8n/workflows/email_retrieval.json`
4. Configure the Gmail credential:
   - Double-click the **Gmail** node in the workflow
   - Under **Credential to connect with**, click **Create New Credential**
   - Select **OAuth2**
   - Paste your **Client ID** and **Client Secret** from Step 3
   - Click **Sign in with Google** and authorize with your Gmail account
5. Configure the Gmail node settings:
   - Set **Search** filter to: `{{ $json.body.gmail_query }}`
   - Make sure **Simplify** is turned **ON**
   - Set **Limit** to `50` (or your preferred max)
6. **Publish the workflow** — click the toggle in the top right to make it active

### Step 5: Use the App

1. Open [http://localhost:8000](http://localhost:8000) in your browser
2. Type a natural language query (e.g., *"Find all emails from April 2026"*)
3. Click **Search Emails** to see results, or **Parse Only** to just see the parsed intent
4. Click on any email card to expand and see full details
5. Click **Download .eml ZIP** to download all results as .eml files

## API Endpoints

| Method | Path | Description | Requires n8n? |
|--------|------|-------------|----------------|
| `POST` | `/query` | Full pipeline → ZIP download | Yes |
| `POST` | `/query/preview` | Full pipeline → JSON response | Yes |
| `POST` | `/query/parse` | Parse intent only (no Gmail) | No |
| `GET` | `/health` | Health check | No |

**Example — parse only (no n8n needed):**
```bash
curl -X POST http://localhost:8000/query/parse \
  -H "Content-Type: application/json" \
  -d '{"query": "Find emails from mihir@example.com in March 2025 about pricing"}'
```

**Example — full search with ZIP download:**
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Find emails from mihir@example.com in March 2025 about pricing"}' \
  --output forensic_emails.zip
```

## Project Structure

```
n8n-project/
├── docker-compose.yml           # n8n + FastAPI services
├── Dockerfile                   # Python 3.12 container for FastAPI
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variable template
│
├── app/
│   ├── main.py                  # FastAPI app entry point
│   ├── config.py                # Settings from environment variables
│   ├── models/
│   │   └── query.py             # Pydantic models (QueryRequest, ParsedIntent, EmailData)
│   ├── services/
│   │   ├── intent_parser.py     # OpenAI GPT-4o-mini: NL → structured intent
│   │   ├── n8n_client.py        # Builds Gmail query + triggers n8n webhook
│   │   └── eml_converter.py     # Converts emails to .eml files → ZIP
│   └── routes/
│       └── query.py             # API endpoint handlers
│
├── static/
│   └── index.html               # Web frontend (single-page app)
│
└── n8n/
    └── workflows/
        └── email_retrieval.json # n8n workflow template (import into n8n)
```

## Using a Different Gmail Account

To search a different Gmail inbox:

1. Go to [Google Cloud Console](https://console.cloud.google.com/) → **APIs & Services → OAuth consent screen**
2. Under **Test users**, add the new Gmail address
3. In n8n, create a new Gmail credential with the same Client ID/Secret
4. Sign in with the new Gmail account when prompted
5. Update the Gmail node in the workflow to use the new credential

You do **not** need to create new OAuth credentials — just add the new email as a test user.

## Troubleshooting

**"Can't reach localhost:8000"**
- Make sure Docker is running: `docker-compose up --build`
- Check container logs: `docker-compose logs app`

**"Email retrieval failed"**
- Make sure the n8n workflow is **published** (active toggle is on)
- Check that the Gmail node has the search filter set to `{{ $json.body.gmail_query }}`
- Check n8n logs: `docker-compose logs n8n`

**"Access blocked" when connecting Gmail**
- Add your Gmail address as a test user in Google Cloud Console OAuth consent screen

**Wrong dates in results (e.g., showing 2023 for "last week")**
- The system prompt dynamically injects today's date — this should work automatically
- If using an older cached version, rebuild: `docker-compose up --build`

**Running FastAPI locally (without Docker)**
```bash
pip install -r requirements.txt
# Update .env: change N8N_WEBHOOK_URL to http://localhost:5678/webhook/email-retrieval
uvicorn app.main:app --reload --port 8000
```

## Stopping the App

```bash
# Stop containers
docker-compose down

# Stop and remove all data (n8n credentials, workflows)
docker-compose down -v
```
