"""
ZEROo Local Document Agent — Application Launcher
Starts the local air-gapped web workstation and opens your browser.
"""

import argparse
import sys
import webbrowser
import threading
import time
import socket
import urllib.request
from pathlib import Path
import os
import subprocess
import uvicorn
from rich.console import Console
from rich.panel import Panel

console = Console()

def is_port_in_use(host: str, port: int) -> bool:
    """Check if the given host:port is currently accepting TCP connections."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.6)
            return s.connect_ex((host, port)) == 0
    except Exception:
        return False

def kill_process_on_port(port: int) -> bool:
    """Find and terminate any process listening on the specified port on Windows."""
    try:
        out = subprocess.check_output(f'netstat -ano | findstr :{port}', shell=True).decode()
        pids = set()
        for line in out.strip().splitlines():
            parts = line.strip().split()
            if len(parts) >= 5 and "LISTENING" in line:
                pid = parts[-1]
                if pid.isdigit() and int(pid) != os.getpid():
                    pids.add(int(pid))
        
        killed = False
        for pid in pids:
            try:
                subprocess.run(f'taskkill /F /PID {pid}', shell=True, capture_output=True)
                killed = True
            except Exception:
                pass
        if killed:
            time.sleep(0.8)
        return killed
    except Exception:
        return False

def open_browser_when_ready(url: str, host: str, port: int):
    """Poll for the server to be ready, then launch the user's default browser."""
    for _ in range(30):
        time.sleep(0.2)
        if is_port_in_use(host, port):
            break
    time.sleep(0.4)
    webbrowser.open(url)

def main():
    parser = argparse.ArgumentParser(description="ZEROo Local Document Agent Launcher")
    parser.add_argument("command", nargs="*", default=["agent"], help="Subcommand (e.g. agent, test, restart)")
    parser.add_argument("--port", type=int, default=8765, help="Port to bind (default: 8765)")
    parser.add_argument("--restart", action="store_true", help="Force restart if port is already in use")
    parser.add_argument("--no-browser", action="store_true", help="Do not open browser automatically")
    args, _ = parser.parse_known_args()

    # The wrappers may put "agent" in front, so "pdf agent test" arrives as "agent agent test".
    words = [word.lower() for word in args.command]
    cmd = next((word for word in words if word in ("test", "restart")), "agent")

    if cmd == "test":
        import pytest
        project_root = Path(__file__).parent
        os.chdir(str(project_root))  # pytest.ini puts .pytest_tmp in the current folder
        sys.exit(pytest.main([str(project_root / "backend" / "tests"), "-v"]))

    host = "127.0.0.1"
    port = args.port
    url = f"http://localhost:{port}"

    if cmd == "restart" or args.restart:
        console.print("[dim]Menghentikan proses server lama...[/dim]")
        kill_process_on_port(port)
        time.sleep(0.5)

    # Check if server is already running on port 8765
    if is_port_in_use(host, port):
        try:
            # The page answers without the session token that /api/* needs.
            page = urllib.request.urlopen(f"http://{host}:{port}/", timeout=1.5).read().decode("utf-8", "replace")
            if "ZEROo — Local Document Agent" in page:
                console.print(Panel.fit(
                    "[bold green]ZEROo Local Document Agent sudah aktif berjalan![/bold green]\n\n"
                    f"• Alamat UI: [bold yellow]{url}[/bold yellow]\n"
                    f"• Status: [green]Online (Air-Gap Guard Aktif)[/green]\n\n"
                    "[dim]Membuka antarmuka di browser sekarang...[/dim]\n\n"
                    "[bold yellow]Tips:[/bold yellow] Jika ingin memulai ulang server secara segar, jalankan:\n"
                    "  [bold cyan]pdf restart[/bold cyan] atau [bold cyan]python run.py restart[/bold cyan]",
                    title="[bold green]ZEROo Workstation[/bold green]",
                    border_style="green"
                ))
                if not args.no_browser:
                    webbrowser.open(url)
                return
        except Exception:
            pass

    console.print(Panel.fit(
        "[bold cyan]ZEROo Local Document Agent[/bold cyan]\n"
        "[dim]Privacy-First, Local-First, AI-Agent-Driven Document Processing[/dim]\n\n"
        f"• Status: [bold green]Online (Air-Gap Active)[/bold green]\n"
        f"• Local UI: [bold yellow]{url}[/bold yellow]\n"
        f"• Network Guard: [green]Outbound Cloud Blocked by Default[/green]",
        title="[bold green]ZEROo Workstation[/bold green]",
        border_style="cyan"
    ))

    # Open browser in a separate background thread once server starts listening
    if not args.no_browser:
        threading.Thread(target=open_browser_when_ready, args=(url, host, port), daemon=True).start()

    # Ensure working directory is project root
    os.chdir(str(Path(__file__).parent))

    # Run uvicorn server
    uvicorn.run("backend.app.main:app", host=host, port=port, log_level="info")

if __name__ == "__main__":
    main()
