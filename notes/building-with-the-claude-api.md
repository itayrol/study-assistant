# Building with the Claude API

## Basics
- Every request sends the whole conversation, because the API remembers nothing between calls. Multi-turn chat means adding each user and assistant message to the list.
- The system prompt sets Claude's role and rules.
- Temperature controls randomness: low for facts, higher for ideas.
- Streaming sends the answer piece by piece, so users see it sooner.
- Structured data: ask for JSON and check it in code.

## Prompt evaluation
An eval checks a prompt on many test cases instead of one. The workflow: write a prompt, build a test dataset (Claude can help generate it), run every case, grade the outputs, improve the prompt and run again. Grading can be code-based (checking format or exact values) or model-based (another model scores the answer).

## Prompt engineering
Be clear and direct, be specific about the output, structure long prompts with XML tags, and give examples of good answers.

## Tool use
I describe each tool with a name, description and input schema. Claude replies with a tool_use block, my code runs the function, and I send back a tool_result in the next message. Claude can use several tools in one task. Built-in tools include text editing and web search.

## RAG: retrieval augmented generation
Instead of sending a whole document, split it into chunks, find the chunks that match the question, and send only those.
- Chunking: by size, by sentence or by section headings.
- Embeddings turn text into numbers so similar meanings sit close together.
- BM25 is keyword search that rewards rare words that match.
- A multi-index pipeline combines embedding search and BM25 for better results.

## More features
Extended thinking for hard problems, image and PDF input, citations that point to the exact source text, prompt caching to make repeated long prompts cheaper and faster, code execution and the Files API.

## MCP: Model Context Protocol
A standard way to connect tools to Claude. A server offers tools, resources (data to read) and prompts (ready templates). A client connects to servers and passes them to Claude. The MCP inspector lets me test a server.

## Claude Code and computer use
Claude Code is an agent for coding in my project. Computer use lets Claude control a screen. Both can be extended with MCP servers.

## Agents and workflows
- Workflows follow steps I design: chaining (one step's output feeds the next), routing (pick a path by input type), parallelization (run parts at once and combine).
- Agents decide their own steps with tools and need a way to inspect their environment.
- Use a workflow when the steps are known, and an agent when they aren't.
