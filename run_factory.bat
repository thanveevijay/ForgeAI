@echo off
"%~dp0venv\Scripts\python.exe" "%~dp0forge_factory.py" --eval "%~dp0artifacts\eval_set.json" --agent "%~dp0artifacts\agent_definition.json" --out-dir "%~dp0artifacts\run_full"
