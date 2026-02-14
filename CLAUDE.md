# MCP Student Sessions

## What This Is

An MCP (Model Context Protocol) server that manages student registration and access control for a WhatsApp-based English tutoring service targeting Brazilian Portuguese speakers. This is a standalone microservice — it handles the **security-sensitive plumbing** (access control, student records) while the actual teaching/conversation logic lives in a separate OpenClaw-based WhatsApp bot. Progress tracking (lessons, level, notes) is intentionally left to the agent's own memory or a separate store — it's not security-sensitive and doesn't belong behind the MCP boundary.

The MCP server will be deployed via **NimbleTools Core** (an open-source Kubernetes-native MCP runtime by NimbleBrain). This means it needs to follow MCP protocol conventions and be packaged as a Docker container.

## Why This Exists

The WhatsApp tutor bot (OpenClaw-based) handles the soft stuff — lessons, teaching style, conversation flow, progress tracking. But it should NOT be the one deciding who has access or managing student registration directly. That's what this MCP server is for: a hard boundary with proper auth, validation, and audit trails between the AI tutor and student identity/access data.

## Architecture Context

```
WhatsApp User <-> OpenClaw Bot (AI tutor logic)
                       |
                       | MCP protocol (JSON-RPC)
                       v
               mcp-student-sessions (THIS PROJECT)
                       |
                       v
                  PostgreSQL / SQLite
```

- The OpenClaw bot calls this MCP server to register students and check access.
- This MCP server is the **only** thing that touches the database.
- NimbleTools Core deploys this as a containerized HTTP service on Kubernetes.

## MCP Tools

The server exposes these tools via the MCP protocol:

### `register_student`
- **Input**: `whatsapp_number` (string), `name` (string), `plan` (string: "free" | "basic" | "premium")
- **Output**: `{ success: boolean, student_id: string }`
- **Purpose**: Onboard a new student when they first message the bot.

### `check_student_access`
- **Input**: `whatsapp_number` (string, E.164 format like `+5531999999999`)
- **Output**: `{ active: boolean, plan: string, expires_at: string | null }`
- **Purpose**: The bot calls this on every interaction to verify if the student is allowed to use the service.

## Tech Stack

- **Language**: Python 3.11+
- **MCP SDK**: Use the official `mcp` Python package (https://github.com/modelcontextprotocol/python-sdk)
- **Database**: SQLite for local dev, PostgreSQL-ready for production (use SQLAlchemy or similar so the DB backend is swappable)
- **Transport**: stdio for local testing, HTTP (SSE) for production deployment via NimbleTools

## Project Structure

Follow NimbleBrain's MCP server conventions (see `mcp-echo`, `mcp-finnhub` repos for reference):

```
mcp-student-sessions/
├── CLAUDE.md              # This file
├── README.md              # Project docs
├── Dockerfile             # For NimbleTools deployment
├── requirements.txt       # Python dependencies
├── server.py              # Main MCP server entry point
├── db.py                  # Database models and operations
├── models.py              # Pydantic models for input/output validation
└── tests/
    └── test_server.py     # Basic tests
```

## NimbleTools Deployment Requirements

For this MCP server to be deployable via NimbleTools Core:

1. **Dockerfile** — Must build a container that runs the MCP server. Keep it simple.
2. **stdio support** — The server must work over stdio (stdin/stdout JSON-RPC) for local testing and for NimbleTools' stdio-to-HTTP adapter.
3. **Environment variables** — Any config (DB connection string, etc.) should come from env vars, not hardcoded.
4. **Health endpoint** — Nice to have for K8s liveness/readiness probes.

Example from NimbleBrain's mcp-finnhub:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "server.py"]
```

## Key Constraints

- **Input validation is critical.** WhatsApp numbers must be validated (E.164 format). Plans must be one of the allowed values. This is the security boundary.
- **Keep it simple.** This is a learning project to understand MCP + NimbleTools. Don't over-engineer. SQLite is fine for now.
- **Follow MCP protocol properly.** Use the `mcp` Python SDK's `@mcp.tool()` decorator pattern. The server should handle `tools/list` and `tools/call` JSON-RPC methods.
- **No auth logic in v1.** For now, assume the caller (the OpenClaw bot) is trusted. Auth between bot and MCP server is a later concern.

## Local Development & Testing

1. Install deps: `pip install -r requirements.txt`
2. Run server over stdio: `python server.py`
3. Test with a JSON-RPC message on stdin:
   ```json
   {"jsonrpc": "2.0", "method": "tools/list", "id": 1}
   ```
4. You can also test with Claude Desktop or Claude Code by adding it to MCP config.

## What Success Looks Like

1. A working MCP server that handles the 2 tools above.
2. A Dockerfile that builds and runs.
3. Can be tested locally over stdio.
4. Ready to `ntcli server deploy` on a NimbleTools cluster (DigitalOcean droplet with k3d).

## References

- NimbleTools Core: https://github.com/NimbleBrainInc/nimbletools-core
- MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk
- NimbleBrain example MCP servers: https://github.com/NimbleBrainInc/mcp-echo, https://github.com/NimbleBrainInc/mcp-finnhub
- MCP spec: https://spec.modelcontextprotocol.io/
