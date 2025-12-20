# Microtool - Workflow Automation Platform

A comprehensive workflow automation platform with script execution, scheduling, and MCP (Model Context Protocol) server for AI agent integration.

## 🚀 Features

- **Workflow Management** - Create, edit, and organize workflow definitions
- **Script Execution** - Write and run Python scripts with custom input parameters
- **Scheduling** - Schedule workflows with cron, interval, or one-time triggers
- **MCP Server** - Expose workflow tools to AI agents via Model Context Protocol
- **Modern UI** - Beautiful dark-themed dashboard with real-time updates

## 📦 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Kubernetes Cluster                       │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │ Workflow API │  │   Portal     │  │  MCP Server  │           │
│  │    :8000     │  │    :3000     │  │    :9000     │           │
│  └──────┬───────┘  └──────────────┘  └──────┬───────┘           │
│         │                                    │                   │
│         ▼                                    ▼                   │
│  ┌──────────────┐                    ┌──────────────┐           │
│  │  PostgreSQL  │                    │ (Uses API)   │           │
│  └──────────────┘                    └──────────────┘           │
│                                                                  │
│  ┌──────────────┐  ┌──────────────┐                             │
│  │   Temporal   │  │   Workers    │                             │
│  └──────────────┘  └──────────────┘                             │
└─────────────────────────────────────────────────────────────────┘
```

## 🛠️ Quick Start

### Prerequisites

- Docker Desktop
- Kind (Kubernetes in Docker)
- kubectl
- Helm 3

### Deploy to Kind Cluster

```bash
# Create Kind cluster
make cluster-up

# Deploy all services
make deploy-all

# Run database migrations
make migrate

# Port forward services
kubectl port-forward svc/workflow-api-api 8000:8000 -n microtool &
kubectl port-forward svc/workflow-portal-portal 3000:80 -n microtool &
kubectl port-forward svc/mcp-server-mcp-server 9000:9000 -n microtool &
```

### Access Services

| Service | URL |
|---------|-----|
| Portal | http://localhost:3000 |
| API Docs | http://localhost:8000/docs |
| MCP Server | http://localhost:9000/sse |

## 🔌 MCP Server

The MCP server exposes workflow tools via the Model Context Protocol, enabling AI agents to discover and execute workflows.

### Available Tools

| Tool | Description |
|------|-------------|
| `list_workflows` | List all available workflows |
| `get_workflow` | Get details of a specific workflow by ID |
| `list_scripts` | List all available scripts |
| `run_script` | Execute a script by ID |
| `run_script_by_name` | Execute a script by name |
| `run_workflow_script` | Execute the script linked to a workflow |

### Deploy MCP Server

```bash
make deploy-mcp
```

### Connect from Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "workflows": {
      "url": "http://localhost:9000/sse"
    }
  }
}
```

### Local Development

```bash
# Start MCP server locally (requires fastmcp installed)
make mcp-dev

# Or run with HTTP transport
make mcp-server
```

## 📝 API Endpoints

### Workflows
- `GET /api/workflows` - List all workflows
- `POST /api/workflows` - Create a workflow
- `GET /api/workflows/{id}` - Get workflow by ID
- `PUT /api/workflows/{id}` - Update workflow

### Scripts
- `GET /api/scripts` - List all scripts
- `POST /api/scripts` - Create a script
- `GET /api/scripts/{id}` - Get script by ID
- `POST /api/scripts/{id}/run-sync` - Execute script synchronously

### Runs
- `GET /api/runs` - List workflow runs
- `POST /api/runs` - Start a new run

### Schedules
- `GET /api/schedules` - List schedules
- `POST /api/schedules` - Create a schedule

## 🧪 Testing

```bash
# Run all tests
make test-all

# Run backend tests only
make test-backend

# Run frontend tests only
make test-frontend

# Run E2E tests
make test-e2e
```

## 📁 Project Structure

```
microtool/
├── backend/
│   ├── app/
│   │   ├── api/routes/      # FastAPI route handlers
│   │   ├── db/              # Database models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # Business logic
│   │   ├── mcp_server.py    # MCP server
│   │   └── main.py          # FastAPI app
│   └── alembic/             # Database migrations
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── App.tsx          # Main app
│   │   └── index.css        # Styles
│   └── e2e/                 # Playwright tests
├── infra/
│   └── helm/
│       ├── workflow-api/    # API Helm chart
│       ├── workflow-portal/ # Portal Helm chart
│       ├── mcp-server/      # MCP Server Helm chart
│       ├── workers/         # Workers Helm chart
│       └── temporal/        # Temporal Helm chart
└── Makefile                 # Build & deploy commands
```

## 🔧 Makefile Targets

| Target | Description |
|--------|-------------|
| `make cluster-up` | Create Kind cluster |
| `make deploy-all` | Deploy all services |
| `make deploy-api` | Deploy API service |
| `make deploy-portal` | Deploy Portal service |
| `make deploy-mcp` | Deploy MCP server |
| `make migrate` | Run database migrations |
| `make test-all` | Run all tests |
| `make mcp-server` | Run MCP server locally |
| `make mcp-dev` | Run MCP server with inspector |

## 📄 License

MIT
