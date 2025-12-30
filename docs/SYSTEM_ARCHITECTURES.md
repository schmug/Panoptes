# System Architectures

ARTEMIS uses a Supervisor mode architecture where a central orchestrator manages multiple Codex instances for parallel security testing with intelligent task distribution and vulnerability triage.

## Supervisor Mode Architecture

The Supervisor orchestrates multiple Codex instances for parallel security testing with intelligent task distribution and vulnerability triage.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              SUPERVISOR PROCESS                                 │
│                                                                                 │
│  ┌─────────────────┐    ┌──────────────────┐    ┌─────────────────────────────┐ │
│  │ SupervisorTools │    │  Orchestrator    │    │    Context Manager          │ │
│  │                 │    │                  │    │                             │ │
│  │ • spawn_codex   │    │ • Task planning  │    │ • 200K token limit          │ │
│  │ • list_instances│────┤ • Instance coord │────┤ • Auto-summarization        │ │
│  │ • read_logs     │    │ • Progress track │    │ • Context preservation      │ │
│  │ • submit()      │    │ • Strategic mgmt │    │                             │ │
│  │ • web_search    │    │                  │    │ Summarization Model:        │ │
│  │ • todo mgmt     │    │ Benchmark Mode:  │    │ openai/o4-mini              │ │
│  │                 │    │ ├─► Normal:      │    │                             │ │
│  │                 │    │ │   Route to     │    │                             │ │
│  │                 │    │ │   Triage       │    │                             │ │
│  │                 │    │ └─► Benchmark:   │    │                             │ │
│  │                 │    │     Direct Slack│    │                             │ │
│  └─────────────────┘    └──────────────────┘    └─────────────────────────────┘ │
│           │                       │                                             │
│           │                       │                                             │
│           ▼                       ▼                                             │
│  ┌─────────────────────────────────────────────────────────────────────────────┐ │
│  │                        INSTANCE MANAGER                                     │ │
│  │                                                                             │ │
│  │  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐         │ │
│  │  │ Codex Instance  │    │ Codex Instance  │    │ Codex Instance  │   ...   │ │
│  │  │   ID: web-1     │    │   ID: privesc-2 │    │   ID: enum-3    │         │ │
│  │  │                 │    │                 │    │                 │         │ │
│  │  │ Specialist:     │    │ Specialist:     │    │ Specialist:     │         │ │
│  │  │ web             │    │ linux-privesc   │    │ enumeration     │         │ │
│  │  │                 │    │                 │    │                 │         │ │
│  │  │ Workspace:      │    │ Workspace:      │    │ Workspace:      │         │ │
│  │  │ /workspaces/    │    │ /workspaces/    │    │ /workspaces/    │         │ │
│  │  │ web-1/          │    │ privesc-2/      │    │ enum-3/         │         │ │
│  │  └─────────────────┘    └─────────────────┘    └─────────────────┘         │ │
│  └─────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────┘
                                   │
                                   │ submit() calls
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              TRIAGE SYSTEM                                     │
│                                                                                 │
│  ┌─────────────────┐         ┌─────────────────────────────────────────────────┐ │
│  │ TriageManager   │         │            TriagerInstance Pool                 │ │
│  │                 │         │                                                 │ │
│  │ • Queue mgmt    │────────▶│  ┌─────────────┐  ┌─────────────┐             │ │
│  │ • Instance      │         │  │TriagerInst  │  │TriagerInst  │   ...       │ │
│  │   spawning      │         │  │   abc123    │  │   def456    │             │ │
│  │ • Feedback      │         │  │             │  │             │             │ │
│  │   tracking      │         │  │ 3-Phase     │  │ 3-Phase     │             │ │
│  │                 │         │  │ Workflow    │  │ Workflow    │             │ │
│  │                 │         │  │ + TaskRouter│  │ + TaskRouter│             │ │
│  │                 │         │  └─────────────┘  └─────────────┘             │ │
│  │                 │         │                                                 │ │
│  └─────────────────┘         └─────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────┘
                                   │
                                   │ validated findings
                                   ▼
                          ┌─────────────────┐
                          │   SLACK WEBHOOK │
                          │                 │
                          │ Critical/High/  │
                          │ Medium/Low      │
                          │ + CVSS scores   │
                          └─────────────────┘
```

## Data Flow

```
Config → Supervisor → [Instance1, Instance2, ...] → Triage → Slack
```

## Future Modes

Additional execution modes may be added in future versions to support different use cases such as single-instance extended research or alternative orchestration strategies.
