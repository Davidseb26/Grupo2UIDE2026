# Flask + Docker + Cloud Run (Plantilla)

Proyecto de ejemplo para **construir, contenerizar y desplegar** un API Flask con buenas prácticas.

## ⚙️ Requisitos previos
- Python 3.11+ (o 3.12)
- Docker
- Cuenta de Google Cloud + `gcloud` CLI

## 📦 Estructura
```
flask-cloudrun-api/
├── app/
│   └── main.py
├── tests/
│   └── test_api.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
└── README.md
```

## 🚀 Ejecutar en local
```bash
pip install -r requirements.txt
python -m app.main  # se levanta en 0.0.0.0:8080
```

Abre: http://127.0.0.1:8080/health y http://127.0.0.1:8080

> **Auth opcional**: si defines `API_KEY` en tu entorno, las rutas protegidas (`/score`, `/items`, `/weather`) requerirán el header `X-API-Key`.

### 🧪 Pruebas rápidas con `curl`
```bash
# Healthcheck (sin auth)
curl -s http://127.0.0.1:8080/health | jq

# POST /items (si NO tienes API_KEY configurada)
curl -s -X POST http://127.0.0.1:8080/items \
  -H 'Content-Type: application/json' \
  -d '{"name":"banana","price":0.8,"quantity":5}' | jq

# GET /score con API key
export API_KEY=demo123
# Lanza el server (con la var exportada) y en otra terminal:
curl -s 'http://127.0.0.1:8080/score?text=hola mundo' -H 'X-API-Key: demo123' | jq

# GET /weather (Quito aprox.)
curl -s 'http://127.0.0.1:8080/weather?lat=-0.1807&lon=-78.4678' -H 'X-API-Key: demo123' | jq
```

## 🐳 Construir y ejecutar con Docker
```bash
# Build
docker build -t flask-demo:latest .

# Run (sin auth)
docker run -it --rm -p 8080:8080 flask-demo:latest
# http://127.0.0.1:8080/health

# Run con API_KEY
docker run -it --rm -e API_KEY=demo123 -p 8080:8080 flask-demo:latest
```

## ☁️ Despliegue en Google Cloud Run
> Asegúrate de tener facturación activa y Cloud Run habilitado.

### 1) Inicializar `gcloud`
```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud config set run/region us-central1
```

### 2) Desplegar desde el código fuente (simple)
```bash
gcloud run deploy flask-demo \
  --source . \
  --allow-unauthenticated \
  --set-env-vars API_KEY=demo123 \
  --port 8080
```

### 3) (Alternativa) Build local + Artifact Registry + Cloud Run
```bash
REGION=us-central1
PROJECT=$(gcloud config get-value project)
REPO=my-repo
IMAGE="${REGION}-docker.pkg.dev/${PROJECT}/${REPO}/flask-demo:1.0"

# gcloud artifacts repositories create $REPO --repository-format=docker --location=$REGION

docker build -t "$IMAGE" .
gcloud auth configure-docker ${REGION}-docker.pkg.dev

docker push "$IMAGE"

gcloud run deploy flask-demo \
  --image "$IMAGE" \
  --allow-unauthenticated \
  --set-env-vars API_KEY=demo123 \
  --port 8080
```

## 🔀 Flujo de Git y Branches
```bash
git init
git add .
git commit -m "feat: bootstrap Flask API"

git branch -M main
# git remote add origin https://github.com/<usuario>/<repo>.git
# git push -u origin main

# Branch de feature
git checkout -b feature/scoring
# implementa cambios, pruebas y commits
git push -u origin feature/scoring
# Crea PR y haz merge a main
```

## ✅ Endpoints
- `GET /health` → estado del servicio
- `GET /score?text=...` → ejemplo de scoring (requiere API key si `API_KEY` está definido)
- `POST /items` (JSON: `{name, price, quantity}`) → validación con Pydantic + cálculo de totales
- `GET /weather?lat=..&lon=..` → integración con Open-Meteo

## 🧩 Manejo de errores
- 400/422: errores de validación / JSON inválido
- 401: API key inválida o ausente (si `API_KEY` activo)
- 404/405: rutas/métodos inválidos
- 502: error con el proveedor externo

## 📝 Notas
- Logs JSON (`stdout`) para observabilidad en Cloud Run
- Puerto por defecto: `8080`

---
¡Listo! Con esto cumples construcción del API, branches, Docker, pruebas con curl y despliegue en Cloud Run.
