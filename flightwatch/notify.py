"""Windows toast (no extra modules) + optional ntfy.sh phone push."""
from __future__ import annotations

import subprocess
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

# Windows PowerShell's AppUserModelID, so toasts show up without registering our own app.
APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"


def toast(title: str, body: str, open_path: Path | None = None) -> None:
    if sys.platform != "win32":
        print(f"[notify] {title}\n{body}")
        return
    launch = f' activationType="protocol" launch="{escape(Path(open_path).resolve().as_uri())}"' if open_path else ""
    lines = "".join(f"<text>{escape(l)}</text>" for l in body.splitlines()[:3])
    xml = (f'<toast{launch} duration="long"><visual><binding template="ToastGeneric">'
           f"<text>{escape(title)}</text>{lines}</binding></visual></toast>")
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] | Out-Null;"
        "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType=WindowsRuntime] | Out-Null;"
        "$x = New-Object Windows.Data.Xml.Dom.XmlDocument; $x.LoadXml($env:FW_XML);"
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($env:FW_APP).Show("
        "[Windows.UI.Notifications.ToastNotification]::new($x))"
    )
    env = dict(__import__("os").environ, FW_XML=xml, FW_APP=APP_ID)
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                   env=env, creationflags=0x08000000, capture_output=True, timeout=30)


def ntfy(cfg: dict, title: str, body: str) -> None:
    topic = cfg.get("ntfy_topic")
    if not topic:
        return
    req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=body.encode(),
                                 headers={"Title": title.encode("ascii", "ignore").decode() or "Flight Watch",
                                          "Tags": "airplane"})
    try:
        urllib.request.urlopen(req, timeout=15).read()
    except Exception:
        pass
