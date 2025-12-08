import express from 'express';
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StreamableHTTPServerTransport } from '@modelcontextprotocol/sdk/server/streamableHttp.js';

// Environment variables for remote MCP servers
const CLOUD_MCP_URL = process.env.CLOUD_MCP_URL || 'http://localhost:8000/mcp';
const GITHUB_MCP_URL = process.env.GITHUB_MCP_URL || 'http://localhost:3000/mcp';
const LANGGRAPH_MCP_URL = process.env.LANGGRAPH_MCP_URL || 'http://localhost:8000/mcp';

// Create MCP gateway server
const server = new McpServer({ name: 'mcp-gateway', version: '1.0.0' });

// Register remote MCPs; these names become prefixes clients can call.
server.registerRemoteMcp('cloud', CLOUD_MCP_URL);
server.registerRemoteMcp('github', GITHUB_MCP_URL);
server.registerRemoteMcp('langgraph', LANGGRAPH_MCP_URL);

// HTTP server setup
const app = express();
app.use(express.json());

app.post('/mcp', async (req, res) => {
  const transport = new StreamableHTTPServerTransport({ enableJsonResponse: true });
  // Close transport on finish
  res.on('close', () => {
    transport.close();
  });
  await server.connect(transport);
  await transport.handleRequest(req, res, req.body);
});

const port = parseInt(process.env.PORT || '8080', 10);
app.listen(port, () => {
  console.log(`MCP Gateway running at http://localhost:${port}/mcp`);
});