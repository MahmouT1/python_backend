# Doubly AI Chatbot

A bilingual (Arabic/English) marketing assistant chatbot for DoublyBusiness.

## Quick Start (Local Development)

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Create your `.env` file

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-key-here
```

### 3. Start the backend

```bash
python main.py
```

You'll see output like this:
```
============================================================
🚀 Doubly AI Chatbot Starting...
============================================================
📍 Server: http://localhost:8000
🔑 API Key: abc123xyz...
============================================================
Add this to your frontend:

   headers: { "X-API-Key": "abc123xyz..." }
============================================================
```

### 4. Update the frontend

Open `index.html` and update the config at the top of the chatbot script:

```javascript
const API_URL = "http://localhost:8000/api/chat";
const API_KEY = "abc123xyz...";  // Paste the key from step 3
```

### 5. Open the frontend

Just open `index.html` in your browser. The chatbot widget is in the bottom-right corner.

---

## Files

| File | Purpose |
|------|---------|
| `main.py` | Backend server |
| `index.html` | Frontend website with chatbot |
| `requirements.txt` | Python dependencies |
| `.env.example` | Environment variables template |
| `.env` | Your actual config (create this) |

---

## Optional Features

### Google Sheets (Lead Storage)

1. Create a Google Cloud service account
2. Share your spreadsheet with the service account email
3. Add to `.env`:
   ```
   GOOGLE_SHEETS_SPREADSHEET_ID=your-sheet-id
   GOOGLE_SERVICE_ACCOUNT_JSON={"type":"service_account",...}
   ```

### Email Notifications

Add to `.env`:
```
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USER=your-email@gmail.com
EMAIL_PASS=your-app-password
EMAIL_TO=sales@yourdomain.com
```

---

## When You're Ready to Deploy

1. Set a fixed `API_KEY` in `.env` (don't use the auto-generated one)
2. Update `ALLOWED_ORIGINS` to your domain only
3. Update `API_URL` in `index.html` to your server URL
4. Deploy backend to Railway, Render, or any Python host
5. Serve frontend via your domain (or same host)

---

## API Endpoints

| Endpoint | Method | Auth | Purpose |
|----------|--------|------|---------|
| `/` | GET | No | Health check |
| `/health` | GET | No | Detailed status |
| `/api/chat` | POST | Yes | Chat with bot |

### Chat Request

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"message": "Hello!", "history": []}'
```

### Response

```json
{
  "reply": "مرحباً! How can I help you with your marketing needs today?",
  "lead": null
}
```
