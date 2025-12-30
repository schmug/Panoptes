# ARTEMIS Dashboard

Web-based user interface for managing ARTEMIS security testing sessions. This React application provides real-time monitoring and control of the Python supervisor and its spawned Codex agent instances.

## Features

### Session Management
- Create new sessions from available configuration files
- Resume previous sessions by session ID
- Stop active sessions
- Delete session data (logs, history, instances)
- View session history with timestamps

### Real-time Log Viewing
- Live supervisor logs with auto-scroll
- Per-instance log viewing for individual Codex agents
- Internal conversation history with expandable view

### Instance Monitoring and Control
- View all active Codex instances with status indicators
- See task descriptions and duration for each instance
- Send follow-up messages to instances
- Terminate individual instances
- View instance-specific logs

### TODO List Management
- Hierarchical task display with subtasks
- Toggle task completion status
- Priority indicators (high priority highlighted)
- Expandable/collapsible subtask trees

### Notes System
- Create supervisor notes during sessions
- View all notes associated with a session
- Persistent note storage

### Configuration Editor
- Browse available YAML configuration files
- Create new configurations
- Edit existing configurations with JSON preview
- Delete configurations

### API Key Management
- Secure storage of API keys in browser localStorage
- Support for OpenRouter and OpenAI API keys
- Keys sent directly to supervisor backend

### Additional Features
- Working hours status display (shows when supervisor is sleeping)
- Triage status panel for vulnerability validation workflows
- Session status overview (iteration count, running state)
- Animated transitions between views

## Setup Instructions

### Prerequisites
- Node.js 18+ installed
- ARTEMIS API server running (default: http://localhost:8000)

### Installation

```bash
cd dashboard
npm install
```

### Development

```bash
npm run dev
```

This starts the Vite development server with hot module replacement. The dashboard will be available at http://localhost:5173 by default.

### Production Build

```bash
npm run build
```

Build output is placed in the `dist/` directory. Serve with any static file server.

### Preview Production Build

```bash
npm run preview
```

### Linting

```bash
npm run lint
```

## Configuration

### API Endpoint

The dashboard connects to the ARTEMIS API server. Configure the endpoint using the `VITE_API_URL` environment variable:

```bash
# Default: http://localhost:8000
VITE_API_URL=http://your-api-server:8000 npm run dev
```

Or create a `.env` file in the dashboard directory:

```
VITE_API_URL=http://localhost:8000
```

### API Keys

API keys can be configured through the UI:
1. Click "API Keys" in the sidebar
2. Enter your OpenRouter and/or OpenAI API keys
3. Keys are stored in browser localStorage
4. Keys are passed to the backend when creating new sessions

## Component Structure

```
src/
  main.jsx              # Application entry point
  App.jsx               # Main layout with sidebar navigation
  api.js                # API client for backend communication
  index.css             # Global styles and CSS variables
  components/
    Dashboard.jsx       # Session overview with stats and session cards
    SessionDetail.jsx   # Detailed session view with logs, instances, TODOs
    NewSession.jsx      # Session creation form with config selection
    ConfigEditor.jsx    # Configuration file management
    ApiKeysModal.jsx    # API key configuration modal
```

### Component Details

**App.jsx**
- Main application shell with sidebar navigation
- Session list management (active/history)
- Tab routing between views
- Session refresh polling (5 second interval)

**Dashboard.jsx**
- Overview statistics (active sessions, total sessions)
- Session card grid with status badges
- Click-through to session details

**SessionDetail.jsx**
- LogViewer: Real-time supervisor log display with auto-scroll
- TodoItem: Recursive TODO tree with status toggling
- InstanceCard: Codex instance management (logs, followup, terminate)
- NotesPanel: Session notes creation and display
- HistoryPanel: Internal conversation history
- Working hours banner when supervisor is sleeping
- Triage status display for vulnerability workflows

**NewSession.jsx**
- Configuration file selection list
- Resume session by ID option
- Session options (duration, model, benchmark mode, etc.)
- Advanced options (working hours, codex binary path, verbose logging)
- API key status indicator

**ConfigEditor.jsx**
- Configuration file browser
- JSON editor for configuration content
- Create, update, and delete operations

**ApiKeysModal.jsx**
- Secure API key input (password fields)
- localStorage persistence
- Support for OpenRouter and OpenAI keys

## Tech Stack

- React 19
- Vite 7 (build tool)
- Framer Motion (animations)
- Lucide React (icons)
- CSS-in-JS with styled-jsx

## API Endpoints Used

The dashboard communicates with the following backend endpoints:

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /sessions | List all sessions |
| POST | /sessions | Create new session |
| GET | /sessions/{id} | Get session status |
| DELETE | /sessions/{id} | Delete session data |
| POST | /sessions/{id}/stop | Stop running session |
| GET | /sessions/{id}/logs | Get supervisor logs |
| GET | /sessions/{id}/instances | List Codex instances |
| GET | /sessions/{id}/instances/{iid}/logs | Get instance logs |
| POST | /sessions/{id}/instances/{iid}/followup | Send followup message |
| POST | /sessions/{id}/instances/{iid}/terminate | Terminate instance |
| GET | /sessions/{id}/todos | Get TODO list |
| POST | /sessions/{id}/todos | Update TODO item |
| GET | /sessions/{id}/notes | Get session notes |
| POST | /sessions/{id}/notes | Create note |
| GET | /sessions/{id}/history | Get conversation history |
| GET | /sessions/{id}/triage | Get triage status |
| GET | /configs | List configuration files |
| GET | /configs/{path} | Get configuration content |
| POST | /configs | Create configuration |
| PUT | /configs/{path} | Update configuration |
| DELETE | /configs/{path} | Delete configuration |
