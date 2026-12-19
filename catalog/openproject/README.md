# OpenProject — loft-cli First-Class Service

Deploy [OpenProject](https://www.openproject.org) project management as a
self-hosted Docker Compose stack.

## What gets deployed

| Container    | Image                      | Port | Purpose            |
|-------------|----------------------------|------|--------------------|
| openproject | openproject/openproject    | 8080 | Project management |

## Prerequisites

- A PostgreSQL instance with an empty database (e.g. `openproject`) owned
  by a dedicated role. Use `kind: postgres_ensure` to create it.

## Variables

| Variable                       | Required | Default                  |
|-------------------------------|----------|--------------------------|
| `OPENPROJECT_DB_HOST`          | yes      | `host.docker.internal`   |
| `OPENPROJECT_DB_PORT`          | no       | `5432`                   |
| `OPENPROJECT_DB_USER`          | no       | `openproject`            |
| `OPENPROJECT_DB_PASSWORD`      | yes      | —                        |
| `OPENPROJECT_DB_NAME`          | no       | `openproject`            |
| `OPENPROJECT_VERSION`          | no       | `15`                     |
| `OPENPROJECT_SECRET_KEY_BASE`  | yes      | —                        |
| `OPENPROJECT_HOST`             | no       | `localhost:8080`         |
