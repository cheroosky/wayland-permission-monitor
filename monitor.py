"""Watch portal records and Flatpak sandbox policy without reading document paths."""

import argparse
import collections
import configparser
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path


def run(*args):
    return subprocess.check_output(
        ["flatpak", *args], text=True, timeout=20, env={**os.environ, "LC_ALL": "C"}
    )


def snapshot(call=run):
    records = collections.Counter()
    for line in call("permissions").splitlines():
        if not line.strip():
            continue
        fields = line.split("\t", 4)
        if len(fields) < 4:
            raise ValueError("Unexpected portal output")
        table, resource, app, rights = fields[:4]
        # Document IDs and restore tokens should stay private.
        kind = table + "/" + resource if table == "devices" else table
        records[(app or "(unattributed)", "portal", kind, rights)] += 1
    for app in sorted(set(call("list", "--app", "--columns=application").splitlines())):
        cfg = configparser.ConfigParser(interpolation=None, strict=False)
        cfg.optionxform = str
        cfg.read_string(call("info", "--show-permissions", app))
        for section in ("Context", "Session Bus Policy", "System Bus Policy"):
            if section not in cfg:
                continue
            for name, values in cfg[section].items():
                for value in filter(None, values.split(";")):
                    records[(app, section, name, value)] += 1
    return records


def delta(old, new):
    for key in sorted(old.keys() | new.keys()):
        if old[key] != new[key]:
            yield {
                "app": key[0],
                "source": key[1],
                "resource": key[2],
                "policy": key[3],
                "before": old[key],
                "after": new[key],
            }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--watch", type=int, metavar="SECONDS")
    p.add_argument("--app", help="filter by application ID substring")
    p.add_argument("--json", action="store_true", help="print JSON lines")
    p.add_argument(
        "--baseline", type=Path, help="compare against and update a local JSON snapshot"
    )
    a = p.parse_args()
    if a.watch is not None and a.watch < 2:
        p.error("minimum interval is 2 seconds")
    old = collections.Counter()
    try:
        initial = not (a.baseline and a.baseline.exists())
        if not initial:
            old.update(
                {tuple(row[:4]): row[4] for row in json.loads(a.baseline.read_text())}
            )
        while True:
            new = snapshot()
            now = datetime.now().astimezone().isoformat(timespec="seconds")
            for item in delta(old, new):
                if a.app and a.app.casefold() not in item["app"].casefold():
                    continue
                item.update(time=now, event="snapshot" if initial else "change")
                print(
                    json.dumps(item)
                    if a.json
                    else "{time}  {event}  {app}  {source}  {resource} = {policy}  ({before} → {after})".format(
                        **item
                    ),
                    flush=True,
                )
            if a.baseline and (initial or new != old):
                import tempfile

                with tempfile.NamedTemporaryFile(
                    mode="w", dir=a.baseline.parent, delete=False
                ) as f:
                    json.dump([list(k) + [v] for k, v in sorted(new.items())], f)
                Path(f.name).replace(a.baseline)
            old, initial = new, False
            if not a.watch:
                break
            time.sleep(a.watch)
    except KeyboardInterrupt:
        return
    except (
        OSError,
        ValueError,
        subprocess.SubprocessError,
        configparser.Error,
        IndexError,
        TypeError,
    ) as exc:
        p.exit(1, f"Snapshot failed: {exc}\n")


if __name__ == "__main__":
    main()
