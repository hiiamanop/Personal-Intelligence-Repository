# PIR Specialist Agents

These subagents cover focused work that should not run on every task. The primary agent decides when to invoke them.

- `reasoning-analyst` evaluates decisions, assumptions, and trade-offs.
- `writing-editor` rewrites text in Ahmad's style.
- `knowledge-researcher` finds and evaluates external evidence.
- `quality-evaluator` scores output against PIR rubrics.
- `intelligence-curator` proposes memory candidates for owner validation.

All five are read-only for files and shell. The researcher and curator may use the PIR MCP evidence and memory proposal tools. None of them can approve memory.

Use a specialist when its capability is actually needed. Do not create a chain of agents for a simple task.
