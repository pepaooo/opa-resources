# Fallback plan

Rule of thumb: **don't debug on stage.** If something breaks, say "here's what
it shows" and open the recording in `talk/recorded/`.

| Symptom | Do this |
|---|---|
| `opa: command not found` | Use Docker: `docker run --rm -v "$PWD":/w -w /w openpolicyagent/opa:1.23.0 eval ...` (same arguments). Or use the standalone binary (see `labs/00-setup`). |
| Docker isn't running / Compose fails | Show `talk/recorded/09-compose-*.txt`. Explain the architecture with the diagram in `demo/README.md`. |
| No network in the room | Nothing here needs the network once the images are pulled. Run `docker pull openpolicyagent/opa:1.23.0 python:3.12-slim` the day before. |
| Smoke test shows a FAIL | Run `cd demo && docker compose down && docker compose up -d --build`, then rerun. If it still fails, use the recordings. |
| Live edit doesn't change the result | Run `docker compose restart opa`. Then revert the edit: `git checkout labs/07-ai-agent-tools/policy.rego`. |
| A command is mistyped / quoting breaks | Copy it from `demo-script.md`, or show the recorded output. |
| Port 8080 or 8181 already in use | Stop the other process, or change the left-hand port in `demo/docker-compose.yml` (and `APP`/`OPA` for `smoke.sh`). |

## Recordings

`talk/record-fallback.sh` runs every demo and saves `talk/recorded/NN-name.txt`
(the command plus its output). Refresh them the day before, with the Compose stack
running so the `09-compose-*` files are included:

```bash
(cd demo && docker compose up -d --build)
talk/record-fallback.sh
```
