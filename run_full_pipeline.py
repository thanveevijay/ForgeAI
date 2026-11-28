import subprocess, sys, pathlib

def main():
    # Resolve paths relative to repository root
    repo_root = pathlib.Path(__file__).parent
    python_exe = pathlib.Path(sys.executable)
    forge_path = repo_root / "forge_factory.py"
    eval_path = repo_root / "artifacts" / "eval_set.json"
    agent_path = repo_root / "artifacts" / "agent_definition.json"
    out_dir = repo_root / "artifacts" / "run_full"
    cmd = [str(python_exe), str(forge_path), "--eval", str(eval_path), "--agent", str(agent_path), "--out-dir", str(out_dir)]
    print("Running pipeline:", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)
    print("STDOUT:\n", result.stdout)
    print("STDERR:\n", result.stderr)
    sys.exit(result.returncode)

if __name__ == "__main__":
    main()
