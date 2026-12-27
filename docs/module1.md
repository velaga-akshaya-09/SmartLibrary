# Module 1: Existing AI with Multimodal Data

**Service:** `module1-multimodal` (FastAPI + Pydantic + Google Gemini `google-genai` SDK)  
**Swagger UI:** `http://localhost:8001/docs`  
**Health Check:** `GET /health`

## Endpoints & Strict Pydantic JSON Contracts

| Modality | Endpoint | Input | Required JSON Output |
| :--- | :--- | :--- | :--- |
| **Text** | `POST /api/m1/text` | JSON `{ "query": "..." }` | `{ "recommendations": [{ "title", "author", "reason" }], "summary": "...", "level": "beginner\|intermediate\|advanced\|general" }` |
| **Audio** | `POST /api/m1/audio` | Multipart `file` (`mp3, wav, m4a, ogg, flac, aac, webm`) | `{ "transcript": "...", "topic": "...", "recommendations": [{ "title", "author", "reason" }] }` |
| **Video** | `POST /api/m1/video` | Multipart `file` (`mp4, webm, mov, avi, mpeg, mkv`) | `{ "summary": "...", "mcqs": [{ "question", "options": [4], "answer", "explanation" }] }` |
| **Image** | `POST /api/m1/image` | Multipart `file` (`jpg, jpeg, png, webp`) | `{ "title": "...", "author": "...", "shelf_hint": "..." }` |

## Error Handling

Every failure (validation `422`, bad file type `415`, oversized file `413`, auth `401`/`403`, rate limit `429`, upstream AI `502`, unexpected `500`) returns the uniform JSON envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable explanation",
    "status_code": 400,
    "details": {}
  }
}
```

## Shared JWT Security

All four endpoints depend on `services/common/auth.py` (`require_roles(Role.STUDENT, Role.LIBRARIAN, Role.ADMIN)`).  
- `AUTH_ENABLED=true` (default in code and `.env.example`) enforces Bearer access tokens and role membership.
- `AUTH_ENABLED=false` may be used temporarily in local `.env` for standalone Swagger testing before `auth-service` is connected.

## Run Locally

```powershell
.\scripts\run_module1.ps1
```

Then open `http://localhost:8001/docs` in your browser.
