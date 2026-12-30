# Claude Platform 101

## What the Claude Platform is
The way to build Claude into my own apps through the API, using an API key from the Claude Console.

## First API call
I call messages.create with a model, a max_tokens limit and a list of messages. The answer comes back as content blocks, plus the stop reason and how many tokens were used.

## Choosing a model
Larger models are smarter and slower and cost more. Smaller ones are fast and cheap. Start with a strong model, test it on real examples, and only move to a smaller one if the results stay good.

## The agent loop
1. Send the user's request and a list of tools.
2. If Claude answers with a tool_use block, run that tool in my code.
3. Send back a tool_result block.
4. Repeat until Claude gives a final answer.
The SDK's Tool Runner can run this loop for me once I understand it.

## Tool use and thinking
A tool has a name, a description and an input schema in JSON. Extended thinking gives Claude room to reason before it answers hard problems.

## Built-in tools, Skills and MCP
Anthropic offers ready tools such as web search, web fetch and code execution. Skills package instructions and files Claude can load. MCP servers connect outside systems.

## Context management
Long-running agents fill the context window, so they need ways to stay inside it and keep costs down, such as clearing old tool results and summarising.

## Managed agents
Anthropic can run the agent loop for me. My app starts the agent and reads the stream of events as it works and reports back.

## Building with Claude Code
I can use Claude Code to write API code, as long as I review what it writes.
