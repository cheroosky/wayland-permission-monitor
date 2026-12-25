# Wayland Permission Monitor

Compare saved desktop portal records and Flatpak sandbox policies. Useful after an app update or a screen sharing session. Works with Python 3.10+, Flatpak and a running user session.

```sh
python3 monitor.py --app spotify
python3 monitor.py --watch 30 --json
python3 monitor.py --baseline ~/.local/state/portal-baseline.json
python3 -m unittest
```

First use prints a snapshot. Following polls or runs with the same baseline show changes in record counts, including removals. The app filter affects display only. A baseline contains the full snapshot and replaces the specified file, so use a dedicated private path. No history is saved by default.

This reports policy, including explicit denials, and stored portal decisions. It cannot tell whether an app is currently recording. It omits portal document IDs and opaque data, so swaps with unchanged totals are invisible. Sandbox paths and app IDs may be sensitive. Duplicate system/user installations use the default Flatpak lookup. No permissions are modified.
