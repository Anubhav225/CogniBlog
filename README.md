# BlogBoard — Multi-Agent Blog Generator (Streamlit Edition)

A multi-agent AI pipeline — built with **LangGraph** + **Groq** — that autonomously
writes, validates, and saves technical blog posts (Machine Learning, Deep Learning,
NLP, Computer Vision, Generative AI, Statistics) or AI-news roundups. This edition
wraps the original CLI tool in a full **Streamlit** UI so you can generate, review,
and browse articles from your browser.

> **This build is Groq-only.** The original project also wired in Tavily/Guardian
> web search, Cloudflare R2 cloud storage, Opik prompt management, and Sentry error
> tracking. All of that has been removed or made optional so the **only** credential
> you need is a free Groq API key. Generated articles are saved to your **local
> disk** under `blogboard/data/blogs/<domain>/` instead of a cloud bucket.

## How it works (the agent pipeline)

```
        ┌──────────────────┐
START ─▶│  Router          │
        └───────┬──────────┘
                │
     domain == "ainews"?
        │              │
       yes             no
        │              │
        ▼              ▼
 ┌─────────────┐ ┌──────────────────┐
 │ News Agent  │ │ Tutorial Agent   │
 │ (drafts AI  │ │ (picks a topic,  │
 │ news from   │ │ writes a deep-   │
 │ model       │ │ dive tutorial)   │
 │ knowledge)  │ │                  │
 └──────┬──────┘ └────────┬─────────┘
        │                 │
        └────────┬────────┘
                  ▼
         ┌──────────────────┐
         │ Validator Agent  │── rejected (max 3x) ──▶ back to the same agent
         │ (reviews draft,  │
         │ titles, slugs,   │
         │ saves to disk)   │
         └────────┬─────────┘
                   │ approved
                   ▼
                  END
```

## Project Structure

```
blogboard-streamlit/
├── app.py                          # Streamlit UI (entry point)
├── requirements.txt
├── .env.example                    # Copy to .env and add your Groq key
├── setup.bat                       # Windows: one-time setup
├── start_app.bat                   # Windows: launch the app
└── blogboard/
    ├── config/settings.py          # Groq-only settings loader
    ├── graph/
    │   ├── state.py                 # Shared pipeline state (TypedDict)
    │   └── graph.py                 # LangGraph wiring
    ├── agents/
    │   ├── tutorial_agent/          # Topic picking + tutorial writing
    │   ├── news_agent/               # AI news roundup writing
    │   └── validator_agent/          # Review / approve / revise loop
    ├── services/
    │   ├── llm.py                    # Groq (ChatGroq) wrapper
    │   ├── storage.py                # Local filesystem storage (replaces R2)
    │   └── prompt_manager.py         # Local prompt formatting (Opik removed)
    └── data/blogs/                  # Generated articles land here, per domain
```

---

## Setup on Windows (VS Code)

### Prerequisites

- **Python 3.10–3.13** installed and added to PATH.
  Check with:
  ```
  python --version
  ```
  If this fails, install Python from https://www.python.org/downloads/ and make
  sure you tick **"Add python.exe to PATH"** during install.
- **VS Code** with the **Python extension** (Microsoft) installed.
- A **free Groq API key** — get one at https://console.groq.com/ (sign up, then
  go to "API Keys" → "Create API Key").

### Step 1 — Unzip the project

Unzip `blogboard-streamlit.zip` anywhere, e.g. `C:\Projects\blogboard-streamlit`.

### Step 2 — Open it in VS Code

- Open VS Code → `File` → `Open Folder...` → select the unzipped
  `blogboard-streamlit` folder.
- Open a terminal inside VS Code: `Terminal` → `New Terminal` (it opens in the
  project root by default).

### Step 3 — Create the virtual environment and install dependencies

VS Code's integrated terminal defaults to **PowerShell** on Windows. Check
which shell you're in by looking at the terminal's dropdown (top-right of the
terminal panel) — the commands differ slightly between PowerShell and Command
Prompt, so use the matching block below.

**PowerShell** (default VS Code terminal):
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> If `Activate.ps1` fails with a message about execution policies (something
> like *"running scripts is disabled on this system"*), run this once to allow
> locally-created scripts, then retry the activate line:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

**Command Prompt** (`cmd.exe`):
```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
```

After activation, you should see `(.venv)` at the start of your terminal
prompt — that confirms the virtual environment is active.

> **Tip:** Once dependencies are installed, click the Python version shown in
> VS Code's bottom-right status bar and pick the interpreter at
> `.venv\Scripts\python.exe` so VS Code's linting/IntelliSense uses the same
> environment. VS Code will then also auto-activate `.venv` in any new
> terminal you open.

**Prefer one command instead of typing each line?** Double-click `setup.bat`
in VS Code's file explorer (or run `.\setup.bat` in the terminal) — it does
the same three steps above in one go. Either approach works identically;
the manual commands just give you more visibility into each step.

### Step 4 — Add your Groq API key

1. In the project root, copy `.env.example` to a new file named `.env`
   (in VS Code's file explorer: right-click `.env.example` → `Copy`, then
   right-click the folder → `Paste`, then rename the copy to `.env`).
2. Open `.env` and replace the placeholder:
   ```
   GROQ_API_KEY=gsk_your_real_key_here
   ```
3. Save the file.

(You can skip this and paste your key directly into the Streamlit sidebar
instead — the `.env` file is just the more convenient option for repeated use.)

### Step 5 — Run the app

Make sure your virtual environment is active (you should still see `(.venv)`
in the prompt — if you closed the terminal, reactivate it first using the
matching activate line from Step 3). Then run:

**PowerShell:**
```powershell
streamlit run app.py
```

**Command Prompt:**
```bat
streamlit run app.py
```

Both shells use the identical `streamlit run app.py` command — only the
activation step (Step 3) differs between them.

**Shortcut:** double-click `start_app.bat`, or run `.\start_app.bat` in the
terminal, to activate the environment and launch the app in one step.

Your browser should open automatically to `http://localhost:8501`. If it
doesn't, open that URL manually. To stop the app, go back to the terminal and
press `Ctrl+C`.

---

## Using the app

1. **Sidebar → API key**: if you set up `.env`, it's already loaded — you'll
   see a green confirmation. Otherwise, paste your key into the password box.
2. **Choose a mode**:
   - **Auto-pick a tutorial topic** — the agent looks at which domain
     (ML/DL/NLP/CV/GenAI/Statistics) hasn't been updated in the longest time
     and invents a fresh topic for it.
   - **Specific tutorial topic** — you choose the domain and type the exact
     topic (and optional subtopics) yourself.
   - **AI News roundup** — generates an AI-news-style post. Since there's no
     external search API in this build, the model drafts the roundup from its
     own training knowledge rather than live headlines — useful for retrospectives
     and explainer-style news pieces, less useful for "what happened this morning."
3. Optionally tick **Dry run** to test the pipeline wiring without calling the
   LLM or writing any files (useful for a first sanity check).
4. Click **🚀 Generate Article** and watch the live progress (which agent is
   running, whether the Validator approved or sent it back for a revision).
5. Once finished, view the generated Markdown inline, or **Download** it.
6. Check the **📚 Article Library** tab any time to browse everything you've
   generated so far, filterable by domain.

Generated files live at:
```
blogboard/data/blogs/<domain>/<slug>.md
blogboard/data/blogs/<domain>/articles.json   (metadata registry)
```

If you later want to publish these to a static site, you can copy this
`blogboard/data/blogs/` folder directly into any frontend that expects a
`blogs/<domain>/{file}.md` + `articles.json` layout (the original repo's
GitHub Pages frontend used exactly this format).

---

## Configuration reference

All settings are read from environment variables / `.env`:

| Variable           | Required | Default                       | Description                          |
|--------------------|----------|--------------------------------|---------------------------------------|
| `GROQ_API_KEY`     | ✅ Yes   | —                              | Your Groq API key                    |
| `GROQ_MODEL_NAME`  | No       | `llama-3.3-70b-versatile`     | Any valid Groq model ID               |
| `LLM_TEMPERATURE`  | No       | `1.0`                          | Base sampling temperature             |

You can also override the model name and temperature directly from the
Streamlit sidebar at runtime, no restart needed.

---

## Troubleshooting

**`'python' is not recognized as an internal or external command`**
Python isn't on PATH. Reinstall Python and check "Add python.exe to PATH",
or use the **py launcher**: replace `python` with `py` in the commands above.

**`streamlit: command not found` / `'streamlit' is not recognized`**
Your virtual environment isn't activated. Run the matching activate command
from Step 3 first (you should see `(.venv)` appear at the start of your
terminal prompt).

**PowerShell: `Activate.ps1 is not digitally signed` / `running scripts is disabled`**
This is PowerShell's execution policy blocking the activation script, not a
problem with the project. Run once:
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```
then re-run `.venv\Scripts\Activate.ps1`. If your organization's IT policy
blocks this, switch the VS Code terminal dropdown to **Command Prompt**
instead and use `.venv\Scripts\activate.bat`.

**`ValueError: GROQ_API_KEY is missing`**
You haven't set the key yet. Either fill in `.env` and restart the app, or
paste the key into the Streamlit sidebar's password field.

**`groq.AuthenticationError` / `401 Unauthorized`**
Your API key is invalid, expired, or has a typo. Generate a fresh one at
https://console.groq.com/keys.

**`groq.RateLimitError` / `429 Too Many Requests`**
You've hit Groq's free-tier rate limit. Wait a minute and try again, or pick
a smaller/cheaper model in the sidebar.

**App opens but the page is blank / stuck loading**
Hard-refresh the browser tab (Ctrl+Shift+R). If that doesn't help, stop the
terminal (Ctrl+C) and re-run `start_app.bat`.

**Port 8501 already in use**
Another Streamlit app is already running. Either close it, or run:
```bat
streamlit run app.py --server.port 8502
```

---

## What changed vs. the original repo (and why)

| Area              | Original                          | This build                                  |
|--------------------|------------------------------------|----------------------------------------------|
| Interface          | CLI (`python backend/run.py`)     | Streamlit web UI                              |
| LLM                | Groq                               | Groq (unchanged)                              |
| News research      | Tavily + Guardian search APIs      | Groq's own knowledge (no external search key) |
| Storage            | Cloudflare R2 (S3-compatible)      | Local filesystem (`blogboard/data/blogs/`)    |
| Prompt management  | Opik (optional, with fallback)     | Removed — always uses local fallback prompts  |
| Error tracking     | Sentry (optional)                  | Removed                                       |
| Frontend website    | Static GitHub Pages site (`web/`) | Not included — use the Streamlit Library tab, or copy `data/blogs/` into your own static site later |

This keeps the exact same agent logic (topic selection, generation prompts,
validator review/revision loop) — only the infrastructure around it changed.

## License

This project is licensed under the MIT License — see the `LICENSE` file from
the original repository for details.
