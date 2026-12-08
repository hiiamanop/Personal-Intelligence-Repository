# ADR 0001. Local-First Deployment

## Context

PIR stores personal knowledge for one user. The owner works on a Mac and uses multiple AI agents. Remote access is not required for the first version. The data is sensitive, and the cost of a security mistake is high.

## Options

1. Cloud-hosted service with a public API.
2. Local service on the owner's machine, with optional private remote access later.
3. Hybrid, with a local vault and a cloud runtime.

## Decision

Use a local-first service for the first version. FastAPI binds to localhost. SQLite and the vault live on the owner's machine. MCP runs locally. Remote access is a later, explicit decision using a private network and authentication.

## Reasons

- The smallest attack surface.
- No dependency on a cloud provider.
- Simpler backups and data ownership.
- Faster iteration for a single user.
- The vault remains usable without the service.

## Consequences

- The system is not available when the machine is off.
- Remote access requires additional design.
- The local environment must be maintained and backed up.
- Multi-user support is deferred.
- A future cloud or hybrid deployment must not change the source-of-truth model.
