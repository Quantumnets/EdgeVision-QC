"""One-command local preparation and measured evaluation."""
import subprocess, sys

def main():
    for cmd in ([sys.executable, "-m", "scripts.prepare_models"], [sys.executable, "-m", "ml.evaluate"]):
        subprocess.run(cmd, check=True)

if __name__ == "__main__": main()
