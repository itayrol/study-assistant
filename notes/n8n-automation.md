# n8n: workflow automation

## What n8n is
n8n connects apps and services into automated workflows. A workflow is a chain of nodes, and data flows from one node to the next.

## Nodes
- Trigger nodes start a workflow: Manual, Schedule (run at set times), Webhook (run when a URL is called), or an app event like a new email.
- Action nodes do the work: send a message, add a row, call an API.
- The HTTP Request node calls any API that has no ready-made node.
- The Code node runs my own JavaScript or Python when no node fits.

## Data between nodes
Data moves as items, and each item is JSON. Expressions read fields from earlier nodes, like {{ $json.email }}. Pinning data lets me test a node without running the whole workflow again.

## Logic
- IF splits the flow into true and false.
- Switch sends items down one of several paths.
- Merge joins two branches back together.
- Loop Over Items handles items in small batches, which helps with API rate limits.

## Credentials
API keys and logins are saved as credentials, not typed inside nodes, so they stay out of exported workflows.

## Errors
An error workflow runs when another workflow fails, for example to send me an alert. Retry on fail helps with APIs that fail now and then.

## AI in n8n
The AI Agent node connects a language model, tools it can call, and memory of the conversation. That is the same idea as tool use with the Claude API, only built visually.

## What I took from it
Think of a process as trigger, steps and output. Handle errors on purpose, and keep secrets in credentials.
