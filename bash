pip install fastapi uvicorn pydantic
pip install fastapi uvicorn httpx pydantic
export WHATSAPP_VERIFY_TOKEN="naijaassist_verify_2026"
export WHATSAPP_APP_SECRET="super_secret_meta_app_key"
export WHATSAPP_ACCESS_TOKEN="EAABsbCS1iHgBA..."
export WHATSAPP_PHONE_NUMBER_ID="109876543210123"
uvicorn whatsapp_router:app --reload --port 8000
docker compose up --build -d
curl http://localhost:8000/health
pip install pytest httpx fastapi
pytest -v
pip install numpy pandas scikit-learn lightgbm onnxmltools skl2onnx onnxruntime
python ml_scoring_pipeline.py
docker compose up --build -d
curl http://localhost:8000/health
pip install pytest pytest-asyncio httpx asyncpg
docker compose up -d --build
pytest -v tests/test_sovereign_integration.py
mkdir -p nginx/certs && cd nginx/certs

# 1. Generate Sovereign Partner Root CA
openssl req -x509 -newkey rsa:4096 -days 365 -nodes \
  -keyout sovereign_partner_ca.key -out sovereign_partner_ca.crt \
  -subj "/C=NG/ST=FCT/L=Abuja/O=Galaxy Backbone Limited/CN=NaijaAssist Sovereign Partner CA"

# 2. Generate NGINX Server Certificate
openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr \
  -subj "/C=NG/ST=FCT/L=Abuja/O=FMCIDE/CN=telco-gw.naijaassist.gov.ng"
openssl x509 -req -in server.csr -CA sovereign_partner_ca.crt -CAkey sovereign_partner_ca.key \
  -CAcreateserial -out server.crt -days 365

# 3. Generate MTN Nigeria Carrier Client Certificate
openssl req -newkey rsa:2048 -nodes -keyout mtn_client.key -out mtn_client.csr \
  -subj "/C=NG/ST=Lagos/O=MTN Nigeria Communications PLC/CN=MTN-NG-USSD-CORE"
openssl x509 -req -in mtn_client.csr -CA sovereign_partner_ca.crt -CAkey sovereign_partner_ca.key \
  -CAcreateserial -out mtn_client.crt -days 365
curl -k https://localhost:8443/v1/telco/ussd/callback
curl -k --cert nginx/certs/mtn_client.crt --key nginx/certs/mtn_client.key \
  -X POST https://localhost:8443/v1/telco/ussd/callback \
  -d "sessionId=123&serviceCode=*700#&phoneNumber=+2348030000000&text="
docker compose run --rm ml_trainer
docker compose exec ml_inference python -c "import urllib.request; urllib.request.urlopen(urllib.request.Request('http://localhost:8001/reload', method='POST'))"
pip install pytest pytest-asyncio httpx fastapi redis fakeredis
pytest -v tests/test_unified_naijaassist_suite.py
pip install streamlit httpx pandas
streamlit run streamlit_app.py
