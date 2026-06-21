#!/usr/bin/env python3
import http.server, socketserver, os

PORT = 5500
ROOT = os.path.dirname(os.path.abspath(__file__))

os.chdir(ROOT)

print("Serving ManualToolsSet at http://localhost:" + str(PORT))
print("  Task Tracker   -> http://localhost:" + str(PORT) + "/task_tracker/")
print("  Checklist      -> http://localhost:" + str(PORT) + "/checklist_builder/")
print("  Work Log       -> http://localhost:" + str(PORT) + "/work_log/")
print("  Mind Map       -> http://localhost:" + str(PORT) + "/mind_map/")
print("  Prompt Builder -> http://localhost:" + str(PORT) + "/prompt_builder/")
print("  World Clock    -> http://localhost:" + str(PORT) + "/world_clock/")
print("Press Ctrl+C to stop.\n")

httpd = socketserver.TCPServer(("", PORT), http.server.SimpleHTTPRequestHandler)
httpd.serve_forever()
