# LLM Multi‑Model Chat Web Application

This repository contains a simple full‑stack web application that lets you interact with multiple large language models (LLMs) from a single UI.  It uses a Node.js/Express back‑end to proxy requests to three providers—Z.AI (GLM‑4.6), OpenAI (ChatGPT), and Anthropic (Claude)—and serves a static HTML/JavaScript front‑end for the user interface.

## Features

* **Single prompt interface** – enter a message once and select which model to query.
* **Supports multiple providers**:
  * **Z.AI GLM‑4.6** via the `https://api.z.ai/api/paas/v4/chat/completions` endpoint.
  * **OpenAI ChatGPT** via the `https://api.openai.com/v1/chat/completions` endpoint (using GPT‑3.5‑Turbo by default).
  * **Anthropic Claude** via the `https://api.anthropic.com/v1/messages` endpoint (using Claude‑3 Sonnet).
* **Clean UI** – responsive design with minimal CSS and a single HTML page.
* **Environment‑based configuration** – store your API keys in a `.env` file so they are not committed to version control.

## Prerequisites

* **Node.js** (v18 or later) – the project uses the native `fetch` API available in newer Node versions.  Check your version with `node -v`.
* **npm** – used to install dependencies.  Verify installation with `npm -v`.
* API keys for each provider you intend to use:
  * **Z.AI API key** – for GLM‑4.6 access (see [Z.AI docs](https://docs.z.ai/guides/llm/glm-4.6)).
  * **OpenAI API key** – for ChatGPT models (create at [OpenAI dashboard](https://platform.openai.com/)).
  * **Anthropic API key** – for Claude (sign up at [Anthropic](https://www.anthropic.com/)).

## Setup

1. **Install dependencies**

   ```bash
   cd fullstack-llm-app
   npm install
   ```

2. **Configure environment variables**

   Copy the example environment file and populate your keys:

   ```bash
   cp .env.example .env
   # Then edit .env with your preferred editor
   ```

   Open `.env` and replace the placeholder values with your actual API keys.  You can also set a custom `PORT` if 3000 is unavailable.

3. **Run the server**

   ```bash
   npm start
   ```

   The Express server will start on `http://localhost:3000` (or your configured port).  It serves the front‑end and proxies API calls.

4. **Open the application**

   Visit `http://localhost:3000` in your browser.  You should see a text area where you can enter a prompt, choose a model, and receive responses from the selected LLM.

## Notes

* The back‑end uses `node-fetch`'s built‑in `fetch` (available in Node 18+).  If you prefer to use the official SDKs, you can replace the request logic in `server.js` with calls to the appropriate SDK (`zai-sdk`, `openai` or `anthropic`) once installed.
* Responses are returned as plain text in the UI for simplicity.  You can extend the UI to display structured data or handle streaming responses.
* Errors (such as missing API keys or upstream errors) will be displayed in the response area.  Check the server console for more detailed logs.

## License

This project is provided as‑is under the MIT License.  Feel free to extend and adapt it for your own use.