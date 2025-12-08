import express from "express";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import * as z from "zod/v4";

// -----------------------------
// Config & low-level GitHub helper
// -----------------------------
const GITHUB_TOKEN = process.env.GITHUB_TOKEN;
if (!GITHUB_TOKEN) {
  console.error("Missing GITHUB_TOKEN env var. Set it before starting the server.");
  process.exit(1);
}

const GITHUB_API = "https://api.github.com";

/**
 * Minimal GitHub REST client.
 */
async function gh(path, method = "GET", body) {
  const res = await fetch(`${GITHUB_API}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "User-Agent": "mcp-github-ci-cd"
    },
    body: body ? JSON.stringify(body) : undefined
  });

  const text = await res.text();
  if (!res.ok) {
    throw new Error(`GitHub API error ${res.status}: ${text}`);
  }
  return text ? JSON.parse(text) : null;
}

// -----------------------------
// MCP server instance
// -----------------------------
const server = new McpServer({
  name: "github-ci-cd",
  version: "1.0.0"
});

// Helper: wrap handler -> MCP response
function wrap(handler) {
  return async (args) => {
    const data = await handler(args);
    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(data, null, 2)
        }
      ],
      structuredContent: data
    };
  };
}

// -----------------------------
// 1) Repos
// -----------------------------

server.registerTool(
  "github_list_repos",
  {
    title: "List personal repositories",
    description: "List repositories visible to the authenticated user.",
    inputSchema: {
      visibility: z.enum(["all", "public", "private"]).optional()
    },
    outputSchema: z.any()
  },
  wrap(async ({ visibility }) => {
    const params = new URLSearchParams();
    if (visibility) params.set("visibility", visibility);
    const query = params.toString();
    return gh(`/user/repos${query ? `?${query}` : ""}`);
  })
);

server.registerTool(
  "github_get_repo",
  {
    title: "Get repository info",
    description: "Get detailed information about a repository owner/repo.",
    inputSchema: {
      owner: z.string(),
      repo: z.string()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo }) => {
    return gh(`/repos/${owner}/${repo}`);
  })
);

// -----------------------------
// 2) Branches & refs
// -----------------------------

server.registerTool(
  "github_list_branches",
  {
    title: "List branches",
    description: "List branches in a repository.",
    inputSchema: {
      owner: z.string(),
      repo: z.string()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo }) => {
    return gh(`/repos/${owner}/${repo}/branches`);
  })
);

server.registerTool(
  "github_create_branch",
  {
    title: "Create branch",
    description:
      "Create a new branch from a base commit SHA using Git refs.",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      new_branch: z.string().describe("Name of the new branch, e.g. feature/foo"),
      base_sha: z.string().describe("SHA of the commit to branch from")
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, new_branch, base_sha }) => {
    const body = {
      ref: `refs/heads/${new_branch}`,
      sha: base_sha
    };
    // POST /repos/{owner}/{repo}/git/refs
    return gh(`/repos/${owner}/${repo}/git/refs`, "POST", body);
  })
);

// -----------------------------
// 3) Files (contents API)
// -----------------------------

server.registerTool(
  "github_get_file",
  {
    title: "Get file contents",
    description:
      "Read a file from a repo using the contents API (base64 encoded content).",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      path: z.string().describe("Path to the file in the repo, e.g. .github/workflows/ci.yml"),
      ref: z.string().optional().describe("Branch, tag, or commit SHA. Default: default branch.")
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, path, ref }) => {
    const params = new URLSearchParams();
    if (ref) params.set("ref", ref);
    const query = params.toString();
    return gh(`/repos/${owner}/${repo}/contents/${encodeURIComponent(path)}${query ? `?${query}` : ""}`);
  })
);

server.registerTool(
  "github_put_file",
  {
    title: "Create or update file",
    description:
      "Create or update a file via the contents API. Content is UTF-8 text; the tool base64-encodes it.",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      path: z.string(),
      message: z.string().describe("Commit message"),
      content: z.string().describe("Raw text content (will be base64 encoded)"),
      branch: z.string().optional().describe("Target branch (default: repo default branch)"),
      sha: z.string().optional().describe("Existing file SHA when updating")
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, path, message, content, branch, sha }) => {
    const body = {
      message,
      content: Buffer.from(content, "utf8").toString("base64"),
      ...(branch ? { branch } : {}),
      ...(sha ? { sha } : {})
    };
    // PUT /repos/{owner}/{repo}/contents/{path}
    return gh(`/repos/${owner}/${repo}/contents/${encodeURIComponent(path)}`, "PUT", body);
  })
);

// -----------------------------
// 4) Issues
// -----------------------------

server.registerTool(
  "github_list_issues",
  {
    title: "List issues",
    description: "List issues in a repository.",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      state: z.enum(["open", "closed", "all"]).optional()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, state }) => {
    const params = new URLSearchParams();
    if (state) params.set("state", state);
    const query = params.toString();
    return gh(`/repos/${owner}/${repo}/issues${query ? `?${query}` : ""}`);
  })
);

server.registerTool(
  "github_create_issue",
  {
    title: "Create issue",
    description: "Create a new issue in a repository.",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      title: z.string(),
      body: z.string().optional(),
      labels: z.array(z.string()).optional(),
      assignees: z.array(z.string()).optional()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, title, body, labels, assignees }) => {
    const payload = {
      title,
      ...(body ? { body } : {}),
      ...(labels ? { labels } : {}),
      ...(assignees ? { assignees } : {})
    };
    return gh(`/repos/${owner}/${repo}/issues`, "POST", payload);
  })
);

server.registerTool(
  "github_update_issue",
  {
    title: "Update issue",
    description: "Update an existing issue (title, body, state, etc.).",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      issue_number: z.number(),
      title: z.string().optional(),
      body: z.string().optional(),
      state: z.enum(["open", "closed"]).optional(),
      labels: z.array(z.string()).optional(),
      assignees: z.array(z.string()).optional()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, issue_number, ...rest }) => {
    return gh(`/repos/${owner}/${repo}/issues/${issue_number}`, "PATCH", rest);
  })
);

// -----------------------------
// 5) Pull requests
// -----------------------------

server.registerTool(
  "github_list_pull_requests",
  {
    title: "List pull requests",
    description: "List pull requests in a repository.",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      state: z.enum(["open", "closed", "all"]).optional()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, state }) => {
    const params = new URLSearchParams();
    if (state) params.set("state", state);
    const query = params.toString();
    return gh(`/repos/${owner}/${repo}/pulls${query ? `?${query}` : ""}`);
  })
);

server.registerTool(
  "github_create_pull_request",
  {
    title: "Create pull request",
    description:
      "Create a pull request from head branch to base branch in a repo.",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      title: z.string(),
      head: z.string().describe("Branch name or owner:branch for the source"),
      base: z.string().describe("Branch name for the target"),
      body: z.string().optional(),
      draft: z.boolean().optional()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, title, head, base, body, draft }) => {
    const payload = {
      title,
      head,
      base,
      ...(body ? { body } : {}),
      ...(typeof draft === "boolean" ? { draft } : {})
    };
    return gh(`/repos/${owner}/${repo}/pulls`, "POST", payload);
  })
);

server.registerTool(
  "github_merge_pull_request",
  {
    title: "Merge pull request",
    description: "Merge a pull request by number.",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      pull_number: z.number(),
      commit_title: z.string().optional(),
      commit_message: z.string().optional(),
      merge_method: z.enum(["merge", "squash", "rebase"]).optional()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, pull_number, commit_title, commit_message, merge_method }) => {
    const payload = {
      ...(commit_title ? { commit_title } : {}),
      ...(commit_message ? { commit_message } : {}),
      ...(merge_method ? { merge_method } : {})
    };
    return gh(`/repos/${owner}/${repo}/pulls/${pull_number}/merge`, "PUT", payload);
  })
);

// -----------------------------
// 6) GitHub Actions: workflows & runs
// -----------------------------

server.registerTool(
  "github_list_workflows",
  {
    title: "List workflows",
    description: "List GitHub Actions workflows in a repository.",
    inputSchema: {
      owner: z.string(),
      repo: z.string()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo }) => {
    return gh(`/repos/${owner}/${repo}/actions/workflows`);
  })
);

server.registerTool(
  "github_list_workflow_runs",
  {
    title: "List workflow runs",
    description:
      "List runs for a given workflow (by numeric ID or filename).",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      workflow_id: z.string().describe("Workflow ID or filename, e.g. ci.yml")
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, workflow_id }) => {
    return gh(
      `/repos/${owner}/${repo}/actions/workflows/${workflow_id}/runs?per_page=20`
    );
  })
);

server.registerTool(
  "github_dispatch_workflow",
  {
    title: "Dispatch workflow",
    description:
      "Trigger a workflow_dispatch event for a workflow. The workflow file must support `on: workflow_dispatch`.",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      workflow_id: z.string().describe("Workflow ID or filename, e.g. ci.yml"),
      ref: z.string().describe("Git ref (branch/tag) to run on, e.g. main"),
      inputs: z.record(z.string(), z.string()).optional()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, workflow_id, ref, inputs }) => {
    const payload = {
      ref,
      ...(inputs ? { inputs } : {})
    };
    return gh(
      `/repos/${owner}/${repo}/actions/workflows/${workflow_id}/dispatches`,
      "POST",
      payload
    );
  })
);

server.registerTool(
  "github_rerun_workflow_run",
  {
    title: "Re-run workflow run",
    description: "Re-run an existing workflow run by run ID.",
    inputSchema: {
      owner: z.string(),
      repo: z.string(),
      run_id: z.number()
    },
    outputSchema: z.any()
  },
  wrap(async ({ owner, repo, run_id }) => {
    return gh(
      `/repos/${owner}/${repo}/actions/runs/${run_id}/rerun`,
      "POST",
      {}
    );
  })
);

// -----------------------------
// HTTP transport wiring (Streamable HTTP)
// -----------------------------

const app = express();
app.use(express.json());

app.post("/mcp", async (req, res) => {
  // Create a new transport per request, per SDK docs.
  const transport = new StreamableHTTPServerTransport({
    sessionIdGenerator: undefined,
    enableJsonResponse: true
  });

  res.on("close", () => {
    transport.close();
  });

  await server.connect(transport);
  await transport.handleRequest(req, res, req.body);
});

const port = parseInt(process.env.PORT || "3000", 10);
app
  .listen(port, () => {
    console.log(`GitHub MCP CI/CD server running at http://localhost:${port}/mcp`);
  })
  .on("error", (error) => {
    console.error("Server error:", error);
    process.exit(1);
  });