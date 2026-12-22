"""Host the mcp-for-blender add-on inside headless bpy, so its MCP server works with no GUI.

The add-on refuses to start under `bpy.app.background` because Blender's timers never
fire there, so queued commands would never run. This host owns the main loop and drains
the queue itself. Localhost only. Started by mcp_up.sh.
"""
import importlib.util
import socket
import sys
import threading
import time

import bpy

# Load addon.py by path: importing the package would pull in the MCP server's own deps.
spec = importlib.util.spec_from_file_location("mcp_for_blender_addon", sys.argv[1])
addon = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = addon
spec.loader.exec_module(addon)

port = int(sys.argv[2]) if len(sys.argv) > 2 else 9876
bpy.ops.wm.read_factory_settings(use_empty=True)
srv = addon.BlenderMCPServer("localhost", port)
srv.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.socket.bind((srv.host, srv.port))
srv.socket.listen(5)
srv.running = True
srv.server_thread = threading.Thread(target=srv._server_loop, args=(srv.socket,), daemon=True)
srv.server_thread.start()
print(f"HOST READY bpy {bpy.app.version_string} on localhost:{port}", flush=True)
while srv.running:
    srv._drain_command_queue()
    time.sleep(0.05)
