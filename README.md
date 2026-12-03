<div align="center">

<!-- Animated Header Wave -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0B1F3A,50:1A56DB,100:0EA5E9&height=210&section=header&text=MIRAI&fontSize=76&fontColor=FFFFFF&fontAlignY=38&animation=fadeIn&desc=Coding%20Task%20Factory%20%C2%B7%20Innodata%20AI%20Hackathon%202026%20(Track%201)&descAlignY=63&descSize=17" width="100%" alt="MIRAI Coding Task Factory Banner" />

<br />

<!-- Official MIRAI Logo -->
<img src="./frontend/public/mirai-logo.jpg" alt="MIRAI Official Logo" width="175" />

<br />
<br />

<!-- Tech & Hackathon Badges -->
<p>
  <img src="https://img.shields.io/badge/Innodata_AI_Hackathon_2026-Track_1-0B1F3A?style=for-the-badge&logo=trophy&logoColor=FACC15" alt="Innodata AI Hackathon 2026 Track 1" />
  <img src="https://img.shields.io/badge/Harbor_CLI-0.25.x-0EA5E9?style=for-the-badge&logo=docker&logoColor=FFFFFF" alt="Harbor CLI 0.25.x" />
  <img src="https://img.shields.io/badge/Track_1-5_Qualified_Tasks-16A34A?style=for-the-badge&logo=checkmarx&logoColor=FFFFFF" alt="Five qualified Track 1 tasks" />
</p>

<p>
  <img src="https://img.shields.io/badge/React_18-20232A?style=flat-square&logo=react&logoColor=61DAFB" alt="React 18" />
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Vite_6-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/Node.js_22-339933?style=flat-square&logo=nodedotjs&logoColor=white" alt="Node.js 22" />
  <img src="https://img.shields.io/badge/Express_5-000000?style=flat-square&logo=express&logoColor=white" alt="Express 5" />
  <img src="https://img.shields.io/badge/SQLite-Local_Accounts-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite local accounts" />
  <img src="https://img.shields.io/badge/Google_GenAI-4285F4?style=flat-square&logo=google&logoColor=white" alt="Google GenAI" />
  <img src="https://img.shields.io/badge/Groq_GPT--OSS_120B-F55036?style=flat-square&logo=lightning&logoColor=white" alt="Groq GPT-OSS 120B" />
  <img src="https://img.shields.io/badge/Adaption_Qwen_3.5_397B-7C3AED?style=flat-square&logo=sparkles&logoColor=white" alt="Adaption Qwen 3.5 397B" />
</p>

<p>
  <a href="#track-1-results">Track 1 results</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#product-showcase">Showcase</a> ·
  <a href="#system-architecture">Architecture</a>
</p>

</div>

## Why MIRAI?

**MIRAI** helps teams turn real repositories into coding benchmarks. The web workbench supports repository intake, task authoring, validation, and agent evaluation. The Innodata AI Hackathon Track 1 factory is a standalone Python CLI that uses an exact Click baseline and Harbor in Docker.

## Track 1 results

All five reference tasks qualified with **Harbor 0.25.0**. Each nop trial scored **0.0** and each oracle trial scored **1.0**. All **2,434** passing Click regression cases stayed green, and all five deliberate mutations lowered the reward.

| Example task | Feature | Nop | Oracle | Mutation |
| --- | --- | ---: | ---: | ---: |
| [Delimited parameter type](submission/track1/tasks/delimited-param-type/) | Split and convert one input token into typed values | 0.0 | 1.0 | 0.667 |
| [Group registration order](submission/track1/tasks/group-registration-order/) | Preserve registration order in help and completion | 0.0 | 1.0 | 0.667 |
| [Inherited parameter source](submission/track1/tasks/inherited-parameter-source/) | Look up parameter provenance through parent command contexts | 0.0 | 1.0 | 0.333 |
| [Echo output terminator](submission/track1/tasks/echo-output-terminator/) | Configure text and binary output terminators | 0.0 | 1.0 | 0.667 |
| [Path home expansion](submission/track1/tasks/path-home-expansion/) | Expand home-relative paths before validation | 0.0 | 1.0 | 0.667 |

[Validation summary](submission/track1/evidence/summary.json) · [Detailed logs](submission/track1/evidence/detailed-logs.zip) · [81-second terminal walkthrough](submission/track1/walkthrough.mp4) · [Technical explanation](submission/track1/TECHNICAL.md)

## End-to-end pipeline

```mermaid
flowchart LR
    A["Verify the pinned Click checkout"] --> B["Run the native pytest baseline"]
    B --> C["Build five tasks with oracles and hidden tests"]
    C --> D["Qualify each task with Harbor nop and oracle"]
    D --> E["Check a deliberate mutation and record evidence"]
```

The factory uses Click 8.5.1 at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Each task includes `instruction.md`, `task.toml`, `environment/`, `solution/`, and `tests/`. The task metadata records the full baseline commit and license. The verifier uses pytest node IDs from `fail_to_pass.json` and `pass_to_pass.json`. A regression failure forces reward `0.0`. When regressions pass, reward is the fraction of feature tests that pass.

Reference mode reproduces the five bundled examples without a model key. Live mode uses `--generate` to propose tasks from pinned Click source. It validates the plans and preflights the baseline, oracle, and mutation in Docker. Full Gemini requests returned HTTP 503 during qualification, so the submitted evidence comes from the reference mode. The live preflight path passed using a provider fixture. [Generation verification and limitations](submission/track1/TECHNICAL.md#live-generation-verification)

## Quick start

### Run the Track 1 factory

Use Python 3.12 or later, Git, Docker with Linux containers, Docker Compose v2, and Buildx. From the MIRAI checkout in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install 'harbor==0.25.*'
harbor --version
docker info
git clone --branch 8.5.1 https://github.com/pallets/click.git .track1-click
python track1/factory.py --repo .track1-click --output .track1-runs/run-01
```

On Linux or WSL, activate the virtual environment with `source .venv/bin/activate`. Clone Click from the shell you use to run the factory. Choose a fresh output directory for a new run. To continue from saved checks, rerun with `--resume` and the same output directory.

To synthesize new tasks, set `GEMINI_API_KEY` in the shell and append `--generate` to the factory command. Use `--plan <path-to-generated-plan.json>` to replay a previously generated plan without a provider key.

#### Try one bundled example

```powershell
$task = 'submission/track1/tasks/delimited-param-type'
harbor run -p $task -a nop -k 1 -o .track1-runs/checks --no-delete -y
harbor run -p $task -a oracle -k 1 -o .track1-runs/checks --no-delete -y
```

### Run the web workbench

Use Node.js 22.18 or later. From the same MIRAI checkout in PowerShell:

```powershell
npm ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm run lint
npm run build
npm run dev
```

Open [MIRAI](http://localhost:3000), choose **Sign in**, and create a local account. SQLite stores accounts and sessions in `.mirai-state/auth.sqlite`. The server stores projects and artifacts under the same state directory. Set `CTF_STATE_DIR` to change its location. Set `AUTH_SECURE_COOKIE=true` when serving MIRAI over HTTPS through a reverse proxy.

Configure optional Gemini, Groq, and Adaption keys in `.env` for the web workbench. Restart MIRAI after changing the file. [.env template](.env.example) · [Workbench guide and API](docs/WORKBENCH.md)

#### Transfer an existing local workspace

Create the destination account first and stop the server. Use the previous owner ID from the backed-up `state.json` and the destination email.

```text
npm run auth:transfer-workspace -- <previous-owner-id> <local-account-email>
```

Use `--unassigned` for older records without an owner. The command makes a backup. Cloud-only records require an export, and existing sign-in credentials do not carry over.

## Standout capabilities

| Workbench stage | What it provides |
| --- | --- |
| Repository intake | Analyze a public GitHub repository or ZIP archive and save a source snapshot |
| Task authoring | Use Gemini to draft a feature specification, a reference change, and tests |
| Validation and repair | Review host-side checks and repair suggestions generated from failure logs |
| Harbor export | Download a task ZIP from the workbench |
| Agent evaluation | Inspect controls, test outcomes, and provider comparisons when configured |
| Workspace history | Sign in with email and password and reopen saved work from this server |

## Product showcase

Screenshots from the web workbench.

<div align="center">

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./screenshot/1.jpeg" alt="MIRAI Landing Hero" width="100%" />
      <br />
      <sub><b>Landing Experience</b> — Repository intake and benchmark validation</sub>
    </td>
    <td align="center" width="50%">
      <img src="./screenshot/5.jpeg" alt="MIRAI Repository Ingestion Workspace" width="100%" />
      <br />
      <sub><b>Authenticated Workspace</b> — ZIP & GitHub ingestion with live job status</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./screenshot/2.jpeg" alt="MIRAI Toolkit Capabilities" width="100%" />
      <br />
      <sub><b>Benchmark Toolkit</b> — Immutable snapshots, traceable tests, Harbor export & agent eval</sub>
    </td>
    <td align="center" width="50%">
      <img src="./screenshot/4.jpeg" alt="MIRAI End-to-End Pipeline" width="100%" />
      <br />
      <sub><b>Workbench workflow</b> — Bring your code, define, verify, and evaluate</sub>
    </td>
  </tr>
</table>

<details>
  <summary><b>View More — About & Design Philosophy Screenshot</b></summary>
  <br />
  <img src="./screenshot/3.jpeg" alt="About MIRAI" width="88%" />
  <br />
  <sub><b>About MIRAI</b> — Closing the gap between generated code and verified working software</sub>
</details>

</div>

## System architecture

```mermaid
flowchart TB
    Browser["React workbench"] --> Express["Express API"]
    Express --> SQLite[("SQLite accounts and sessions")]
    Express --> Disk[("Projects and artifacts on disk")]
    Express --> Jobs["Authoring, validation, and evaluation jobs"]
    Jobs --> Providers["Optional Gemini, Groq, and Adaption APIs"]

    Click["Pinned local Click clone"] --> Python["Python Track 1 factory"]
    Python --> Docker["Docker and Harbor 0.25.x"]
    Docker --> Evidence["Task packages and qualification evidence"]
```

| Path | Contents |
| --- | --- |
| [frontend/](frontend/) and [server/](server/) | Web UI, API, and account management |
| [track1/](track1/) | Python factory, generation, and verifier |
| [submission/track1/tasks/](submission/track1/tasks/) | Five qualified examples |
| [submission/track1/evidence/](submission/track1/evidence/) | Harbor results, logs, and terminal capture |
| [docs/](docs/) | Workbench architecture and API reference |

<div align="center">

<!-- Animated Footer Wave -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0EA5E9,50:1A56DB,100:0B1F3A&height=115&section=footer" width="100%" alt="MIRAI Footer Wave" />

</div>
