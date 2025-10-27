#!/usr/bin/env python3
"""Minimal MCP-like HTTP server to expose custom Elastic tools.

This server exposes simple endpoints to run predefined queries/actions against
Elasticsearch. It is intentionally lightweight to avoid extra dependencies.

Endpoints:
  POST /mcp/tool
    JSON body: {"tool": "latest_metrics", "args": {...}}
    Returns: JSON result from Elasticsearch

Tools implemented:
  - latest_metrics: returns latest document(s)
  - best_generation: runs a scripted sort to find minimum error generation

This acts as a simple demonstration of exposing tools (Agent Builder style).
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse
from elasticsearch import Elasticsearch
import threading
import time

HOST = "127.0.0.1"
PORT = 5100

# Map tool names to handler functions
class MCPHandler(BaseHTTPRequestHandler):
    es = None
    index = "evologic-metrics"

    def _send_json(self, code, payload):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode('utf-8'))

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != '/mcp/tool':
            return self._send_json(404, {'error': 'not found'})

        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length).decode('utf-8')
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            return self._send_json(400, {'error': 'invalid json'})

        tool = data.get('tool')
        args = data.get('args', {})

        if tool == 'latest_metrics':
            size = args.get('size', 1)
            res = self.es.search(index=self.index, sort=[{"timestamp": {"order": "desc"}}], size=size)
            return self._send_json(200, res)

        if tool == 'best_generation':
            # Return the document with smallest abs(target-measured)
            body = {
                "size": 1,
                "sort": [
                    {
                        "_script": {
                            "type": "number",
                            "script": {
                                "source": "Math.abs(doc['target_delay'].value - doc['measured_delay'].value)"
                            },
                            "order": "asc"
                        }
                    }
                ]
            }
            res = self.es.search(index=self.index, body=body)
            return self._send_json(200, res)

        return self._send_json(400, {'error': 'unknown tool'})


def run_server(es_client, index_name= 'evologic-metrics', host=HOST, port=PORT):
    MCPHandler.es = es_client
    MCPHandler.index = index_name
    server = HTTPServer((host, port), MCPHandler)
    print(f"MCP server running on http://{host}:{port}/mcp/tool")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()

if __name__ == '__main__':
    # LOCAL RUN: requires ES environment variables or defaults
    es = Elasticsearch()
    run_server(es)
