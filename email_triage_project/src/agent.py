import os
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv() # Load environment variables

# Define Output Schema
class EmailAnalysis(BaseModel):
    priority: str = Field(description="Priority: 'high', 'medium', or 'low'")
    category: str = Field(description="Category (e.g., Exam, Internship, Promo)")
    summary: str = Field(description="Max 15 words summary")
    action_needed: bool = Field(description="True if user must do something")

# Initialize Model
llm = ChatGoogleGenerativeAI(
    model="gemini-flash-latest",
    temperature=0.0,
    google_api_key=os.environ.get("GEMINI_API_KEY")
)
structured_llm = llm.with_structured_output(EmailAnalysis)

SYSTEM_PROMPT = """
You are a strict email triage assistant for a student.
RULES:
- HIGH: From 'Sathyabama', Exams, Placements, or Deadlines < 48h.
- MEDIUM: Technical events (Webinars, Hackathons) with registration links.
- LOW: Ads, Newsletters, 'Bootcamp' sales, General spam.
"""

def analyze_email(email_text: str):
    """Sends email text to Gemini and returns structured data."""
    try:
        full_prompt = f"{SYSTEM_PROMPT}\n\nEmail Content:\n{email_text}"
        ans = structured_llm.invoke(full_prompt)
        print(ans)
        return ans
    except Exception as e:
        print(f"AI Error: {e}")
        # Return a fallback object so the app doesn't crash
        return EmailAnalysis(
            priority="low", 
            category="Error", 
            summary="Could not analyze email.", 
            action_needed=False
        )