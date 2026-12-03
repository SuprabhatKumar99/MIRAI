# MIRAI

MIRAI is a coding-task workbench and an Innodata AI Hackathon Track 1 submission. The web app uses React, Express, and local SQLite accounts. The Track 1 factory runs independently with Python and generates Harbor tasks from a pinned Click checkout.

## Repository layout

| Path | Contents |
| --- | --- |
| [`frontend/`](frontend/) and [`server/`](server/) | Web workbench, API, and account management |
| [`track1/`](track1/) | Python factory, feature generation, and verifier |
| [`submission/track1/tasks/`](submission/track1/tasks/) | Five qualified Harbor task examples |
| [`submission/track1/evidence/`](submission/track1/evidence/) | Validation results, trial logs, and recorded terminal output |
| [`docs/`](docs/) | Workbench architecture and API reference |

## Run the web workbench

Use Node.js 22.18 or later. In PowerShell:

```powershell
npm ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm run lint
npm run build
npm run dev
```

Open [MIRAI](http://localhost:3000), choose **Sign in**, and create a local account. SQLite accounts and sessions live in `.mirai-state/auth.sqlite`. Projects and artifacts use the server disk store under the same directory. Set `CTF_STATE_DIR` to change this location, and set `AUTH_SECURE_COOKIE=true` when serving MIRAI over HTTPS through a reverse proxy.

Gemini, Groq, and Adaption API keys are optional for the workbench. Configure them in `.env` and restart MIRAI after changes. See the [workbench guide](docs/WORKBENCH.md) for setup details and the API reference.

## Run the Track 1 factory

Use Python 3.12 or later, Git, Docker with Linux containers, Docker Compose v2, and Buildx. Activate a Python virtual environment with Harbor 0.25.x on `PATH`. In PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install 'harbor==0.25.*'
harbor --version
docker info
git clone --branch 8.5.1 https://github.com/pallets/click.git .track1-click
python track1/factory.py --repo .track1-click --output .track1-runs/run-01
```

On Linux or WSL, activate the environment with `source .venv/bin/activate`. Clone Click and run the factory from the same shell environment.

The reference run uses Click 8.5.1 at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` and requires no model key. Choose a fresh output directory for a new run. To continue after interruption, use `--resume` with the same directory after baseline evidence has been saved.

Use `--generate` to propose tasks from the pinned source through Gemini. Export `GEMINI_API_KEY` to the shell first and optionally set `GEMINI_MODEL`. To replay an earlier generated plan, use `--plan <path-to-generated-plan.json>`. The [technical notes](submission/track1/TECHNICAL.md) describe the live provider limitations and exactly what was verified.

### Try a published example

```powershell
$task = 'submission/track1/tasks/delimited-param-type'
harbor run -p $task -a nop -k 1 -o .track1-runs/checks --no-delete -y
harbor run -p $task -a oracle -k 1 -o .track1-runs/checks --no-delete -y
```

The expected rewards are `0.0` for nop and `1.0` for oracle. All bundled examples qualified with Harbor 0.25.0. Each example includes `instruction.md`, `task.toml`, `environment/`, `solution/`, and `tests/`.

- [Delimited parameter type](submission/track1/tasks/delimited-param-type)
- [Group registration order](submission/track1/tasks/group-registration-order)
- [Inherited parameter source](submission/track1/tasks/inherited-parameter-source)
- [Echo output terminator](submission/track1/tasks/echo-output-terminator)
- [Path home expansion](submission/track1/tasks/path-home-expansion)

[Validation summary](submission/track1/evidence/summary.json) · [Detailed logs](submission/track1/evidence/detailed-logs.zip) · [Terminal walkthrough](submission/track1/walkthrough.mp4)

## Transfer an existing local workspace

Create the destination account first, then stop the server. Use the previous owner ID from the backed-up `state.json` and the destination email.

```text
npm run auth:transfer-workspace -- <previous-owner-id> <local-account-email>
```

Use `--unassigned` for older records without an owner. The command backs up the state before transferring it. Cloud-only records require an export, and existing sign-in credentials do not carry over.
