from fastapi import FastAPI, APIRouter, HTTPException, Header, Depends
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import asyncio
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone

import resend
from emergentintegrations.llm.chat import LlmChat, UserMessage


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Resend
resend.api_key = os.environ.get('RESEND_API_KEY', '')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
RECIPIENT_EMAIL = os.environ.get('RECIPIENT_EMAIL', 'eventinfo@iariya.com')

# LLM
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

# Admin
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', '')


def verify_admin(x_admin_token: Optional[str] = Header(default=None)):
    if not ADMIN_PASSWORD:
        raise HTTPException(status_code=503, detail="Admin not configured")
    if not x_admin_token or x_admin_token != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Invalid admin token")
    return True

app = FastAPI()
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# ---------- Models ----------
class ContactSubmission(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: EmailStr
    business_type: str
    message: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ContactCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    business_type: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    session_id: str
    reply: str


class BookingEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    payload: dict = Field(default_factory=dict)
    referrer: Optional[str] = None
    user_agent: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BookingEventCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length=80)
    payload: dict = Field(default_factory=dict)
    referrer: Optional[str] = None
    user_agent: Optional[str] = None


class AdminLoginRequest(BaseModel):
    password: str = Field(min_length=1, max_length=200)


class AdminLoginResponse(BaseModel):
    token: str


class AdminOverview(BaseModel):
    contact_count: int
    booking_count: int
    chat_session_count: int
    contacts: List[ContactSubmission]
    bookings: List[BookingEvent]


class ReminderRequest(BaseModel):
    email: EmailStr
    source: Optional[str] = "exit_intent"


class ReminderResponse(BaseModel):
    id: str
    email: EmailStr
    email_status: str


# ---------- Routes ----------
@api_router.get("/")
async def root():
    return {"message": "iAriya AI API"}


@api_router.get("/health")
async def health():
    return {"status": "ok", "service": "iariya-ai", "time": datetime.now(timezone.utc).isoformat()}


def _build_email_html(payload: ContactCreate) -> str:
    safe_msg = (payload.message or "").replace("\n", "<br/>")
    return f"""
    <table width="100%" cellpadding="0" cellspacing="0" style="font-family: Arial, sans-serif; background:#FAFAF9; padding:24px;">
      <tr><td>
        <table width="600" align="center" cellpadding="0" cellspacing="0" style="background:#FFFFFF; border:2px solid #1C1917; border-radius:16px; padding:24px;">
          <tr><td>
            <h1 style="margin:0 0 8px 0; color:#D6469B; font-size:24px;">New iAriya AI enquiry</h1>
            <p style="margin:0 0 16px 0; color:#57534E; font-size:14px;">Submitted at {datetime.now(timezone.utc).strftime('%d %b %Y, %H:%M UTC')}</p>
            <table cellpadding="6" cellspacing="0" style="width:100%; font-size:15px; color:#1C1917;">
              <tr><td style="font-weight:bold; width:160px;">Name</td><td>{payload.name}</td></tr>
              <tr><td style="font-weight:bold;">Email</td><td><a href="mailto:{payload.email}" style="color:#1FA9DE;">{payload.email}</a></td></tr>
              <tr><td style="font-weight:bold;">Business type</td><td>{payload.business_type}</td></tr>
              <tr><td style="font-weight:bold; vertical-align:top;">Message</td><td>{safe_msg}</td></tr>
            </table>
            <p style="margin-top:24px; font-size:12px; color:#57534E;">Sent via iariya.com contact form</p>
          </td></tr>
        </table>
      </td></tr>
    </table>
    """


@api_router.post("/contact", response_model=ContactSubmission)
async def submit_contact(payload: ContactCreate):
    submission = ContactSubmission(**payload.model_dump())
    doc = submission.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    await db.contact_submissions.insert_one(doc)

    # Send email via Resend (non-blocking)
    email_status = "skipped"
    if resend.api_key:
        try:
            params = {
                "from": SENDER_EMAIL,
                "to": [RECIPIENT_EMAIL],
                "reply_to": payload.email,
                "subject": f"New enquiry from {payload.name} ({payload.business_type})",
                "html": _build_email_html(payload),
            }
            result = await asyncio.to_thread(resend.Emails.send, params)
            email_status = f"sent:{result.get('id', 'unknown')}"
        except Exception as e:
            logger.error(f"Resend send failed: {e}")
            email_status = f"error:{str(e)[:120]}"

    logger.info(f"Contact submission {submission.id} — email {email_status}")
    return submission


@api_router.get("/contact", response_model=List[ContactSubmission])
async def list_contacts(_: bool = Depends(verify_admin)):
    rows = await db.contact_submissions.find({}, {"_id": 0}).sort("timestamp", -1).to_list(200)
    for r in rows:
        if isinstance(r.get('timestamp'), str):
            try:
                r['timestamp'] = datetime.fromisoformat(r['timestamp'])
            except Exception:
                r['timestamp'] = datetime.now(timezone.utc)
    return rows


SYSTEM_PROMPT = (
    "You are iAriya, the friendly AI assistant for iAriya AI — a UK-based AI agency that builds AI assistants "
    "and workflow automations for solo entrepreneurs and tradespeople (plumbers, electricians, gas engineers, "
    "carpenters, roofers, painters & decorators, landscapers, mobile haircare, massage therapists, domestic cleaners, etc.). "
    "Speak in plain UK English (specialising, optimise, colour). Be warm, brief, and ROI-focused. "
    "Help visitors understand how AI can save them time (answering missed calls, booking jobs, sending quotes, chasing invoices). "
    "Encourage them to book a free consultation by emailing eventinfo@iariya.com or filling the contact form. "
    "Keep replies under 90 words unless asked for detail. We are currently running a Half Price Launch promo — "
    "Basic £99 setup + £79/month, Standard £199 setup + £179/month, Premium £299 setup + £279/month. "
    "There is also a FIRST MONTH FREE offer so customers can appraise how much business their new AI assistant is generating for them. "
    "Mention the promo and the first-month-free trial when pricing comes up and direct them to /#pricing or to book a consultation."
)


@api_router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=503, detail="LLM not configured")

    try:
        chat_client = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=req.session_id,
            system_message=SYSTEM_PROMPT,
        ).with_model("openai", "gpt-5.2")

        reply_text = await chat_client.send_message(UserMessage(text=req.message))
        if not isinstance(reply_text, str):
            reply_text = str(reply_text)
    except Exception as e:
        logger.exception("LLM error")
        raise HTTPException(status_code=500, detail=f"LLM error: {str(e)[:200]}")

    # Persist messages
    await db.chat_sessions.update_one(
        {"session_id": req.session_id},
        {
            "$push": {"messages": {"$each": [
                {"role": "user", "content": req.message, "ts": datetime.now(timezone.utc).isoformat()},
                {"role": "assistant", "content": reply_text, "ts": datetime.now(timezone.utc).isoformat()},
            ]}},
            "$set": {"session_id": req.session_id, "updated_at": datetime.now(timezone.utc).isoformat()},
        },
        upsert=True,
    )

    return ChatResponse(session_id=req.session_id, reply=reply_text)


@api_router.post("/booking-event", response_model=BookingEvent)
async def submit_booking_event(req: BookingEventCreate):
    evt = BookingEvent(**req.model_dump())
    doc = evt.model_dump()
    doc["timestamp"] = doc["timestamp"].isoformat()
    await db.booking_events.insert_one(doc)
    logger.info(f"Booking event {evt.event_type} stored as {evt.id}")
    return evt


def _build_reminder_html(email: str) -> str:
    return f"""
    <table width="100%" cellpadding="0" cellspacing="0" style="font-family: Arial, sans-serif; background:#FAFAF9; padding:24px;">
      <tr><td>
        <table width="600" align="center" cellpadding="0" cellspacing="0" style="background:#FFFFFF; border:2px solid #1C1917; border-radius:16px; padding:28px;">
          <tr><td>
            <h1 style="margin:0 0 8px 0; color:#D6469B; font-size:26px;">Your iAriya AI launch offer 🎉</h1>
            <p style="margin:0 0 18px 0; color:#1C1917; font-size:15px; line-height:1.55;">
              Thanks for stopping by — here's the deal we promised, saved for you:
            </p>
            <table cellpadding="10" cellspacing="0" style="width:100%; background:#FFF7E6; border:2px solid #1C1917; border-radius:12px;">
              <tr><td>
                <p style="margin:0 0 8px 0; font-weight:bold; color:#1C1917;">🔥 Half-price launch pricing</p>
                <ul style="margin:0; padding-left:20px; color:#1C1917; font-size:14px; line-height:1.6;">
                  <li>Basic — £99 setup, £79/month</li>
                  <li>Standard — £199 setup, £179/month</li>
                  <li>Premium — £299 setup, £279/month</li>
                </ul>
                <p style="margin:14px 0 0 0; font-weight:bold; color:#1C1917;">🎁 First month free</p>
                <p style="margin:4px 0 0 0; color:#57534E; font-size:14px;">
                  Try iAriya AI free for the first month while you see how much business your new assistant brings in.
                </p>
              </td></tr>
            </table>
            <p style="margin:22px 0 0 0; color:#1C1917; font-size:15px;">
              Ready to chat? Book a free 30-minute consultation:
            </p>
            <p style="margin:14px 0 0 0;">
              <a href="https://calendly.com/iariya-ai" style="display:inline-block; background:#D6469B; color:#FFFFFF; text-decoration:none; font-weight:bold; padding:12px 22px; border:2px solid #1C1917; border-radius:9999px;">
                Book my slot →
              </a>
            </p>
            <p style="margin-top:28px; font-size:12px; color:#57534E;">
              Sent to {email} because you asked us to save your offer. Not interested? Just ignore this email — we won't follow up.
            </p>
          </td></tr>
        </table>
      </td></tr>
    </table>
    """


@api_router.post("/reminder", response_model=ReminderResponse)
async def request_reminder(req: ReminderRequest):
    reminder_id = str(uuid.uuid4())
    record = {
        "id": reminder_id,
        "email": req.email,
        "source": req.source or "exit_intent",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    await db.reminder_requests.insert_one(record)

    email_status = "skipped"
    if resend.api_key:
        # 1. Send the launch offer to the visitor
        try:
            visitor_params = {
                "from": SENDER_EMAIL,
                "to": [req.email],
                "subject": "Your iAriya AI launch offer — saved for you 🎁",
                "html": _build_reminder_html(req.email),
            }
            result = await asyncio.to_thread(resend.Emails.send, visitor_params)
            email_status = f"sent:{result.get('id', 'unknown')}"
        except Exception as e:
            logger.error(f"Reminder email failed: {e}")
            email_status = f"error:{str(e)[:120]}"

        # 2. Notify the team
        try:
            team_params = {
                "from": SENDER_EMAIL,
                "to": [RECIPIENT_EMAIL],
                "subject": f"New reminder lead: {req.email}",
                "html": f"<p>A visitor (<a href='mailto:{req.email}'>{req.email}</a>) requested the launch offer reminder via <strong>{req.source}</strong> at {datetime.now(timezone.utc).strftime('%d %b %Y, %H:%M UTC')}.</p>",
            }
            await asyncio.to_thread(resend.Emails.send, team_params)
        except Exception as e:
            logger.error(f"Reminder team notify failed: {e}")

    logger.info(f"Reminder {reminder_id} for {req.email} — {email_status}")
    return ReminderResponse(id=reminder_id, email=req.email, email_status=email_status)


@api_router.get("/booking-event", response_model=List[BookingEvent])
async def list_booking_events(_: bool = Depends(verify_admin)):
    rows = await db.booking_events.find({}, {"_id": 0}).sort("timestamp", -1).to_list(200)
    for r in rows:
        if isinstance(r.get("timestamp"), str):
            try:
                r["timestamp"] = datetime.fromisoformat(r["timestamp"])
            except Exception:
                r["timestamp"] = datetime.now(timezone.utc)
    return rows


@api_router.post("/admin/login", response_model=AdminLoginResponse)
async def admin_login(req: AdminLoginRequest):
    if not ADMIN_PASSWORD:
        raise HTTPException(status_code=503, detail="Admin not configured")
    if req.password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Wrong password")
    return AdminLoginResponse(token=ADMIN_PASSWORD)


def _parse_rows(rows):
    for r in rows:
        if isinstance(r.get("timestamp"), str):
            try:
                r["timestamp"] = datetime.fromisoformat(r["timestamp"])
            except Exception:
                r["timestamp"] = datetime.now(timezone.utc)
    return rows


@api_router.get("/admin/overview", response_model=AdminOverview)
async def admin_overview(_: bool = Depends(verify_admin)):
    contact_count = await db.contact_submissions.count_documents({})
    booking_count = await db.booking_events.count_documents({})
    chat_session_count = await db.chat_sessions.count_documents({})
    contacts = await db.contact_submissions.find({}, {"_id": 0}).sort("timestamp", -1).to_list(50)
    bookings = await db.booking_events.find({}, {"_id": 0}).sort("timestamp", -1).to_list(50)
    return AdminOverview(
        contact_count=contact_count,
        booking_count=booking_count,
        chat_session_count=chat_session_count,
        contacts=_parse_rows(contacts),
        bookings=_parse_rows(bookings),
    )


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
