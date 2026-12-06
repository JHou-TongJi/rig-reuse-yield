"""Rebuild all figures used in the final manuscript from the released inputs."""
from pathlib import Path
import subprocess
import sys


def main():
    root=Path(__file__).resolve().parents[1]
    output=root/"results/manuscript/figures"
    for script, options in [
        ("rebuild_existing_figures.py",["--output-dir",str(output)]),
        ("plot_audit_panels.py",["--output",str(output)]),
        ("plot_replay.py",[]),
    ]:
        subprocess.run([sys.executable,str(root/"tools"/script),*options],check=True)
    for n in range(1,30):
        if not (output/f"figure_{n:02d}.png").is_file():
            raise RuntimeError(f"Missing Figure {n}")


if __name__=="__main__":
    main()
