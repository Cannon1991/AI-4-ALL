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
