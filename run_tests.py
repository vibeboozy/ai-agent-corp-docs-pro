#!/usr/bin/env python
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "pytest", "../tests/unit/test_document.py", "-v", "--tb=short"],
    cwd=r"C:\Users\iostrouh\projects\ai-projects\ai-agent-corp-docs_v2\backend",
    capture_output=True,
    text=True
)

with open(r"C:\Users\iostrouh\temp_test_output.txt", "w", encoding="utf-8") as f:
    f.write("STDOUT:\n")
    f.write(result.stdout)
    f.write("\n\nSTDERR:\n")
    f.write(result.stderr)
    f.write("\n\nReturn code: ")
    f.write(str(result.returncode))