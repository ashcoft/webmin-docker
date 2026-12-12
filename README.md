# webmin-docker

A native Docker module for [Webmin](https://webmin.com/): container status and
lifecycle, logs, images, Compose projects and system pruning, all inside the
Webmin UI and its authentication and ACL system.

The module is plain Perl, uses the Docker CLI without a shell, and validates
every value that reaches the command line.

## Which Docker UI should I use?

If you are deciding between Portainer, lazydocker and a Webmin module, they
solve different problems:

| Option | Best for | Strengths | Trade-offs |
| --- | --- | --- | --- |
| **Portainer** | Full Docker administration | Stacks, registries, volumes, networks, RBAC, secrets, Swarm, a mature UI | Separate login and user database, heavier, another service to patch |
| **lazydocker** | Terminal / SSH use | Fast keyboard-driven TUI, logs and stats | Not a web UI, no central auth or ACL, one operator at a time |
| **Dozzle** | Log viewing | Tiny, read-only live log viewer | Logs only, not management |
| **This module** | Webmin users | Native Webmin auth and ACL, quick status/actions, Compose up/down, images, logs | Focused scope; not a Portainer replacement |

**Recommendation:** keep Portainer for advanced Docker administration (it is
already running on this host) and use this module as the lightweight,
Webmin-native companion for day-to-day status, restarts, logs and Compose
lifecycle. Use Dozzle only if you want a dedicated live log viewer. Avoid
lazydocker for a shared web panel because it has no web UI or access control.

## Features

- Container list with state, health, image, status and ports
- Start, stop, restart, pause, unpause, kill and remove containers
- Live-ish log viewer with configurable line count and auto-refresh
- `docker inspect` viewer
- Image list, pull and prune
- Compose project list and `up`, `down`, `restart`, `stop`, `start`, `pull`
- System overview (client/server versions, `docker system df`) and prune actions
- Read-only mode support
- Per-user ACLs for manage, remove and Compose actions
- Local or remote Docker (`docker -H`) with optional TLS verification

## Requirements

- Webmin 2.0 or newer
- Docker CLI (`docker`) on the Webmin host
- For Compose features, Docker Compose v2 (`docker compose`) or a legacy
  `docker-compose` binary configured in the module settings

> The module talks to Docker through the CLI. If Webmin runs on a different
> machine than the Docker daemon, the `docker` CLI must still be installed on
> the Webmin host and the daemon must be reachable (see below).

## Installation

### From a `.wbm` package

Build the package:

```sh
sh tools/package.sh
```

Then in Webmin go to **Webmin → Webmin Configuration → Webmin Modules →
Install from uploaded file** and upload `dist/webmin-docker.wbm`.

### Manually

```sh
cp -r docker /usr/share/webmin/docker
chown -R root:root /usr/share/webmin/docker
chmod 755 /usr/share/webmin/docker/*.cgi
```

Then restart Webmin or reload the modules list. The module appears under
**Servers → Docker**.

## Configuration

Open the module and use **Module configuration** (the cog icon), or go to
`/config.cgi?docker`.

| Setting | Description |
| --- | --- |
| `docker_bin` | Path to the `docker` command. Empty auto-detects it. |
| `docker_host` | Value passed to `docker -H`, for example `ssh://root@192.168.1.13` or `tcp://192.168.1.13:2376`. Empty uses the local socket. |
| `compose_bin` | Path to a legacy `docker-compose` binary. Empty uses `docker compose`. |
| `docker_tls_verify` | Set `DOCKER_TLS_VERIFY=1` for a remote TLS endpoint. |
| `docker_cert_path` | Set `DOCKER_CERT_PATH` for client certificates. |
| `show_all` | Show stopped containers by default. |
| `log_lines` | Default number of log lines. |
| `allow_prune` | Allow prune actions. |
| `allow_remove` | Allow container and image removal. |

### Remote Docker

Prefer one of these over exposing the daemon on plain TCP:

- **SSH transport:** enable SSH on the Docker host and set
  `docker_host=ssh://root@192.168.1.13`. The Docker CLI uses the Webmin host's
  SSH keys.
- **TLS transport:** expose the daemon on `2376` with client certificates and
  set `docker_host=tcp://192.168.1.13:2376`, `docker_tls_verify=1` and
  `docker_cert_path=/root/.docker`.

Never expose the daemon on unauthenticated `2375`.

## Security

- Commands are executed with `IPC::Open3` and an argument list, never through
  a shell.
- Container names, image references and Compose project names are validated
  against strict patterns; values starting with `-` are rejected.
- Compose actions are limited to projects already reported by
  `docker compose ls`, and their configuration files must be absolute and
  exist.
- Actions are logged through Webmin's action log.
- `docker inspect` hides secret-like environment values (password, token,
  secret, key, credential) by default; disable `redact_secrets` to see them.
- Read-only Webmin sessions cannot change anything.
- ACLs can restrict manage, remove and Compose actions per user.

## Development

```sh
sh tools/check-perl.sh   # perl -c on every CGI and library
sh tools/package.sh      # build dist/webmin-docker.wbm
```

CI runs both checks on every push and pull request.

## Layout

```
docker/
  module.info        Webmin module metadata
  config.info        Module configuration fields
  config             Default configuration
  acl_security.pl    Per-user ACL options
  docker-lib.pl      Docker CLI helpers and validation
  index.cgi          Containers
  container.cgi      Container actions
  logs.cgi           Container logs
  inspect.cgi        docker inspect
  images.cgi         Images
  image.cgi          Image actions
  compose.cgi        Compose projects
  compose_action.cgi Compose actions
  system.cgi         Docker system and disk usage
  system_action.cgi  Prune actions
  lang/en            English strings
  help/index.html    Help page
  images/icon.svg    Module icon
```

## License

GPL-3.0. See [LICENSE](LICENSE).
