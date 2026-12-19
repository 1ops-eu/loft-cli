# catalog/ — First-Class Service Artifacts

This directory contains deployment artifacts for first-class catalog services. Each subdirectory maps to a named catalog entry registered in `_builtins.py` (for OSS services) or by addon registration (for commercial services).

## Structure

```
catalog/
  n8n/
    docker-compose.yml         Docker Compose stack for n8n
    templates/
      n8n.env.j2               Environment template (Jinja2)
    README.md
  openproject/
    docker-compose.yml         Docker Compose stack for OpenProject
    templates/
      openproject.env.j2       Environment template (Jinja2)
    README.md
```

## Design

- **Artifacts are real files** — not embedded Python strings or database blobs. They live here so anyone can review them in the OSS repo.
- Each service uses `kind: "stack"` with a unique `name` (e.g. `"n8n"`) that distinguishes it in the catalog registry. A stack bundles child resources (postgres_ensure, compose_project, http_check) into a single deployable unit.
- Catalog entries now include `default_resources` — a list of `ResourceTemplate` objects that define the child resources for first-class service stacks. These declare the expected resource graph (kinds, config, dependencies, and artifact references) so that tooling can materialize a complete stack scaffold.
- `catalog scaffold <name> <dir>` materializes a service's `default_resources` and associated artifacts into a local directory, giving you a ready-to-customize starting point.
- At registration time, `_load_catalog_artifacts()` in `_builtins.py` walks the service's folder and reads file contents into `ServiceArtifact` objects attached to the `CatalogEntry`.
- Artifacts flow through `loft catalog export` into the schema JSON, then to the backend and frontend where they power the stack service picker UI.
- `catalog list` shows only base spec kinds. `catalog services` shows first-class services separately.

## OSS vs Commercial Services

OSS ships with n8n and OpenProject as first-class services. Additional services (e.g. Temporal) can be registered by commercial addons (loft-cli-pro) using the same `register_catalog_entry()` mechanism with their own `catalog/` directory.

## Adding a New Service

1. Create `catalog/<service>/` with a `docker-compose.yml` and optional templates
2. Add a `README.md` describing the service
3. Register the catalog entry in `_builtins.py` with `name="<service>"` and `kind="stack"`
4. Run `make lint && make test` to verify
5. Regenerate the schema JSON: `loft-cli catalog export > backend/schemas/loft-cli-<version>.json`
