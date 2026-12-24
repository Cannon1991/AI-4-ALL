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
