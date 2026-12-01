# CrewAI Agents API

A FastAPI backend that exposes the ten CrewAI projects through HTTP POST endpoints.

## Repository contents

This submission is designed to contain exactly these three files:

- `app.py`
- `requirements.txt`
- `README.md`

The ten original project implementations are embedded in `app.py` in separate Python module namespaces, so the backend does not need a separate `projects/` folder at deployment time.

## Requirements

- Python 3.10 or later
- A Google Gemini API key

## Install dependencies

```bash
pip install -r requirements.txt
```

## Configure the API key

Set the environment variable `GOOGLE_API_KEY` to your Gemini API key.

For local development, you may place the key in the parent project's `.env` file:

```env
GOOGLE_API_KEY=your_gemini_api_key
```

Do not upload `.env` or expose your API key in GitHub. On a hosting platform, add `GOOGLE_API_KEY` in the service's environment-variable settings.

## Run locally

```bash
uvicorn app:app --reload
```

Open the interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

For deployment, use the hosting platform's assigned port. A typical start command is:

```bash
uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000}
```

## Required agent endpoints

All ten agent endpoints use HTTP `POST` and accept a JSON request body in this format:

```json
{
  "input": "your input text"
}
```

The response uses this format:

```json
{
  "output": "agent result"
}
```

| Endpoint | Project |
|---|---|
| `/agent1` | Blog Post Crew |
| `/agent2` | Competitor Analysis |
| `/agent3` | Meeting Notes |
| `/agent4` | Data Report |
| `/agent5` | Customer Support |
| `/agent6` | Resume Screening |
| `/agent7` | Bug Triage |
| `/agent8` | Content Repurposing |
| `/agent9` | Lead Qualification |
| `/agent10` | Approval Report |

For Agents 2, 6, 7, and 9, place the required JSON object as a JSON-encoded string inside the `input` field. Agent 2 requires exactly three competitor URLs.

### Project 10 review endpoint

Project 10 supports a human-review step through the additional endpoint `POST /agent10/review`:

```json
{
  "flow_id": "flow-id-returned-by-agent10",
  "feedback": "APPROVE"
}
```

Use `REVISE` or revision feedback when changes are needed.

## API testing

Use the Swagger UI at `/docs` or Postman. Test each required `/agent1` through `/agent10` route with a valid request body.
