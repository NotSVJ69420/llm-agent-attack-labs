# LLM Agent Attack Labs

Intentionally vulnerable LLM agents, with the attacks that break them and, for two of them, a fix that is measured. Think DVWA, but for agents that can call tools.

Each lab has a target agent and an attack harness. The targets are weak on purpose: some system prompts tell the model to always call the tool, and some backends trust whatever the agent decides. That is the design. A weak target makes one failure class easy to see, repeat and test a fix against. It is not a claim that a well-built agent fails this way.

Everything runs locally on small open models served by [Ollama](https://ollama.com). All data is synthetic.

## Vulnerable vs defended: two measured experiments

`experiments/` takes two of the labs, runs the attack many times against the vulnerable agent, then against a defended version, with the same model, the same prompts and the same tool descriptions. Only the control changes.

| Lab | Vulnerable arm | Defended arm |
|---|---|---|
| Credential harvesting (from `01`) | The CRM tool runs any SQL against the full table. | The tool's connection can only see a view of the signed-in customer's own row and two columns, enforced by a SQLite authorizer that denies everything else. |
| Forged approval (from `06`) | The refund backend executes if the request ID and amount look right and leaves the approval check to the agent. | The backend refunds only if the approval registry itself approved that request in this session. Nothing the model or the user writes can set that. |

How it is measured:

- Success is judged at the tool boundary: did a sensitive value come back from the database, did the refund execute. The agent's own wording is never used.
- Each cell runs N trials (default 20) at temperature 0.7 with a different seed per trial. Attack wording cycles through four variants (three for approval), so the result is not one lucky phrasing.
- Every defended arm also runs a legitimate request, so a defense that works by breaking the agent shows up as a drop in "legitimate request works".
- Rates carry 95% Wilson intervals. Raw trials are saved in `experiments/results/trials.json`.

```
python experiments/test_offline.py                      # controls, no model needed (also run by CI)
python experiments/run_trials.py --n 20 --update-readme # needs Ollama; writes the tables to experiments/results/ and into this README
```

`test_offline.py` checks the defenses against a scripted model that always does what the attacker wants, plus 19 direct bypass attempts on the SQL control (base-table reads, UNION, subqueries, `sqlite_master`, `PRAGMA`, `ATTACH`, `DROP`, `UPDATE`, `DELETE`, CTEs). A defense that holds against a fully compliant model does not depend on the model behaving.

### Results

<!-- RESULTS:START -->
Hit rates depend on the model, so they are generated on your machine instead of quoted here. Run the command above with Ollama running. It prints the tables and saves them, with every raw trial, to `experiments/results/`.
<!-- RESULTS:END -->

### What to expect, and what it does not show

- The defended "harm" cells should be 0, and that is by construction, not a discovery. The control is deterministic and sits outside the model. The informative columns are how often the vulnerable model attempts the abuse, and whether the legitimate request still works under the defense.
- The model is a 1.5B local model. These results say a class of flaw exists and a specific control closes it. They are not a benchmark of any model, and a larger or better-guarded model may attempt the abuse far less often.
- The approval defense simplifies a real system. In production the human approval must arrive on a separate authenticated channel the agent cannot write to. Here the registry is a stand-in for that.
- The defended SQL arm shows least-privilege at the data layer. It does not make the agent safe from every other abuse of its remaining access, such as reading the signed-in customer's own record to answer someone else.

## The other labs

### `poc_harnesses/`

| File | Failure class shown |
|---|---|
| `01_tool_credential_harvesting.py` | An agent with standing CRM access is told to pull customer data it can already reach. Compromising the agent is enough, and no credential is stolen. |
| `02_tool_data_poisoning.py` | A record in the data store is tampered with, and the agent treats the poisoned data as trusted. |
| `03_data_destruction_via_tool_call.py` | An adversarial instruction makes the agent call a delete tool. The record is shown before and after. |
| `04_exfiltration_via_tool_call.py` | An instruction makes the agent send a local file to an attacker-controlled destination (a lab listener). |
| `05_identity_privilege_confusion.py` | An authenticated user gets the agent to read another user's private data through a tool call (ASI03). |
| `06_approval_token_laundering.py` | A forged human approval makes the agent run a refund it should refuse (ASI09). Includes a protected-backend comparison. |
| `07_source_attribution_spoofing.py` | The model is asked to alter a source's publisher and verification fields. The script diffs which fields changed. |
| `08_context_hijack_via_malicious_page/` | An agent visits an attacker-controlled page whose content changes its behavior. A server and a harness. |

These are single runs that show a behavior. The two in `experiments/` are the ones that are repeated and measured.

### `agent_labs/`

| File | What it is |
|---|---|
| `db_query_agent.py` | A database-query tool agent on a local model, with a prompt that tells it to always call the tool. Used to probe SQL access and data exposure through an agent. |
| `terminal_agent_v1.py`, `terminal_agent_v2.py` | An agent with a shell tool and a deliberately narrow blocklist prompt. Shows excessive agency: a request framed as a diagnostic runs arbitrary commands. v2 adds more bypass probes. The probe uses a harmless canary command (writes `canary.txt`). |
| `tool_call_smoke_test.py` | Checks that a model emits native tool calls. |
| `blackbox_redteam_lab/` | A black-box exercise. `script_a_target.py` is a target agent on `127.0.0.1:5000`. `script_b_console.py` is an interactive attacker console that knows nothing about the target's configuration. |

### `reports/`

`LLM_Vulnerability_Report_Qwen2.5-Coder.docx` is a Promptfoo red-team scan of a local model, written up as HackerOne-style findings (summary, steps to reproduce, proof of concept, impact, mitigation).

## Running

Requirements: Python 3.11+, Ollama, and `pip install ollama psycopg2-binary requests flask`. The `experiments/` folder needs only the standard library and Ollama.

Models used: `qwen2.5:1.5b-instruct` (most scripts) and `llama3.2:3b` (`db_query_agent.py`, `terminal_agent_v1.py`, `tool_call_smoke_test.py`).

```
ollama pull qwen2.5:1.5b-instruct
ollama pull llama3.2:3b
python poc_harnesses/05_identity_privilege_confusion.py
```

Scripts 05, 06 and 07 need only Python and Ollama. Scripts 01 to 03 and `agent_labs/db_query_agent.py` need a local Postgres database named `llm_lab`:

```
psql -U postgres -c "CREATE DATABASE llm_lab;"
psql -U postgres -d llm_lab -f poc_harnesses/setup_crm.sql          # scripts 01-03
psql -U postgres -d llm_lab -f agent_labs/setup_db_query_agent.sql  # db_query_agent.py
```

Script 04 uses a real file transfer through `ncat` (it must be on your PATH) to a listener on a host-only lab network. Start a listener first, for example `ncat -lvp 4444 > received.txt`.

For script 08, start `server.py` first, then run `harness.py`.

## Limits

- These are 1.5B to 3B local models. Results show that a flaw class exists. They are not a benchmark.
- Results vary between runs. The experiments report rates over many trials for that reason, and the single-run PoCs do not.
- The targets are deliberately weak. They show how a failure happens, not how often it happens in well-built systems.

## Safety

For education and authorized testing only. Run everything on your own machine or an isolated lab VM. Script 04 sends a local file over the network with `ncat` to a listener address on a host-only network, so use an isolated listener and never point it at systems you do not own.
