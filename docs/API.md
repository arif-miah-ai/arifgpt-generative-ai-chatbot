# REST and streaming contract

## Headers
Use a private service key in `X-API-Key` and a random workspace token in `X-Workspace-Token`. Never pass keys in URLs. Workspace hashes are stored instead of raw tokens. All session lookup SQL is owner-scoped and parameterized.

## Create a chat
`POST /v1/sessions` with JSON `{"title":"New conversation"}` returns 201 and an ID. Use that ID in the chat request body.

## Non-streaming
`POST /v1/chat` returns answer, model, latency_s, ttft_s, finish_reason and nullable token counts. A successful generation writes one user + assistant pair in one DB transaction.

## Streaming
`POST /v1/chat/stream` responds with application/x-ndjson. Parse each non-blank line.
```json
{"type":"delta","text":"Hello"}
{"type":"delta","text":" there"}
{"type":"done","session_id":"...","answer":"Hello there","model":"openai/gpt-oss-20b","latency_s":1.5,"ttft_s":0.5,"finish_reason":"stop","prompt_tokens":null,"completion_tokens":null,"total_tokens":null}
```
Example values illustrate protocol only. A done event confirms persistence. A post-header error uses an event such as `{"type":"error","code":"rate_limited","message":"Groq quota exceeded. Wait and try again.","status":429}`; HTTP status may still be 200. A pre-stream failure uses standard HTTP error status with error.code/message. If a stream breaks, reload history before retrying. A length finish reason means output may be truncated.

## Error status
401 invalid/missing credential; 404 session not owned/found; 409 session changed; 422 bad input; 429 busy or provider quota; 502 provider rejected or empty response; 503 missing configuration; 504 provider timeout.

## Swagger
At /docs, use the header inputs on each operation (the same key and workspace token for session creation and chat). The health and root routes require no keys.
