import os
import uuid
import random
from datetime import datetime
import httpx
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="NaijaAssist — Sovereign AI Control Center",
    page_icon="🇳🇬",
    layout="wide",
)

GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8000")

# ==============================================================================
# 1. SESSION STATE & DEMO DATA INITIALIZATION
# ==============================================================================

if "chat_history" not in st.session_state:
    st.session_state.chat_history = [
        {
            "role": "assistant",
            "agent": "Router Agent",
            "content": (
                "Welcome to **NaijaAssist** (Powered by FGN, NITDA & Telco Partners). "
                "How can I assist you today in English, Pidgin, Hausa, Yoruba, or Igbo?\n\n"
                "• *\"Abeg check if I qualify for federal agricultural grant\"*\n"
                "• *\"Book NRC train ticket from Lagos to Ibadan\"*\n"
                "• *\"Check FMBN 6% mortgage eligibility\"*\n"
                "• *\"Download my NPC birth attestation\"*"
            ),
        }
    ]

if "pending_action" not in st.session_state:
    st.session_state.pending_action = None

if "kyc_stage" not in st.session_state:
    st.session_state.kyc_stage = "IDLE"  # IDLE | AWAITING_NIN | AWAITING_OTP | VERIFIED

if "generated_otp" not in st.session_state:
    st.session_state.generated_otp = None

if "verified_citizen" not in st.session_state:
    st.session_state.verified_citizen = None

if "ussd_screen" not in st.session_state:
    st.session_state.ussd_screen = (
        "Welcome to NaijaAssist (*700#)\n"
        "1. Check Welfare Grants\n"
        "2. Book NRC Train\n"
        "3. Verify NIN Status\n"
        "4. AI Voice Callback"
    )

if "ussd_path" not in st.session_state:
    st.session_state.ussd_path = ""

if "audit_logs" not in st.session_state:
    st.session_state.audit_logs = [
        {
            "Time (WAT)": "10:15:02",
            "Channel": "WhatsApp",
            "Telco": "MTN",
            "Agent": "Welfare Agent",
            "Action": "FGN-AGRI-2026 Grant",
            "Status": "CONFIRMED",
            "Reference": "FGN-8A91C2",
        },
        {
            "Time (WAT)": "10:22:41",
            "Channel": "USSD (*700#)",
            "Telco": "Airtel",
            "Agent": "Transit Agent",
            "Action": "NRC Lagos -> Ibadan",
            "Status": "CONFIRMED",
            "Reference": "NRC-44B90E",
        },
    ]

DEMO_CITIZENS = {
    "12345678901": {
        "name": "Amina Yusuf",
        "state": "Kano",
        "occupation": "Smallholder Farmer",
        "income": "₦45,000/mo",
        "welfare_match": "94% — FMARD Input Voucher (₦150,000) + NSIP Cash Transfer (₦25,000/mo)",
        "housing_match": "68% — Social Housing Tier (FHA Karsana / Kano Cooperative)",
    },
    "98765432109": {
        "name": "Chinedu Okafor",
        "state": "Lagos",
        "occupation": "Artisan / Tailor",
        "income": "₦320,000/mo",
        "welfare_match": "91% — BOI / SMEDAN Artisan Equipment Grant (₦100,000)",
        "housing_match": "92% — FMBN 6% NHF Mortgage (FHA Renewed Hope Estate, ₦84,050/mo)",
    },
}

# ==============================================================================
# 2. SIDEBAR: SOVEREIGN OPERATOR & BACKEND CONNECTION
# ==============================================================================

with st.sidebar:
    st.title("🇳🇬 NaijaAssist")
    st.caption("Sovereign AI, ML & Predictive Analytics Platform")

    selected_provider = st.selectbox(
        "Select Service Operator",
        [
            "1. MTN Nigeria (Voice, SMS & *700#)",
            "2. Airtel Nigeria (Voice, SMS & *700#)",
            "3. Globacom / Glo (Voice, SMS & *700#)",
            "4. WhatsApp Cloud API (No App Needed)",
            "5. ICT, Construction & Real Estate Hub",
        ],
    )

    selected_lang = st.selectbox(
        "Preferred Language (N-ATLAS)",
        ["Nigerian English (en-NG)", "Nigerian Pidgin (pcm)", "Hausa (ha)", "Yoruba (yo)", "Igbo (ig)"],
    )

    user_msisdn = st.text_input("Citizen Phone (MSISDN)", value="+2348030000000")

    st.divider()
    backend_online = False
    try:
        r = httpx.get(f"{GATEWAY_URL}/health", timeout=1.0)
        if r.status_code == 200:
            backend_online = True
    except Exception:
        backend_online = False

    if backend_online:
        st.success(f"Gateway Connected: {GATEWAY_URL}")
    else:
        st.info("Running in Standalone Interactive Simulator Mode")

    if st.button("Reset Session & KYC"):
        st.session_state.pending_action = None
        st.session_state.kyc_stage = "IDLE"
        st.session_state.generated_otp = None
        st.session_state.verified_citizen = None
        st.session_state.ussd_path = ""
        st.rerun()

# ==============================================================================
# 3. MAIN TABS: OMNICHANNEL EXPERIENCE
# ==============================================================================

tab_whatsapp, tab_ussd, tab_voice, tab_tv, tab_audit = st.tabs([
    "💬 WhatsApp & AI Agents",
    "📱 Feature Phone (*700# USSD)",
    "📞 AI Voice Concierge",
    "📺 Broadcast TV / DTT Hub",
    "🛡️ Sovereign Audit Ledger",
])

# ------------------------------------------------------------------------------
# TAB 1: WHATSAPP & 7 SPECIALIZED AGENTS + HITL APPROVAL
# ------------------------------------------------------------------------------
with tab_whatsapp:
    st.subheader("WhatsApp & Conversational AI Agents (Zero-App Interface)")

    col_chat, col_hitl = st.columns([2, 1])

    with col_chat:
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                if msg.get("agent"):
                    st.caption(f"**{msg['agent']}** • {selected_provider.split(' ')[1]}")
                st.markdown(msg["content"])

        prompt = st.chat_input("Message NaijaAssist (e.g., 'Book train to Ibadan' or 'Check welfare grants')...")
        if prompt:
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            low = prompt.lower()

            if any(w in low for w in ["train", "nrc", "ibadan", "kaduna", "ticket"]):
                agent = "Transit & Bookings Agent (NRC)"
                act = {
                    "id": f"act_nrc_{uuid.uuid4().hex[:5]}",
                    "type": "NRC E-Ticket Booking",
                    "summary": "Mobolaji Johnson (Lagos) -> Obafemi Awolowo (Ibadan) | Standard Class | ₦3,600",
                }
                reply = (
                    f"I found an available NRC train seat:\n"
                    f"- **Route:** Lagos -> Ibadan (Tomorrow, 08:00 AM)\n"
                    f"- **Fare:** ₦3,600 (Standard Class)\n\n"
                    f"Please authorize this booking in the **Identity & Approval Panel** on the right."
                )
            elif any(w in low for w in ["house", "mortgage", "fmbn", "land", "estate"]):
                agent = "Real Estate & Housing Agent"
                act = {
                    "id": f"act_hou_{uuid.uuid4().hex[:5]}",
                    "type": "FMBN 6% Mortgage Pre-Qualification",
                    "summary": "FHA Renewed Hope Estate (AGIS Verified C-of-O) | 6% Single-Digit NHF Rate",
                }
                reply = (
                    "I can run our predictive affordability check against verified FHA/FMBN housing schemes. "
                    "Please complete your **NIMC NIN + OTP verification** on the right to view your score."
                )
            elif any(w in low for w in ["certificate", "birth", "nin", "npc"]):
                agent = "Civic & Certificates Agent"
                act = {
                    "id": f"act_civ_{uuid.uuid4().hex[:5]}",
                    "type": "NPC Digitally Signed Birth Attestation",
                    "summary": "Official Cryptographically Signed PDF Certificate (NPC_Birth_Certificate.pdf)",
                }
                reply = (
                    "Ready to retrieve your digitally signed **NPC Birth Attestation PDF**. "
                    "Verify your NIN and 6-digit telco OTP on the right to release the document."
                )
            else:
                agent = "Welfare & Social Investment Agent"
                act = {
                    "id": f"act_wel_{uuid.uuid4().hex[:5]}",
                    "type": "Predictive Welfare & Grant Eligibility Scan",
                    "summary": "National Social Register (NSIP) & FMARD Input Subsidy Matching",
                }
                reply = (
                    "I will scan Federal and State social investment programs using our predictive eligibility model. "
                    "Please verify your **11-digit NIN** in the approval panel to continue."
                )

            st.session_state.pending_action = act
            st.session_state.kyc_stage = "AWAITING_NIN"
            st.session_state.chat_history.append({"role": "assistant", "agent": agent, "content": reply})
            st.rerun()

    with col_hitl:
        st.markdown("### 🔐 Identity & HITL Approval")
        if not st.session_state.pending_action:
            st.info("No pending action. Ask an agent to book a ticket, check grants, or pull a certificate.")
        else:
            act = st.session_state.pending_action
            st.warning(f"**Pending Action ({act['id']})**\n\n{act['type']}\n\n*{act['summary']}*")

            if st.session_state.kyc_stage == "AWAITING_NIN":
                nin_input = st.text_input("Enter 11-Digit NIN (Demo: 12345678901 or 98765432109)", max_chars=11)
                if st.button("Verify NIN & Send Telco OTP", type="primary"):
                    citizen = DEMO_CITIZENS.get(nin_input)
import os
import uuid
import random
from datetime import datetime
import httpx
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="NaijaAssist — Sovereign AI Control Center",
    page_icon="🇳🇬",
    layout="wide",
)

GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8000")

# ==============================================================================
# 1. SESSION STATE & DEMO DATA INITIALIZATION
# ==============================================================================

if "chat_history" not in st.session_state:
    st.session_state.chat_history = [
        {
            "role": "assistant",
            "agent": "Router Agent",
            "content": (
                "Welcome to **NaijaAssist** (Powered by FGN, NITDA & Telco Partners). "
                "How can I assist you today in English, Pidgin, Hausa, Yoruba, or Igbo?\n\n"
                "• *\"Abeg check if I qualify for federal agricultural grant\"*\n"
                "• *\"Book NRC train ticket from Lagos to Ibadan\"*\n"
                "• *\"Check FMBN 6% mortgage eligibility\"*\n"
                "• *\"Download my NPC birth attestation\"*"
            ),
        }
    ]

if "pending_action" not in st.session_state:
    st.session_state.pending_action = None

if "kyc_stage" not in st.session_state:
    st.session_state.kyc_stage = "IDLE"

if "generated_otp" not in st.session_state:
    st.session_state.generated_otp = None

if "verified_citizen" not in st.session_state:
    st.session_state.verified_citizen = None

if "ussd_screen" not in st.session_state:
    st.session_state.ussd_screen = (
        "Welcome to NaijaAssist (*700#)\n"
        "1. Check Welfare Grants\n"
        "2. Book NRC Train\n"
        "3. Verify NIN Status\n"
        "4. AI Voice Callback"
    )

if "ussd_path" not in st.session_state:
    st.session_state.ussd_path = ""

if "audit_logs" not in st.session_state:
    st.session_state.audit_logs = [
        {
            "Time (WAT)": "10:15:02",
            "Channel": "WhatsApp",
            "Telco": "MTN",
            "Agent": "Welfare Agent",
            "Action": "FGN-AGRI-2026 Grant",
            "Status": "CONFIRMED",
            "Reference": "FGN-8A91C2",
        },
        {
            "Time (WAT)": "10:22:41",
            "Channel": "USSD (*700#)",
            "Telco": "Airtel",
            "Agent": "Transit Agent",
            "Action": "NRC Lagos -> Ibadan",
            "Status": "CONFIRMED",
            "Reference": "NRC-44B90E",
        },
    ]

DEMO_CITIZENS = {
    "12345678901": {
        "name": "Amina Yusuf",
        "state": "Kano",
        "occupation": "Smallholder Farmer",
        "income": "₦45,000/mo",
        "welfare_match": "94% — FMARD Input Voucher (₦150,000) + NSIP Cash Transfer (₦25,000/mo)",
        "housing_match": "68% — Social Housing Tier (FHA Karsana / Kano Cooperative)",
    },
    "98765432109": {
        "name": "Chinedu Okafor",
        "state": "Lagos",
        "occupation": "Artisan / Tailor",
        "income": "₦320,000/mo",
        "welfare_match": "91% — BOI / SMEDAN Artisan Equipment Grant (₦100,000)",
        "housing_match": "92% — FMBN 6% NHF Mortgage (FHA Renewed Hope Estate, ₦84,050/mo)",
    },
}

# ==============================================================================
# 2. SIDEBAR: SOVEREIGN OPERATOR & BACKEND CONNECTION
# ==============================================================================

with st.sidebar:
    st.title("🇳🇬 NaijaAssist")
    st.caption("Sovereign AI, ML & Predictive Analytics Platform")

    selected_provider = st.selectbox(
        "Select Service Operator",
        [
            "1. MTN Nigeria (Voice, SMS & *700#)",
            "2. Airtel Nigeria (Voice, SMS & *700#)",
            "3. Globacom / Glo (Voice, SMS & *700#)",
            "4. WhatsApp Cloud API (No App Needed)",
            "5. ICT, Construction & Real Estate Hub",
        ],
    )
    provider_short = selected_provider.split(" ")[1]

    selected_lang = st.selectbox(
        "Preferred Language (N-ATLAS)",
        ["Nigerian English (en-NG)", "Nigerian Pidgin (pcm)", "Hausa (ha)", "Yoruba (yo)", "Igbo (ig)"],
    )

    user_msisdn = st.text_input("Citizen Phone (MSISDN)", value="+2348030000000")

    st.divider()
    backend_online = False
    try:
        r = httpx.get(f"{GATEWAY_URL}/health", timeout=1.0)
        if r.status_code == 200:
            backend_online = True
    except Exception:
        backend_online = False

    if backend_online:
        st.success(f"Gateway Connected: {GATEWAY_URL}")
    else:
        st.info("Running in Standalone Interactive Simulator Mode")

    if st.button("Reset Session & KYC"):
        st.session_state.pending_action = None
        st.session_state.kyc_stage = "IDLE"
        st.session_state.generated_otp = None
        st.session_state.verified_citizen = None
        st.session_state.ussd_path = ""
        st.rerun()

# ==============================================================================
# 3. MAIN TABS: OMNICHANNEL EXPERIENCE
# ==============================================================================

tab_whatsapp, tab_ussd, tab_voice, tab_tv, tab_audit = st.tabs([
    "💬 WhatsApp & AI Agents",
    "📱 Feature Phone (*700# USSD)",
    "📞 AI Voice Concierge",
    "📺 Broadcast TV / DTT Hub",
    "🛡️ Sovereign Audit Ledger",
])

# ------------------------------------------------------------------------------
# TAB 1: WHATSAPP & 7 SPECIALIZED AGENTS + HITL APPROVAL
# ------------------------------------------------------------------------------
with tab_whatsapp:
    st.subheader("WhatsApp & Conversational AI Agents (Zero-App Interface)")
    col_chat, col_hitl = st.columns([2, 1])

    with col_chat:
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                if msg.get("agent"):
                    st.caption(f"**{msg['agent']}** • {provider_short}")
                st.markdown(msg["content"])

        prompt = st.chat_input("Message NaijaAssist (e.g., 'Book train to Ibadan' or 'Check welfare grants')...")
        if prompt:
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            low = prompt.lower()

            if any(w in low for w in ["train", "nrc", "ibadan", "kaduna", "ticket"]):
                agent = "Transit & Bookings Agent (NRC)"
                act = {
                    "id": f"act_nrc_{uuid.uuid4().hex[:5]}",
                    "type": "NRC E-Ticket Booking",
                    "summary": "Mobolaji Johnson (Lagos) -> Obafemi Awolowo (Ibadan) | Standard Class | ₦3,600",
                }
                reply = (
                    "I found an available NRC train seat:\n"
                    "- **Route:** Lagos -> Ibadan (Tomorrow, 08:00 AM)\n"
                    "- **Fare:** ₦3,600 (Standard Class)\n\n"
                    "Please authorize this booking in the **Identity & Approval Panel** on the right."
                )
            elif any(w in low for w in ["house", "mortgage", "fmbn", "land", "estate"]):
                agent = "Real Estate & Housing Agent"
                act = {
                    "id": f"act_hou_{uuid.uuid4().hex[:5]}",
                    "type": "FMBN 6% Mortgage Pre-Qualification",
                    "summary": "FHA Renewed Hope Estate (AGIS Verified C-of-O) | 6% Single-Digit NHF Rate",
                }
                reply = (
                    "I can run our predictive affordability check against verified FHA/FMBN housing schemes. "
                    "Please complete your **NIMC NIN + OTP verification** on the right to view your score."
                )
            elif any(w in low for w in ["certificate", "birth", "nin", "npc"]):
                agent = "Civic & Certificates Agent"
                act = {
                    "id": f"act_civ_{uuid.uuid4().hex[:5]}",
                    "type": "NPC Digitally Signed Birth Attestation",
                    "summary": "Official Cryptographically Signed PDF Certificate (NPC_Birth_Certificate.pdf)",
                }
                reply = (
                    "Ready to retrieve your digitally signed **NPC Birth Attestation PDF**. "
                    "Verify your NIN and 6-digit telco OTP on the right to release the document."
                )
            else:
                agent = "Welfare & Social Investment Agent"
                act = {
                    "id": f"act_wel_{uuid.uuid4().hex[:5]}",
                    "type": "Predictive Welfare & Grant Eligibility Scan",
                    "summary": "National Social Register (NSIP) & FMARD Input Subsidy Matching",
                }
                reply = (
                    "I will scan Federal and State social investment programs using our predictive eligibility model. "
                    "Please verify your **11-digit NIN** in the approval panel to continue."
                )

            st.session_state.pending_action = act
            st.session_state.kyc_stage = "AWAITING_NIN"
            st.session_state.chat_history.append({"role": "assistant", "agent": agent, "content": reply})
            st.rerun()

    with col_hitl:
        st.markdown("### 🔐 Identity & HITL Approval")
        if not st.session_state.pending_action:
            st.info("No pending action. Ask an agent to book a ticket, check grants, or pull a certificate.")
        else:
            act = st.session_state.pending_action
            st.warning(f"**Pending Action ({act['id']})**\n\n{act['type']}\n\n*{act['summary']}*")

            if st.session_state.kyc_stage == "AWAITING_NIN":
                nin_input = st.text_input("Enter 11-Digit NIN (Demo: 12345678901 or 98765432109)", max_chars=11)
                if st.button("Verify NIN & Send Telco OTP", type="primary"):
                    citizen = DEMO_CITIZENS.get(nin_input)
                    if not citizen:
