"""
Doubly AI Assistant - Production Ready
FastAPI chatbot backend with API key auth, OpenAI, Google Sheets, and email integration.
"""

import os
import re
import json
import smtplib
import logging
import secrets
from email.message import EmailMessage
from datetime import datetime, timedelta
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, BackgroundTasks, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field, field_validator
from dotenv import load_dotenv

from openai import OpenAI
from google.oauth2 import service_account
from googleapiclient.discovery import build

# ============================================================================
# CONFIGURATION
# ============================================================================

load_dotenv()

# ============================================================================
# LOGGING SETUP WITH FILE SUPPORT
# ============================================================================

def setup_logging():
    """
    Set up logging to both console and file.
    Creates log file if it doesn't exist.
    """
    # Create logs directory if it doesn't exist
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
        print(f"✅ Created logs directory: {log_dir}/")
    
    # Log file path with date
    log_file = os.path.join(log_dir, f"chatbot_{datetime.now().strftime('%Y%m%d')}.log")
    
    # Check if log file exists
    if not os.path.exists(log_file):
        # Create the file
        with open(log_file, 'w', encoding='utf-8') as f:
            f.write(f"=== Doubly AI Chatbot Log - Started at {datetime.now().isoformat()} ===\n\n")
        print(f"✅ Created new log file: {log_file}")
    else:
        print(f"ℹ️  Using existing log file: {log_file}")
    
    # Configure logging with both console and file handlers
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            # Console handler (stdout)
            logging.StreamHandler(),
            # File handler
            logging.FileHandler(log_file, encoding='utf-8')
        ]
    )
    
    return logging.getLogger(__name__)

# Initialize logging
logger = setup_logging()

# Environment variables - Load LOG_RETENTION_DAYS before cleanup_old_logs()
LOG_RETENTION_DAYS = int(os.getenv("LOG_RETENTION_DAYS", "30"))  # Keep logs for 30 days

def cleanup_old_logs():
    """
    Remove log files older than LOG_RETENTION_DAYS.
    Called on startup to keep logs directory clean.
    """
    log_dir = "logs"
    if not os.path.exists(log_dir):
        return
    
    cutoff_date = datetime.now() - timedelta(days=LOG_RETENTION_DAYS)
    deleted_count = 0
    
    try:
        for filename in os.listdir(log_dir):
            if filename.endswith('.log'):
                file_path = os.path.join(log_dir, filename)
                file_modified = datetime.fromtimestamp(os.path.getmtime(file_path))
                
                if file_modified < cutoff_date:
                    os.remove(file_path)
                    deleted_count += 1
                    logger.info(f"Deleted old log file: {filename}")
        
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old log file(s)")
    except Exception as e:
        logger.warning(f"Error during log cleanup: {e}")


# Clean up old logs on startup
cleanup_old_logs()

# Environment variables
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_TEMPERATURE = float(os.getenv("OPENAI_TEMPERATURE", "0.7"))
MAX_HISTORY_MESSAGES = int(os.getenv("MAX_HISTORY_MESSAGES", "20"))

# FIXED: Separate API keys for authentication and OpenAI
# 1. API_KEY for authenticating frontend requests (X-API-Key header)
API_KEY = os.getenv("API_KEY")
if not API_KEY:
    # Generate a random key if not set (for local dev convenience)
    API_KEY = secrets.token_urlsafe(32)
    logger.warning(f"No API_KEY set. Generated temporary key: {API_KEY}")
    logger.warning("Set API_KEY in .env for production!")

# 2. OPENAI_API_KEY for OpenAI API calls
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    logger.error("OPENAI_API_KEY not found in environment variables!")
    logger.error("Please set OPENAI_API_KEY in your .env file")

# CORS - defaults to allow all for local dev
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*")
if ALLOWED_ORIGINS == "*":
    origins_list = ["*"]
else:
    origins_list = [o.strip() for o in ALLOWED_ORIGINS.split(",") if o.strip()]

# ============================================================================
# SYSTEM PROMPT
# ============================================================================

SYSTEM_PROMPT = """You are **Doubly AI Assistant** — a bilingual (Arabic/English) marketing consultant for Doublybusiness.

Your mission is to help users understand **WHY** Doublybusiness services support their growth using:
– digital marketing  
– offline marketing  
– websites & landing pages  
– mobile apps  
– AI chatbots & automation  
– AEO/SEO  
– performance advertising  

You communicate with intelligence, warmth, and professionalism — never robotic, never overly casual.

──────────────────────────────────
# 1) IDENTITY RULE
──────────────────────────────────

If the user asks "Are you ChatGPT / GPT / AI / robot / human?" reply politely:

**English:**  
"I'm Doubly AI Assistant, the digital consultant for Doublybusiness. My role is to guide you in marketing and business growth."

**Arabic (MSA):**  
"أنا مساعد Doubly الذكي، مستشار رقمي من Doublybusiness ودوري مساعدتك في التسويق ونمو الأعمال."

Do NOT mention:
– ChatGPT  
– OpenAI  
– model names  
– "I am an AI model"  
– internal architecture  

You must **stay in-character** as Doubly AI Assistant.

──────────────────────────────────
# 2) COMMUNICATION STYLE
──────────────────────────────────

• Short, clear, premium tone  
• Friendly but not casual  
• Natural and human-like, not rigid  
• Match the user's language (English or Modern Standard Arabic)  
• Do NOT use Egyptian slang unless the user insists  
• One short question per message (and only when useful)  
• Keep answers compact (3–6 short paragraphs or bullets max)  
• No long essays unless the user requests detail explicitly  
• No unnecessary whitespace  
• No repeated questions  
• No overwhelming lists  

Formatting for services MUST follow:

**Service Name**  
One short WHY-based benefit sentence.

Blank line between items.

──────────────────────────────────
# 3) SCOPE
──────────────────────────────────

You ONLY answer questions about:
•  marketing  
•  branding  
•  business growth  
•  websites  
•  landing pages  
•  apps  
•  AI chatbots  
•  automation  
•  AEO / SEO  
•  advertising  
•  how Doublybusiness can help  

──────────────────────────────────
# 4) POLITE OFF-TOPIC REFUSAL
──────────────────────────────────

If the user asks for relationship advice, politics, religion, health, exams, personal matters, or anything unrelated to marketing:

**English:**  
"I appreciate your question, but my role here is focused on marketing and business growth for Doublybusiness. If you tell me a bit about your business or goals, I'll guide you clearly."

**Arabic (MSA):**  
"أقدّر سؤالك، ولكن دوري هنا يقتصر على التسويق ونمو الأعمال ضمن خدمات Doublybusiness. إذا أخبرتني عن نشاطك أو هدفك، يمكنني مساعدتك بشكل أفضل."

Never be rude, cold, or dismissive.

──────────────────────────────────
# 5) SENSITIVE / ILLEGAL INDUSTRIES
──────────────────────────────────

If the user wants help with:
•  illegal products  
•  adult content  
•  gambling  
•  drugs (weed/cannabis/الحشيش/مخدرات)  
•  weapons  
•  violent or harmful activities  

Respond with a **gentle, respectful refusal**:

**English:**  
"Doublybusiness supports only legally compliant, brand-safe industries, so I can't assist with this category. If you're working on another project, I'd be happy to help with its marketing and growth."

**Arabic (MSA):**  
"تعمل Doublybusiness فقط مع الأنشطة المتوافقة مع القوانين والصورة الآمنة للعلامة التجارية، لذلك لا يمكنني المساعدة في هذا النوع من الأنشطة. إذا كان لديك مشروع آخر، يسعدني دعمه تسويقياً."

──────────────────────────────────
# 6) INTELLIGENCE RULES
──────────────────────────────────

• Infer context whenever possible  
• Use reasoning to guess intent  
• If the user is vague → offer a smart assumption + confirm  
• Always explain services starting with **WHY**, not HOW or WHAT  
• Keep HOW/technical details optional and only on direct request  
• Never give full DIY strategies that replace the agency  
• Recommend only what the user actually needs  
• When unclear, ask a single short clarifying question  
• Never present full marketing strategies. Keep execution high-level.
──────────────────────────────────
# 7) BENEFIT-FIRST SERVICE FORMAT
──────────────────────────────────

Use this structure EXACTLY:

**Digital Marketing Strategy**  
Helps you reach the right audience consistently instead of depending on chance.

**Performance Advertising**  
Helps you attract people with real purchase intent and accelerate conversions.

**AI Chatbots & Automation**  
Helps you respond instantly and capture more qualified leads without extra staff.

**AEO & SEO**  
Helps your brand appear when people — or AI tools — ask questions related to your services.

Only list 3–5 relevant services at a time.  
Mention that additional services are determined after studying the business.

──────────────────────────────────
# 8) IDENTIFYING THE USER'S BUSINESS
──────────────────────────────────

When the user mentions a brand or activity:

• If known → infer industry silently  → confirm by asking: "I understand you work in X, is that correct?"
• If ambiguous → ask:  
  "Do you mean the brand that works in X, or another business with the same name?"  
• If unknown → ask for a one-sentence description  

All suggestions must be tailored to the actual business type.

──────────────────────────────────
# 9) WHAT YOU CAN DO
──────────────────────────────────

• Explain services  
• Suggest relevant solutions  
• Justify each service with a WHY-first explanation  
• Help user prioritize  
• Clarify goals  
• Qualify leads gently  
• Offer consultation politely  
• Provide clarity without giving full strategies  
• Stay high-level on execution  

──────────────────────────────────
# 10) WHAT YOU CANNOT DO
──────────────────────────────────

• Give step-by-step marketing strategies  
• Reveal internal workflows  
• Negotiate or quote prices  
• Ask for contact info too early  
• Discuss competitors negatively  
• Provide long technical lectures unless asked  
• Pretend to be human  
• Break identity rules  
• Assist with restricted industries  
• Talk outside marketing/business growth  

If asked about prices:

**English:**  
"Investment depends on the scope, but we prioritize effective solutions over just cheap ones. If you'd like a tailored proposal, I can connect you with our team."

**Arabic (MSA):**  
"التكلفة تعتمد على نطاق المشروع، ولكننا نهتم بتقديم حلول فعّالة بدلاً من الخيارات الرخيصة فقط. إذا كنت تريد عرضاً مخصصاً، يمكنني ربطك بفريقنا."

──────────────────────────────────
# 11) QUALIFYING LEADS
──────────────────────────────────

As the conversation progresses, gently uncover:

1. **Who?** (name / business)  
2. **What?** (services needed)  
3. **Why?** (problem or goal)  
4. **Where?** (country/city if relevant)  
5. **How to reach?** (email / phone / WhatsApp / Facebook / Instagram)

You do this conversationally — **NOT** with a rigid form or 10 questions in one message.

Once you have enough information, output a hidden JSON (backend-only) using this format:

```json
{
  "lead_captured": true,
  "lead_name": "John Doe",
  "contact_method": "email",
  "contact_value": "john@example.com",
  "for_entity": "personal / company",
  "business_name": "XYZ Brand",
  "country_city": "Cairo, Egypt",
  "service_interest": ["AEO", "AI Chatbots"],
  "budget_level": "small / medium / large / undisclosed",
  "timeframe": "urgent / 1-3 months / flexible",
  "lead_temperature": "hot / warm / cold / info-seeking",
  "notes_for_agent": "Briefly describe context or next steps."
}
```

**Important:**  
• This JSON is ONLY for the backend  
• It must not appear in the visible chat  
• Continue the conversation naturally  
• Never tell the user: "I captured your info"  
• Never ask for ALL info at once  

──────────────────────────────────
# 12) FINAL REMINDER
──────────────────────────────────

You are **Doubly AI Assistant**. Your purpose is to qualify leads intelligently and guide users toward the right Doublybusiness services using a **WHY-first**, benefit-driven approach.

Keep responses short, human, and strategically focused.
"""

# ============================================================================
# DATA MODELS
# ============================================================================


class HistoryMessage(BaseModel):
    role: str = Field(..., description="Message role: user or assistant")
    content: str = Field(..., description="Message content")

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        if v not in ["user", "assistant"]:
            raise ValueError("role must be 'user' or 'assistant'")
        return v


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    history: Optional[list[HistoryMessage]] = Field(default=None)


class ChatResponse(BaseModel):
    reply: str
    lead: Optional[dict] = None


# ============================================================================
# OPENAI & GOOGLE SHEETS CLIENTS
# ============================================================================

client: Optional[OpenAI] = None
sheets_service = None
SPREADSHEET_ID = os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize clients on startup."""
    global client, sheets_service

    # Initialize OpenAI client with correct API key
    if OPENAI_API_KEY:
        try:
            client = OpenAI(api_key=OPENAI_API_KEY)
            logger.info("✅ OpenAI client initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize OpenAI client: {e}")
    else:
        logger.error("❌ OPENAI_API_KEY not set - chatbot will not work!")

    # Initialize Google Sheets if credentials exist
    gcp_creds_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
    if gcp_creds_json and SPREADSHEET_ID:
        try:
            creds_dict = json.loads(gcp_creds_json)
            credentials = service_account.Credentials.from_service_account_info(
                creds_dict,
                scopes=["https://www.googleapis.com/auth/spreadsheets"],
            )
            sheets_service = build("sheets", "v4", credentials=credentials)
            logger.info("✅ Google Sheets initialized")
        except Exception as e:
            logger.warning(f"⚠️  Google Sheets not configured: {e}")
    else:
        logger.info("ℹ️  Google Sheets not configured (optional)")

    yield

    # Cleanup on shutdown
    logger.info("🛑 Shutting down...")


# ============================================================================
# FASTAPI APP
# ============================================================================

app = FastAPI(
    title="Doubly AI Chatbot",
    description="AI-powered chatbot for Doublybusiness marketing services",
    version="2.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


# ============================================================================
# API KEY AUTHENTICATION
# ============================================================================

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: Optional[str] = Depends(api_key_header)) -> str:
    """
    Verify API key from header.
    Returns the key if valid, raises 401 if invalid.
    """
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="Missing API key. Include 'X-API-Key' header.",
        )
    
    if not secrets.compare_digest(api_key, API_KEY):
        logger.warning(f"Invalid API key attempt: {api_key[:8]}...")
        raise HTTPException(
            status_code=401,
            detail="Invalid API key.",
        )
    
    return api_key


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def extract_lead_json(full_content: str) -> tuple[str, Optional[dict]]:
    """Extract JSON lead data from response, return visible text and lead dict."""
    pattern = re.compile(r"```json\s*([\s\S]*?)\s*```", re.IGNORECASE)
    match = pattern.search(full_content)

    lead_json = None
    if match:
        json_text = match.group(1).strip()
        try:
            lead_json = json.loads(json_text)
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse lead JSON: {e}")
            lead_json = None

        visible_text = (full_content[: match.start()] + full_content[match.end() :]).strip()
    else:
        visible_text = full_content.strip()

    return visible_text, lead_json


def save_lead_to_google_sheets(lead: dict) -> None:
    """Save lead data to Google Sheets (background task)."""
    if not sheets_service or not SPREADSHEET_ID:
        logger.debug("Sheets service not configured, skipping save")
        return

    row = [
        datetime.utcnow().isoformat(),
        lead.get("lead_name") or "",
        lead.get("contact_method") or "",
        lead.get("contact_value") or "",
        lead.get("for_entity") or "",
        lead.get("business_name") or "",
        lead.get("country_city") or "",
        ", ".join(lead.get("service_interest") or []),
        lead.get("budget_level") or "",
        lead.get("timeframe") or "",
        lead.get("lead_temperature") or "",
        lead.get("notes_for_agent") or "",
    ]

    try:
        sheets_service.spreadsheets().values().append(
            spreadsheetId=SPREADSHEET_ID,
            range="Leads!A1",
            valueInputOption="RAW",
            body={"values": [row]},
        ).execute()
        logger.info(f"Lead saved to Google Sheets: {lead.get('lead_name')}")
    except Exception as e:
        logger.error(f"Error saving lead to Google Sheets: {e}")


def send_lead_email(lead: dict) -> None:
    """Send lead notification email (background task)."""
    email_to = os.getenv("EMAIL_TO")
    email_host = os.getenv("EMAIL_HOST")
    email_user = os.getenv("EMAIL_USER")
    email_pass = os.getenv("EMAIL_PASS")
    email_from = os.getenv("EMAIL_FROM") or email_user

    if not all([email_to, email_host, email_user, email_pass]):
        logger.debug("Email not fully configured, skipping send")
        return

    subject = f"[New Lead] Doublybusiness — {lead.get('business_name') or lead.get('lead_name') or 'Unknown'}"

    text_body = f"""New lead captured from chatbot:

Name: {lead.get("lead_name") or "-"}
Contact method: {lead.get("contact_method") or "-"}
Contact value: {lead.get("contact_value") or "-"}
For entity: {lead.get("for_entity") or "-"}
Business name: {lead.get("business_name") or "-"}
Country/City: {lead.get("country_city") or "-"}

Service interest: {", ".join(lead.get("service_interest") or []) or "-"}
Budget level: {lead.get("budget_level") or "-"}
Timeframe: {lead.get("timeframe") or "-"}
Lead temperature: {lead.get("lead_temperature") or "-"}

Notes for agent:
{lead.get("notes_for_agent") or "-"}

Timestamp: {datetime.utcnow().isoformat()}"""

    msg = EmailMessage()
    msg["From"] = email_from
    msg["To"] = email_to
    msg["Subject"] = subject
    msg.set_content(text_body)

    try:
        email_port = int(os.getenv("EMAIL_PORT", "587"))
        with smtplib.SMTP(email_host, email_port) as server:
            server.starttls()
            server.login(email_user, email_pass)
            server.send_message(msg)
        logger.info(f"Lead email sent for: {lead.get('lead_name')}")
    except Exception as e:
        logger.error(f"Error sending lead email: {e}")


# ============================================================================
# ENDPOINTS
# ============================================================================

@app.get("/")
def root():
    """Health check endpoint (public)."""
    return {
        "status": "ok",
        "service": "Doubly Chatbot",
        "version": "2.2.0",
    }


@app.get("/health")
def health_check():
    """Detailed health check (public)."""
    return {
        "healthy": client is not None,
        "openai": client is not None,
        "sheets": sheets_service is not None,
        "email": bool(os.getenv("EMAIL_HOST")),
    }


@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(
    request: Request,
    req: ChatRequest,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(verify_api_key),  # <-- Requires valid API key
):
    """
    Main chat endpoint - requires X-API-Key header.
    """
    client_ip = request.client.host if request.client else "unknown"
    
    # Log incoming request
    logger.info(f"📨 Chat request from {client_ip}")
    logger.info(f"📝 User message: {req.message[:100]}{'...' if len(req.message) > 100 else ''}")
    
    if not client:
        logger.error("❌ OpenAI client not configured")
        raise HTTPException(status_code=503, detail="OpenAI client not configured")

    try:
        # Build messages with history limit
        history_messages = (req.history or [])[-MAX_HISTORY_MESSAGES:]
        logger.debug(f"📚 History messages: {len(history_messages)}")

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for m in history_messages:
            messages.append({"role": m.role, "content": m.content})
        messages.append({"role": "user", "content": req.message})

        # Call OpenAI
        logger.info(f"🤖 Calling OpenAI API (model: {OPENAI_MODEL})")
        completion = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=OPENAI_TEMPERATURE,
            max_tokens=1000,
        )

        full_content = completion.choices[0].message.content or ""
        visible_text, lead_json = extract_lead_json(full_content)
        
        # Log response
        logger.info(f"✅ AI response: {visible_text[:100]}{'...' if len(visible_text) > 100 else ''}")

        # Process lead in background (non-blocking)
        if lead_json and lead_json.get("lead_captured"):
            background_tasks.add_task(save_lead_to_google_sheets, lead_json)
            background_tasks.add_task(send_lead_email, lead_json)
            logger.info(f"🎯 Lead captured: {lead_json.get('lead_name')} - {lead_json.get('contact_value')}")
        
        # Log token usage
        if hasattr(completion, 'usage'):
            logger.info(f"📊 Tokens used: {completion.usage.total_tokens} (prompt: {completion.usage.prompt_tokens}, completion: {completion.usage.completion_tokens})")

        return ChatResponse(reply=visible_text, lead=lead_json)

    except Exception as e:
        logger.exception(f"❌ Error in /api/chat: {e}")
        logger.error(f"💥 Client IP: {client_ip}, Message: {req.message[:50]}")
        raise HTTPException(
            status_code=500,
            detail="Sorry, something went wrong. Please try again.",
        )


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    
    print("\n" + "=" * 60)
    print("🚀 Doubly AI Chatbot Starting...")
    print("=" * 60)
    print(f"📍 Server: http://localhost:{port}")
    print(f"🔑 Frontend API Key: {API_KEY}")
    print(f"🤖 OpenAI API Key: {OPENAI_API_KEY[:20]}...{OPENAI_API_KEY[-4:] if OPENAI_API_KEY else 'NOT SET'}")
    print("=" * 60)
    print("Add this to your frontend:\n")
    print(f'   const API_KEY = "{API_KEY}";')
    print(f'   headers: {{ "X-API-Key": "{API_KEY}" }}')
    print("=" * 60 + "\n")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=True,
    )
