#!/usr/bin/env python3
"""
End-to-End Test Script for Medical Document Processing System

Tests all 10 SOAP notes through the complete pipeline:
1. Document creation
2. Summarization
3. Structured extraction (with ICD-10/RxNorm enrichment)
4. FHIR conversion

Generates a detailed test report.
"""
import asyncio
import json
import time
from pathlib import Path
from typing import Dict, List, Any
import httpx

BASE_URL = "http://localhost:8000"
DATA_DIR = Path(__file__).parent.parent / "data"

class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


class TestRunner:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=60.0)
        self.results: List[Dict[str, Any]] = []
        self.start_time = None
        
    async def check_health(self) -> bool:
        """Verify system is running"""
        try:
            response = await self.client.get(f"{BASE_URL}/health")
            return response.status_code == 200
        except Exception as e:
            print(f"{Colors.RED}✗ System not reachable: {e}{Colors.RESET}")
            return False
    
    async def create_document(self, title: str, content: str, doc_type: str = "soap_note") -> Dict[str, Any]:
        """Create a document"""
        response = await self.client.post(
            f"{BASE_URL}/documents",
            json={
                "title": title,
                "content": content,
                "document_type": doc_type,
            }
        )
        response.raise_for_status()
        return response.json()
    
    async def summarize_note(self, content: str) -> Dict[str, Any]:
        """Summarize a medical note"""
        response = await self.client.post(
            f"{BASE_URL}/summarize_note",
            json={
                "note_text": content,
                "summary_type": "brief"
            }
        )
        response.raise_for_status()
        return response.json()
    
    async def extract_structured(self, document_id: int) -> Dict[str, Any]:
        """Extract structured data from document"""
        response = await self.client.post(
            f"{BASE_URL}/extraction/extract",
            json={
                "document_id": document_id,
                "force_refresh": False,
                "enrich_codes": True
            }
        )
        response.raise_for_status()
        return response.json()
    
    async def convert_to_fhir(self, extraction: Dict[str, Any]) -> Dict[str, Any]:
        """Convert extraction to FHIR"""
        response = await self.client.post(
            f"{BASE_URL}/to_fhir",
            json=extraction
        )
        response.raise_for_status()
        return response.json()
    
    async def test_soap_note(self, soap_file: Path) -> Dict[str, Any]:
        """Test a single SOAP note through complete pipeline"""
        note_name = soap_file.stem
        print(f"\n{Colors.BLUE}{Colors.BOLD}Testing {note_name}...{Colors.RESET}")
        
        result = {
            "note": note_name,
            "success": False,
            "stages": {},
            "flags": [],
            "errors": []
        }
        
        try:
            # Read SOAP note
            content = soap_file.read_text()
            
            # Stage 1: Create document
            print(f"  {Colors.YELLOW}→{Colors.RESET} Creating document...")
            doc_start = time.time()
            doc = await self.create_document(
                title=f"Test: {note_name}",
                content=content
            )
            doc_time = time.time() - doc_start
            result["stages"]["document"] = {
                "success": True,
                "document_id": doc["id"],
                "time": round(doc_time, 2)
            }
            print(f"    {Colors.GREEN}✓{Colors.RESET} Document created (ID: {doc['id']}, {doc_time:.2f}s)")
            
            # Stage 2: Summarization
            print(f"  {Colors.YELLOW}→{Colors.RESET} Generating summary...")
            summ_start = time.time()
            summary = await self.summarize_note(content)
            summ_time = time.time() - summ_start
            result["stages"]["summary"] = {
                "success": True,
                "model": summary.get("model"),
                "tokens": summary.get("total_tokens"),
                "time": round(summ_time, 2),
                "summary": summary.get("summary", "")[:100] + "..."
            }
            print(f"    {Colors.GREEN}✓{Colors.RESET} Summary generated ({summary.get('model')}, {summary.get('total_tokens')} tokens, {summ_time:.2f}s)")
            
            # Stage 3: Structured extraction
            print(f"  {Colors.YELLOW}→{Colors.RESET} Extracting structured data...")
            extract_start = time.time()
            extraction = await self.extract_structured(doc["id"])
            extract_time = time.time() - extract_start
            
            # Analyze extraction
            patient = extraction.get("patient", {})
            diagnoses = extraction.get("diagnoses", [])
            medications = extraction.get("medications", [])
            vitals = extraction.get("vitals", {})
            flags = extraction.get("flags", [])
            confidence = extraction.get("overall_confidence", 0)
            
            result["stages"]["extraction"] = {
                "success": True,
                "time": round(extract_time, 2),
                "patient_name": patient.get("name"),
                "num_diagnoses": len(diagnoses),
                "num_medications": len(medications),
                "has_vitals": bool(vitals),
                "overall_confidence": round(confidence, 2),
                "num_flags": len(flags)
            }
            result["flags"] = flags
            
            print(f"    {Colors.GREEN}✓{Colors.RESET} Extracted {len(diagnoses)} diagnoses, {len(medications)} medications ({extract_time:.2f}s)")
            if flags:
                print(f"    {Colors.YELLOW}⚠{Colors.RESET} {len(flags)} quality flags detected")
                for flag in flags:
                    print(f"      • {flag.get('type')}: {flag.get('description')}")
            
            # Check for ICD-10/RxNorm enrichment
            icd10_count = sum(1 for d in diagnoses if d.get("icd10_codes"))
            rxnorm_count = sum(1 for m in medications if m.get("rxnorm_codes"))
            print(f"    {Colors.GREEN}✓{Colors.RESET} Enriched {icd10_count}/{len(diagnoses)} diagnoses with ICD-10, {rxnorm_count}/{len(medications)} medications with RxNorm")
            
            # Stage 4: FHIR conversion
            print(f"  {Colors.YELLOW}→{Colors.RESET} Converting to FHIR...")
            fhir_start = time.time()
            fhir_bundle = await self.convert_to_fhir(extraction)
            fhir_time = time.time() - fhir_start
            
            num_resources = len(fhir_bundle.get("entry", []))
            result["stages"]["fhir"] = {
                "success": True,
                "time": round(fhir_time, 2),
                "bundle_type": fhir_bundle.get("type"),
                "num_resources": num_resources
            }
            print(f"    {Colors.GREEN}✓{Colors.RESET} FHIR Bundle created ({num_resources} resources, {fhir_time:.2f}s)")
            
            result["success"] = True
            print(f"  {Colors.GREEN}{Colors.BOLD}✓ {note_name} PASSED{Colors.RESET}")
            
        except Exception as e:
            error_msg = str(e)
            result["errors"].append(error_msg)
            print(f"  {Colors.RED}{Colors.BOLD}✗ {note_name} FAILED: {error_msg}{Colors.RESET}")
        
        return result
    
    async def run_all_tests(self):
        """Run tests on all SOAP notes"""
        self.start_time = time.time()
        
        print(f"{Colors.BOLD}{'='*60}{Colors.RESET}")
        print(f"{Colors.BOLD}Medical Document Processing - End-to-End Tests{Colors.RESET}")
        print(f"{Colors.BOLD}{'='*60}{Colors.RESET}")
        
        # Check system health
        print(f"\n{Colors.YELLOW}Checking system health...{Colors.RESET}")
        if not await self.check_health():
            print(f"{Colors.RED}System not available. Please start with: docker compose up{Colors.RESET}")
            return
        print(f"{Colors.GREEN}✓ System is healthy{Colors.RESET}")
        
        # Find all SOAP notes
        soap_files = sorted(DATA_DIR.glob("soap_*.txt"))
        print(f"\n{Colors.BOLD}Found {len(soap_files)} SOAP notes to test{Colors.RESET}")
        
        # Run tests
        for soap_file in soap_files:
            result = await self.test_soap_note(soap_file)
            self.results.append(result)
        
        # Generate report
        await self.generate_report()
        
        await self.client.aclose()
    
    async def generate_report(self):
        """Generate test summary report"""
        total_time = time.time() - self.start_time
        
        print(f"\n{Colors.BOLD}{'='*60}{Colors.RESET}")
        print(f"{Colors.BOLD}Test Summary{Colors.RESET}")
        print(f"{Colors.BOLD}{'='*60}{Colors.RESET}")
        
        passed = sum(1 for r in self.results if r["success"])
        failed = len(self.results) - passed
        
        print(f"\n{Colors.BOLD}Results:{Colors.RESET}")
        print(f"  Total tests: {len(self.results)}")
        print(f"  {Colors.GREEN}Passed: {passed}{Colors.RESET}")
        print(f"  {Colors.RED}Failed: {failed}{Colors.RESET}")
        print(f"  Duration: {total_time:.2f}s")
        
        # Aggregate statistics
        if self.results:
            print(f"\n{Colors.BOLD}Performance:{Colors.RESET}")
            
            # Calculate averages for successful tests
            successful_results = [r for r in self.results if r["success"]]
            if successful_results:
                avg_summary_time = sum(
                    r["stages"].get("summary", {}).get("time", 0) 
                    for r in successful_results
                ) / len(successful_results)
                
                avg_extract_time = sum(
                    r["stages"].get("extraction", {}).get("time", 0) 
                    for r in successful_results
                ) / len(successful_results)
                
                avg_fhir_time = sum(
                    r["stages"].get("fhir", {}).get("time", 0) 
                    for r in successful_results
                ) / len(successful_results)
                
                print(f"  Avg summarization: {avg_summary_time:.2f}s")
                print(f"  Avg extraction: {avg_extract_time:.2f}s")
                print(f"  Avg FHIR conversion: {avg_fhir_time:.2f}s")
            
            # Quality flags analysis
            all_flags = []
            for r in self.results:
                all_flags.extend(r.get("flags", []))
            
            if all_flags:
                print(f"\n{Colors.BOLD}Quality Flags Detected:{Colors.RESET}")
                flag_types = {}
                for flag in all_flags:
                    flag_type = flag.get("type", "unknown")
                    flag_types[flag_type] = flag_types.get(flag_type, 0) + 1
                
                for flag_type, count in sorted(flag_types.items(), key=lambda x: -x[1]):
                    print(f"  • {flag_type}: {count} occurrences")
        
        # Save detailed report
        report_file = Path("test_report.json")
        with open(report_file, "w") as f:
            json.dump({
                "summary": {
                    "total": len(self.results),
                    "passed": passed,
                    "failed": failed,
                    "duration": round(total_time, 2)
                },
                "results": self.results
            }, f, indent=2)
        
        print(f"\n{Colors.BOLD}Detailed report saved to: {report_file}{Colors.RESET}")
        
        if failed == 0:
            print(f"\n{Colors.GREEN}{Colors.BOLD}🎉 ALL TESTS PASSED!{Colors.RESET}")
        else:
            print(f"\n{Colors.YELLOW}{Colors.BOLD}⚠ Some tests failed. Review errors above.{Colors.RESET}")


async def main():
    runner = TestRunner()
    await runner.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
