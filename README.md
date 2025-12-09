# Take-Home Assignment Packet

**This is the complete packet to send to candidates.**

## Contents

- `instructions.md` - The full assignment instructions
- `data/` - 10 SOAP notes for the assignment (soap_01 through soap_10)

## How to Send

You can send this entire `candidate_packet/` directory to candidates. Options:

1. **Zip the folder:**
   ```bash
   cd candidate_packet
   zip -r take-home-assignment.zip .
   ```

2. **Copy to a new repo:**
   ```bash
   cp -r candidate_packet/* /path/to/candidate-assignment/
   ```

3. **Send via email:** Attach the zipped folder or share via file hosting.

## What's Included

The instructions ask candidates to build a medical document processing backend with:
1. FastAPI foundation
2. LLM API integration
3. RAG pipeline
4. Agent for structured data extraction
5. FHIR format conversion
6. Docker containerization

The 10 SOAP notes in `data/` include a mix of clinical scenarios with varying data quality—some clean, some with realistic edge cases. The instructions hint at robustness requirements without revealing specific trap categories.

## What's NOT Included (Confidential)

The following are kept separate in `evaluation_materials/`:
- **17 blind test notes** - Used to test generalization
- Evaluation rubrics and trap explanations
- Answer keys with expected outputs

---

**⚠️ Do not include anything from `evaluation_materials/` when sending to candidates.**
