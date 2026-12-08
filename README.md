# Claude Clone UI/UX

**An open-source, Claude-style chat interface for AI coding agents.** A clean desktop and mobile web UI, modeled on the Claude app and Claude Code, that you can put in front of your own agent, local LLM or self-hosted model.

One HTML file. One small Python server. No build step, no npm, no dependencies.

![Desktop](docs/desktop.png)

<img src="docs/phone.png" width="300" alt="Phone layout">

## Features

- **Session sidebar**: every agent session in one list, with live status (working / idle / unread), pins, sections, rename, archive and search
- **Chat pane in the Claude style**: streamed answers, collapsible thinking, tool-call rows, file-edit cards with +/− diff counts, Markdown and code blocks
- **Model picker**: any number of model slots, with online/offline state
- **Permission prompts**: approve or deny an agent's actions inline
- **Attachments**: images, PDFs and files
- **Message queue**: Enter sends, Ctrl+Enter queues a message for the running task
- **Mobile layout**: a phone UI modeled on the Claude iOS app (devices, sessions, drawer, session view)
- **Light, dark and system themes**, font and density settings
- **Multiple machines**: sessions from several servers or laptops side by side

## Quick start

```bash
git clone https://github.com/truthprotectors/Claude-clone-UI-UX.git
cd Claude-clone-UI-UX
python3 demo_server.py
# open http://127.0.0.1:8300/
```

The demo server ships with sample sessions and answers every message with a scripted, streamed reply, so you can try the whole interface without an agent attached.

## Connect your own agent

Replace `demo_server.py` with a backend that serves the API below (it is about 150 lines in the demo; use it as the template). The page calls everything relative to itself under `api/`.

| Method | Path | Returns |
|---|---|---|
| GET | `api/me` | `{id, name, email}` (401 sends the user to `api/login`) |
| GET | `api/sessions` | `{sessions: [{id, title, machine, cwd, mode, created, archived, offline}]}` |
| GET | `api/status` | `{status: {<id>: {status: "running"\|"idle", last, t0}}}` |
| GET | `api/models` | `{models: [{label, sub, id, online}]}` |
| GET/POST | `api/state` | per-user UI state (pins, sections, settings) as one JSON object |
| POST | `api/rename` `api/archive` `api/restore` `api/delete` | `{id, title?}` |
| GET | `api/s/<id>/events?since=<seq>` | long-poll: `{events: [...]}` newer than `seq` |
| GET | `api/s/<id>/history?before=<t>&limit=<n>` | older events: `{events, more}` |
| POST | `api/s/<id>/send` | `{text}` |
| POST | `api/s/<id>/stop` `mode` `answer` `spawn` `upload` | stop the turn, permission mode, permission answer, new session, file upload |

**Events** each have `seq`, `t` (unix time) and `kind`:

- `hello`: first event, carrying `status`, `mode`, `model_id`, `model_label`, `ctx`
- `user` `{text}`: the user's message
- `think` `{text}`: thinking text
- `tool` `{id, name, args}`, then `tool_result` `{id, text}`
- `delta` `{text}`: a streamed piece of the answer
- `assistant` `{text}`: the final answer
- `status` `{status}`, `step` `{text}`, `todos` `{items}`
- `permission` `{id, action, args}`, `permission_answer` `{id, allow}`
- `error`, `note`

This works with any agent loop: Claude Code-style CLIs, OpenAI-compatible endpoints, Ollama, llama.cpp, vLLM, or your own.

## Files

| File | What it is |
|---|---|
| `index.html` | The whole interface (HTML, CSS and JS in one file) |
| `demo_server.py` | Demo backend with sample sessions (Python 3, stdlib only) |
| `icon.svg` | App icon |

## License

GNU Affero General Public License v3.0 (AGPL-3.0, see `LICENSE`). If you distribute a modified version or run one as a network service, you must publish your changes under the AGPL-3.0.

**Commercial license:** to use this in closed-source products or services without the AGPL obligations, contact the truthprotectors organization (open a GitHub issue titled "Commercial license").

This is an independent project, not affiliated with or endorsed by Anthropic. "Claude" is a trademark of Anthropic.

## More from truthprotectors

- **[TC Mini](https://github.com/truthprotectors/TC-Mini)** — private AI that runs entirely on your phone or PC (WebGPU in the browser, or Ollama / LM Studio). [Open it now](https://truthprotectors.github.io/TC-Mini/app/) · [weights](https://huggingface.co/truthcoder/TC-Mini)
- **[Abliterated LLM Benchmarks](https://github.com/truthprotectors/abliterated-llm-benchmarks)** — 74 open-weight models and quants on SWE-bench Verified, refusals and speed · [dataset](https://huggingface.co/datasets/truthcoder/abliterated-llm-benchmarks)
- **[Claude-clone UI/UX](https://github.com/truthprotectors/Claude-clone-UI-UX)** — open-source Claude-style chat UI for AI coding agents
