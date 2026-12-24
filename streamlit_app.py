import os
import uuid
import random
from datetime import datetime
import httpx
import pandas as pd
import streamlit as st

st.set_page_config(page_title="NaijaAssist — Sovereign AI", page_icon="🇳🇬", layout="wide")
GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8000")

# Initialize State
defaults = {
    "chat": [{"role": "assistant", "agent": "Router Agent", "text": "Welcome to **NaijaAssist**! Ask to **book an NRC train**, **check welfare grants**, **check FMBN mortgage**, or **pull your NPC birth certificate**."}],
    "pending": None,
    "stage": "IDLE",
    "otp": None,
    "citizen": None,
    "ussd": "Welcome to NaijaAssist (*700#)\n1. Check Welfare Grants\n2. Book NRC Train\n3. Verify NIN\n4. AI Voice Callback",
    "ussd_path": "",
    "logs": [{"Time": "10:15:02", "Channel": "WhatsApp", "Telco": "MTN", "Action": "FGN-AGRI-2026 Grant", "Status": "CONFIRMED", "Ref": "FGN-8A91C2"}],
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

CITIZENS = {
    "12345678901": {"name": "Amina Yusuf", "state": "Kano", "welfare": "94% — FMARD Input Voucher (₦150,000) + NSIP Cash Transfer (₦25,000/mo)"},
    "98765432109": {"name": "Chinedu Okafor", "state": "Lagos", "welfare": "91% — BOI Artisan Grant (₦100,000) + FMBN 6% NHF Mortgage Pre-Approved"},
}

with st.sidebar:
    st.title("🇳🇬 NaijaAssist")
    st.caption("Sovereign AI, ML & Predictive Analytics")
    op = st.selectbox("Service Operator", ["MTN Nigeria", "Airtel Nigeria", "Globacom (Glo)", "WhatsApp (No App)", "ICT & Real Estate Hub"])
    lang = st.selectbox("Language (N-ATLAS)", ["Nigerian English", "Nigerian Pidgin", "Hausa", "Yoruba", "Igbo"])
    msisdn = st.text_input("Citizen Phone", value="+2348030000000")
    try:
        online = httpx.get(f"{GATEWAY_URL}/health", timeout=0.8).status_code == 200
    except Exception:
        online = False
    st.success("Gateway Online") if online else st.info("Standalone Simulator Mode")
    if st.button("Reset Session"):
        for k in ["pending", "otp", "citizen"]:
            st.session_state[k] = None
        st.session_state.stage = "IDLE"
        st.session_state.ussd_path = ""
        st.rerun()

t_wa, t_ussd, t_voice, t_tv, t_audit = st.tabs(["💬 WhatsApp Agents", "📱 *700# USSD", "📞 Voice Concierge", "📺 Broadcast TV", "🛡️ Audit Ledger"])

with t_wa:
    c_chat, c_kyc = st.columns([2, 1])
    with c_chat:
        for m in st.session_state.chat:
            with st.chat_message(m["role"]):
                if m.get("agent"):
                    st.caption(f"**{m['agent']}** • {op}")
                st.markdown(m["text"])
        prompt = st.chat_input("Type in English, Pidgin, Hausa, Yoruba, or Igbo...")
        if prompt:
            st.session_state.chat.append({"role": "user", "text": prompt})
            low = prompt.lower()
            if "train" in low or "ibadan" in low:
                ag, tp, sm = "Transit Agent (NRC)", "NRC Train Ticket", "Lagos -> Ibadan | Standard | ₦3,600"
            elif "house" in low or "mortgage" in low or "fmbn" in low:
                ag, tp, sm = "Real Estate Agent", "FMBN 6% Mortgage Check", "FHA Renewed Hope Estate (Verified C-of-O)"
            elif "cert" in low or "birth" in low:
                ag, tp, sm = "Civic Agent", "NPC Birth Certificate", "Digitally Signed PDF Attestation"
            else:
                ag, tp, sm = "Welfare Agent", "Predictive Welfare Scan", "NSIP & FMARD Subsidy Eligibility"
            st.session_state.pending = {"id": f"act_{uuid.uuid4().hex[:5]}", "type": tp, "summary": sm}
            st.session_state.stage = "AWAITING_NIN"
            st.session_state.chat.append({"role": "assistant", "agent": ag, "text": f"Ready for **{tp}** ({sm}). Complete **NIN + OTP** on the right."})
            st.rerun()

    with c_kyc:
        st.subheader("🔐 HITL Approval")
        act = st.session_state.pending
        if not act:
            st.info("No pending action.")
        else:
            st.warning(f"**{act['type']}** (`{act['id']}`)\n\n{act['summary']}")
            if st.session_state.stage == "AWAITING_NIN":
                nin = st.text_input("11-Digit NIN (12345678901 or 98765432109)", max_chars=11)
                if st.button("Send Telco OTP", type="primary"):
                    if nin in CITIZENS:
                        st.session_state.citizen = CITIZENS[nin]
                        st.session_state.otp = str(random.randint(100000, 999999))
                        st.session_state.stage = "AWAITING_OTP"
                        st.rerun()
                    else:
                        st.error("Use demo NIN 12345678901 or 98765432109.")
            elif st.session_state.stage == "AWAITING_OTP":
                cit = st.session_state.citizen
                st.success(f"Matched: **{cit['name']}** ({cit['state']})")
                st.caption(f"Demo SMS OTP: **`{st.session_state.otp}`**")
                code = st.text_input("6-Digit OTP", max_chars=6)
                b1, b2 = st.columns(2)
                if b1.button("Approve", type="primary"):
                    if code == st.session_state.otp:
                        ref = f"FGN-{uuid.uuid4().hex[:6].upper()}"
                        st.session_state.logs.insert(0, {"Time": datetime.now().strftime("%H:%M:%S"), "Channel": "WhatsApp", "Telco": op, "Action": act["type"], "Status": "CONFIRMED", "Ref": ref})
                        res_txt = cit["welfare"] if "Welfare" in act["type"] else act["summary"]
                        st.session_state.chat.append({"role": "assistant", "agent": "Execution Engine", "text": f"✅ **Confirmed (`{ref}`)** for {cit['name']}: {res_txt}"})
                        st.session_state.pending, st.session_state.stage = None, "IDLE"
                        st.rerun()
                    else:
                        st.error("Wrong OTP.")
                if b2.button("Cancel"):
                    st.session_state.pending, st.session_state.stage = None, "IDLE"
                    st.rerun()

with t_ussd:
    u1, u2 = st.columns(2)
    with u1:
        st.code(st.session_state.ussd)
        reply = st.text_input("USSD Input (1, 2, or 12345678901)")
        c1, c2 = st.columns(2)
        if c1.button("Send"):
            p = f"{st.session_state.ussd_path}*{reply}".strip("*")
            st.session_state.ussd_path = p
            if p == "1":
                st.session_state.ussd = "CON Enter 11-digit NIN for Welfare Scan:"
            elif p.startswith("1*") and p.split("*")[1] in CITIZENS:
                c = CITIZENS[p.split("*")[1]]
                st.session_state.ussd = f"END {c['name']}: {c['welfare'][:75]}..."
            elif p == "2":
                st.session_state.ussd = "CON NRC Route:\n1. Lagos-Ibadan (N3,600)\n2. Abuja-Kaduna (N6,500)"
            elif p in ("2*1", "2*2"):
                st.session_state.ussd = "END Train seat held! Reply YES to SMS from 700."
            else:
                st.session_state.ussd = "END Invalid input. Dial *700# again."
            st.rerun()
        if c2.button("Dial *700#"):
            st.session_state.ussd_path = ""
            st.session_state.ussd = defaults["ussd"]
            st.rerun()
    with u2:
        st.info("Zero-data GSM-7 USSD gateway hosted on MTN, Airtel & Glo core networks under NCC USPF zero-rating.")

with t_voice:
    venue = st.text_input("Clinic / Restaurant", value="Lagoon Hospital Ikeja")
    obj = st.text_input("Booking Objective", value="Book outpatient consultation tomorrow at 10:00 AM")
    if st.button("Trigger Outbound AI Call", type="primary"):
        st.success(f"Call placed via {op} SIP Trunk! SMS confirmation sent to {msisdn}.")
        st.markdown(f"> **AI Concierge:** Good day, calling from NaijaAssist on behalf of Amina Yusuf to {obj.lower()}.\n\n> **Receptionist:** Confirmed for 10:00 AM tomorrow.")

with t_tv:
    state_tv = st.selectbox("Broadcast Region", ["Lagos (LOS)", "Kano (KAN)", "FCT Abuja (FCT)", "Ekiti (EKI)"])
    st.info(f"**📺 {state_tv} DTT Briefing:** FMARD fertilizer vouchers active • NRC 08:00 AM train on schedule • FMBN 6% NHF mortgages open.")
    st.success(f"**📱 Pair Set-Top Box:** Send **`PAIR TV{random.randint(1000,9999)}`** to **700** via WhatsApp or SMS.")

with t_audit:
    st.dataframe(pd.DataFrame(st.session_state.logs), use_container_width=True)
