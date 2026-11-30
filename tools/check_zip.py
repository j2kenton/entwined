"""Extract a release ZIP, check its launcher, and play every quick taste from it."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def check(path):
    # Import the robot by an absolute path, then let it import the extracted game.
    tools = Path(__file__).resolve().parent
    with TemporaryDirectory(prefix="entwined-zip-") as tmp:
        root = Path(tmp) / "entwined"
        with ZipFile(path) as archive:
            archive.extractall(tmp)
            mode = (archive.getinfo("entwined/play.sh").external_attr >> 16) & 0o777
        if not mode & 0o111:
            raise RuntimeError("play.sh in the ZIP is missing its execute permission")
        if os.name == "nt":
            launcher = ["cmd.exe", "/d", "/c", "play.bat"]
        else:
            (root / "play.sh").chmod(mode)
            launcher = ["./play.sh"]

        result = subprocess.run(launcher + ["--help"], cwd=root, capture_output=True, text=True, check=True)
        if "--trial" not in result.stdout:
            raise RuntimeError("The launcher did not show the game's help: " + result.stdout)
        print(f"{sys.platform}: {result.stdout.splitlines()[0]}", flush=True)

        # Load the package before playtest adds the source checkout to sys.path.
        taste = """
from pathlib import Path
import sys
root = Path.cwd().resolve()
sys.path.insert(0, str(root))
import game
if not Path(game.__file__).parent.samefile(root / 'game'):
    raise RuntimeError(f'The robot loaded {game.__file__}, expected the game in {root}')
sys.path.insert(0, sys.argv[1])
import playtest
from game import rules as R
for hero in R.ORDER:
    for scale in (1, 2):
        game, _ = playtest.run_trial(hero, scale, 1)
        print(hero, 'scale', scale, 'losses:', game.st.losses, flush=True)
"""
        subprocess.run([sys.executable, "-c", taste, str(tools)], cwd=root, check=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python tools/check_zip.py PATH.zip")
    check(sys.argv[1])
