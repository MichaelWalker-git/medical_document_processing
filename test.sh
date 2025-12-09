#!/bin/bash

# Color codes for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

BASE_URL="http://localhost:8000"

echo -e "${YELLOW}================================${NC}"
echo -e "${YELLOW}Medical Document Processor Tests${NC}"
echo -e "${YELLOW}================================${NC}\n"

# Test 1: Health Check
echo -e "${YELLOW}[1/6] Testing Health Check...${NC}"
HEALTH=$(curl -s $BASE_URL/health)
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Health check passed${NC}"
    echo "$HEALTH" | jq .
else
    echo -e "${RED}✗ Health check failed${NC}"
    exit 1
fi

# Test 2: Create Document
echo -e "\n${YELLOW}[2/6] Creating Document...${NC}"
CREATE_RESPONSE=$(curl -s -X POST $BASE_URL/documents \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test SOAP Note",
    "content": "SOAP Note\nDate: 2024-01-15\nPatient: Test Patient\n\nSubjective: Patient reports headache.\nObjective: BP 120/80, Temp 98.6F\nAssessment: Tension headache\nPlan: Rest and hydration",
    "document_type": "soap_note",
    "patient_id": "test-001"
  }')

DOC_ID=$(echo $CREATE_RESPONSE | jq -r '.id')

if [ "$DOC_ID" != "null" ] && [ -n "$DOC_ID" ]; then
    echo -e "${GREEN}✓ Document created with ID: $DOC_ID${NC}"
    echo "$CREATE_RESPONSE" | jq .
else
    echo -e "${RED}✗ Failed to create document${NC}"
    echo "$CREATE_RESPONSE"
    exit 1
fi

# Test 3: List Documents
echo -e "\n${YELLOW}[3/6] Listing Documents...${NC}"
LIST_RESPONSE=$(curl -s "$BASE_URL/documents?page=1&size=10")
TOTAL=$(echo $LIST_RESPONSE | jq -r '.total')

if [ "$TOTAL" -ge 1 ]; then
    echo -e "${GREEN}✓ Found $TOTAL document(s)${NC}"
    echo "$LIST_RESPONSE" | jq '.items[] | {id, title, document_type}'
else
    echo -e "${RED}✗ Failed to list documents${NC}"
    exit 1
fi

# Test 4: Get Specific Document
echo -e "\n${YELLOW}[4/6] Getting Document $DOC_ID...${NC}"
GET_RESPONSE=$(curl -s $BASE_URL/documents/$DOC_ID)
GET_ID=$(echo $GET_RESPONSE | jq -r '.id')

if [ "$GET_ID" = "$DOC_ID" ]; then
    echo -e "${GREEN}✓ Retrieved document successfully${NC}"
    echo "$GET_RESPONSE" | jq '{id, title, document_type, patient_id}'
else
    echo -e "${RED}✗ Failed to retrieve document${NC}"
    exit 1
fi

# Test 5: Update Document
echo -e "\n${YELLOW}[5/6] Updating Document $DOC_ID...${NC}"
UPDATE_RESPONSE=$(curl -s -X PUT $BASE_URL/documents/$DOC_ID \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Updated Test SOAP Note"
  }')

UPDATED_TITLE=$(echo $UPDATE_RESPONSE | jq -r '.title')

if [ "$UPDATED_TITLE" = "Updated Test SOAP Note" ]; then
    echo -e "${GREEN}✓ Document updated successfully${NC}"
    echo "$UPDATE_RESPONSE" | jq '{id, title, updated_at}'
else
    echo -e "${RED}✗ Failed to update document${NC}"
    exit 1
fi

# Test 6: Delete Document
echo -e "\n${YELLOW}[6/6] Deleting Document $DOC_ID...${NC}"
DELETE_RESPONSE=$(curl -s -X DELETE $BASE_URL/documents/$DOC_ID)
DELETE_ID=$(echo $DELETE_RESPONSE | jq -r '.id')

if [ "$DELETE_ID" = "$DOC_ID" ]; then
    echo -e "${GREEN}✓ Document deleted successfully${NC}"
    echo "$DELETE_RESPONSE" | jq .
else
    echo -e "${RED}✗ Failed to delete document${NC}"
    exit 1
fi

# Summary
echo -e "\n${YELLOW}================================${NC}"
echo -e "${GREEN}✓ All tests passed!${NC}"
echo -e "${YELLOW}================================${NC}\n"

echo -e "Next steps:"
echo -e "  • Test summarization with: curl -X POST $BASE_URL/summarize_note -H 'Content-Type: application/json' -d '{\"note_text\":\"...\",\"summary_type\":\"brief\"}'"
echo -e "  • View API docs at: http://localhost:8000/docs"
echo -e "  • Check logs with: docker-compose logs -f api\n"
