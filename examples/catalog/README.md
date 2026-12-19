# loft-cli catalog — feature catalog introspection

The `loft-cli catalog` commands let you introspect the full catalog of spec
kinds and first-class services registered in loft-cli (including any installed addon kinds).

## Commands

### catalog list

Print a table of all registered base spec kinds with short descriptions:

```
$ loft-cli catalog list
Kind                Description
bootstrap           Harden a fresh Debian/Ubuntu host ...
service             Install and configure services ...
file_template       Render Jinja2 templates and upload managed config files ...
compose_project     Deploy a Docker Compose project ...
stack               Group related resources into a deployable boundary ...
http_check          GET-only HTTP readiness probe ...
backup_job          Host-local backup operations with retention ...
systemd_unit        Deploy and manage a host-native systemd service ...
systemd_timer       Deploy scheduled execution via systemd timers ...
postgres_ensure     Ensure PostgreSQL resources exist ...
package             Install or remove system packages ...
```

### catalog services

Print a table of first-class service entries — curated deployments of base kinds
that ship with deployment artifacts (docker-compose.yml, env templates, etc.):

```
$ loft-cli catalog services
Name                Kind                Artifacts   Description
n8n                 stack               2           n8n workflow automation ...
openproject         stack               2           OpenProject project management ...
```

Services are distinct from base kinds: they reuse a base kind's schema (e.g.
`stack`) but provide curated step templates, outputs, and deployment
artifacts. Each service is a stack that bundles child resources (postgres_ensure,
compose_project, http_check) into a single deployable unit. Additional services
can be registered by addons.

### catalog show <kind>

Print detailed field information, step templates, and outputs for a single kind
or service:

```
$ loft-cli catalog show bootstrap
Name: bootstrap
Kind: bootstrap
Harden a fresh Debian/Ubuntu host: SSH hardening, firewall, admin user setup...

Fields:
  meta.name                      str          (required)  Human-readable name for this spec...
  host.address                   str          (required)  Public IP address or DNS hostname...
  ...

Steps:
  apt_update                     Refresh apt package index
  install_packages               Install baseline packages (ufw, wireguard, etc.)
  create_admin_user              Create admin user and add to sudo/docker groups
  ...
  (pass --code to show shell command templates)

Outputs:
  ssh_alias
    SSH Host alias to connect to this host after bootstrap.
    Example: ssh {provider}--{host.name}  # e.g. ssh hetzner--dev-vps
```

Add `--code` (or `-c`) to see the shell command template that each step executes.
Placeholder tokens use Jinja-style `{{dotted.field.path}}` (e.g. `{{admin_user.name}}`,
`{{ssh.port}}`) that map to the kind's own spec fields. Downstream consumers (the
1ops website SpecEditor, docs renderers) interpolate real values against these
tokens; the CLI itself prints them verbatim.

Add `--artifacts` to include the contents of service artifacts in the output:

```
$ loft-cli catalog show n8n --artifacts
```

```
$ loft-cli catalog show bootstrap --code
...
Steps:
  apt_update  Refresh apt package index
    | apt-get update -y

  create_admin_user  Create admin user account
    | adduser --disabled-password --gecos '' {{admin_user.name}}

  configure_ssh_port  Set custom SSH port in sshd_config
    condition: {'not': {'field': 'ssh.port', 'equals': 22}}
    | cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak
    | sed -i 's/^#\?Port .*/Port {{ssh.port}}/' /etc/ssh/sshd_config
  ...
```

If the kind is unknown, the command exits non-zero with a clear error:

```
$ loft-cli catalog show unknown-kind
Unknown kind: 'unknown-kind'
Run 'loft-cli catalog list' to see all available kinds.
```

### catalog scaffold <name> <dir>

Materialize a service's default resources and artifacts into a local directory,
giving you a ready-to-customize starting point for a stack deployment:

```
$ loft-cli catalog scaffold n8n ./my-n8n/
Scaffolded n8n into ./my-n8n/
  docker-compose.yml
  templates/n8n.env.j2
  spec.yaml
```

The generated `spec.yaml` contains the service's `default_resources` pre-filled
with placeholder values. Edit it to match your environment, then deploy with
`loft-cli apply spec.yaml`.

### catalog export

Serialize all catalog entries — including step templates with code blocks — to
JSON for machine-readable consumption:

```
$ loft-cli catalog export | python -m json.tool
{
  "kinds": [
    {
      "name": "bootstrap",
      "kind": "bootstrap",
      "description": "Harden a fresh Debian/Ubuntu host ...",
      "fields": [
        {"name": "host.address", "type": "str", "required": true, "description": "..."}
      ],
      "step_templates": [
        {
          "id": "apt_update",
          "description": "Refresh apt package index",
          "condition": null,
          "code_block": "apt-get update -y"
        }
      ],
      "outputs": [
        {"name": "ssh_alias", "description": "...", "example": "..."}
      ],
      "artifacts": []
    },
    {
      "name": "n8n",
      "kind": "stack",
      "description": "n8n workflow automation ...",
      "artifacts": [
        {"path": "docker-compose.yml", "description": "Docker Compose stack", "content": "..."},
        {"path": "templates/n8n.env.j2", "description": "Environment template", "content": "..."}
      ],
      ...
    },
    ...
  ]
}
```

## Addon extension

External addons can register their own catalog entries. Entries registered by
addons appear after the built-in kinds in all catalog commands:

```python
# In my_addon/register.py:
from loft_cli_core.registry import register_catalog_entry, CatalogEntry, OutputTemplate

def register():
    register_catalog_entry("custom_deploy", CatalogEntry(
        name="custom_deploy",
        kind="custom_deploy",
        description="Custom deployment via external addon.",
        outputs=[
            OutputTemplate(
                name="deploy_url",
                description="Public URL of the deployed application.",
                example="https://myapp.example.com",
            ),
        ],
    ))
```

After installing the addon:
```
$ loft-cli catalog list
Kind            Description
...
custom_deploy   Custom deployment via external addon.
```
