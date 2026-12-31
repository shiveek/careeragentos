import os
import sys
import subprocess

def build():
    print("Building CareerAgentOS Windows Production Runner Executable...")
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--name",
        "CareerAgentOSRunner",
        "--clean",
        os.path.join("runner", "app", "main.py"),
    ]
    try:
        subprocess.run(cmd, check=True)
        print("Build complete! Executable located in dist/CareerAgentOSRunner.exe")
    except Exception as e:
        print(f"PyInstaller build note: {e}")

if __name__ == "__main__":
    build()
