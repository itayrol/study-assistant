# Claude Code 101

## What Claude Code is
An AI coding agent that works inside my project. Unlike a chat, it can read files, run commands and make edits itself, asking permission along the way.

## How it works
It runs an agentic loop: gather context, take an action with a tool, look at the result, and repeat until the task is done. Everything it reads goes into the context window, which has a limit.

## Setup
It runs in the terminal, in VS Code and JetBrains, in Claude Desktop and on the web. I start it with the claude command inside my project folder.

## Permission modes
- Manual: it asks before each edit or command.
- Accept edits: it edits files without asking each time.
- Auto mode: it works with fewer interruptions.
- Plan mode: it explores and writes a plan before touching any code.

## The workflow
Explore, then plan, then code, then commit. Let it read the code first, agree on a plan, build in small steps, then review and commit.

## Managing context
- /context shows what is using the context window.
- /compact shrinks the conversation into a summary.
- /clear starts fresh for a new task.

## CLAUDE.md
A file in the project that Claude reads every session: how to run tests, code style, and rules for the project. Keep it short and true.

## Extending Claude Code
- Subagents: helpers with their own context window, for tasks like code review.
- Skills: saved instructions that Claude loads when a task matches.
- MCP servers: connect outside tools and data, like GitHub or a database.
- Hooks: scripts that run at set moments, for example to format code after every edit or to block a risky command.

## Code review
Read every change before committing it. Ask Claude to explain anything unclear.
