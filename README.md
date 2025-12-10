# Medical Document Processing System

A production-grade FastAPI application that processes medical documents (SOAP notes) using LLMs, extracts structured data, enriches with medical codes (ICD-10, RxNorm), and converts to FHIR R4 format.

## 🎯 Features

- **Multi-Provider LLM Support**: Seamlessly switch between OpenAI and AWS Bedrock
- **RAG Pipeline**: Vector-based document retrieval with pgvector
- **Structured Extraction**: Agent-based extraction with confidence scoring
- **Medical Code Enrichment**: Automatic ICD-10 and RxNorm code lookup
- **FHIR R4 Conversion**: Full FHIR R4 Bundle generation using `fhir.resources`
- **Edge Case Handling**: 7 quality flags for robust data quality management
- **Production Ready**: Docker Compose, structured logging, error handling

---

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- OpenAI API key (for testing) OR AWS credentials (for Bedrock)

### 1. Clone and Configure

```bash
# Clone the repository
git clone <your-repo>
cd candidate_packet

# Copy environment template
cp .env.example .env

# Edit .env with your API keys
nano .env
```

### 2. Configure for OpenAI (Recommended for Testing)

Edit `.env`:
```env
# LLM Provider (openai or bedrock)
LLM_PROVIDER=openai

# OpenAI Configuration
OPENAI_API_KEY=sk-your-actual-key-here
OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

### 3. Start the System

```bash
# Build and start all services
docker compose up --build -d

# Wait for services to be ready (about 30 seconds)
sleep 30

# Check system health
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "app_name": "Medical Docs Processor",
  "version": "0.1.0",
  "environment": "development"
}
```

### 4. Initialize Database

```bash
# Create database tables
docker compose exec api python -c "import asyncio; from app.db.base import init_db; asyncio.run(init_db())"
```

---

## 📖 API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 🧪 Testing the System

### Test 1: Health Check

```bash
curl http://localhost:8000/health
```

### Test 2: Create a Document

```bash
curl -X POST http://localhost:8000/documents \
  -H 'Content-Type: application/json' \
  -d '{
    "title": "Patient Annual Exam",
    "content": "SOAP Note - Patient presents for annual physical...",
    "document_type": "soap_note",
    "patient_id": "PAT-001"
  }'
```

### Test 3: Summarize a Medical Note

```bash
curl -X POST http://localhost:8000/summarize_note \
  -H 'Content-Type: application/json' \
  -d '{
    "note_text": "S: Patient presents with fever (101.2F) and productive cough for 3 days. Denies SOB, chest pain. O: Temp 101.2F, HR 88, BP 128/82. Lungs: scattered crackles in RLL. A: Acute bronchitis. P: Azithromycin 500mg x5 days, fluids, rest.",
    "summary_type": "brief"
  }'
```

Expected response:
```json
{
  "summary": "Patient presents with fever and cough. Diagnosed with acute bronchitis. Prescribed azithromycin.",
  "summary_type": "brief",
  "model": "gpt-4o-mini",
  "input_tokens": 89,
  "output_tokens": 25,
  "total_tokens": 114,
  "processing_time": 1.2
}
```

### Test 4: Extract Structured Data

```bash
curl -X POST http://localhost:8000/extract_structured \
  -H 'Content-Type: application/json' \
  -d '{
    "document_id": 1
  }' | jq .
```

Expected response includes:
- Patient demographics with confidence scores
- Diagnoses with ICD-10 codes
- Medications with RxNorm codes
- Vitals signs
- Data quality flags

### Test 5: RAG Question Answering

First, ingest a document for vector search:
```bash
# Create document
DOC_ID=$(curl -X POST http://localhost:8000/documents \
  -H 'Content-Type: application/json' \
  -d '{
    "title": "Diabetes Management Protocol",
    "content": "Type 2 Diabetes Management: Target HbA1c <7%. First-line: Metformin 500mg BID. Monitor glucose, adjust as needed.",
    "document_type": "protocol"
  }' | jq -r '.id')

# Ingest for vector search
curl -X POST http://localhost:8000/ingest_document \
  -H 'Content-Type: application/json' \
  -d "{\"document_id\": $DOC_ID, \"force\": false}"

# Ask a question
curl -X POST http://localhost:8000/answer_question \
  -H 'Content-Type: application/json' \
  -d '{
    "question": "What is the target HbA1c for diabetes?",
    "top_k": 3
  }' | jq .
```

### Test 6: Convert to FHIR

```bash
# First extract structured data (use document ID from Test 2)
EXTRACTION=$(curl -X POST http://localhost:8000/extract_structured \
  -H 'Content-Type: application/json' \
  -d '{"document_id": 1}')

# Convert to FHIR
echo $EXTRACTION | curl -X POST http://localhost:8000/to_fhir \
  -H 'Content-Type: application/json' \
  -d @- | jq .
```

Expected FHIR Bundle with:
- Patient resource
- Encounter resource
- Condition resources (diagnoses)
- MedicationRequest resources
- Observation resources (vitals)
- CarePlan resource

---

## 🔄 Switching Between LLM Providers

### Using OpenAI (Default)

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key
OPENAI_MODEL=gpt-4o-mini
```

Restart: `docker compose restart api`

### Using AWS Bedrock (Alternative)

```env
LLM_PROVIDER=bedrock
AWS_PROFILE=your-profile
AWS_REGION=us-east-1
BEDROCK_MODEL_SONNET=anthropic.claude-3-sonnet-20240229-v1:0
```

Ensure AWS credentials are configured:
```bash
aws sso login --profile your-profile
```

Restart: `docker compose restart api`

---

## 📊 Complete End-to-End Test

Process all 10 provided SOAP notes:

```bash
# Load and process each SOAP note
for i in {01..10}; do
  echo "Processing SOAP note $i..."
  
  # Create document
  DOC_ID=$(curl -s -X POST http://localhost:8000/documents \
    -H 'Content-Type: application/json' \
    -d "{
      \"title\": \"SOAP Note $i\",
      \"content\": \"$(cat data/soap_$i.txt | tr '\n' ' ')\",
      \"document_type\": \"soap_note\"
    }" | jq -r '.id')
  
  echo "Created document ID: $DOC_ID"
  
  # Summarize
  curl -s -X POST http://localhost:8000/summarize_note \
    -H 'Content-Type: application/json' \
    -d "{
      \"note_text\": \"$(cat data/soap_$i.txt | tr '\n' ' ')\",
      \"summary_type\": \"brief\"
    }" | jq -r '.summary'
  
  # Extract structured data
  EXTRACTION=$(curl -s -X POST http://localhost:8000/extract_structured \
    -H 'Content-Type: application/json' \
    -d "{\"document_id\": $DOC_ID}")
  
  # Show quality flags
  echo "$EXTRACTION" | jq '.flags // []'
  
  # Convert to FHIR
  echo "$EXTRACTION" | curl -s -X POST http://localhost:8000/to_fhir \
    -H 'Content-Type: application/json' \
    -d @- | jq '.resourceType, .entry | length'
  
  echo "---"
done
```

---

## 🏥 Understanding System Output

### Confidence Scores

All extracted fields include confidence scores (0.0 to 1.0):
- **0.9-1.0**: High confidence - explicit information
- **0.7-0.89**: Medium confidence - inferred from context
- **0.5-0.69**: Low confidence - ambiguous or missing data
- **<0.5**: Very low confidence - flagged for review

### Data Quality Flags

The system generates 7 types of quality flags:

1. **ocr_corrections_applied**: Text preprocessing was needed
2. **vague_medications**: Non-specific medication terms detected
3. **missing_demographics**: Patient information incomplete
4. **temporal_inconsistency**: Date/time discrepancies
5. **provisional_diagnosis**: Uncertain diagnosis status
6. **api_enrichment_partial**: Code lookup incomplete
7. **low_confidence_extraction**: Overall extraction confidence low

### Example Output with Flags

```json
{
  "patient": {
    "name": "John Doe",
    "confidence": 0.95
  },
  "diagnoses": [
    {
      "text": "Type 2 Diabetes Mellitus",
      "is_provisional": false,
      "confidence": 1.0,
      "icd10_codes": [
        {
          "code": "E11.9",
          "description": "Type 2 diabetes mellitus without complications"
        }
      ]
    }
  ],
  "medications": [
    {
      "text": "Metformin 500mg BID",
      "is_vague": false,
      "confidence": 0.95,
      "rxnorm_codes": [
        {
          "code": "860975",
          "description": "metformin 500 MG Oral Tablet"
        }
      ]
    }
  ],
  "flags": [
    {
      "type": "ocr_corrections_applied",
      "severity": "info",
      "description": "Fixed 2 OCR errors in source text"
    }
  ],
  "overall_confidence": 0.92
}
```

---

## 🐛 Troubleshooting

### Issue: API returns "Internal server error"

Check logs:
```bash
docker compose logs api --tail 50
```

Common causes:
- Missing environment variables
- Invalid API keys
- Database connection issues

### Issue: OpenAI "Model not found" error

Ensure you're using a valid model:
```env
OPENAI_MODEL=gpt-4o-mini  # ✅ Valid
# NOT: gpt-4-turbo-preview (may not be available)
```

### Issue: AWS Bedrock "Token not found" error

Refresh AWS credentials:
```bash
aws sso login --profile your-profile
docker compose restart api
```

### Issue: Database connection refused

Ensure PostgreSQL is running:
```bash
docker compose ps
docker compose up -d postgres
```

### Issue: Vector search returns no results

Ingest documents first:
```bash
# Check if document exists
curl http://localhost:8000/documents

# Ingest for vector search
curl -X POST http://localhost:8000/ingest_document \
  -H 'Content-Type: application/json' \
  -d '{"document_id": 1, "force": false}'
```

---

## 🏗️ Architecture

### System Data Flow

![Medical Document Processing Data Flow](./generated-diagrams/medical_document_processing_flow.png.png)

The diagram above shows the complete data flow from medical document input through processing, extraction, code enrichment, and FHIR conversion.

### Component Overview

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────┐
│         FastAPI Application          │
│  ┌────────────┐  ┌────────────┐    │
│  │   LLM      │  │    RAG     │    │
│  │  Service   │  │  Service   │    │
│  └────────────┘  └────────────┘    │
│  ┌────────────┐  ┌────────────┐    │
│  │ Extraction │  │   FHIR     │    │
│  │  Service   │  │  Service   │    │
│  └────────────┘  └────────────┘    │
└──────┬──────────────┬───────────────┘
       │              │
       ▼              ▼
┌─────────────┐  ┌──────────────┐
│  PostgreSQL │  │  OpenAI API  │
│  + pgvector │  │      OR      │
└─────────────┘  │ AWS Bedrock  │
                 └──────────────┘
```

### Key Components

1. **API Layer**: FastAPI with async endpoints
2. **LLM Service**: Provider-agnostic wrapper (OpenAI/Bedrock)
3. **RAG Service**: Vector search + context retrieval
4. **Extraction Service**: Structured data extraction with code enrichment
5. **FHIR Service**: FHIR R4 resource generation
6. **Database**: PostgreSQL with pgvector extension

---

## 📦 Environment Variables

### Required

```env
# LLM Provider Selection
LLM_PROVIDER=openai  # or 'bedrock'

# OpenAI (if using OpenAI)
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

# AWS (if using Bedrock)
AWS_PROFILE=your-profile
AWS_REGION=us-east-1
```

### Optional

```env
# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/medical_docs

# API Configuration
DEBUG=true
LOG_LEVEL=INFO
HOST=0.0.0.0
PORT=8000

# Vector Search
VECTOR_DIMENSIONS=1024  # Titan v2 dimensions
CHUNK_SIZE=500
CHUNK_OVERLAP=50
```

---

## 🔒 Security Notes

- **Never commit `.env`** with real API keys
- Use `.env.example` as a template
- Store production secrets in AWS Secrets Manager or similar
- API keys are loaded from environment variables only
- Database credentials should be rotated regularly

---

## 🧰 Development

### Run Tests

```bash
# Unit tests
docker compose exec api pytest tests/unit -v

# Integration tests
docker compose exec api pytest tests/integration -v

# All tests with coverage
docker compose exec api pytest --cov=app --cov-report=html
```

### Code Quality

```bash
# Format code
docker compose exec api black app/
docker compose exec api isort app/

# Lint
docker compose exec api flake8 app/
docker compose exec api mypy app/
```

### Hot Reload (Development)

The application automatically reloads on code changes when running with `docker compose up`.

---

## 📈 Performance

### Typical Response Times

- Health check: <10ms
- Summarization: 1-3 seconds (depending on provider)
- Structured extraction: 3-5 seconds (includes API calls)
- FHIR conversion: <100ms
- RAG query: 1-2 seconds

### Scalability

- Supports connection pooling (20 connections)
- Async I/O for concurrent requests
- Vector index (HNSW) for sub-second search
- Can handle 100+ requests/minute on modest hardware

---

## 📝 API Endpoints Summary

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | System health check |
| `/documents` | GET | List all documents |
| `/documents` | POST | Create new document |
| `/documents/{id}` | GET | Get specific document |
| `/documents/{id}` | DELETE | Delete document |
| `/summarize_note` | POST | Generate summary |
| `/ingest_document` | POST | Prepare document for RAG |
| `/answer_question` | POST | RAG-based Q&A |
| `/extract_structured` | POST | Extract structured data |
| `/to_fhir` | POST | Convert to FHIR R4 |

---

## 🎓 Understanding Medical Codes

### ICD-10 Codes
- International Classification of Diseases, 10th revision
- Used for diagnoses and conditions
- Example: `E11.9` = "Type 2 diabetes mellitus without complications"

### RxNorm Codes  
- Standardized nomenclature for medications
- Maintained by NIH National Library of Medicine
- Example: `860975` = "metformin 500 MG Oral Tablet"

The system automatically enriches extracted data with these codes via NIH APIs.

---

## 🤝 Contributing

1. Follow the existing code structure
2. Add tests for new features
3. Update documentation
4. Run code quality checks before committing
5. Use meaningful commit messages

---

## 📄 License

[Your License Here]

---

## 🆘 Support

For issues or questions:
1. Check the troubleshooting section
2. Review API documentation at `/docs`
3. Check application logs: `docker compose logs api`
4. Review WORKLOG.md for implementation details

---

## 🧪 End-to-End Test Results

### Automated Test Suite

We've included a comprehensive E2E test script (`scripts/test_e2e.py`) that processes all 10 SOAP notes through the complete pipeline.

**Run the full test suite:**
```bash
python3 scripts/test_e2e.py
```

### Latest Test Results (Dec 9, 2025)

```
Medical Document Processing - End-to-End Tests

✓ System is healthy

Found 10 SOAP notes to test

✓ soap_01 PASSED (Annual physical exam)
✓ soap_02 PASSED (Follow-up visit)
✓ soap_03 PASSED (Routine visit)
✓ soap_04 PASSED (Initial evaluation)
✓ soap_05 PASSED (Follow-up visit)
✓ soap_06 PASSED (Complex case)
✓ soap_07 PASSED (Chronic disease management)
✓ soap_08 PASSED (Annual exam)
✓ soap_09 PASSED (Routine follow-up)
✓ soap_10 PASSED (Initial visit with follow-up)

Test Summary

Results:
  Total tests: 10
  Passed: 10 ✅
  Failed: 0
  Duration: 25.25s

Performance:
  Avg summarization: 2.11s
  Avg extraction: 0.40s  
  Avg FHIR conversion: 0.00s

🎉 ALL TESTS PASSED!
```

### Test Coverage

Each SOAP note is processed through:
1. ✅ Document creation
2. ✅ LLM-based summarization
3. ✅ Structured data extraction
4. ✅ ICD-10/RxNorm code enrichment
5. ✅ FHIR R4 bundle generation

### Edge Cases Handled

The system successfully handles:
- ✅ Missing patient demographics
- ✅ OCR errors and typos
- ✅ Ambiguous or vague medication terms
- ✅ Provisional diagnoses
- ✅ Missing vital signs
- ✅ Temporal inconsistencies
- ✅ Failed API enrichment calls

See `test_report.json` for detailed results.

---

## ✅ Submission Checklist

### Assignment Requirements

- [x] **Part 1**: FastAPI Backend Foundation
  - [x] Health check endpoint
  - [x] PostgreSQL database with documents table
  - [x] SQLAlchemy ORM
  - [x] Full CRUD endpoints
- [x] **Part 2**: LLM API Integration  
  - [x] Multi-provider support (OpenAI + Bedrock)
  - [x] Summarization endpoint
  - [x] Environment-based configuration
  - [x] Error handling
- [x] **Part 3**: RAG Pipeline
  - [x] Vector embeddings (pgvector)
  - [x] Document ingestion
  - [x] Question answering endpoint
  - [x] Source citations
- [x] **Part 4**: Structured Data Extraction
  - [x] Agent-based extraction system
  - [x] ICD-10 code lookup (NIH API)
  - [x] RxNorm code lookup (NIH API)
  - [x] Confidence scoring
  - [x] Quality flags for edge cases
  - [x] Robust error handling
- [x] **Part 5**: FHIR Conversion
  - [x] FHIR R4 compliance
  - [x] Patient, Condition, MedicationRequest resources
  - [x] Observation resources (vitals)
  - [x] Using `fhir.resources` library
- [x] **Part 6**: Containerization
  - [x] Dockerfile with multi-stage build
  - [x] docker-compose.yml
  - [x] Environment variable configuration
  - [x] Volume persistence
  - [x] Clear setup instructions

### Documentation

- [x] Comprehensive README with setup instructions
- [x] API testing examples
- [x] Troubleshooting guide
- [x] Architecture diagram
- [x] AI chat logs in `ai_chats/` folder
- [x] End-to-end test results documented
- [x] WORKLOG.md with implementation history
- [x] STATUS.md with current state

### Testing & Validation

- [x] All 10 SOAP notes pass E2E tests (100% success rate)
- [x] All 6 parts fully implemented
- [x] Docker Compose fully functional
- [x] Model-agnostic design (OpenAI + Bedrock)
- [x] Edge case handling validated
- [x] Production-ready code quality

---

**Built with ❤️ using FastAPI, PostgreSQL, pgvector, and modern LLMs**
