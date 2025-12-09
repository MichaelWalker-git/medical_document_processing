# Testing Guide - Medical Document Processing System

## Overview
This guide walks through testing the application locally using Docker Compose.

---

## Prerequisites

1. **Docker & Docker Compose** installed
2. **AWS Credentials** (for Bedrock - optional for basic testing)
3. **Git** repository cloned

---

## Quick Start

### 1. Set Up Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your AWS credentials (if testing Bedrock)
# For basic document management testing, you can skip AWS credentials
```

### 2. Start Services with Docker Compose

```bash
# Build and start all services (PostgreSQL + API)
docker-compose up --build

# Or run in detached mode
docker-compose up -d --build
```

**Expected Output:**
- PostgreSQL container starts on port 5432
- FastAPI app starts on port 8000
- You should see logs from both services

### 3. Verify Health Check

```bash
# Test the health endpoint
curl http://localhost:8000/health

# Expected response:
# {
#   "status": "healthy",
#   "app_name": "Medical Docs Processor",
#   "version": "0.1.0",
#   "environment": "development"
# }
```

### 4. Access API Documentation

Open in your browser:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Testing Document Management (Part 1)

### Create a Document

```bash
curl -X POST http://localhost:8000/documents \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test SOAP Note",
    "content": "SOAP Note\nDate: 2024-01-15\nPatient: John Doe\n\nSubjective: Patient reports headache.\nObjective: BP 120/80, Temp 98.6F\nAssessment: Tension headache\nPlan: Rest and hydration",
    "document_type": "soap_note",
    "patient_id": "patient-001"
  }'
```

**Expected Response:**
```json
{
  "id": 1,
  "title": "Test SOAP Note",
  "content": "SOAP Note...",
  "document_type": "soap_note",
  "patient_id": "patient-001",
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-01-15T10:00:00Z"
}
```

### List Documents

```bash
# List all documents (paginated)
curl http://localhost:8000/documents?page=1&size=10

# With sorting
curl "http://localhost:8000/documents?page=1&size=10&sort_by=created_at&order=desc"
```

### Get Specific Document

```bash
# Replace {id} with actual document ID
curl http://localhost:8000/documents/1
```

### Update Document

```bash
curl -X PUT http://localhost:8000/documents/1 \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Updated SOAP Note"
  }'
```

### Delete Document

```bash
curl -X DELETE http://localhost:8000/documents/1
```

---

## Testing Summarization (Part 2)

**Note:** Requires valid AWS Bedrock credentials in `.env`

### Brief Summary

```bash
curl -X POST http://localhost:8000/summarize_note \
  -H "Content-Type: application/json" \
  -d '{
    "note_text": "SOAP Note\nDate: 01/15/2024\nPatient: Jane Smith (patient-002)\n\nSubjective:\nPatient presents with persistent cough for 5 days, worsening at night. Reports fever up to 101°F. Denies shortness of breath.\n\nObjective:\nVitals: BP 118/76, HR 88, Temp 100.2°F, RR 16, O2 Sat 98%\nLungs: Slight rhonchi in right lower lobe, no wheezing\nThroat: Mild erythema\n\nAssessment:\nAcute bronchitis, likely viral etiology\n\nPlan:\n1. Supportive care with rest and hydration\n2. Guaifenesin 400mg PO Q4H PRN for cough\n3. Acetaminophen 650mg PO Q6H PRN for fever\n4. Return if symptoms worsen or persist >7 days\n5. F/U in 1 week PRN",
    "summary_type": "brief"
  }'
```

### Detailed Summary

```bash
curl -X POST http://localhost:8000/summarize_note \
  -H "Content-Type: application/json" \
  -d '{
    "note_text": "...",
    "summary_type": "detailed"
  }'
```

### Patient-Friendly Summary

```bash
curl -X POST http://localhost:8000/summarize_note \
  -H "Content-Type: application/json" \
  -d '{
    "note_text": "...",
    "summary_type": "patient_friendly"
  }'
```

---

## Testing with Provided SOAP Notes

### Load a Real SOAP Note

```bash
# Read one of the provided SOAP notes
curl -X POST http://localhost:8000/documents \
  -H "Content-Type: application/json" \
  -d "{
    \"title\": \"SOAP Note 01\",
    \"content\": \"$(cat data/soap_01.txt)\",
    \"document_type\": \"soap_note\"
  }"

# Then summarize it
SOAP_CONTENT=$(cat data/soap_01.txt)
curl -X POST http://localhost:8000/summarize_note \
  -H "Content-Type: application/json" \
  -d "{
    \"note_text\": \"$SOAP_CONTENT\",
    \"summary_type\": \"brief\"
  }"
```

---

## Troubleshooting

### Issue: Database Connection Error

**Symptom:** `ConnectionRefusedError` or database errors

**Solution:**
```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# View PostgreSQL logs
docker logs medical-docs-postgres

# Restart services
docker-compose down
docker-compose up --build
```

### Issue: Port Already in Use

**Symptom:** `Address already in use` error

**Solution:**
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process or change port in docker-compose.yml
```

### Issue: Bedrock Authentication Error

**Symptom:** `Unable to locate credentials` or `InvalidSignatureException`

**Solution:**
1. Verify AWS credentials in `.env`:
   ```bash
   AWS_ACCESS_KEY_ID=your_key_here
   AWS_SECRET_ACCESS_KEY=your_secret_here
   AWS_REGION=us-east-1
   ```

2. Or use AWS CLI credentials:
   ```bash
   aws configure
   ```

3. Test without Bedrock:
   - Document management works without AWS credentials
   - Summarization requires Bedrock access

### Issue: Import Errors

**Symptom:** `ModuleNotFoundError` or import errors

**Solution:**
```bash
# Rebuild containers
docker-compose down
docker-compose build --no-cache
docker-compose up
```

---

## Viewing Logs

### All Services

```bash
docker-compose logs -f
```

### Just API Logs

```bash
docker-compose logs -f api
```

### Just Database Logs

```bash
docker-compose logs -f postgres
```

---

## Stopping Services

```bash
# Stop services (keeps data)
docker-compose stop

# Stop and remove containers (keeps volumes)
docker-compose down

# Stop, remove containers, and remove volumes (fresh start)
docker-compose down -v
```

---

## Testing Checklist

- [ ] Services start successfully
- [ ] Health check returns 200 OK
- [ ] Can create a document
- [ ] Can list documents with pagination
- [ ] Can retrieve a specific document
- [ ] Can update a document
- [ ] Can delete a document
- [ ] Can generate brief summary (if AWS configured)
- [ ] Can generate detailed summary (if AWS configured)
- [ ] Can generate patient-friendly summary (if AWS configured)
- [ ] Swagger UI is accessible
- [ ] Logs show structured output

---

## Next Steps

Once basic testing is complete:
1. Test with all 10 provided SOAP notes
2. Verify edge case handling
3. Check database persistence
4. Monitor token usage (for Bedrock)
5. Test error scenarios

---

## Manual Testing Script

Save this as `test.sh` for automated testing:

```bash
#!/bin/bash

BASE_URL="http://localhost:8000"

echo "Testing Health Check..."
curl -s $BASE_URL/health | jq .

echo -e "\n\nCreating Document..."
DOC_ID=$(curl -s -X POST $BASE_URL/documents \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test Document",
    "content": "Test content",
    "document_type": "soap_note"
  }' | jq -r '.id')

echo "Created document with ID: $DOC_ID"

echo -e "\n\nListing Documents..."
curl -s "$BASE_URL/documents?page=1&size=10" | jq .

echo -e "\n\nGetting Document $DOC_ID..."
curl -s $BASE_URL/documents/$DOC_ID | jq .

echo -e "\n\nDeleting Document $DOC_ID..."
curl -s -X DELETE $BASE_URL/documents/$DOC_ID | jq .

echo -e "\n\nAll tests completed!"
```

Run with:
```bash
chmod +x test.sh
./test.sh
