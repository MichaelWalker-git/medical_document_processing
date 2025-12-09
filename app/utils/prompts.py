"""
Prompt templates for LLM operations
"""

# System prompts for different tasks
SUMMARIZATION_SYSTEM = """You are a medical AI assistant specialized in summarizing clinical documentation. 
You understand medical terminology and can create clear, accurate summaries of medical encounters."""


# Summarization prompts
BRIEF_SUMMARY_PROMPT = """Provide a brief, concise summary of the following medical note in 2-3 sentences. 
Focus on the key clinical findings, diagnosis, and treatment plan.

Medical Note:
{note_text}

Brief Summary:"""


DETAILED_SUMMARY_PROMPT = """Provide a comprehensive summary of the following medical note, organized into clear sections:

1. **Chief Complaint & History**: Main reason for visit and relevant history
2. **Key Findings**: Important vitals, exam findings, and test results
3. **Assessment**: Diagnosis or clinical impression
4. **Plan**: Treatment plan, medications, and follow-up

Medical Note:
{note_text}

Detailed Summary:"""


PATIENT_FRIENDLY_SUMMARY_PROMPT = """Create a patient-friendly summary of the following medical note that:
- Uses simple, non-medical language
- Explains medical terms in layperson's terms
- Is clear and easy to understand
- Maintains accuracy while being accessible
- Is appropriate for a patient to read

Medical Note:
{note_text}

Patient-Friendly Summary:"""


def get_summarization_prompt(note_text: str, summary_type: str) -> tuple[str, str]:
    """
    Get the appropriate prompt for summarization
    
    Args:
        note_text: The medical note text
        summary_type: Type of summary (brief, detailed, patient_friendly)
        
    Returns:
        Tuple of (system_prompt, user_prompt)
    """
    prompt_map = {
        "brief": BRIEF_SUMMARY_PROMPT,
        "detailed": DETAILED_SUMMARY_PROMPT,
        "patient_friendly": PATIENT_FRIENDLY_SUMMARY_PROMPT,
    }
    
    user_prompt = prompt_map.get(summary_type, BRIEF_SUMMARY_PROMPT).format(
        note_text=note_text
    )
    
    return SUMMARIZATION_SYSTEM, user_prompt
