import os
import hmac
import hashlib
import uuid
import random
import logging
from typing import Dict, Any, Optional, List
import httpx
from fastapi import FastAPI, Request, Response, HTTPException, Header, Query
from fastapi.responses import PlainTextResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("naijaassist.whatsapp")

app = FastAPI(
    title="NaijaAssist WhatsApp Cloud API & Router Agent",
    version="1.0.0",
)

# ==============================================================================
# 1. CONFIGURATION & SOVEREIGN STATE STORE (Use Redis + PostgreSQL in Prod)
# ==============================================================================

WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "naijaassist_verify_2026")
WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET", "")
WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "sandbox_token")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "100000000000001")
GRAPH_API_URL = f"https://facebook.com{WHATSAPP_PHONE_NUMBER_ID}/messages"

# Session state keyed by user MSISDN (e.g., "2348030000000")
USER_SESSIONS: Dict[str, Dict[str, Any]] = {}
PENDING_ACTIONS: Dict[str, Dict[str, Any]] = {}

# Simulated NIMC Citizen Registry
MOCK_NIMC_DB = {
    "12345678901": {
        "full_name": "Amina Yusuf",
        "state": "Kano",
        "occupation": "Smallholder Farmer",
        "monthly_income": 45000,
        "household_size": 5,
    },
    "98765432109": {
        "full_name": "Chinedu Okafor",
        "state": "Lagos",
        "occupation": "Artisan / Tailor",
        "monthly_income": 85000,
        "household_size": 3,
    },
}

# ==============================================================================
# 2. OUTBOUND WHATSAPP CLOUD API CLIENT
# ==============================================================================

class WhatsAppClient:
    """Async client for dispatching text, interactive buttons, and signed PDFs via Meta Graph API."""

    @staticmethod
    async def send_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
        if WHATSAPP_ACCESS_TOKEN == "sandbox_token":
            logger.info(f"[SANDBOX WHATSAPP OUTBOUND] -> {payload}")
            return {"status": "sandbox_logged", "payload": payload}

        headers = {
            "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(GRAPH_API_URL, json=payload, headers=headers)
            if resp.status_code >= 400:
                logger.error(f"Meta Graph API Error {resp.status_code}: {resp.text}")
            return resp.json()

    @classmethod
    async def send_text(cls, to_msisdn: str, body: str) -> Dict[str, Any]:
        return await cls.send_payload({
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to_msisdn,
            "type": "text",
            "text": {"preview_url": False, "body": body},
        })

    @classmethod
    async def send_buttons(
        cls,
        to_msisdn: str,
        header_text: str,
        body_text: str,
        buttons: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Sends up to 3 quick-reply buttons for zero-typing HITL approvals."""
        formatted_buttons = [
            {"type": "reply", "reply": {"id": b["id"], "title": b["title"][:20]}}
            for b in buttons[:3]
        ]
        return await cls.send_payload({
            "messaging_product": "whatsapp",
            "to": to_msisdn,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "header": {"type": "text", "text": header_text[:60]},
                "body": {"text": body_text[:1024]},
                "action": {"buttons": formatted_buttons},
            },
        })

    @classmethod
    async def send_document(
        cls,
        to_msisdn: str,
        doc_url: str,
        filename: str,
        caption: str,
    ) -> Dict[str, Any]:
        """Delivers cryptographically signed NIMC/NPC certificates or NRC e-tickets."""
        return await cls.send_payload({
            "messaging_product": "whatsapp",
            "to": to_msisdn,
            "type": "document",
            "document": {
                "link": doc_url,
                "filename": filename,
                "caption": caption,
            },
        })

# ==============================================================================
# 3. MULTIMODAL TRANSCRIPTION & ROUTER AGENT LOGIC
# ==============================================================================

async def transcribe_whatsapp_voice_note(media_id: str) -> str:
    """
    Placeholder for N-ATLAS / Whisper ASR pipeline hosted on Galaxy Backbone.
    Fetches OGG/Opus audio from Meta Media API and transcribes Pidgin/Hausa/Yoruba/Igbo.
    """
    logger.info(f"Transcribing WhatsApp voice note media_id={media_id} via N-ATLAS ASR...")
    return "Abeg help me check if I qualify for federal grant or book train go Ibadan"

def get_session(msisdn: str) -> Dict[str, Any]:
    if msisdn not in USER_SESSIONS:
        USER_SESSIONS[msisdn] = {
            "session_id": f"sess_{uuid.uuid4().hex[:8]}",
            "msisdn": msisdn,
            "stage": "IDLE",  # IDLE | AWAITING_NIN | AWAITING_OTP
            "kyc_verified": False,
            "nin": None,
            "expected_otp": None,
            "pending_action_id": None,
        }
    return USER_SESSIONS[msisdn]

def classify_intent(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["train", "nrc", "ibadan", "kaduna", "ticket", "rail"]):
        return "TRANSIT_AGENT"
    if any(k in t for k in ["welfare", "grant", "subsidy", "benefit", "palliative", "support"]):
        return "WELFARE_AGENT"
    if any(k in t for k in ["certificate", "birth", "nin", "slip", "npc", "attestation"]):
        return "CIVIC_AGENT"
    if any(k in t for k in ["house", "mortgage", "fmbn", "land", "rent"]):
        return "REAL_ESTATE_AGENT"
    return "MAIN_MENU"

async def route_and_respond(msisdn: str, user_text: str, action_reply_id: Optional[str] = None) -> Dict[str, Any]:
    """Core state machine orchestrating the 7 specialized agents and HITL security checks."""
    session = get_session(msisdn)
    clean_text = user_text.strip()

    # ------------------------------------------------------------------
    # STEP A: Handle Interactive Button Clicks (Approve / Cancel / Menu)
    # ------------------------------------------------------------------
    if action_reply_id:
        if action_reply_id.startswith("cancel_"):
            act_id = action_reply_id.replace("cancel_", "")
            PENDING_ACTIONS.pop(act_id, None)
            session["stage"] = "IDLE"
            return await WhatsAppClient.send_text(
                msisdn, "Action cancelled. Reply *Menu* anytime to explore NaijaAssist services."
            )

        if action_reply_id.startswith("approve_"):
            act_id = action_reply_id.replace("approve_", "")
            session["pending_action_id"] = act_id
            if not session["kyc_verified"]:
                session["stage"] = "AWAITING_NIN"
                return await WhatsAppClient.send_text(
                    msisdn,
                    "To protect your identity, please reply with your *11-digit NIN* (e.g., 12345678901).",
                )
            return await execute_approved_action(msisdn, session, act_id)

        # Map menu button replies to text intents
        menu_map = {
            "menu_welfare": "check welfare grant",
            "menu_transit": "book nrc train ticket",
            "menu_civic": "get birth certificate",
        }
        if action_reply_id in menu_map:
            clean_text = menu_map[action_reply_id]

    # ------------------------------------------------------------------
    # STEP B: Handle Multi-Turn KYC Handshake (NIN -> 6-Digit Telco OTP)
    # ------------------------------------------------------------------
    if session["stage"] == "AWAITING_NIN":
        if not (clean_text.isdigit() and len(clean_text) == 11):
            return await WhatsAppClient.send_text(
                msisdn, "Invalid format. Please enter a valid *11-digit NIN* (numbers only)."
            )
        citizen = MOCK_NIMC_DB.get(clean_text)
        if not citizen:
            return await WhatsAppClient.send_text(
                msisdn, "NIN not found in NIMC registry. Please check the digits and try again (Demo: 12345678901)."
            )
        otp = str(random.randint(100000, 999999))
        session["nin"] = clean_text
        session["expected_otp"] = otp
        session["stage"] = "AWAITING_OTP"
        return await WhatsAppClient.send_text(
            msisdn,
            f"NIMC record matched for *{citizen['full_name']}*.\n"
            f"We sent a 6-digit OTP via SMS to your registered number.\n"
            f"Please reply with the 6-digit code to authorize this action.\n\n_(Sandbox OTP: {otp})_",
        )

    if session["stage"] == "AWAITING_OTP":
        if clean_text != session["expected_otp"]:
            return await WhatsAppClient.send_text(
                msisdn, "Incorrect OTP. Please enter the 6-digit code sent to your phone."
            )
        session["kyc_verified"] = True
        session["expected_otp"] = None
        session["stage"] = "IDLE"
        act_id = session.get("pending_action_id")
        if act_id:
            return await execute_approved_action(msisdn, session, act_id)

    # ------------------------------------------------------------------
    # STEP C: Intent Classification & Domain Agent Dispatch
    # ------------------------------------------------------------------
    intent = classify_intent(clean_text)

    if intent == "TRANSIT_AGENT":
