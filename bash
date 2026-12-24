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
