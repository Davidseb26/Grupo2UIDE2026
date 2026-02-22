"""
Flask demo API ready for Docker and Google Cloud Run.
Includes:
- GET /health (healthcheck)
- GET /score (simple scoring example)
- POST /items (body validation + calculation con Pydantic)
- GET /weather (integración con Open-Meteo)
- Auth opcional por API key via header `X-API-Key` si está definida la variable de entorno API_KEY
- Logs JSON simples por stdout (apto para Cloud Run)
"""
from flask import Flask, request, jsonify
from pydantic import BaseModel, Field, ValidationError
from typing import Optional
import logging
import os
import time
import requests

app = Flask(__name__)

# ------------------------- Logging JSON ------------------------------
class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "time": int(time.time()),
        }
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload)

handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("api")
logger.setLevel(logging.INFO)
logger.handlers = [handler]
app.logger.handlers = [handler]
app.logger.setLevel(logging.INFO)

# --------------------------- Auth -----------------------------------
API_KEY = os.getenv("API_KEY")

def require_api_key():
    if API_KEY is None:
        return None
    header_key = request.headers.get("X-API-Key")
    if header_key != API_KEY:
        return jsonify({"error": "Invalid or missing API key"}), 401
    return None

# -------------------------- Modelos ---------------------------------
class Item(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    price: float = Field(..., ge=0)
    quantity: int = Field(..., ge=1, le=1000)

# ------------------------- Rutas ------------------------------------
@app.get("/health")
def health():
    return jsonify({"status": "ok"})

@app.get("/score")
def score():
    err = require_api_key()
    if err:
        return err
    text = request.args.get("text", type=str)
    if not text:
        return jsonify({"error": "Missing 'text' query param"}), 400
    length = len(text)
    vowels = sum(1 for c in text.lower() if c in "aeiouáéíóú")
    total = length + vowels * 2
    return jsonify({"text": text, "length": length, "vowels": vowels, "score": total})

@app.post("/items")
def create_item():
    err = require_api_key()
    if err:
        return err
    try:
        data = request.get_json(force=True, silent=False)
    except Exception:
        return jsonify({"error": "Invalid JSON body"}), 400

    try:
        item = Item(**(data or {}))
    except ValidationError as ve:
        return jsonify({"error": "Validation error", "details": ve.errors()}), 422

    subtotal = item.price * item.quantity
    tax = round(subtotal * 0.12, 2)  # IVA 12% como ejemplo
    total = round(subtotal + tax, 2)
    return jsonify({"item": item.model_dump(), "subtotal": subtotal, "tax": tax, "total": total})

@app.get("/weather")
def weather():
    err = require_api_key()
    if err:
        return err
    try:
        lat = float(request.args.get("lat"))
        lon = float(request.args.get("lon"))
    except (TypeError, ValueError):
        return jsonify({"error": "Query params 'lat' y 'lon' son requeridos y deben ser numéricos"}), 400

    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        data = r.json()
        cw = data.get("current_weather", {})
        return jsonify({
            "latitude": data.get("latitude"),
            "longitude": data.get("longitude"),
            "temperature": cw.get("temperature"),
            "windspeed": cw.get("windspeed"),
            "time": cw.get("time"),
            "source": "open-meteo",
        })
    except requests.RequestException as e:
        logger.error(f"weather_error: {e}")
        return jsonify({"error": "Weather provider error"}), 502

# ----------------------- Errores globales ----------------------------
@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not Found"}), 404

@app.errorhandler(405)
def method_not_allowed(e):
    return jsonify({"error": "Method Not Allowed"}), 405

@app.errorhandler(500)
def server_error(e):
    logger.error(f"server_error: {e}")
    return jsonify({"error": "Internal Server Error"}), 500

if __name__ == "__main__":
    # Para desarrollo local
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)), debug=True)
