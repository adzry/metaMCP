const express = require('express');
const path = require('path');

// Create Express app
const app = express();
const PORT = process.env.PORT || 3000;

// Middleware to parse JSON request bodies
app.use(express.json());

// Serve the static front‑end files from the `public` directory
app.use(express.static(path.join(__dirname, 'public')));

/**
 * Helper function to fetch from a third‑party API.  Each model handler calls this
 * function with the appropriate URL, headers and payload.  It returns an
 * object with either a `result` containing the assistant's reply or an
 * `error` describing what went wrong.
 */
async function callModel({ url, headers, body }) {
  try {
    const response = await fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      const text = await response.text();
      return { error: `Upstream returned status ${response.status}: ${text}` };
    }
    const data = await response.json();
    return { result: data };
  } catch (err) {
    return { error: err.message };
  }
}

/**
 * POST /api/glm
 *
 * Calls Z.AI's GLM‑4.6 model using the Z.AI REST API.  Expects a JSON body
 * containing a `prompt` field.  Requires the environment variable
 * `ZAI_API_KEY` to be set.  Returns the full JSON response from Z.AI.
 */
app.post('/api/glm', async (req, res) => {
  const { prompt } = req.body;
  if (!prompt) {
    return res.status(400).json({ error: 'Missing prompt.' });
  }
  const apiKey = process.env.ZAI_API_KEY;
  if (!apiKey) {
    return res.status(500).json({ error: 'ZAI_API_KEY environment variable not set.' });
  }
  const url = 'https://api.z.ai/api/paas/v4/chat/completions';
  const headers = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${apiKey}`,
  };
  const body = {
    model: 'glm-4.6',
    messages: [
      {
        role: 'system',
        content: 'You are a helpful assistant.',
      },
      {
        role: 'user',
        content: prompt,
      },
    ],
    max_tokens: 1024,
    temperature: 0.7,
  };
  const { result, error } = await callModel({ url, headers, body });
  if (error) {
    return res.status(500).json({ error });
  }
  // Extract the assistant's message content if available
  const message = result?.choices?.[0]?.message?.content || null;
  res.json({ response: message, raw: result });
});

/**
 * POST /api/chatgpt
 *
 * Calls OpenAI's ChatGPT model via the OpenAI API.  Expects a JSON body
 * containing a `prompt` field.  Requires the environment variable
 * `OPENAI_API_KEY` to be set.  Returns the assistant's reply and the raw
 * response.
 */
app.post('/api/chatgpt', async (req, res) => {
  const { prompt } = req.body;
  if (!prompt) {
    return res.status(400).json({ error: 'Missing prompt.' });
  }
  const apiKey = process.env.OPENAI_API_KEY;
  if (!apiKey) {
    return res.status(500).json({ error: 'OPENAI_API_KEY environment variable not set.' });
  }
  const url = 'https://api.openai.com/v1/chat/completions';
  const headers = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${apiKey}`,
  };
  const body = {
    model: 'gpt-3.5-turbo',
    messages: [
      {
        role: 'system',
        content: 'You are a helpful assistant.',
      },
      {
        role: 'user',
        content: prompt,
      },
    ],
    max_tokens: 1024,
    temperature: 0.7,
  };
  const { result, error } = await callModel({ url, headers, body });
  if (error) {
    return res.status(500).json({ error });
  }
  const message = result?.choices?.[0]?.message?.content || null;
  res.json({ response: message, raw: result });
});

/**
 * POST /api/claude
 *
 * Calls Anthropic's Claude model via the Anthropic API.  Expects a JSON body
 * containing a `prompt` field.  Requires the environment variable
 * `ANTHROPIC_API_KEY` to be set.  The Anthropic API uses a slightly different
 * request format.  Returns the assistant's reply and the raw response.
 */
app.post('/api/claude', async (req, res) => {
  const { prompt } = req.body;
  if (!prompt) {
    return res.status(400).json({ error: 'Missing prompt.' });
  }
  const apiKey = process.env.ANTHROPIC_API_KEY;
  if (!apiKey) {
    return res.status(500).json({ error: 'ANTHROPIC_API_KEY environment variable not set.' });
  }
  // Anthropic uses different endpoint and structure
  // See https://docs.anthropic.com/claude/reference/messages_post for details
  const url = 'https://api.anthropic.com/v1/messages';
  const headers = {
    'Content-Type': 'application/json',
    'X-API-Key': apiKey,
    'Anthropic-Version': '2023-06-01',
  };
  const body = {
    model: 'claude-3-sonnet-20240229',
    messages: [
      {
        role: 'user',
        content: prompt,
      },
    ],
    max_tokens: 1024,
    temperature: 0.7,
  };
  const { result, error } = await callModel({ url, headers, body });
  if (error) {
    return res.status(500).json({ error });
  }
  // Anthropic returns a top‑level 'content' field for the assistant
  const message = result?.content?.[0]?.text || null;
  res.json({ response: message, raw: result });
});

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({ status: 'ok' });
});

// Fallback route: serve index.html for any unknown path (client‑side routing)
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// Start the server
app.listen(PORT, () => {
  console.log(`Server is running on http://localhost:${PORT}`);
});