# n8n — loft-cli First-Class Service

Deploy [n8n](https://n8n.io) workflow automation as a self-hosted Docker
Compose stack.

## What gets deployed

| Container | Image      | Port | Purpose                    |
|-----------|------------|------|----------------------------|
| n8n       | n8nio/n8n  | 5678 | Workflow automation server |

## Prerequisites

- A PostgreSQL instance with an empty database (e.g. `n8n`) owned by a
  dedicated role. Use `kind: postgres_ensure` to create it.

## Variables

| Variable              | Required | Default                  |
|-----------------------|----------|--------------------------|
| `N8N_DB_HOST`         | yes      | `host.docker.internal`   |
| `N8N_DB_PORT`         | no       | `5432`                   |
| `N8N_DB_USER`         | no       | `n8n`                    |
| `N8N_DB_PASSWORD`     | yes      | —                        |
| `N8N_DB_NAME`         | no       | `n8n`                    |
| `N8N_VERSION`         | no       | `1.64.3`                 |
| `N8N_ENCRYPTION_KEY`  | yes      | —                        |
| `N8N_WEBHOOK_URL`     | no       | `http://localhost:5678`  |
