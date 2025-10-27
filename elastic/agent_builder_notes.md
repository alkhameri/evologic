Agent Builder & MCP integration notes

This project demonstrates how to register custom tools (queries/actions) using Elastic Agent Builder and expose them via a lightweight MCP-like server bundled with the project.

1) Agent Builder

- Use the Elastic Agent Builder to package custom queries and actions that call the local MCP endpoint provided by this project. The Agent Builder lets you add policies that execute queries or trigger actions.

- Example tool manifest (JSON) — this is a conceptual example showing a custom "LatestMetrics" action that calls the MCP endpoint:

```json
{
  "name": "evologic_tools",
  "tools": [
    {
      "id": "latest_metrics",
      "type": "query",
      "description": "Return the latest metrics document",
      "endpoint": "http://127.0.0.1:5100/mcp/tool",
      "method": "POST",
      "body": { "tool": "latest_metrics", "args": { "size": 1 } }
    }
  ]
}
```

Agent Builder will let you register the above as a custom tool that can be executed from Fleet or via an action. In our demo the MCP server is included at `controller/mcp_server.py`.

2) Expose custom tools using MCP

- The included `mcp_server.py` exposes a minimal endpoint `/mcp/tool`.
- The Agent Builder tool can be configured to call that endpoint to execute pre-defined queries against Elastic.

3) Example flow for the Elastic track

- Run the EvoLogic controller which will populate the `evologic-metrics` index.
- Start the MCP server (it is started automatically by `controller/main.py`, or run `python controller/mcp_server.py`).
- Register the agent/manifest via Agent Builder to call the MCP endpoint.
- Use Fleet to invoke the registered tools or configure policies that run periodically.

Notes

- This is a lightweight demonstration; on a real deployment you should secure the MCP endpoint (API keys or service tokens) and run it behind a proxy.
- The included MCP server is intentionally minimal to illustrate the concept for the hackathon submission (Elastic track). It exposes two tools: `latest_metrics` and `best_generation`.
