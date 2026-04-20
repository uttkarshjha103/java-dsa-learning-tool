#!/usr/bin/env python3
"""
Simple HTTP server to serve the phishing detection demo frontend
"""
import http.server
import socketserver
import os

PORT = 8080

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        super().end_headers()

# Change to the directory containing index.html
os.chdir(os.path.dirname(os.path.abspath(__file__)))

Handler = MyHTTPRequestHandler

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    print(f"")
    print(f"=" * 60)
    print(f"🛡️  Phishing Detection System - Frontend Demo")
    print(f"=" * 60)
    print(f"")
    print(f"✅ Server running at: http://localhost:{PORT}")
    print(f"")
    print(f"📂 Serving files from: {os.getcwd()}")
    print(f"")
    print(f"🌐 Open your browser and navigate to:")
    print(f"   http://localhost:{PORT}")
    print(f"")
    print(f"Press Ctrl+C to stop the server")
    print(f"=" * 60)
    print(f"")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\n🛑 Server stopped")
