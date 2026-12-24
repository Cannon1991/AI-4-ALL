uvicorn main:app --reload
import uuid
import random
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional, Any
from fastapi import FastAPI, HTTPException, Form
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

app = FastAPI(
    title="NaijaAssist Sovereign AI Gateway",
    description="Omnichannel Router Agent, Welfare Predictive Engine, and NRC Ticketing Prototype",
    version="1.0.0",
)

# ==============================================================================
# 1. DOMAIN MODELS & STATE STORE (In-Memory for Prototype; Redis/Postgres in Prod)
# ==============================================================================

class Channel(str, Enum):
    WHATSAPP = "whatsapp"
    VOICE = "voice"
    SMS = "sms"
    USSD = "ussd"

class Provider(str, Enum):
    MTN = "mtn"
    AIRTEL = "airtel"
    GLO = "glo"
    META = "meta"

class AgentType(str, Enum):
    ROUTER = "router_agent"
    WELFARE = "welfare_agent"
    TRANSIT = "transit_agent"
    CIVIC = "civic_agent"
    REAL_ESTATE = "real_estate_agent"
    FINANCE = "finance_agent"
    CONCIERGE = "concierge_agent"
    AGRI = "agri_agent"

class IncomingEvent(BaseModel):
    channel: Channel
    provider: Provider
    user_msisdn: str = Field(..., example="+2348030000000")
    text: str = Field(..., example="Abeg check if I qualify for federal grant")

class KYCInitiateRequest(BaseModel):
    session_id: str
    nin: str = Field(..., min_length=11, max_length=11, example="12345678901")

class ActionApprovalRequest(BaseModel):
    session_id: str
    action_id: str
    otp_code: str
    approved: bool

# Mock Sovereign Databases
SESSIONS: Dict[str, Dict[str, Any]] = {}
PENDING_ACTIONS: Dict[str, Dict[str, Any]] = {}

MOCK_NIMC_REGISTRY = {
    "12345678901": {
        "full_name": "Amina Yusuf",
        "state": "Kano",
        "age": 29,
        "occupation": "Smallholder Farmer",
        "monthly_income_ngn": 45000,
        "household_size": 5,
        "registered_phone": "+2348030000000",
    },
    "98765432109": {
        "full_name": "Chinedu Okafor",
        "state": "Lagos",
        "age": 34,
        "occupation": "Artisan / Tailor",
        "monthly_income_ngn": 85000,
        "household_size": 3,
        "registered_phone": "+2348021112222",
    },
}

NRC_SCHEDULES = [
    {
        "train_id": "NRC-LI-0800",
        "route": "Mobolaji Johnson (Lagos) -> Obafemi Awolowo (Ibadan)",
        "departure": "2026-12-24 08:00 WAT",
        "class": "Standard",
        "fare_ngn": 3600,
        "seats_available": 42,
    },
    {
        "train_id": "NRC-AK-0930",
        "route": "Idu (Abuja) -> Rigasa (Kaduna)",
        "departure": "2026-12-24 09:30 WAT",
        "class": "Business",
        "fare_ngn": 6500,
        "seats_available": 14,
    },
]

# ==============================================================================
# 2. ROUTER AGENT (Intent Classification & Session Management)
# ==============================================================================

def get_or_create_session(msisdn: str, channel: str, provider: str) -> Dict[str, Any]:
    for sid, sess in SESSIONS.items():
        if sess["user_msisdn"] == msisdn:
            return sess
    session_id = f"sess_{uuid.uuid4().hex[:8]}"
    SESSIONS[session_id] = {
        "session_id": session_id,
        "user_msisdn": msisdn,
        "channel": channel,
        "provider": provider,
        "kyc_verified": False,
        "nin": None,
        "pending_otp": None,
        "active_agent": AgentType.ROUTER,
    }
    return SESSIONS[session_id]

def classify_intent(text: str) -> AgentType:
    """Lightweight keyword/Pidgin intent router (replace with fine-tuned LLM in prod)."""
    t = text.lower()
    if any(w in t for w in ["train", "nrc", "ibadan", "kaduna", "ticket", "rail", "station"]):
        return AgentType.TRANSIT
    if any(w in t for w in ["welfare", "grant", "benefit", "subsidy", "support", "money", "palliative", "loan"]):
        return AgentType.WELFARE
    if any(w in t for w in ["nin", "certificate", "birth", "attestation", "npc"]):
        return AgentType.CIVIC
    if any(w in t for w in ["house", "land", "mortgage", "rent", "fmbn"]):
        return AgentType.REAL_ESTATE
    return AgentType.ROUTER

# ==============================================================================
# 3. SPECIALIZED WORKFLOWS: WELFARE PREDICTIVE ENGINE & NRC TRANSIT
# ==============================================================================

def run_welfare_predictive_scoring(citizen: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Simulates an ML eligibility model (XGBoost/LightGBM) scoring citizen features
    against active Federal & State Social Investment Programs.
    """
    eligible_programs = []

    # Rule/Model 1: Agricultural Input & Fertilizer Subsidy
    if "farmer" in citizen["occupation"].lower() or citizen["monthly_income_ngn"] < 60000:
        eligible_programs.append({
            "program_code": "FGN-AGRI-2026",
            "name": "National Agricultural Input & Mechanization Grant",
            "benefit": "50% Fertilizer Subsidy + ₦150,000 Input Voucher",
            "confidence_score": 0.94,
        })

    # Rule/Model 2: Conditional Cash Transfer / Household Support
    if citizen["monthly_income_ngn"] <= 90000 and citizen["household_size"] >= 3:
        eligible_programs.append({
            "program_code": "NSIP-CCT-04",
            "name": "Renewed Hope Conditional Cash Transfer",
            "benefit": "₦25,000 monthly stipend for 6 months",
            "confidence_score": 0.89,
        })

    # Rule/Model 3: MSME Nano-Business Grant
    if "artisan" in citizen["occupation"].lower() or "tailor" in citizen["occupation"].lower():
        eligible_programs.append({
            "program_code": "BOI-MSME-NANO",
            "name": "BOI / SMEDAN Artisan Equipment Grant",
            "benefit": "₦100,000 non-repayable micro-grant",
            "confidence_score": 0.91,
        })

    return eligible_programs

def handle_transit_agent(session: Dict[str, Any], text: str) -> Dict[str, Any]:
    t = text.lower()
    # Select route based on user query
    selected_train = NRC_SCHEDULES[1] if ("abuja" in t or "kaduna" in t) else NRC_SCHEDULES[0]

    action_id = f"act_nrc_{uuid.uuid4().hex[:6]}"
    PENDING_ACTIONS[action_id] = {
        "action_id": action_id,
        "session_id": session["session_id"],
        "type": "NRC_TICKET_BOOKING",
        "details": selected_train,
        "status": "AWAITING_APPROVAL",
    }

    return {
        "agent": AgentType.TRANSIT,
        "message": (
            f"I found an available NRC train:\n"
            f"• Route: {selected_train['route']}\n"
            f"• Departure: {selected_train['departure']}\n"
            f"• Class: {selected_train['class']} | Fare: ₦{selected_train['fare_ngn']:,}\n\n"
            f"To confirm and lock this seat, please verify your NIN and approve Action ID: {action_id}."
        ),
        "pending_action_id": action_id,
        "requires_kyc_approval": True,
        "interactive_buttons": [
            {"id": f"approve_{action_id}", "title": "Verify & Approve"},
            {"id": f"cancel_{action_id}", "title": "Cancel"},
        ],
    }

def handle_welfare_agent(session: Dict[str, Any]) -> Dict[str, Any]:
    if not session["kyc_verified"]:
        return {
            "agent": AgentType.WELFARE,
            "message": (
                "I can scan federal and state social investment databases to see which grants or "
                "subsidies you qualify for. Please submit your 11-digit NIN via /auth/kyc/initiate to proceed."
            ),
            "requires_kyc": True,
        }

    citizen = MOCK_NIMC_REGISTRY[session["nin"]]
    matches = run_welfare_predictive_scoring(citizen)

    if not matches:
        return {
            "agent": AgentType.WELFARE,
            "message": f"Hello {citizen['full_name']}, no active welfare grants matched your profile today.",
        }

    top_match = matches[0]
    action_id = f"act_wel_{uuid.uuid4().hex[:6]}"
    PENDING_ACTIONS[action_id] = {
        "action_id": action_id,
        "session_id": session["session_id"],
        "type": "WELFARE_APPLICATION",
        "details": {"citizen": citizen["full_name"], "program": top_match},
        "status": "AWAITING_APPROVAL",
    }

    summary_lines = "\n".join(
        [f"• {m['name']} ({m['benefit']}) — Match: {int(m['confidence_score']*100)}%" for m in matches]
    )

    return {
        "agent": AgentType.WELFARE,
        "message": (
            f"Welcome {citizen['full_name']} ({citizen['state']} State). Based on our predictive analytics, "
            f"you qualify for {len(matches)} program(s):\n{summary_lines}\n\n"
            f"Approve Action ID {action_id} to auto-submit your verified application."
        ),
        "eligible_programs": matches,
        "pending_action_id": action_id,
        "requires_kyc_approval": True,
    }

# ==============================================================================
# 4. API ENDPOINTS (Core Orchestrator, KYC/HITL, WhatsApp & Telco USSD)
# ==============================================================================

@app.post("/v1/orchestrator/events")
def route_event(event: IncomingEvent):
    """Main entry point for normalized messages from MTN, Airtel, Glo, and WhatsApp."""
    session = get_or_create_session(event.user_msisdn, event.channel, event.provider)
    agent = classify_intent(event.text)
    session["active_agent"] = agent

    if agent == AgentType.TRANSIT:
        payload = handle_transit_agent(session, event.text)
    elif agent == AgentType.WELFARE:
        payload = handle_welfare_agent(session)
    else:
        payload = {
            "agent": AgentType.ROUTER,
            "message": (
                "Welcome to NaijaAssist (Powered by FGN & Telco Partners). How can I help you today?\n"
openapi: 3.1.0
info:
  title: NaijaAssist Sovereign AI Gateway API
  version: 1.0.0
  description: |
    Omnichannel AI, Machine Learning, and Predictive Analytics API for the Federal Republic of Nigeria.
    Integrates MTN Nigeria, Airtel Nigeria, Globacom (Glo), WhatsApp Business Cloud API, Broadcast TV hubs,
    and MDA backends (NIMC, NRC, NSIP, FMBN).
  contact:
    name: NCAIR & Galaxy Backbone Engineering Team
    email: api-support@naijaassist.gov.ng
servers:
  - url: https://naijaassist.gov.ng
    description: Sovereign Production Gateway (Galaxy Backbone Tier-4 Abuja)
  - url: https://naijaassist.gov.ng
    description: NITDA Regulatory Sandbox Environment

security:
  - HmacSignatureAuth: []
  - BearerAuth: []

tags:
  - name: Orchestrator
    description: Central Router Agent and canonical multi-channel event ingestion
  - name: Identity & HITL
    description: NIMC NIN verification, telco OTP dispatch, and explicit action approval
  - name: Telco Gateways
    description: MTN, Airtel, and Glo USSD (*700#) and outbound voice concierge endpoints
  - name: WhatsApp Webhooks
    description: Meta WhatsApp Business Cloud API webhook receiver and interactive delivery

paths:
  /orchestrator/events:
    post:
      tags: [Orchestrator]
      summary: Route canonical user event to specialized AI agents
      description: |
        Normalizes incoming text, audio streams, or interactive replies from WhatsApp, Voice, SMS,
        USSD, or Smart TV and dispatches them to one of the 7 domain agents.
      operationId: routeCanonicalEvent
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/IncomingEvent'
      responses:
        '200':
          description: Agent response generated successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/OrchestratorResponse'
        '429':
          $ref: '#/components/responses/RateLimitError'
        '502':
          $ref: '#/components/responses/UpstreamAgencyError'

  /auth/kyc/initiate:
    post:
      tags: [Identity & HITL]
      summary: Initiate NIMC identity handshake and OTP dispatch
      description: Validates an 11-digit NIN against NIMC and triggers a 6-digit SMS OTP via the user's telco.
      operationId: initiateKycVerification
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/KYCInitiateRequest'
      responses:
        '200':
          description: OTP dispatched to NIMC-registered phone number
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/KYCInitiateResponse'
        '404':
          description: Session or NIN not found in NIMC registry

  /actions/approve:
    post:
      tags: [Identity & HITL]
      summary: Execute pending high-stakes action with explicit citizen approval
      description: |
        Human-in-the-Loop (HITL) confirmation endpoint required before booking NRC tickets,
        issuing civil certificates, or submitting welfare/housing applications.
      operationId: approvePendingAction
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ActionApprovalRequest'
      responses:
        '200':
          description: Action executed or cancelled per user instruction
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ActionApprovalResponse'
        '401':
          $ref: '#/components/responses/UnauthorizedKycError'
        '404':
          description: Invalid session_id or action_id

  /telco/voice/outbound:
    post:
      tags: [Telco Gateways]
      summary: Trigger outbound AI Voice Concierge call
      description: Places a real-time voice call via MTN, Airtel, or Glo SIP trunks to book appointments or make reservations on the citizen's behalf.
      operationId: triggerOutboundVoiceCall
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OutboundVoiceRequest'
      responses:
        '202':
          description: Outbound call queued on carrier SIP trunk
          content:
            application/json:
              schema:
                type: object
                properties:
                  call_id:
                    type: string
                    example: call_mtn_992831
                  status:
                    type: string
                    example: INITIATED
        '429':
          $ref: '#/components/responses/RateLimitError'

  /telco/ussd/callback:
    post:
      tags: [Telco Gateways]
      summary: Telco USSD (*700#) state machine callback
      description: Handles GSM-7 USSD sessions from feature phones across MTN, Airtel, and Glo.
      operationId: handleUssdCallback
      requestBody:
        required: true
        content:
          application/x-www-form-urlencoded:
            schema:
              type: object
              required: [sessionId, serviceCode, phoneNumber]
              properties:
                sessionId:
                  type: string
                  example: ussd_883920
                serviceCode:
                  type: string
                  example: "*700#"
                phoneNumber:
                  type: string
                  example: "+2348050000000"
                text:
                  type: string
                  example: "1*12345678901"
      responses:
        '200':
          description: Plain text USSD menu prefixed with CON or END (max 160 chars)
          content:
            text/plain:
              schema:
                type: string
                example: "CON Welcome to NaijaAssist (*700#)\n1. Check Welfare Grants\n2. Book NRC Train"

  /webhooks/whatsapp:
    get:
      tags: [WhatsApp Webhooks]
      summary: Meta WhatsApp Cloud API webhook verification challenge
      operationId: verifyWhatsAppWebhook
      parameters:
        - name: hub.mode
          in: query
          required: true
          schema:
            type: string
            example: subscribe
        - name: hub.verify_token
          in: query
          required: true
          schema:
            type: string
        - name: hub.challenge
          in: query
          required: true
          schema:
            type: string
      responses:
        '200':
          description: Returns hub.challenge plain text string
          content:
            text/plain:
              schema:
                type: string
    post:
      tags: [WhatsApp Webhooks]
      summary: Receive inbound WhatsApp messages, voice notes, and button replies
      operationId: receiveWhatsAppEvent
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/WhatsAppWebhookPayload'
      responses:
        '200':
          description: Event acknowledged

components:
  securitySchemes:
    HmacSignatureAuth:
      type: apiKey
      in: header
      name: X-Signature-256
      description: HMAC-SHA256 signature of the raw request payload for Telco and Meta webhooks
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT

  responses:
    UnauthorizedKycError:
      description: NIN or OTP verification failed or expired
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
          example:
            error_code: KYC_UNVERIFIED
            message: Invalid or expired 6-digit OTP. Please request a new code.
    RateLimitError:
      description: Daily quota exceeded for outbound calls or sessions
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
          example:
            error_code: TELCO_RATE_LIMIT
            message: Daily limit of 5 outbound concierge calls reached. Request downgraded to SMS.
    UpstreamAgencyError:
      description: Upstream MDA API (NIMC, NRC, FMBN) timed out
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
          example:
            error_code: AGENCY_UPSTREAM_TIMEOUT
            message: NRC ticketing server is temporarily slow. Your seat hold will be retried via SMS.

  schemas:
    ChannelEnum:
      type: string
      enum: [whatsapp, voice, sms, ussd, smart_tv]

    ProviderEnum:
      type: string
      enum: [mtn, airtel, glo, meta, nbc_broadcast, gbb_portal]

    AgentEnum:
      type: string
      enum:
        - router_agent
        - welfare_agent
        - transit_agent
        - civic_agent
        - real_estate_agent
        - finance_agent
        - concierge_agent
        - agri_agent

    IncomingEvent:
      type: object
      required: [event_id, channel, provider, user_msisdn, input]
      properties:
        event_id:
          type: string
          example: evt_9823749823
        channel:
          $ref: '#/components/schemas/ChannelEnum'
        provider:
          $ref: '#/components/schemas/ProviderEnum'
        user_msisdn:
          type: string
          pattern: '^\+234[0-9]{10}$'
          example: "+2348030000000"
        language_hint:
          type: string
          enum: [en-NG, pcm, ha, yo, ig]
          default: en-NG
        input:
          type: object
          required: [type, content]
          properties:
            type:
              type: string
              enum: [text, audio_stream_url, interactive_reply]
            content:
              type: string
              example: "Abeg check if I qualify for federal grant or book train go Ibadan"
        timestamp:
          type: string
import os
import json
import uuid
import random
import hashlib
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional
import redis.asyncio as redis
import asyncpg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://naija_admin:sovereign_pass_2026@localhost:5432/naijaassist_db")
NIN_HASH_SALT = os.getenv("NIN_HASH_SALT", "dev_salt")

SESSION_TTL_SEC = 1800   # 30 minutes session persistence
ACTION_TTL_SEC = 600     # 10 minutes to approve pending OTP action

redis_client: Optional[redis.Redis] = None
pg_pool: Optional[asyncpg.Pool] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global redis_client, pg_pool
    redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    pg_pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)
    yield
    await redis_client.close()
    await pg_pool.close()

app = FastAPI(title="NaijaAssist Persistent Sovereign Gateway", lifespan=lifespan)

# Simulated NIMC Registry
MOCK_NIMC = {
    "12345678901": {"full_name": "Amina Yusuf", "state": "Kano", "phone": "+2348030000000"},
    "98765432109": {"full_name": "Chinedu Okafor", "state": "Lagos", "phone": "+2348021112222"},
}

def hash_nin(nin: str) -> str:
    return hashlib.sha256(f"{NIN_HASH_SALT}:{nin}".encode()).hexdigest()

class EventIn(BaseModel):
    channel: str = Field(..., example="whatsapp")
    provider: str = Field(..., example="mtn")
    user_msisdn: str = Field(..., example="+2348030000000")
    text: str = Field(..., example="Book train go Ibadan")

class KYCIn(BaseModel):
    user_msisdn: str = Field(..., example="+2348030000000")
    nin: str = Field(..., min_length=11, max_length=11, example="12345678901")

class ApproveIn(BaseModel):
    user_msisdn: str = Field(..., example="+2348030000000")
    action_id: str
    otp_code: str
    approved: bool = True

@app.get("/health")
async def health_check():
    await redis_client.ping()
    async with pg_pool.acquire() as conn:
        await conn.fetchval("SELECT 1")
    return {"status": "healthy", "redis": "connected", "postgres": "connected"}

@app.post("/v1/orchestrator/events")
async def handle_event(event: EventIn):
    sess_key = f"session:{event.user_msisdn}"
    raw_sess = await redis_client.get(sess_key)

    if raw_sess:
        session = json.loads(raw_sess)
    else:
        session = {
            "session_id": f"sess_{uuid.uuid4().hex[:8]}",
            "user_msisdn": event.user_msisdn,
            "channel": event.channel,
            "provider": event.provider,
            "kyc_verified": False,
            "nin": None,
        }

    # Create a persistent pending action in Redis
    act_id = f"act_{uuid.uuid4().hex[:6]}"
    is_train = "train" in event.text.lower() or "ibadan" in event.text.lower()
    action_payload = {
        "action_id": act_id,
        "user_msisdn": event.user_msisdn,
        "type": "NRC_TICKET_BOOKING" if is_train else "WELFARE_GRANT_APPLICATION",
        "summary": "Lagos -> Ibadan Standard Train (₦3,600)" if is_train else "FGN Agricultural Input Grant (₦150,000)",
    }

    await redis_client.setex(f"action:{act_id}", ACTION_TTL_SEC, json.dumps(action_payload))
    await redis_client.setex(sess_key, SESSION_TTL_SEC, json.dumps(session))

    return {
        "session_id": session["session_id"],
        "pending_action_id": act_id,
        "action_summary": action_payload["summary"],
        "message": f"Action queued ({act_id}). Verify NIN via /v1/auth/kyc/initiate and approve via /v1/actions/approve.",
    }

@app.post("/v1/auth/kyc/initiate")
async def initiate_kyc(req: KYCIn):
    sess_key = f"session:{req.user_msisdn}"
    raw_sess = await redis_client.get(sess_key)
    if not raw_sess:
        raise HTTPException(status_code=404, detail="Active session not found")

    citizen = MOCK_NIMC.get(req.nin)
    if not citizen:
        raise HTTPException(status_code=404, detail="NIN not found in NIMC registry")

    otp = str(random.randint(100000, 999999))
    session = json.loads(raw_sess)
    session["nin"] = req.nin
    session["pending_otp"] = otp
    await redis_client.setex(sess_key, SESSION_TTL_SEC, json.dumps(session))

    return {
        "status": "OTP_SENT",
        "citizen_name": citizen["full_name"],
        "demo_otp": otp,
    }

@app.post("/v1/actions/approve")
async def approve_action(req: ApproveIn):
    sess_key = f"session:{req.user_msisdn}"
    act_key = f"action:{req.action_id}"

    raw_sess, raw_act = await redis_client.get(sess_key), await redis_client.get(act_key)
    if not raw_sess or not raw_act:
        raise HTTPException(status_code=404, detail="Session or pending action expired/not found")

    session = json.loads(raw_sess)
    action = json.loads(raw_act)

    if not session.get("kyc_verified"):
        if req.otp_code != session.get("pending_otp"):
            raise HTTPException(status_code=401, detail="Invalid OTP code")
        session["kyc_verified"] = True
        session["pending_otp"] = None
        await redis_client.setex(sess_key, SESSION_TTL_SEC, json.dumps(session))

    # Delete pending action from Redis once processed
    await redis_client.delete(act_key)

    if not req.approved:
        return {"status": "CANCELLED", "action_id": req.action_id}

    receipt_ref = f"FGN-{uuid.uuid4().hex[:8].upper()}"
    citizen_token = hash_nin(session["nin"])
    masked_phone = f"{req.user_msisdn[:7]}****{req.user_msisdn[-2:]}"

    # Write immutable audit record to PostgreSQL
    async with pg_pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO citizen_action_audit
            (action_id, citizen_token, msisdn_masked, channel, telco_provider, action_type, payload, agency_receipt_ref)
            VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8)
            """,
            req.action_id,
            citizen_token,
            masked_phone,
            session["channel"],
            session["provider"],
            action["type"],
            json.dumps(action),
            receipt_ref,
        )

    return {
        "status": "EXECUTED_AND_AUDITED",
        "receipt_ref": receipt_ref,
        "action": action["summary"],
        "persisted_in": "PostgreSQL (citizen_action_audit)",
    }
import os
import json
import uuid
import base64
import asyncio
import logging
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("naijaassist.voice")

app = FastAPI(title="NaijaAssist Telco SIP/WebSocket Voice Concierge", version="1.0.0")

# In-memory store for prototype (backed by Redis AOF in the Docker Compose stack)
ACTIVE_CALLS: Dict[str, Dict[str, Any]] = {}

# ==============================================================================
# 1. DOMAIN MODELS
# ==============================================================================

class TelcoCarrier(str, Enum):
    MTN = "mtn"
    AIRTEL = "airtel"
    GLO = "glo"

class OutboundBookingRequest(BaseModel):
    citizen_msisdn: str = Field(..., example="+2348030000000")
    citizen_name: str = Field(..., example="Amina Yusuf")
    carrier: TelcoCarrier = Field(default=TelcoCarrier.MTN)
    venue_name: str = Field(..., example="Lagoon Hospital Ikeja")
    venue_phone: str = Field(..., example="+2348021112222")
    booking_category: str = Field(..., example="CLINIC_APPOINTMENT")  # or RESTAURANT_RESERVATION
    objective: str = Field(
        ...,
        example="Book a general outpatient consultation for Amina Yusuf tomorrow at 10:00 AM.",
    )
    language: str = Field(default="en-NG", example="en-NG")  # en-NG | pcm | ha | yo | ig
    max_duration_sec: int = Field(default=180, le=300)

# ==============================================================================
# 2. SOVEREIGN SPEECH & DIALOGUE ADAPTERS (N-ATLAS ASR + Nigerian TTS + LLM)
# ==============================================================================

class SovereignSpeechEngine:
    """
    Wraps Galaxy Backbone-hosted N-ATLAS ASR (8kHz PCMU -> Text)
    and Nigerian-accented Neural TTS (Text -> 8kHz PCMU base64 frames).
    """

    @staticmethod
    async def transcribe_pcmu_chunk(audio_bytes: bytes, language: str) -> str:
        # In production: stream G.711 mu-law frames to local Whisper/N-ATLAS gRPC server
        await asyncio.sleep(0.05)
        return "Good morning, Lagoon Hospital reception. How may I help you?"

    @staticmethod
    async def synthesize_pcmu_speech(text: str, language: str) -> bytes:
        # In production: call local Nigerian-accented TTS engine returning 8kHz mu-law bytes
        await asyncio.sleep(0.05)
        return f"SYNTHESIZED_PCMU_AUDIO[{language}]: {text}".encode("utf-8")


class ConciergeDialogueAgent:
    """Goal-driven conversational agent for negotiating bookings with human receptionists."""

    @staticmethod
    async def generate_next_turn(call_state: Dict[str, Any], receptionist_utterance: str) -> Dict[str, Any]:
        history = call_state["transcript"]
        history.append({"role": "receptionist", "text": receptionist_utterance})
        turn_count = len([m for m in history if m["role"] == "ai_concierge"])

        # Turn 0: Polite disclosure & booking request
        if turn_count == 0:
            reply = (
                f"Good day. I am calling from NaijaAssist, the automated digital assistant, on behalf of "
                f"{call_state['citizen_name']}. We would like to {call_state['objective']} "
                f"Is that time slot available?"
            )
            done = False
            confirmed = False

        # Turn 1: Handle availability confirmation & provide citizen contact callback
        elif turn_count == 1:
            if any(w in receptionist_utterance.lower() for w in ["no", "full", "booked", "unavailable"]):
                reply = "Understood. What is the earliest available slot on that same day?"
                done = False
                confirmed = False
            else:
                reply = (
                    f"Thank you very much. Please register the booking under {call_state['citizen_name']}, "
                    f"phone number {call_state['citizen_msisdn']}. Have a wonderful day."
                )
                done = True
                confirmed = True

        # Turn 2+: Fallback wrap-up
        else:
            reply = (
                f"Thank you for confirming. We have noted the appointment for {call_state['citizen_name']}. Goodbye."
            )
            done = True
            confirmed = True

        history.append({"role": "ai_concierge", "text": reply})
        return {
            "reply_text": reply,
            "end_call": done,
            "booking_confirmed": confirmed,
        }

# ==============================================================================
# 3. TELCO SIP & SMS DISPATCH HELPERS
# ==============================================================================

async def dispatch_telco_sip_invite(call_id: str, call_data: Dict[str, Any]) -> None:
    """
    Triggers an outbound SIP INVITE via MTN, Airtel, or Glo IMS/SIP Trunk,
    instructing the carrier Media Gateway to connect its audio stream to:
    wss://api.naijaassist.gov.ng/v1/telco/voice/ws/{call_id}
    """
    logger.info(
        f"[{call_data['carrier'].upper()} SIP TRUNK] Dialing {call_data['venue_phone']} "
        f"(CallerID: 0700-NAIJA-AI) | Stream -> /v1/telco/voice/ws/{call_id}"
    )

async def send_post_call_sms_summary(call_data: Dict[str, Any]) -> None:
    """Dispatches an SMS confirmation to the citizen via their telco SMSC."""
    status_label = "CONFIRMED" if call_data.get("booking_confirmed") else "FOLLOW-UP NEEDED"
    sms_body = (
        f"NaijaAssist Concierge ({status_label}): Your call to {call_data['venue_name']} "
        f"regarding '{call_data['objective']}' has completed. Ref: {call_data['call_id']}."
    )
    logger.info(f"[{call_data['carrier'].upper()} SMSC -> {call_data['citizen_msisdn']}] {sms_body}")

# ==============================================================================
# 4. REST & WEBSOCKET ENDPOINTS
# ==============================================================================

@app.post("/v1/telco/voice/outbound", status_code=202)
async def initiate_outbound_concierge_call(
    req: OutboundBookingRequest,
    background_tasks: BackgroundTasks,
):
    """Queues an outbound AI voice call via MTN, Airtel, or Glo."""
    call_id = f"call_{req.carrier.value}_{uuid.uuid4().hex[:8]}"
    call_record = {
        "call_id": call_id,
        "status": "DIALING",
        "citizen_msisdn": req.citizen_msisdn,
        "citizen_name": req.citizen_name,
        "carrier": req.carrier.value,
        "venue_name": req.venue_name,
        "venue_phone": req.venue_phone,
        "booking_category": req.booking_category,
        "objective": req.objective,
        "language": req.language,
        "max_duration_sec": req.max_duration_sec,
        "booking_confirmed": False,
        "transcript": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    ACTIVE_CALLS[call_id] = call_record
    background_tasks.add_task(dispatch_telco_sip_invite, call_id, call_record)

    return {
        "call_id": call_id,
        "status": "DIALING",
        "carrier": req.carrier.value,
        "websocket_media_endpoint": f"/v1/telco/voice/ws/{call_id}",
        "message": f"NaijaAssist Concierge is calling {req.venue_name} via {req.carrier.value.upper()}. You will receive an SMS summary once complete.",
    }

@app.get("/v1/telco/voice/calls/{call_id}")
async def get_call_transcript_and_status(call_id: str):
    """Retrieves the real-time status, booking outcome, and transcript of a concierge call."""
    call = ACTIVE_CALLS.get(call_id)
    if not call:
        raise HTTPException(status_code=404, detail="Call ID not found")
    return call

@app.websocket("/v1/telco/voice/ws/{call_id}")
async def telco_sip_media_websocket(websocket: WebSocket, call_id: str):
    """
    Full-duplex WebSocket media bridge connected to the Telco SIP Media Gateway.
    Receives JSON-wrapped base64 G.711 PCMU audio frames and streams synthesized voice back.
    """
    call = ACTIVE_CALLS.get(call_id)
    if not call:
        await websocket.close(code=4004, reason="Unknown call_id")
        return

    await websocket.accept()
    call["status"] = "IN_PROGRESS"
    audio_buffer = bytearray()

    try:
        while True:
            raw_msg = await asyncio.wait_for(
                websocket.receive_text(), timeout=float(call["max_duration_sec"])
            )
            event = json.loads(raw_msg)
            event_type = event.get("event")

            if event_type == "media":
                # Accumulate incoming 20ms G.711 PCMU audio packets from receptionist
                chunk = base64.b64decode(event["media"]["payload"])
                audio_buffer.extend(chunk)

                # Trigger turn processing once ~1.5s of speech (12,000 bytes at 8kHz) or VAD end-of-speech arrives
                if event.get("vad_speech_end") or len(audio_buffer) >= 12000:
                    utterance = await SovereignSpeechEngine.transcribe_pcmu_chunk(
                        bytes(audio_buffer), call["language"]
                    )
                    audio_buffer.clear()

                    decision = await ConciergeDialogueAgent.generate_next_turn(call, utterance)
                    tts_bytes = await SovereignSpeechEngine.synthesize_pcmu_speech(
                        decision["reply_text"], call["language"]
                    )

                    await websocket.send_json({
                        "event": "media",
                        "call_id": call_id,
                        "transcript_text": decision["reply_text"],
                        "media": {
                            "encoding": "audio/pcmu",
                            "sample_rate": 8000,
import re
import hmac
import json
import hashlib
import pytest
from fastapi.testclient import TestClient

import whatsapp_router
from whatsapp_router import app, USER_SESSIONS, PENDING_ACTIONS

client = TestClient(app)

# ==============================================================================
# TEST HELPERS & FIXTURES
# ==============================================================================

def build_whatsapp_webhook_payload(
    msisdn: str,
    msg_type: str = "text",
    text_body: str = "",
    button_id: str = "",
    button_title: str = "",
) -> dict:
    """Constructs a Meta WhatsApp Business Cloud API webhook event payload."""
    message: dict = {"from": msisdn, "type": msg_type}

    if msg_type == "text":
        message["text"] = {"body": text_body}
    elif msg_type == "interactive":
        message["interactive"] = {
            "type": "button_reply",
            "button_reply": {"id": button_id, "title": button_title},
        }
    elif msg_type == "audio":
        message["audio"] = {"id": "media_voice_note_99812"}

    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "1000000001",
                "changes": [{"value": {"messages": [message]}}],
            }
        ],
    }

@pytest.fixture(autouse=True)
def reset_state_and_capture_outbound(monkeypatch):
    """
    Clears in-memory session/action state before every test and intercepts
    outbound WhatsApp Graph API payloads for assertions.
    """
    USER_SESSIONS.clear()
    PENDING_ACTIONS.clear()
    sent_messages = []

    async def mock_send_payload(payload: dict):
        sent_messages.append(payload)
        return {"status": "mocked_ok", "payload": payload}

    monkeypatch.setattr(whatsapp_router.WhatsAppClient, "send_payload", mock_send_payload)
    return sent_messages

# ==============================================================================
# 1. FULL END-TO-END HAPPY PATH: INTENT -> BUTTON -> NIN -> OTP -> PDF DELIVERY
# ==============================================================================

def test_full_whatsapp_nrc_ticket_nin_otp_pdf_flow(reset_state_and_capture_outbound):
    sent = reset_state_and_capture_outbound
    msisdn = "2348030000000"

    # STEP 1: Citizen sends Pidgin request to book an NRC train ticket
    res1 = client.post(
        "/webhooks/whatsapp",
        json=build_whatsapp_webhook_payload(msisdn, "text", "Abeg book train go Ibadan"),
    )
    assert res1.status_code == 200
    assert len(sent) == 1
    assert sent[-1]["type"] == "interactive"
    assert sent[-1]["interactive"]["header"]["text"] == "NRC Train Seat Hold"

    # Extract dynamic approve button ID (e.g., "approve_act_nrc_xxxxxx")
    buttons = sent[-1]["interactive"]["action"]["buttons"]
    approve_btn_id = buttons[0]["reply"]["id"]
    assert approve_btn_id.startswith("approve_act_nrc_")

    # STEP 2: Citizen taps "Approve & Book" button -> Trigger NIN prompt
    res2 = client.post(
        "/webhooks/whatsapp",
        json=build_whatsapp_webhook_payload(
            msisdn,
            msg_type="interactive",
            button_id=approve_btn_id,
            button_title="Approve & Book",
        ),
    )
    assert res2.status_code == 200
    assert "11-digit NIN" in sent[-1]["text"]["body"]
    assert USER_SESSIONS[msisdn]["stage"] == "AWAITING_NIN"

    # STEP 3: Citizen replies with valid 11-digit NIN -> Dispatches 6-digit Telco OTP
    res3 = client.post(
        "/webhooks/whatsapp",
        json=build_whatsapp_webhook_payload(msisdn, "text", "12345678901"),
    )
    assert res3.status_code == 200
    otp_prompt_text = sent[-1]["text"]["body"]
    assert "Amina Yusuf" in otp_prompt_text
    assert USER_SESSIONS[msisdn]["stage"] == "AWAITING_OTP"

    # Extract the 6-digit OTP generated for the session
    otp_match = re.search(r"Sandbox OTP: (\d{6})", otp_prompt_text)
    assert otp_match is not None
    otp_code = otp_match.group(1)

    # STEP 4: Citizen replies with the 6-digit OTP -> Issues PNR & Signed PDF Boarding Pass
    res4 = client.post(
        "/webhooks/whatsapp",
        json=build_whatsapp_webhook_payload(msisdn, "text", otp_code),
    )
    assert res4.status_code == 200
    assert USER_SESSIONS[msisdn]["kyc_verified"] is True
    assert USER_SESSIONS[msisdn]["stage"] == "IDLE"

    # Expect 2 outbound messages: Confirmation text + Signed PDF Document
    assert len(sent) == 5
    confirmation_msg = sent[-2]
    pdf_msg = sent[-1]

    assert confirmation_msg["type"] == "text"
    assert "NRC E-Ticket Confirmed!" in confirmation_msg["text"]["body"]

    assert pdf_msg["type"] == "document"
    assert pdf_msg["document"]["filename"].endswith("_Boarding_Pass.pdf")
    assert pdf_msg["document"]["link"].startswith("https://naijaassist.gov.ng")

# ==============================================================================
# 2. CIVIC CERTIFICATE PDF DELIVERY VIA VOICE NOTE INPUT
# ==============================================================================

def test_civic_certificate_pdf_delivery_flow(reset_state_and_capture_outbound):
    sent = reset_state_and_capture_outbound
    msisdn = "2348021112222"

    # Request birth certificate
    client.post(
        "/webhooks/whatsapp",
        json=build_whatsapp_webhook_payload(msisdn, "text", "I need my NPC birth certificate"),
    )
    approve_btn_id = sent[-1]["interactive"]["action"]["buttons"][0]["reply"]["id"]

    # Tap Verify & Download
    client.post(
        "/webhooks/whatsapp",
        json=build_whatsapp_webhook_payload(
            msisdn, "interactive", button_id=approve_btn_id, button_title="Verify & Download"
        ),
    )

    # Submit Chinedu Okafor's NIN
    client.post(
        "/webhooks/whatsapp",
        json=build_whatsapp_webhook_payload(msisdn, "text", "98765432109"),
    )
    otp_code = re.search(r"Sandbox OTP: (\d{6})", sent[-1]["text"]["body"]).group(1)

    # Submit OTP and verify signed NPC PDF document delivery
    client.post(
        "/webhooks/whatsapp",
        json=build_whatsapp_webhook_payload(msisdn, "text", otp_code),
    )
    pdf_msg = sent[-1]
    assert pdf_msg["type"] == "document"
    assert pdf_msg["document"]["filename"] == "NPC_Birth_Attestation_Verified.pdf"
    assert "Chinedu Okafor" in pdf_msg["document"]["caption"]

# ==============================================================================
# 3. SECURITY & EDGE-CASE TESTS (Invalid NIN, Wrong OTP, Cancellation, HMAC)
# ==============================================================================

def test_rejects_malformed_nin_and_wrong_otp(reset_state_and_capture_outbound):
    sent = reset_state_and_capture_outbound
    msisdn = "2348050000000"

    client.post("/webhooks/whatsapp", json=build_whatsapp_webhook_payload(msisdn, "text", "check welfare grant"))
    approve_btn = sent[-1]["interactive"]["action"]["buttons"][0]["reply"]["id"]
    client.post(
        "/webhooks/whatsapp",
        json=build_whatsapp_webhook_payload(msisdn, "interactive", button_id=approve_btn, button_title="Check"),
    )

    # 1. Malformed NIN (too short)
    client.post("/webhooks/whatsapp", json=build_whatsapp_webhook_payload(msisdn, "text", "12345"))
    assert "Invalid format" in sent[-1]["text"]["body"]
    assert USER_SESSIONS[msisdn]["stage"] == "AWAITING_NIN"

    # 2. Valid NIN format -> advances to OTP
    client.post("/webhooks/whatsapp", json=build_whatsapp_webhook_payload(msisdn, "text", "12345678901"))
    assert USER_SESSIONS[msisdn]["stage"] == "AWAITING_OTP"

    # 3. Wrong 6-digit OTP -> stays locked
    client.post("/webhooks/whatsapp", json=build_whatsapp_webhook_payload(msisdn, "text", "000000"))
    assert "Incorrect OTP" in sent[-1]["text"]["body"]
    assert USER_SESSIONS[msisdn]["kyc_verified"] is False

def test_user_cancels_pending_action(reset_state_and_capture_outbound):
    sent = reset_state_and_capture_outbound
    msisdn = "2348091234567"

    client.post("/webhooks/whatsapp", json=build_whatsapp_webhook_payload(msisdn, "text", "book train"))
    cancel_btn = sent[-1]["interactive"]["action"]["buttons"][1]["reply"]["id"]
    assert cancel_btn.startswith("cancel_")

    client.post(
        "/webhooks/whatsapp",
        json=build_whatsapp_webhook_payload(msisdn, "interactive", button_id=cancel_btn, button_title="Cancel"),
    )
    assert "Action cancelled" in sent[-1]["text"]["body"]
    assert len(PENDING_ACTIONS) == 0

def test_meta_hmac_sha256_signature_verification(monkeypatch):
    secret = "test_sovereign_meta_secret"
    monkeypatch.setattr(whatsapp_router, "WHATSAPP_APP_SECRET", secret)

    payload = build_whatsapp_webhook_payload("2348030000000", "text", "Menu")
    raw_bytes = json.dumps(payload).encode("utf-8")

    # 1. Invalid signature must return HTTP 401
    bad_res = client.post(
        "/webhooks/whatsapp",
        content=raw_bytes,
        headers={"Content-Type": "application/json", "X-Hub-Signature-256": "sha256=deadbeef"},
    )
    assert bad_res.status_code == 401

    # 2. Valid HMAC-SHA256 signature must return HTTP 200
    valid_sig = "sha256=" + hmac.new(secret.encode("utf-8"), raw_bytes, hashlib.sha256).hexdigest()
    good_res = client.post(
        "/webhooks/whatsapp",
        content=raw_bytes,
        headers={"Content-Type": "application/json", "X-Hub-Signature-256": valid_sig},
    )
    assert good_res.status_code == 200
import os
import json
from pathlib import Path
from typing import Dict, List, Any
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
import onnxmltools
from onnxmltools.convert.common.data_types import FloatTensorType
import onnxruntime as ort

ARTIFACT_DIR = Path("./onnx_models")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

WELFARE_ONNX_PATH = ARTIFACT_DIR / "welfare_eligibility_v1.onnx"
HOUSING_ONNX_PATH = ARTIFACT_DIR / "real_estate_prequal_v1.onnx"

# ==============================================================================
# 1. FEATURE DEFINITIONS & SYNTHETIC SOVEREIGN DATASET GENERATOR
# ==============================================================================

WELFARE_FEATURES = [
    "monthly_income_ngn",
    "household_size",
    "dependents_count",
    "is_smallholder_farmer",
    "is_msme_artisan",
    "lga_climate_shock_index",   # 0.0 (normal) to 1.0 (severe flood/drought anomaly)
    "regional_cpi_multiplier",   # Cost-of-living index normalized across states
]

HOUSING_FEATURES = [
    "monthly_income_ngn",
    "nhf_months_contributed",    # National Housing Fund (FMBN) contribution streak
    "property_price_ngn",
    "debt_to_income_ratio",      # Projected monthly mortgage / monthly income
    "equity_downpayment_ratio",  # Available savings / required downpayment
    "title_verified_flag",       # 1.0 if AGIS / State Land Registry C-of-O verified, else 0.0
]

def generate_synthetic_welfare_data(n_samples: int = 8000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    income = rng.lognormal(mean=10.8, sigma=0.75, size=n_samples).clip(15000, 800000)
    hh_size = rng.integers(1, 10, size=n_samples)
    dependents = np.minimum(hh_size - 1, rng.integers(0, 7, size=n_samples))
    is_farmer = rng.binomial(1, 0.38, size=n_samples)
    is_artisan = rng.binomial(1, 0.27, size=n_samples)
    climate_shock = rng.beta(2.0, 5.0, size=n_samples)
    cpi_mult = rng.uniform(0.95, 1.35, size=n_samples)

    # Underlying policy eligibility signal (vulnerable households, farmers in climate-stressed LGAs)
    income_per_capita = income / (hh_size + 1)
    logit = (
        2.8
        - 0.00008 * income_per_capita
        + 0.25 * dependents
        + 0.95 * is_farmer
        + 0.55 * is_artisan
        + 2.10 * climate_shock
        + 0.80 * (cpi_mult - 1.0)
        + rng.normal(0, 0.35, size=n_samples)
    )
    prob = 1 / (1 + np.exp(-logit))
    eligible = (prob >= 0.55).astype(int)

    return pd.DataFrame({
        "monthly_income_ngn": income,
        "household_size": hh_size,
        "dependents_count": dependents,
        "is_smallholder_farmer": is_farmer,
        "is_msme_artisan": is_artisan,
        "lga_climate_shock_index": climate_shock,
        "regional_cpi_multiplier": cpi_mult,
        "eligible": eligible,
    })

def generate_synthetic_housing_data(n_samples: int = 8000, seed: int = 99) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    income = rng.lognormal(mean=12.1, sigma=0.65, size=n_samples).clip(50000, 2500000)
    nhf_months = rng.integers(0, 48, size=n_samples)
    prop_price = rng.uniform(4_500_000, 35_000_000, size=n_samples)

    # FMBN NHF 6% annual rate over 20 years (~0.007164 monthly factor)
    monthly_repayment = (prop_price * 0.90) * 0.007164
    dti_ratio = (monthly_repayment / income).clip(0.05, 1.5)
    equity_ratio = rng.uniform(0.2, 1.6, size=n_samples)
    title_verified = rng.binomial(1, 0.88, size=n_samples)

    # Hard regulatory rules: C-of-O title must be verified, NHF >= 6 months, DTI <= 33.3%
    qualified = (
        (title_verified == 1)
        & (nhf_months >= 6)
        & (dti_ratio <= 0.333)
        & (equity_ratio >= 0.85)
    ).astype(int)

    return pd.DataFrame({
        "monthly_income_ngn": income,
        "nhf_months_contributed": nhf_months,
        "property_price_ngn": prop_price,
        "debt_to_income_ratio": dti_ratio,
        "equity_downpayment_ratio": equity_ratio,
        "title_verified_flag": title_verified,
        "qualified": qualified,
    })

# ==============================================================================
# 2. LIGHTGBM TRAINING WITH MONOTONIC CONSTRAINTS & ONNX EXPORT
# ==============================================================================

def train_and_export_models() -> None:
    print("1. Training Welfare & Social Investment LightGBM Model...")
    df_wel = generate_synthetic_welfare_data()
    Xw_train, Xw_test, yw_train, yw_test = train_test_split(
        df_wel[WELFARE_FEATURES], df_wel["eligible"], test_size=0.2, random_state=42
    )

    # Monotonic constraints:
    # Higher income (-1) strictly lowers vulnerability score;
    # Larger household (+1), dependents (+1), farmer (+1), climate shock (+1) strictly increase priority.
    welfare_clf = lgb.LGBMClassifier(
        n_estimators=120,
        learning_rate=0.06,
        num_leaves=31,
        monotone_constraints=[-1, 1, 1, 1, 1, 1, 1],
        random_state=42,
        verbose=-1,
    )
    welfare_clf.fit(Xw_train, yw_train)
    wel_auc = roc_auc_score(yw_test, welfare_clf.predict_proba(Xw_test)[:, 1])
    print(f"   -> Welfare Validation ROC-AUC: {wel_auc:.4f}")

    # Export Welfare model to ONNX
    wel_onnx = onnxmltools.convert_lightgbm(
        welfare_clf,
        initial_types=[("input", FloatTensorType([None, len(WELFARE_FEATURES)]))],
        target_opset=15,
    )
    onnxmltools.utils.save_model(wel_onnx, str(WELFARE_ONNX_PATH))
    print(f"   -> Exported ONNX artifact: {WELFARE_ONNX_PATH}")

    print("\n2. Training Real Estate & FMBN Mortgage Pre-Qualification Model...")
    df_hou = generate_synthetic_housing_data()
    Xh_train, Xh_test, yh_train, yh_test = train_test_split(
        df_hou[HOUSING_FEATURES], df_hou["qualified"], test_size=0.2, random_state=42
    )

    # Monotonic constraints:
    # Higher income (+1), NHF streak (+1), equity (+1), verified title (+1) increase approval;
    # Higher property price (-1) and higher Debt-to-Income (-1) decrease approval.
    housing_clf = lgb.LGBMClassifier(
        n_estimators=120,
        learning_rate=0.06,
        num_leaves=31,
        monotone_constraints=[1, 1, -1, -1, 1, 1],
        random_state=42,
        verbose=-1,
    )
    housing_clf.fit(Xh_train, yh_train)
    hou_auc = roc_auc_score(yh_test, housing_clf.predict_proba(Xh_test)[:, 1])
    print(f"   -> Real Estate Validation ROC-AUC: {hou_auc:.4f}")

    # Export Housing model to ONNX
    hou_onnx = onnxmltools.convert_lightgbm(
        housing_clf,
        initial_types=[("input", FloatTensorType([None, len(HOUSING_FEATURES)]))],
        target_opset=15,
    )
    onnxmltools.utils.save_model(hou_onnx, str(HOUSING_ONNX_PATH))
    print(f"   -> Exported ONNX artifact: {HOUSING_ONNX_PATH}")

# ==============================================================================
# 3. REAL-TIME ONNX INFERENCE & EXPLAINABILITY ENGINE
# ==============================================================================

class SovereignONNXPredictor:
    """Sub-10ms ONNX Runtime inference engine for FastAPI microservice integration."""

    def __init__(self, welfare_onnx: Path, housing_onnx: Path):
        self.welfare_sess = ort.InferenceSession(str(welfare_onnx), providers=["CPUExecutionProvider"])
        self.housing_sess = ort.InferenceSession(str(housing_onnx), providers=["CPUExecutionProvider"])

    def score_welfare(self, citizen: Dict[str, Any]) -> Dict[str, Any]:
        vec = np.array([[float(citizen[f]) for f in WELFARE_FEATURES]], dtype=np.float32)
        outputs = self.welfare_sess.run(None, {"input": vec})
        # LightGBM ONNX outputs: [predicted_labels, list_of_prob_dicts]
        prob_eligible = float(outputs[1][0][1])

        reasons: List[str] = []
        if citizen["is_smallholder_farmer"] == 1:
            reasons.append("Verified smallholder farmer eligible for FMARD agricultural input subsidy")
        if citizen["lga_climate_shock_index"] >= 0.45:
            reasons.append("LGA flagged for recent rainfall/drought anomaly priority relief")
        if citizen["monthly_income_ngn"] <= 75000 and citizen["dependents_count"] >= 2:
            reasons.append("Household income-to-dependent ratio qualifies for NSIP Conditional Cash Transfer")

        return {
            "domain": "WELFARE",
            "eligible": prob_eligible >= 0.55,
            "match_probability": round(prob_eligible, 4),
            "explainability_reasons": reasons or ["Standard household demographic assessment"],
        }

    def score_real_estate(self, applicant: Dict[str, Any]) -> Dict[str, Any]:
        if applicant["title_verified_flag"] < 1.0:
            return {
                "domain": "REAL_ESTATE",
                "qualified": False,
                "approval_probability": 0.0,
                "explainability_reasons": [
                    "BLOCKED: Property lacks verified C-of-O or Governor's Consent in State Land Registry."
                ],
            }

        vec = np.array([[float(applicant[f]) for f in HOUSING_FEATURES]], dtype=np.float32)
        outputs = self.housing_sess.run(None, {"input": vec})
        prob_qual = float(outputs[1][0][1])

        monthly_repayment = (applicant["property_price_ngn"] * 0.90) * 0.007164
        reasons = [
            f"Land title verified in State Registry",
            f"NHF contribution streak: {int(applicant['nhf_months_contributed'])} months",
            f"Estimated FMBN 6% monthly repayment: ₦{monthly_repayment:,.0f} ({applicant['debt_to_income_ratio']*100:.1f}% of income)",
        ]

        return {
            "domain": "REAL_ESTATE",
            "qualified": prob_qual >= 0.60,
            "approval_probability": round(prob_qual, 4),
            "estimated_monthly_repayment_ngn": round(monthly_repayment, 2),
version: "3.9"

services:
  gateway:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: naijaassist_gateway
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      - REDIS_URL=redis://redis:6379/0
      - DATABASE_URL=postgresql://naija_admin:sovereign_gbb_2026@postgres:5432/naijaassist_db
      - NIN_HASH_SALT=fgn_gbb_sovereign_hsm_salt_2026
      - ONNX_MODEL_DIR=/srv/app/onnx_models
      - WHATSAPP_VERIFY_TOKEN=naijaassist_verify_2026
      - WHATSAPP_ACCESS_TOKEN=sandbox_token
    volumes:
      - ./onnx_models:/srv/app/onnx_models:ro
    depends_on:
      redis:
        condition: service_healthy
      postgres:
        condition: service_healthy
    networks:
      - sovereign_net

  redis:
    image: redis:7-alpine
    container_name: naijaassist_redis
    restart: unless-stopped
    command: ["redis-server", "--appendonly", "yes", "--save", "60", "1"]
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5
    networks:
      - sovereign_net

  postgres:
    image: postgis/postgis:16-3.4-alpine
    container_name: naijaassist_postgres
    restart: unless-stopped
    environment:
      - POSTGRES_USER=naija_admin
      - POSTGRES_PASSWORD=sovereign_gbb_2026
      - POSTGRES_DB=naijaassist_db
    volumes:
      - pg_data:/var/lib/postgresql/data
      - ./db/init.sql:/docker-entrypoint-initdb.d/init.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U naija_admin -d naijaassist_db"]
      interval: 5s
      timeout: 5s
      retries: 5
    networks:
      - sovereign_net

volumes:
  redis_data:
  pg_data:

networks:
  sovereign_net:
    driver: bridge
import os
import json
import uuid
import random
import hashlib
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional
import numpy as np
import redis.asyncio as redis
import asyncpg
import onnxruntime as ort
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://naija_admin:sovereign_gbb_2026@localhost:5432/naijaassist_db")
NIN_HASH_SALT = os.getenv("NIN_HASH_SALT", "dev_salt")
ONNX_MODEL_DIR = Path(os.getenv("ONNX_MODEL_DIR", "./onnx_models"))

SESSION_TTL_SEC = 1800
ACTION_TTL_SEC = 600

redis_client: Optional[redis.Redis] = None
pg_pool: Optional[asyncpg.Pool] = None
welfare_onnx: Optional[ort.InferenceSession] = None
housing_onnx: Optional[ort.InferenceSession] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global redis_client, pg_pool, welfare_onnx, housing_onnx
    redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    pg_pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)

    w_path = ONNX_MODEL_DIR / "welfare_eligibility_v1.onnx"
    h_path = ONNX_MODEL_DIR / "real_estate_prequal_v1.onnx"
    if w_path.exists():
        welfare_onnx = ort.InferenceSession(str(w_path), providers=["CPUExecutionProvider"])
    if h_path.exists():
        housing_onnx = ort.InferenceSession(str(h_path), providers=["CPUExecutionProvider"])

    yield
    await redis_client.close()
    await pg_pool.close()

app = FastAPI(title="NaijaAssist Unified Sovereign Stack", lifespan=lifespan)

# Simulated NIMC Registry for KYC & feature enrichment
MOCK_NIMC = {
    "12345678901": {
        "full_name": "Amina Yusuf",
        "state_code": "KAN",
        "lga_code": "KN-04",
        "monthly_income_ngn": 45000.0,
        "household_size": 5,
        "dependents_count": 4,
        "is_smallholder_farmer": 1,
        "is_msme_artisan": 0,
        "nhf_months_contributed": 0,
        "lga_climate_shock_index": 0.62,
        "regional_cpi_multiplier": 1.12,
    },
    "98765432109": {
        "full_name": "Chinedu Okafor",
        "state_code": "LOS",
        "lga_code": "LA-11",
        "monthly_income_ngn": 320000.0,
        "household_size": 3,
        "dependents_count": 2,
        "is_smallholder_farmer": 0,
        "is_msme_artisan": 1,
        "nhf_months_contributed": 18,
        "lga_climate_shock_index": 0.15,
        "regional_cpi_multiplier": 1.25,
    },
}

def hash_nin(nin: str) -> str:
    return hashlib.sha256(f"{NIN_HASH_SALT}:{nin}".encode()).hexdigest()

class EventIn(BaseModel):
    channel: str = Field(..., example="whatsapp")
    provider: str = Field(..., example="mtn")
    user_msisdn: str = Field(..., example="+2348030000000")
    text: str = Field(..., example="Check my welfare grant or FMBN housing eligibility")

class KYCIn(BaseModel):
    user_msisdn: str = Field(..., example="+2348030000000")
    nin: str = Field(..., min_length=11, max_length=11, example="12345678901")

class ApproveIn(BaseModel):
    user_msisdn: str = Field(..., example="+2348030000000")
    action_id: str
    otp_code: str
    approved: bool = True

def run_onnx_welfare(profile: Dict[str, Any]) -> float:
    if welfare_onnx is None:
        return 0.91 if profile["is_smallholder_farmer"] else 0.64
    vec = np.array([[
        profile["monthly_income_ngn"],
        profile["household_size"],
        profile["dependents_count"],
        profile["is_smallholder_farmer"],
        profile["is_msme_artisan"],
        profile["lga_climate_shock_index"],
        profile["regional_cpi_multiplier"],
    ]], dtype=np.float32)
    return float(welfare_onnx.run(None, {"input": vec})[1][0][1])

@app.get("/health")
async def health():
    await redis_client.ping()
    async with pg_pool.acquire() as conn:
        listings_count = await conn.fetchval("SELECT COUNT(*) FROM housing_listings")
    return {
        "status": "healthy",
        "redis": "ok",
        "postgres_postgis": "ok",
        "seeded_housing_listings": listings_count,
        "onnx_welfare_loaded": welfare_onnx is not None,
        "onnx_housing_loaded": housing_onnx is not None,
    }

@app.post("/v1/orchestrator/events")
async def route_event(event: EventIn):
    sess_key = f"session:{event.user_msisdn}"
    raw_sess = await redis_client.get(sess_key)
    session = json.loads(raw_sess) if raw_sess else {
        "session_id": f"sess_{uuid.uuid4().hex[:8]}",
        "user_msisdn": event.user_msisdn,
        "channel": event.channel,
        "provider": event.provider,
        "kyc_verified": False,
        "nin": None,
    }

    t = event.text.lower()
    if any(k in t for k in ["house", "mortgage", "fmbn", "estate"]):
        act_type = "REAL_ESTATE_PREQUAL"
        summary = "FMBN 6% NHF Mortgage & Verified FHA Estate Matching"
    elif any(k in t for k in ["train", "nrc", "ibadan", "kaduna"]):
        act_type = "NRC_TICKET_BOOKING"
        summary = "Lagos -> Ibadan Standard Train (₦3,600)"
    else:
        act_type = "WELFARE_PREDICTIVE_APPLICATION"
        summary = "FGN Social Investment & Input Subsidy Predictive Scan"

    act_id = f"act_{uuid.uuid4().hex[:6]}"
    action_data = {
        "action_id": act_id,
        "user_msisdn": event.user_msisdn,
        "type": act_type,
        "summary": summary,
    }
    await redis_client.setex(f"action:{act_id}", ACTION_TTL_SEC, json.dumps(action_data))
    await redis_client.setex(sess_key, SESSION_TTL_SEC, json.dumps(session))

    return {
        "session_id": session["session_id"],
        "pending_action_id": act_id,
        "action_type": act_type,
        "summary": summary,
        "next_step": "Verify NIN at /v1/auth/kyc/initiate, then approve at /v1/actions/approve",
    }

@app.post("/v1/auth/kyc/initiate")
async def initiate_kyc(req: KYCIn):
    sess_key = f"session:{req.user_msisdn}"
    raw_sess = await redis_client.get(sess_key)
    if not raw_sess:
        raise HTTPException(status_code=404, detail="Session not found")

    citizen = MOCK_NIMC.get(req.nin)
    if not citizen:
        raise HTTPException(status_code=404, detail="NIN not found in NIMC")

    otp = str(random.randint(100000, 999999))
    session = json.loads(raw_sess)
    session["nin"] = req.nin
    session["pending_otp"] = otp
    await redis_client.setex(sess_key, SESSION_TTL_SEC, json.dumps(session))

    return {"status": "OTP_SENT", "citizen": citizen["full_name"], "demo_otp": otp}

@app.post("/v1/actions/approve")
async def approve_action(req: ApproveIn):
    sess_key = f"session:{req.user_msisdn}"
    act_key = f"action:{req.action_id}"
    raw_sess, raw_act = await redis_client.get(sess_key), await redis_client.get(act_key)

    if not raw_sess or not raw_act:
        raise HTTPException(status_code=404, detail="Session or pending action expired")

    session = json.loads(raw_sess)
    action = json.loads(raw_act)

    if not session.get("kyc_verified"):
        if req.otp_code != session.get("pending_otp"):
            raise HTTPException(status_code=401, detail="Invalid OTP")
        session["kyc_verified"] = True
        session["pending_otp"] = None
        await redis_client.setex(sess_key, SESSION_TTL_SEC, json.dumps(session))

    await redis_client.delete(act_key)
    if not req.approved:
        return {"status": "CANCELLED", "action_id": req.action_id}

    citizen = MOCK_NIMC[session["nin"]]
    c_token = hash_nin(session["nin"])
    receipt = f"FGN-{uuid.uuid4().hex[:8].upper()}"
    ml_result: Dict[str, Any] = {}

    async with pg_pool.acquire() as conn:
        # Upsert pseudonymized profile into PostgreSQL feature store
        await conn.execute(
            """
            INSERT INTO citizen_profiles
            (citizen_token, state_code, lga_code, household_size, dependents_count,
             estimated_monthly_income_ngn, nhf_months_contributed, is_smallholder_farmer, is_msme_artisan)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            ON CONFLICT (citizen_token) DO UPDATE SET updated_at = NOW()
            """,
            c_token, citizen["state_code"], citizen["lga_code"], citizen["household_size"],
            citizen["dependents_count"], citizen["monthly_income_ngn"], citizen["nhf_months_contributed"],
            citizen["is_smallholder_farmer"], citizen["is_msme_artisan"],
        )

        if action["type"] == "WELFARE_PREDICTIVE_APPLICATION":
            prob = run_onnx_welfare(citizen)
            ml_result = {"program": "FGN Agricultural & Household Support Grant", "match_probability": round(prob, 4)}
            await conn.execute(
                """
                INSERT INTO ml_eligibility_predictions (citizen_token, domain, match_probability, explainability_reasons)
                VALUES ($1, 'WELFARE', $2, $3::jsonb)
                """,
                c_token, round(prob, 4), json.dumps(["Income-to-dependent ratio & LGA climate score evaluated"]),
            )

        elif action["type"] == "REAL_ESTATE_PREQUAL":
            rows = await conn.fetch("SELECT estate_name, unit_price_ngn FROM housing_listings WHERE title_verified = TRUE")
            ml_result = {
                "nhf_months": citizen["nhf_months_contributed"],
                "verified_estates": [{"estate": r["estate_name"], "price_ngn": float(r["unit_price_ngn"])} for r in rows],
            }

        # Write immutable HITL audit log
        await conn.execute(
            """
            INSERT INTO citizen_action_audit
            (action_id, citizen_token, msisdn_masked, channel, telco_provider, action_type, payload, agency_receipt_ref)
            VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8)
            """,
            req.action_id, c_token, f"{req.user_msisdn[:7]}****{req.user_msisdn[-2:]}",
import os
import hashlib
import pytest
import pytest_asyncio
import httpx
import asyncpg

BASE_URL = os.getenv("GATEWAY_URL", "http://localhost:8000")
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://naija_admin:sovereign_gbb_2026@localhost:5432/naijaassist_db",
)
NIN_HASH_SALT = os.getenv("NIN_HASH_SALT", "fgn_gbb_sovereign_hsm_salt_2026")


def expected_citizen_token(nin: str) -> str:
    return hashlib.sha256(f"{NIN_HASH_SALT}:{nin}".encode()).hexdigest()


@pytest_asyncio.fixture
async def db_conn():
    """Connects directly to the Dockerized PostgreSQL/PostGIS instance for assertions."""
    conn = await asyncpg.connect(DATABASE_URL)
    yield conn
    await conn.close()


@pytest_asyncio.fixture
async def api_client():
    """Async HTTP client targeting the live FastAPI Docker container."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        # Ensure the Docker stack is up before running tests
        health = await client.get("/health")
        assert health.status_code == 200, "Docker Compose stack is not running on port 8000"
        yield client


# ==============================================================================
# 1. FULL END-TO-END WELFARE FLOW -> REDIS -> ONNX -> POSTGRESQL AUDIT LEDGER
# ==============================================================================

@pytest.mark.asyncio
async def test_full_welfare_nin_otp_postgres_audit_flow(api_client, db_conn):
    msisdn = "+2348030000000"
    nin = "12345678901"  # Amina Yusuf (Kano Smallholder Farmer)
    c_token = expected_citizen_token(nin)

    # Clean prior test records for this citizen token
    await db_conn.execute("DELETE FROM citizen_action_audit WHERE citizen_token = $1", c_token)
    await db_conn.execute("DELETE FROM ml_eligibility_predictions WHERE citizen_token = $1", c_token)
    await db_conn.execute("DELETE FROM citizen_profiles WHERE citizen_token = $1", c_token)

    # STEP 1: Trigger Welfare Predictive Scan via Orchestrator
    evt_res = await api_client.post(
        "/v1/orchestrator/events",
        json={
            "channel": "whatsapp",
            "provider": "mtn",
            "user_msisdn": msisdn,
            "text": "Abeg check if I qualify for federal agricultural grant",
        },
    )
    assert evt_res.status_code == 200
    evt_data = evt_res.json()
    action_id = evt_data["pending_action_id"]
    assert evt_data["action_type"] == "WELFARE_PREDICTIVE_APPLICATION"

    # STEP 2: Initiate NIMC KYC -> Dispatches 6-digit OTP stored in Redis
    kyc_res = await api_client.post(
        "/v1/auth/kyc/initiate",
        json={"user_msisdn": msisdn, "nin": nin},
    )
    assert kyc_res.status_code == 200
    kyc_data = kyc_res.json()
    assert kyc_data["citizen"] == "Amina Yusuf"
    otp_code = kyc_data["demo_otp"]
    assert len(otp_code) == 6

    # STEP 3: Approve Pending Action with OTP -> Executes ONNX & Commits to PostgreSQL
    app_res = await api_client.post(
        "/v1/actions/approve",
        json={
            "user_msisdn": msisdn,
            "action_id": action_id,
            "otp_code": otp_code,
            "approved": True,
        },
    )
    assert app_res.status_code == 200
    app_data = app_res.json()
    assert app_data["status"] == "CONFIRMED"
    assert app_data["receipt_ref"].startswith("FGN-")
    assert app_data["outcome"]["match_probability"] >= 0.55

    # STEP 4: Verify PostgreSQL Pseudonymized Feature Store (NDPA Privacy Check)
    profile_row = await db_conn.fetchrow(
        "SELECT * FROM citizen_profiles WHERE citizen_token = $1", c_token
    )
    assert profile_row is not None
    assert profile_row["state_code"] == "KAN"
    assert profile_row["is_smallholder_farmer"] == 1

    # STEP 5: Verify ML Prediction & Explainability Log in PostgreSQL
    ml_row = await db_conn.fetchrow(
        "SELECT * FROM ml_eligibility_predictions WHERE citizen_token = $1", c_token
    )
    assert ml_row is not None
    assert ml_row["domain"] == "WELFARE"
    assert float(ml_row["match_probability"]) >= 0.55

    # STEP 6: Verify Immutable HITL Audit Record in PostgreSQL
    audit_row = await db_conn.fetchrow(
        "SELECT * FROM citizen_action_audit WHERE action_id = $1", action_id
    )
    assert audit_row is not None
    assert audit_row["citizen_token"] == c_token
    assert audit_row["agency_receipt_ref"] == app_data["receipt_ref"]
    # Confirm raw phone number is masked for NDPA compliance
    assert audit_row["msisdn_masked"] == "+234803****00"
    assert nin not in str(dict(audit_row))

    # STEP 7: Replay Protection Check (Re-submitting same action_id must fail with 404)
    replay_res = await api_client.post(
        "/v1/actions/approve",
        json={
            "user_msisdn": msisdn,
            "action_id": action_id,
            "otp_code": otp_code,
            "approved": True,
        },
    )
    assert replay_res.status_code == 404


# ==============================================================================
# 2. REAL ESTATE & FMBN MORTGAGE FLOW -> POSTGIS LISTINGS VERIFICATION
# ==============================================================================

@pytest.mark.asyncio
async def test_real_estate_fmbn_prequal_flow(api_client, db_conn):
    msisdn = "+2348021112222"
    nin = "98765432109"  # Chinedu Okafor (Lagos, 18 months NHF)

    evt_res = await api_client.post(
        "/v1/orchestrator/events",
        json={
            "channel": "whatsapp",
            "provider": "airtel",
            "user_msisdn": msisdn,
            "text": "Check FMBN mortgage and verified FHA housing estates",
        },
    )
    action_id = evt_res.json()["pending_action_id"]

    kyc_res = await api_client.post(
        "/v1/auth/kyc/initiate",
        json={"user_msisdn": msisdn, "nin": nin},
    )
    otp_code = kyc_res.json()["demo_otp"]

    app_res = await api_client.post(
        "/v1/actions/approve",
        json={
            "user_msisdn": msisdn,
            "action_id": action_id,
            "otp_code": otp_code,
            "approved": True,
        },
    )
    assert app_res.status_code == 200
    body = app_res.json()
    assert body["action_type"] == "REAL_ESTATE_PREQUAL"
    assert body["outcome"]["nhf_months"] == 18
    assert len(body["outcome"]["verified_estates"]) >= 2


# ==============================================================================
# 3. SECURITY TEST: INVALID OTP BLOCKS EXECUTION & PREVENTS DB WRITE
# ==============================================================================

@pytest.mark.asyncio
async def test_invalid_otp_blocks_approval_and_db_write(api_client, db_conn):
    msisdn = "+2348059998888"
    nin = "12345678901"

    evt_res = await api_client.post(
        "/v1/orchestrator/events",
        json={
            "channel": "ussd",
            "provider": "glo",
            "user_msisdn": msisdn,
            "text": "Book train go Ibadan",
        },
    )
    action_id = evt_res.json()["pending_action_id"]

    await api_client.post(
        "/v1/auth/kyc/initiate",
        json={"user_msisdn": msisdn, "nin": nin},
    )

    # Attempt approval with wrong 6-digit OTP
    bad_app_res = await api_client.post(
        "/v1/actions/approve",
        json={
            "user_msisdn": msisdn,
            "action_id": action_id,
            "otp_code": "000000",
            "approved": True,
        },
    )
    assert bad_app_res.status_code == 401

    # Confirm no audit row was written to PostgreSQL
    audit_row = await db_conn.fetchrow(
        "SELECT * FROM citizen_action_audit WHERE action_id = $1", action_id
    )
    assert audit_row is None
  nginx_proxy:
    image: nginx:1.27-alpine
    container_name: naijaassist_nginx
    restart: unless-stopped
    ports:
      - "443:443"     # WhatsApp Cloud API & Broadcast TV Ingress
      - "8443:8443"   # MTN, Airtel & Glo mTLS Ingress
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/certs:/etc/nginx/certs:ro
    depends_on:
      - gateway
    networks:
      - sovereign_net
version: "3.9"

services:
  # 1. ONE-SHOT / BATCH LIGHTGBM -> ONNX MODEL TRAINER
  ml_trainer:
    build:
      context: .
      dockerfile: Dockerfile.ml
    container_name: naijaassist_ml_trainer
    command: ["python", "ml/train_export.py"]
    environment:
      - ONNX_OUTPUT_DIR=/models
      - DATABASE_URL=postgresql://naija_admin:sovereign_gbb_2026@postgres:5432/naijaassist_db
    volumes:
      - onnx_artifacts:/models
    depends_on:
      postgres:
        condition: service_healthy
    networks:
      - sovereign_net

  # 2. REAL-TIME ONNX INFERENCE & EXPLAINABILITY MICROSERVICE
  ml_inference:
    build:
      context: .
      dockerfile: Dockerfile.ml
    container_name: naijaassist_ml_inference
    restart: unless-stopped
    command: ["uvicorn", "ml.inference_server:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "2"]
    environment:
      - ONNX_MODEL_DIR=/models
    volumes:
      - onnx_artifacts:/models:ro
    depends_on:
      ml_trainer:
        condition: service_completed_successfully
    healthcheck:
      test: ["CMD-SHELL", "python -c \"import urllib.request; urllib.request.urlopen('http://localhost:8001/health')\""]
      interval: 5s
      timeout: 3s
      retries: 5
    networks:
      - sovereign_net

  # 3. SOVEREIGN FASTAPI ORCHESTRATOR GATEWAY
  gateway:
    build:
      context: .
      dockerfile: Dockerfile.gateway
    container_name: naijaassist_gateway
    restart: unless-stopped
    environment:
      - REDIS_URL=redis://redis:6379/0
      - DATABASE_URL=postgresql://naija_admin:sovereign_gbb_2026@postgres:5432/naijaassist_db
      - ML_INFERENCE_URL=http://ml_inference:8001
      - NIN_HASH_SALT=fgn_gbb_sovereign_hsm_salt_2026
      - WHATSAPP_VERIFY_TOKEN=naijaassist_verify_2026
      - WHATSAPP_ACCESS_TOKEN=sandbox_token
    depends_on:
      redis:
        condition: service_healthy
      postgres:
        condition: service_healthy
      ml_inference:
        condition: service_healthy
    networks:
      - sovereign_net

  # 4. NGINX mTLS & RATE-LIMITING EDGE PROXY
  nginx_proxy:
    image: nginx:1.27-alpine
    container_name: naijaassist_nginx
    restart: unless-stopped
    ports:
      - "443:443"     # WhatsApp Cloud API & Broadcast TV Ingress
      - "8443:8443"   # MTN, Airtel & Glo mTLS Ingress
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/certs:/etc/nginx/certs:ro
    depends_on:
      - gateway
    networks:
      - sovereign_net

  # 5. PERSISTENT REDIS SESSION & PENDING APPROVAL STORE
  redis:
    image: redis:7-alpine
    container_name: naijaassist_redis
    restart: unless-stopped
    command: ["redis-server", "--appendonly", "yes", "--save", "60", "1"]
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5
    networks:
      - sovereign_net

  # 6. SOVEREIGN POSTGRESQL + POSTGIS FEATURE STORE & AUDIT LEDGER
  postgres:
    image: postgis/postgis:16-3.4-alpine
    container_name: naijaassist_postgres
    restart: unless-stopped
    environment:
      - POSTGRES_USER=naija_admin
      - POSTGRES_PASSWORD=sovereign_gbb_2026
      - POSTGRES_DB=naijaassist_db
    volumes:
      - pg_data:/var/lib/postgresql/data
      - ./db/init.sql:/docker-entrypoint-initdb.d/init.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U naija_admin -d naijaassist_db"]
      interval: 5s
      timeout: 5s
      retries: 5
    networks:
      - sovereign_net

volumes:
  onnx_artifacts:
  redis_data:
  pg_data:

networks:
  sovereign_net:
    driver: bridge
import os
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Dict, Any, List, Optional
import numpy as np
import onnxruntime as ort
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

MODEL_DIR = Path(os.getenv("ONNX_MODEL_DIR", "/models"))
WELFARE_MODEL = MODEL_DIR / "welfare_eligibility_v1.onnx"
HOUSING_MODEL = MODEL_DIR / "real_estate_prequal_v1.onnx"

sessions: Dict[str, Optional[ort.InferenceSession]] = {"welfare": None, "housing": None}

def load_onnx_sessions() -> None:
    if WELFARE_MODEL.exists():
        sessions["welfare"] = ort.InferenceSession(str(WELFARE_MODEL), providers=["CPUExecutionProvider"])
    if HOUSING_MODEL.exists():
        sessions["housing"] = ort.InferenceSession(str(HOUSING_MODEL), providers=["CPUExecutionProvider"])

@asynccontextmanager
async def lifespan(app: FastAPI):
    load_onnx_sessions()
    yield

app = FastAPI(title="NaijaAssist Sovereign ONNX Inference Service", lifespan=lifespan)

class WelfareScoreRequest(BaseModel):
    monthly_income_ngn: float
    household_size: int
    dependents_count: int
    is_smallholder_farmer: int
    is_msme_artisan: int
    lga_climate_shock_index: float
    regional_cpi_multiplier: float

class HousingScoreRequest(BaseModel):
    monthly_income_ngn: float
    nhf_months_contributed: int
    property_price_ngn: float
    debt_to_income_ratio: float
    equity_downpayment_ratio: float
    title_verified_flag: float

@app.get("/health")
def health():
    if not sessions["welfare"] or not sessions["housing"]:
        raise HTTPException(status_code=503, detail="ONNX models not yet loaded")
    return {"status": "healthy", "models_loaded": ["welfare_eligibility_v1", "real_estate_prequal_v1"]}

@app.post("/reload")
def reload_models():
    """Allows hot-reloading newly trained ONNX artifacts without dropping traffic."""
    load_onnx_sessions()
    return {"status": "reloaded"}

@app.post("/score/welfare")
def score_welfare(req: WelfareScoreRequest):
    vec = np.array([[
        req.monthly_income_ngn,
        req.household_size,
        req.dependents_count,
        req.is_smallholder_farmer,
        req.is_msme_artisan,
        req.lga_climate_shock_index,
        req.regional_cpi_multiplier,
    ]], dtype=np.float32)

    prob = float(sessions["welfare"].run(None, {"input": vec})[1][0][1])
    reasons: List[str] = []
    if req.is_smallholder_farmer == 1:
        reasons.append("Verified smallholder farmer eligible for FMARD input subsidy")
    if req.lga_climate_shock_index >= 0.45:
        reasons.append("LGA flagged for rainfall/drought anomaly priority relief")
    if req.monthly_income_ngn <= 75000 and req.dependents_count >= 2:
        reasons.append("Household income-to-dependent ratio qualifies for NSIP Cash Transfer")

    return {
        "domain": "WELFARE",
        "eligible": prob >= 0.55,
        "match_probability": round(prob, 4),
        "explainability_reasons": reasons or ["Standard household demographic assessment"],
    }

@app.post("/score/real-estate")
def score_real_estate(req: HousingScoreRequest):
    if req.title_verified_flag < 1.0:
        return {
            "domain": "REAL_ESTATE",
            "qualified": False,
            "approval_probability": 0.0,
            "explainability_reasons": ["BLOCKED: Property lacks verified C-of-O title in State Registry."],
        }

    vec = np.array([[
        req.monthly_income_ngn,
        req.nhf_months_contributed,
        req.property_price_ngn,
        req.debt_to_income_ratio,
        req.equity_downpayment_ratio,
        req.title_verified_flag,
    ]], dtype=np.float32)

    prob = float(sessions["housing"].run(None, {"input": vec})[1][0][1])
    monthly_repayment = (req.property_price_ngn * 0.90) * 0.007164

    return {
        "domain": "REAL_ESTATE",
        "qualified": prob >= 0.60,
        "approval_probability": round(prob, 4),
        "estimated_monthly_repayment_ngn": round(monthly_repayment, 2),
        "explainability_reasons": [
            "Land title verified in State Land Registry",
            f"NHF contribution streak: {req.nhf_months_contributed} months",
            f"Estimated FMBN 6% monthly repayment: ₦{monthly_repayment:,.0f} ({req.debt_to_income_ratio*100:.1f}% DTI)",
        ],
    }
import uuid
import random
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Union
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(
    title="NaijaAssist Broadcast TV & DTT Set-Top Box JSON-RPC API",
    version="1.0.0",
)

# In-memory store for prototype (backed by Redis TTL keys in production)
TV_DEVICES: Dict[str, Dict[str, Any]] = {}
PAIRING_CODES: Dict[str, str] = {}  # pairing_code -> device_id

# ==============================================================================
# 1. JSON-RPC 2.0 ENVELOPE MODELS
# ==============================================================================

class JsonRpcRequest(BaseModel):
    jsonrpc: str = Field("2.0", pattern="^2\\.0$")
    method: str = Field(..., example="tv.getDailyBriefing")
    params: Dict[str, Any] = Field(default_factory=dict)
    id: Union[str, int, None] = Field(default=1)

class JsonRpcError(BaseModel):
    code: int
    message: str
    data: Optional[Any] = None

class JsonRpcResponse(BaseModel):
    jsonrpc: str = "2.0"
    result: Optional[Any] = None
    error: Optional[JsonRpcError] = None
    id: Union[str, int, None]

# ==============================================================================
# 2. LOCALIZED STATE BRIEFING CATALOG (DTT Carousel & Smart TV Feed)
# ==============================================================================

STATE_BRIEFINGS = {
    "LOS": [
        {
            "card_id": "brief_los_01",
            "category": "TRANSIT",
            "title": "NRC Lagos–Ibadan Holiday Train Schedule",
            "summary": "Morning train departs Mobolaji Johnson Station (Ebute Metta) at 08:00 AM. 42 Standard seats available.",
            "badge": "₦3,600 Standard",
            "remote_action": {"key": "GREEN", "label": "Book via Phone QR", "intent": "BOOK_NRC_LOS_IB"},
        },
        {
            "card_id": "brief_los_02",
            "category": "REAL_ESTATE",
            "title": "FMBN Cooperative Housing Scheme — Epe",
            "summary": "6% single-digit NHF mortgage applications open for verified contributors. Units from ₦9.8M.",
            "badge": "Verified LASG C-of-O",
            "remote_action": {"key": "YELLOW", "label": "Check Eligibility", "intent": "CHECK_FMBN_LOS"},
        },
    ],
    "KAN": [
        {
            "card_id": "brief_kan_01",
            "category": "AGRICULTURE & WELFARE",
            "title": "Dry-Season Fertilizer & Input Voucher Rollout",
            "summary": "Smallholder farmers in Kano LGAs qualify for 50% subsidized NPK fertilizer and ₦150,000 input vouchers.",
            "badge": "FMARD / NSIP Active",
            "remote_action": {"key": "GREEN", "label": "Claim Voucher", "intent": "CLAIM_AGRI_KAN"},
        },
    ],
}

# ==============================================================================
# 3. JSON-RPC METHOD HANDLERS
# ==============================================================================

def rpc_get_daily_briefing(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Returns 10-foot UI visual cards and localized N-ATLAS audio narration URLs
    for DTT set-top boxes (FreeTV, StarTimes, GOtv) and Smart TVs.
    """
    device_id = params.get("device_id", "stb_unknown")
    state_code = params.get("state_code", "LOS").upper()
    language = params.get("language", "en-NG")  # en-NG | pcm | ha | yo | ig

    cards = STATE_BRIEFINGS.get(state_code, STATE_BRIEFINGS["LOS"])
    device_state = TV_DEVICES.get(device_id, {"paired": False})

    return {
        "device_id": device_id,
        "state_code": state_code,
        "language": language,
        "is_household_paired": device_state.get("paired", False),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "audio_briefing_stream": f"https://naijaassist.gov.ng{state_code.lower()}_{language}.aac",
        "cards": cards,
        "footer_ticker": "Dial *700# on MTN, Airtel, or Glo or scan QR with WhatsApp to apply for any benefit.",
    }

def rpc_initiate_pairing(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generates a 6-character code so a household member can link their NIMC-verified
    WhatsApp/SMS session to the TV screen without typing their NIN on a remote control.
    """
    device_id = params.get("device_id")
    if not device_id:
        raise ValueError("Missing required parameter: device_id")

    pair_code = f"TV{random.randint(1000, 9999)}"
    TV_DEVICES[device_id] = {
        "device_id": device_id,
        "paired": False,
        "pair_code": pair_code,
        "household_name": None,
        "personalized_benefits": [],
    }
    PAIRING_CODES[pair_code] = device_id

    return {
        "device_id": device_id,
        "pairing_code": pair_code,
        "whatsapp_deep_link": f"https://wa.me{pair_code}",
        "sms_instruction": f"Text PAIR {pair_code} to 700 on MTN, Airtel, or Glo",
        "expires_in_sec": 300,
    }

def rpc_get_household_benefits(params: Dict[str, Any]) -> Dict[str, Any]:
    """Fetches personalized welfare & housing matches once the TV is paired via phone."""
    device_id = params.get("device_id")
    device = TV_DEVICES.get(device_id)

    if not device or not device.get("paired"):
        return {
            "paired": False,
            "message": "Television not yet linked. Press RED on your remote to display a WhatsApp/SMS pairing code.",
        }

    return {
        "paired": True,
        "household_name": device["household_name"],
        "qualified_programs": device["personalized_benefits"],
        "remote_prompt": "Press GREEN to send application approval prompt to your paired phone.",
    }

def rpc_trigger_phone_action(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    When a user presses GREEN/YELLOW on a TV card, dispatches the HITL approval
    prompt directly to their linked WhatsApp or SMS number.
    """
    device_id = params.get("device_id")
    intent = params.get("intent", "GENERAL_INQUIRY")
    device = TV_DEVICES.get(device_id)

    if not device or not device.get("paired"):
        return {
            "status": "PAIRING_REQUIRED",
            "message": "Link your phone first so we can send the approval prompt to your WhatsApp/SMS.",
        }

    action_id = f"act_tv_{uuid.uuid4().hex[:6]}"
    return {
        "status": "DISPATCHED_TO_PHONE",
        "action_id": action_id,
        "intent": intent,
        "message": f"Check your phone ({device['masked_phone']}) to confirm and enter your OTP.",
    }

RPC_METHODS = {
    "tv.getDailyBriefing": rpc_get_daily_briefing,
    "tv.initiatePairing": rpc_initiate_pairing,
    "tv.getHouseholdBenefits": rpc_get_household_benefits,
    "tv.triggerPhoneAction": rpc_trigger_phone_action,
}

# ==============================================================================
# 4. JSON-RPC 2.0 ENDPOINT & PHONE-SIDE PAIRING CALLBACK
# ==============================================================================

@app.post("/v1/tv/rpc", response_model=JsonRpcResponse)
async def handle_tv_json_rpc(req: JsonRpcRequest):
    """Single JSON-RPC 2.0 endpoint for DTT Set-Top Boxes and Smart TV clients."""
    handler = RPC_METHODS.get(req.method)
    if not handler:
        return JsonRpcResponse(
            id=req.id,
            error=JsonRpcError(code=-32601, message=f"Method not found: {req.method}"),
        )

    try:
        result = handler(req.params)
        return JsonRpcResponse(id=req.id, result=result)
    except ValueError as exc:
        return JsonRpcResponse(
            id=req.id,
            error=JsonRpcError(code=-32602, message=str(exc)),
        )

@app.post("/v1/tv/pair/confirm")
async def confirm_tv_pairing_from_phone(pair_code: str, citizen_name: str, masked_phone: str):
    """Called internally by the WhatsApp/SMS Orchestrator once the user verifies NIN + OTP."""
    device_id = PAIRING_CODES.pop(pair_code.upper(), None)
    if not device_id or device_id not in TV_DEVICES:
        raise HTTPException(status_code=404, detail="Invalid or expired TV pairing code")

    TV_DEVICES[device_id].update({
        "paired": True,
        "household_name": citizen_name,
        "masked_phone": masked_phone,
        "personalized_benefits": [
            {
                "program": "Renewed Hope Conditional Cash Transfer",
                "amount": "₦25,000 / month",
                "match_score": "92%",
            },
            {
                "program": "FMARD Agricultural Input Subsidy",
                "amount": "₦150,000 Voucher",
                "match_score": "94%",
            },
        ],
    })
    return {"status": "TV_PAIRED", "device_id": device_id, "household": citizen_name}
import re
import json
import base64
import pytest
import pytest_asyncio
import fakeredis.aioredis
from fastapi.testclient import TestClient

import voice_concierge
import whatsapp_router

# ==============================================================================
# 1. TELCO SIP/WEBSOCKET VOICE CONCIERGE STREAM TESTS
# ==============================================================================

def test_websocket_voice_concierge_clinic_booking_flow(monkeypatch):
    """
    Verifies outbound call queuing, full-duplex WebSocket PCMU audio turn negotiation,
    automatic hangup upon booking confirmation, and post-call SMS summary dispatch.
    """
    voice_concierge.ACTIVE_CALLS.clear()
    dispatched_sms = []

    async def mock_send_sms(call_data: dict):
        dispatched_sms.append(call_data.copy())

    monkeypatch.setattr(voice_concierge, "send_post_call_sms_summary", mock_send_sms)
    client = TestClient(voice_concierge.app)

    # Step 1: Queue outbound clinic appointment call via MTN SIP trunk
    init_res = client.post(
        "/v1/telco/voice/outbound",
        json={
            "citizen_msisdn": "+2348030000000",
            "citizen_name": "Amina Yusuf",
            "carrier": "mtn",
            "venue_name": "Lagoon Hospital Ikeja",
            "venue_phone": "+2348021112222",
            "booking_category": "CLINIC_APPOINTMENT",
            "objective": "book a general outpatient consultation tomorrow at 10:00 AM.",
            "language": "en-NG",
        },
    )
    assert init_res.status_code == 202
    call_id = init_res.json()["call_id"]
    ws_path = init_res.json()["websocket_media_endpoint"]

    # Sample base64 G.711 PCMU audio payload
    sample_pcmu_b64 = base64.b64encode(b"\xff" * 320).decode("ascii")

    # Step 2: Open WebSocket stream simulating the Telco SIP Media Gateway
    with client.websocket_connect(ws_path) as ws:
        assert voice_concierge.ACTIVE_CALLS[call_id]["status"] == "IN_PROGRESS"

        # Turn 1: Receptionist answers -> AI Concierge states objective
        ws.send_json({
            "event": "media",
            "vad_speech_end": True,
            "media": {"payload": sample_pcmu_b64},
        })
        turn1 = ws.receive_json()
        assert turn1["event"] == "media"
        assert "NaijaAssist" in turn1["transcript_text"]
        assert "Amina Yusuf" in turn1["transcript_text"]
        assert turn1["media"]["encoding"] == "audio/pcmu"

        # Turn 2: Receptionist confirms slot -> AI provides callback phone & sends hangup
        ws.send_json({
            "event": "media",
            "vad_speech_end": True,
            "media": {"payload": sample_pcmu_b64},
        })
        turn2 = ws.receive_json()
        assert turn2["event"] == "media"
        assert "+2348030000000" in turn2["transcript_text"]

        hangup_msg = ws.receive_json()
        assert hangup_msg["event"] == "hangup"
        assert hangup_msg["call_id"] == call_id

    # Step 3: Verify call state marked COMPLETED, confirmed=True, and SMS sent
    final_call = client.get(f"/v1/telco/voice/calls/{call_id}").json()
    assert final_call["status"] == "COMPLETED"
    assert final_call["booking_confirmed"] is True
    assert len(final_call["transcript"]) == 4
    assert len(dispatched_sms) == 1
    assert dispatched_sms[0]["call_id"] == call_id

# ==============================================================================
# 2. WHATSAPP HITL FLOW (INTENT -> BUTTON -> NIN -> OTP -> PDF DELIVERY)
# ==============================================================================

def test_whatsapp_hitl_approval_and_pdf_delivery(monkeypatch):
    """
    Verifies end-to-end WhatsApp Cloud API webhook handling, interactive button replies,
    NIMC NIN matching, 6-digit OTP verification, and signed PDF ticket delivery.
    """
    whatsapp_router.USER_SESSIONS.clear()
    whatsapp_router.PENDING_ACTIONS.clear()
    outbound_whatsapp = []

    async def mock_wa_send(payload: dict):
        outbound_whatsapp.append(payload)
        return {"status": "ok"}

    monkeypatch.setattr(whatsapp_router.WhatsAppClient, "send_payload", mock_wa_send)
    client = TestClient(whatsapp_router.app)
    msisdn = "2348030000000"

    def send_wa(msg_obj: dict):
        return client.post(
            "/webhooks/whatsapp",
            json={
                "object": "whatsapp_business_account",
                "entry": [{"id": "1", "changes": [{"value": {"messages": [msg_obj]}}]}],
            },
        )

    # 1. User requests NRC train ticket
    res1 = send_wa({"from": msisdn, "type": "text", "text": {"body": "Book train go Ibadan"}})
    assert res1.status_code == 200
    approve_id = outbound_whatsapp[-1]["interactive"]["action"]["buttons"][0]["reply"]["id"]

    # 2. User taps "Approve & Book"
    send_wa({
        "from": msisdn,
        "type": "interactive",
        "interactive": {"type": "button_reply", "button_reply": {"id": approve_id, "title": "Approve"}},
    })
    assert "11-digit NIN" in outbound_whatsapp[-1]["text"]["body"]

    # 3. User supplies valid NIN
    send_wa({"from": msisdn, "type": "text", "text": {"body": "12345678901"}})
    otp_match = re.search(r"Sandbox OTP: (\d{6})", outbound_whatsapp[-1]["text"]["body"])
    assert otp_match is not None
    otp = otp_match.group(1)

    # 4. User submits 6-digit OTP -> receives confirmation text + signed PDF boarding pass
    send_wa({"from": msisdn, "type": "text", "text": {"body": otp}})
    assert outbound_whatsapp[-2]["type"] == "text"
    assert "NRC E-Ticket Confirmed!" in outbound_whatsapp[-2]["text"]["body"]
    assert outbound_whatsapp[-1]["type"] == "document"
    assert outbound_whatsapp[-1]["document"]["filename"].endswith("_Boarding_Pass.pdf")

# ==============================================================================
# 3. REDIS PERSISTENCE & CONTAINER RESTART RESILIENCE TESTS
# ==============================================================================

@pytest_asyncio.fixture
async def persistent_redis():
    """
    Provides an async Redis client backed by FakeRedis (simulating Redis AOF storage
    across FastAPI worker restarts).
    """
    server = fakeredis.FakeServer()
    client = fakeredis.aioredis.FakeRedis(server=server, decode_responses=True)
    yield client, server
    await client.aclose()

@pytest.mark.asyncio
async def test_redis_session_and_pending_action_survive_worker_restart(persistent_redis):
    """
    Proves that when a citizen initiates KYC/OTP on Worker Instance A and the FastAPI
    container restarts (Worker Instance B), their session, pending OTP, and unapproved
    action remain intact in Redis until approved, then get atomically deleted.
    """
    redis_worker_a, shared_redis_server = persistent_redis
    msisdn = "+2348030000000"
    action_id = "act_nrc_991122"

    # --- WORKER INSTANCE A: Store Session + Pending Action + OTP ---
    session_state = {
        "session_id": "sess_persist_01",
        "user_msisdn": msisdn,
        "channel": "whatsapp",
        "provider": "mtn",
        "kyc_verified": False,
        "nin": "12345678901",
        "pending_otp": "482910",
    }
    pending_action = {
        "action_id": action_id,
        "user_msisdn": msisdn,
        "type": "NRC_TICKET_BOOKING",
        "summary": "Lagos -> Ibadan Standard Train (₦3,600)",
    }

    await redis_worker_a.setex(f"session:{msisdn}", 1800, json.dumps(session_state))
    await redis_worker_a.setex(f"action:{action_id}", 600, json.dumps(pending_action))
    await redis_worker_a.aclose()  # Simulate Worker A shutting down

    # --- WORKER INSTANCE B: Reconnect after FastAPI Container Restart ---
    redis_worker_b = fakeredis.aioredis.FakeRedis(server=shared_redis_server, decode_responses=True)

    restored_sess_raw = await redis_worker_b.get(f"session:{msisdn}")
    restored_act_raw = await redis_worker_b.get(f"action:{action_id}")

    assert restored_sess_raw is not None, "Session lost across worker restart"
    assert restored_act_raw is not None, "Pending action lost across worker restart"

    restored_sess = json.loads(restored_sess_raw)
    restored_act = json.loads(restored_act_raw)

    # Validate OTP & consume pending action atomically
    assert restored_sess["pending_otp"] == "482910"
    assert restored_act["type"] == "NRC_TICKET_BOOKING"

    restored_sess["kyc_verified"] = True
    restored_sess["pending_otp"] = None
    await redis_worker_b.setex(f"session:{msisdn}", 1800, json.dumps(restored_sess))
    await redis_worker_b.delete(f"action:{action_id}")

    # Verify action cannot be replayed and TTL is active on session
    assert await redis_worker_b.get(f"action:{action_id}") is None
    assert await redis_worker_b.ttl(f"session:{msisdn}") > 0

    await redis_worker_b.aclose()
import re
import ipaddress
import logging
from typing import Dict, Tuple, Optional
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("naijaassist.security.mtls")

# ==============================================================================
# 1. APPROVED SOVEREIGN PARTNER CA ALLOWLIST (MTN, AIRTEL, GLO)
# ==============================================================================

# Maps verified (Common Name, Organization) pairs -> canonical carrier code
APPROVED_TELCO_CERTIFICATES: Dict[Tuple[str, str], str] = {
    ("MTN-NG-USSD-CORE", "MTN Nigeria Communications PLC"): "mtn",
    ("MTN-NG-SIP-GW", "MTN Nigeria Communications PLC"): "mtn",
    ("AIRTEL-NG-USSD-CORE", "Airtel Networks Limited"): "airtel",
    ("AIRTEL-NG-SIP-GW", "Airtel Networks Limited"): "airtel",
    ("GLO-NG-USSD-CORE", "Globacom Limited"): "glo",
    ("GLO-NG-SIP-GW", "Globacom Limited"): "glo",
}

# Internal Docker / Galaxy Backbone private proxy subnets permitted to forward mTLS headers
TRUSTED_PROXY_SUBNETS = [
    ipaddress.ip_network("127.0.0.1/32"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
]

def is_trusted_proxy(client_ip: Optional[str]) -> bool:
    if not client_ip:
        return False
    try:
        addr = ipaddress.ip_address(client_ip)
        return any(addr in net for net in TRUSTED_PROXY_SUBNETS)
    except ValueError:
        return False

def parse_x509_dn(dn_header: str) -> Dict[str, str]:
    """
    Parses RFC 2253 or OpenSSL slash-delimited Distinguished Name strings:
    e.g., "CN=MTN-NG-USSD-CORE,O=MTN Nigeria Communications PLC,L=Lagos,ST=Lagos,C=NG"
    or    "/C=NG/ST=Lagos/L=Lagos/O=MTN Nigeria Communications PLC/CN=MTN-NG-USSD-CORE"
    """
    fields: Dict[str, str] = {}
    if dn_header.startswith("/"):
        parts = [p for p in dn_header.split("/") if "=" in p]
    else:
        # Split on unescaped commas
        parts = [p.strip() for p in re.split(r"(?<!\\),", dn_header) if "=" in p]

    for part in parts:
        key, val = part.split("=", 1)
        fields[key.strip().upper()] = val.strip()
    return fields

# ==============================================================================
# 2. TELCO mTLS VERIFICATION MIDDLEWARE
# ==============================================================================

class TelcoMTLSValidationMiddleware(BaseHTTPMiddleware):
    """
    Enforces carrier client-certificate allowlisting on all /v1/telco/* endpoints
    using the X-Telco-Client-DN header injected by the NGINX mTLS edge proxy.
    """

    def __init__(self, app, protected_prefix: str = "/v1/telco/"):
        super().__init__(app)
        self.protected_prefix = protected_prefix

    async def dispatch(self, request: Request, call_next):
        if not request.url.path.startswith(self.protected_prefix):
            return await call_next(request)

        # 1. Verify the request arrived via our internal NGINX reverse proxy (anti-spoofing)
        peer_ip = request.client.host if request.client else None
        if not is_trusted_proxy(peer_ip):
            logger.warning(f"Blocked direct external access to {request.url.path} from {peer_ip}")
            return JSONResponse(
                status_code=403,
                content={"error_code": "UNTRUSTED_INGRESS", "message": "Direct access forbidden."},
            )

        # 2. Extract X-Telco-Client-DN and optional serial forwarded by NGINX
        client_dn_raw = request.headers.get("X-Telco-Client-DN", "").strip()
        cert_serial = request.headers.get("X-Telco-Cert-Serial", "UNKNOWN")

        if not client_dn_raw or client_dn_raw.upper() == "(NONE)":
            logger.warning(f"Missing X-Telco-Client-DN on {request.url.path}")
            return JSONResponse(
                status_code=401,
                content={"error_code": "MISSING_MTLS_CERT", "message": "Carrier mTLS certificate required."},
            )

        # 3. Parse DN and validate against MTN, Airtel, and Glo allowlist
        dn_fields = parse_x509_dn(client_dn_raw)
        common_name = dn_fields.get("CN", "")
        organization = dn_fields.get("O", "")

        verified_carrier = APPROVED_TELCO_CERTIFICATES.get((common_name, organization))
        if not verified_carrier:
            logger.error(
                f"Rejected unauthorized mTLS certificate: CN='{common_name}', O='{organization}', Serial='{cert_serial}'"
            )
            return JSONResponse(
                status_code=403,
                content={
                    "error_code": "UNAUTHORIZED_CARRIER_CERT",
                    "message": "Client certificate is not on the approved NCC/GBB telco allowlist.",
                },
            )

        # 4. Attach verified carrier identity to request state for downstream handlers
        request.state.verified_carrier = verified_carrier
        request.state.telco_cert_serial = cert_serial

        return await call_next(request)

# ==============================================================================
# 3. EXAMPLE FASTAPI INTEGRATION
# ==============================================================================

app = FastAPI(title="NaijaAssist Telco Gateway")
app.add_middleware(TelcoMTLSValidationMiddleware)

@app.post("/v1/telco/ussd/callback")
async def ussd_callback(request: Request):
    # Downstream routes read the cryptographically verified carrier directly from request.state
    carrier = request.state.verified_carrier
    return {
        "status": "ACCEPTED",
        "verified_carrier": carrier,
        "cert_serial": request.state.telco_cert_serial,
    }
from fastapi.testclient import TestClient
from telco_mtls_middleware import app

client = TestClient(app)

def test_allows_valid_mtn_certificate():
    res = client.post(
        "/v1/telco/ussd/callback",
        headers={
            "X-Telco-Client-DN": "CN=MTN-NG-USSD-CORE,O=MTN Nigeria Communications PLC,C=NG",
            "X-Telco-Cert-Serial": "04A9F1",
        },
    )
    assert res.status_code == 200
    assert res.json()["verified_carrier"] == "mtn"

def test_rejects_unapproved_certificate():
    res = client.post(
        "/v1/telco/ussd/callback",
        headers={"X-Telco-Client-DN": "CN=ROGUE-GW,O=Unknown Telecom Ltd,C=NG"},
    )
    assert res.status_code == 403
    assert res.json()["error_code"] == "UNAUTHORIZED_CARRIER_CERT"
import os
import re
import asyncio
import ipaddress
import logging
from contextlib import asynccontextmanager
from typing import Dict, Tuple, Optional
import asyncpg
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("naijaassist.security.mtls")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://naija_admin:sovereign_gbb_2026@postgres:5432/naijaassist_db",
)

# Default Sovereign Partner CA Allowlist (MTN, Airtel, Glo)
APPROVED_TELCO_CERTIFICATES: Dict[Tuple[str, str], str] = {
    ("MTN-NG-USSD-CORE", "MTN Nigeria Communications PLC"): "mtn",
    ("MTN-NG-SIP-GW", "MTN Nigeria Communications PLC"): "mtn",
    ("AIRTEL-NG-USSD-CORE", "Airtel Networks Limited"): "airtel",
    ("AIRTEL-NG-SIP-GW", "Airtel Networks Limited"): "airtel",
    ("GLO-NG-USSD-CORE", "Globacom Limited"): "glo",
    ("GLO-NG-SIP-GW", "Globacom Limited"): "glo",
}

TRUSTED_PROXY_SUBNETS = [
    ipaddress.ip_network("127.0.0.1/32"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
]

def is_trusted_proxy(client_ip: Optional[str]) -> bool:
    if not client_ip:
        return False
    try:
        addr = ipaddress.ip_address(client_ip)
        return any(addr in net for net in TRUSTED_PROXY_SUBNETS)
    except ValueError:
        return False

def parse_x509_dn(dn_header: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    if dn_header.startswith("/"):
        parts = [p for p in dn_header.split("/") if "=" in p]
    else:
        parts = [p.strip() for p in re.split(r"(?<!\\),", dn_header) if "=" in p]

    for part in parts:
        key, val = part.split("=", 1)
        fields[key.strip().upper()] = val.strip()
    return fields

async def write_mtls_audit_log(
    pool: Optional[asyncpg.Pool],
    carrier: Optional[str],
    client_dn: str,
    cert_serial: str,
    peer_ip: str,
    path: str,
    status_code: int,
    rejection_reason: Optional[str] = None,
) -> None:
    """Asynchronously persists mTLS verification outcomes to PostgreSQL."""
    if pool is None:
        return
    try:
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO telco_mtls_audit_log
                (verified_carrier, client_dn, cert_serial, peer_ip, request_path, http_status, rejection_reason)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                carrier,
                client_dn[:500] if client_dn else None,
                cert_serial[:64],
                peer_ip,
                path[:200],
                status_code,
                rejection_reason,
            )
    except Exception as exc:
        logger.error(f"Failed to persist mTLS audit log to PostgreSQL: {exc}")

# ==============================================================================
# DATABASE-BACKED TELCO mTLS MIDDLEWARE
# ==============================================================================

class TelcoMTLSValidationMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, protected_prefix: str = "/v1/telco/"):
        super().__init__(app)
        self.protected_prefix = protected_prefix

    async def dispatch(self, request: Request, call_next):
        if not request.url.path.startswith(self.protected_prefix):
            return await call_next(request)

        pool: Optional[asyncpg.Pool] = getattr(request.app.state, "pg_pool", None)
        peer_ip = request.client.host if request.client else "0.0.0.0"
        client_dn_raw = request.headers.get("X-Telco-Client-DN", "").strip()
        cert_serial = request.headers.get("X-Telco-Cert-Serial", "UNKNOWN").strip()

        # 1. Verify internal NGINX reverse proxy origin
        if not is_trusted_proxy(peer_ip):
            asyncio.create_task(
                write_mtls_audit_log(
                    pool, None, client_dn_raw, cert_serial, peer_ip,
                    request.url.path, 403, "UNTRUSTED_INGRESS"
                )
            )
            return JSONResponse(
                status_code=403,
                content={"error_code": "UNTRUSTED_INGRESS", "message": "Direct access forbidden."},
            )

        # 2. Check presence of X-Telco-Client-DN header
        if not client_dn_raw or client_dn_raw.upper() == "(NONE)":
            asyncio.create_task(
                write_mtls_audit_log(
                    pool, None, client_dn_raw, cert_serial, peer_ip,
                    request.url.path, 401, "MISSING_MTLS_CERT"
                )
            )
            return JSONResponse(
                status_code=401,
                content={"error_code": "MISSING_MTLS_CERT", "message": "Carrier mTLS certificate required."},
            )

        # 3. Validate Common Name (CN) & Organization (O) against allowlist
        dn_fields = parse_x509_dn(client_dn_raw)
        verified_carrier = APPROVED_TELCO_CERTIFICATES.get(
            (dn_fields.get("CN", ""), dn_fields.get("O", ""))
        )

        if not verified_carrier:
            asyncio.create_task(
                write_mtls_audit_log(
                    pool, None, client_dn_raw, cert_serial, peer_ip,
                    request.url.path, 403, "UNAUTHORIZED_CARRIER_CERT"
                )
            )
            return JSONResponse(
                status_code=403,
                content={
                    "error_code": "UNAUTHORIZED_CARRIER_CERT",
                    "message": "Client certificate is not on the approved NCC/GBB telco allowlist.",
                },
            )

        # 4. Attach verified carrier identity & log successful handshake asynchronously
        request.state.verified_carrier = verified_carrier
        request.state.telco_cert_serial = cert_serial

        response = await call_next(request)
        asyncio.create_task(
            write_mtls_audit_log(
                pool, verified_carrier, client_dn_raw, cert_serial, peer_ip,
                request.url.path, response.status_code, None
            )
        )
        return response

# ==============================================================================
# FASTAPI LIFESPAN & AUDIT QUERY ENDPOINT
# ==============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pg_pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)
    yield
    await app.state.pg_pool.close()

app = FastAPI(title="NaijaAssist Telco Gateway (DB-Audited)", lifespan=lifespan)
app.add_middleware(TelcoMTLSValidationMiddleware)

@app.post("/v1/telco/ussd/callback")
async def ussd_callback(request: Request):
    return {
        "status": "ACCEPTED",
        "verified_carrier": request.state.verified_carrier,
        "cert_serial": request.state.telco_cert_serial,
    }

@app.get("/v1/admin/mtls-audit")
async def get_recent_mtls_logs(limit: int = 20):
    """Allows NITDA / NCC security auditors to inspect recent carrier mTLS handshakes."""
    async with app.state.pg_pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT log_id, verified_carrier, cert_serial, peer_ip, request_path,
                   http_status, rejection_reason, created_at
            FROM telco_mtls_audit_log
            ORDER BY created_at DESC
            LIMIT $1
            """,
            limit,
        )
    return [dict(r) for r in rows]
