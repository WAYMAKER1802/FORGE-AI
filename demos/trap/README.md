# Negative groundability demo

Use the unchanged HR documents, which do not contain the requested policies:

```bash
python -m forgeai.cli build --brief-file demos/trap/brief.txt --docs demos/hr/documents --auto --run-name trap_live
```

Expected (not a measured Ollama result): status `halted`, all three requested topics unsupported, no `agent_final.json`, exit code 2. Inspect `requirements.json`, `coverage.md`, `state.json`, and `report.md`. An incomplete run caused by an unavailable model is not a successful trap test.
