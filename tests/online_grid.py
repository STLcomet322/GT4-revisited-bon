#!/usr/bin/env python3
"""Compare starting-grid moves in one local lobby using pad actions, clicks and drags."""

import argparse
import configparser
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("disc", type=Path)
    parser.add_argument("--build", type=Path, default=Path("build"))
    args = parser.parse_args()
    app = args.build.resolve() / "gt4r"
    disc = args.disc.resolve(strict=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GT3R_", "GT4R_"))}
    env.update(GT4R_NET_LOOPBACK="1", SDL_AUDIODRIVER="dummy", GT4R_WINDOW="960x540")

    # Six slots, first driver to fourth. The desktop and simulated phone use
    # different logical coordinates for the same 16:9 window.
    for touch, tab, first, fourth in ((False, "270:64", "180:150", "180:320"),
                                      (True, "190:80", "180:150", "180:275")):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "config.ini"
            config.write_text("[online]\nserver =\nname = Host\n[online_cpu]\nopponents = 5\nplace = 1\n")
            keys = [
                "wait45,up,cross,wait5,right,down,shot:before",
                "cross,down,down,down,shot:pending,triangle,shot:cancel",
                "cross,down,down,down,cross,shot:pad",
                "left,left,left,shot:restored",
                f"click:{first},click:{fourth},shot:tap",
                f"drag:{fourth}:{first},shot:undo",
                f"drag:{first}:{fourth},shot:drag",
                f"up,up,up,up,left,click:{tab},wait4,quit",
            ]
            result = subprocess.run([app, disc, "--host", "--headless", "--fast", "--keys", ",".join(keys),
                                     "--shot-frame", "99999", "--shot", root / "unused.png"],
                                    cwd=root, env=dict(env, GT4R_DATA_DIR=tmp, GT4R_TOUCH="1" if touch else "0"),
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
            if result.returncode:
                raise RuntimeError(result.stdout.decode(errors="replace")[-2000:])
            settings = configparser.ConfigParser(interpolation=None)
            settings.read(config)
            assert settings.getint("online", "grid_order") == 1
            shots = {f.stem: f.read_bytes() for f in root.glob("*.png")}
            assert len({shots["before"], shots["pending"], shots["pad"]}) == 3
            assert shots["before"] == shots["cancel"] == shots["restored"] == shots["undo"]
            assert shots["pad"] == shots["tap"] == shots["drag"]
            print("Touch" if touch else "Desktop", "grid controls passed")


if __name__ == "__main__":
    main()
