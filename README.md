# Olympus

Olympus is the portable Docker Compose orchestrator for FAFAR services. Its workspace is discovered from this checkout, so commands work regardless of the current directory. See [README.workspace.md](README.workspace.md) for the workspace overview.

## Commands

The CLI follows the shape `olymctl <ambiente> [--remote] <comando> [flags]`. An environment selects the Compose stack; `--remote` runs the command on that environment's configured remote host. The same remote modifier is also accepted after the command for compatibility.

```sh
olymctl dev up [app|reverse-proxy|postgres-db|mongo-db|mysql-db] [--no-pull] [--branch NAME] [--commit SHA]
olymctl prod up [app] [--no-pull] [--branch NAME] [--commit SHA]
olymctl prod up --prepare-only
olymctl prod rollback APP [--commit SHA]
olymctl dev status
olymctl prod status
olymctl dev ports
olymctl prod ports
olymctl prod --remote up [app] [--no-pull]
olymctl prod --remote up --prepare-only
olymctl prod --remote rollback APP [--commit SHA]
olymctl prod --remote status
olymctl prod --remote ports
olymctl history
olymctl down dev|prod [app]
```

In dev, `olymctl dev up postgres-db`, `olymctl dev up mongo-db` and `olymctl dev up mysql-db` start an individual database service without changing app checkouts.
`reverse-proxy` is also available as an app target: `olymctl dev up reverse-proxy --no-pull`.

The remote production endpoint is currently hardcoded in `olymctl` as `root@150.164.110.1:10022`. Configure the SSH key locally, matching that host in `~/.ssh/config`:

```sshconfig
Host 150.164.110.1
  User root
  IdentityFile ~/.ssh/<private-key>
```

The remote VM must have `olymctl` available on `PATH` (install it once from the server checkout with `sudo ./scripts/install-path.sh`). `status` and `ports` work for both `dev` and `prod` locally. Remote execution currently targets only production; `dev --remote` is not configured yet.

The CLI does not yet have a command to define remote environments. Adding remote environment configuration is a later step; for now the production user, host, and port stay hardcoded in the script, while the SSH key remains in the operator's SSH config.

Unless `--no-pull` is used, `up` first fetches Olympus `origin/main`. If Olympus advances, the CLI switches to that revision and re-executes the same `up` command before preparing application repositories. A dirty Olympus checkout or local commits absent from `origin/main` stop the update. `--no-pull` skips Git updates for both Olympus and the applications. A remote production `up` performs the same Olympus update on the server before invoking its refreshed CLI.

```sh
olymctl prod --remote up
olymctl prod --remote up escuta --no-pull
olymctl prod --remote rollback escuta
olymctl prod --remote rollback escuta --commit abc1234
olymctl dev status
olymctl prod --remote status
olymctl prod --remote ports
```

`status` prints a one-time container snapshot with CPU and RAM usage, health, state, network I/O, and block I/O. Network and block I/O are cumulative since each container started; stopped containers have no live resource sample. `ports` lists ports declared inside each container and host-to-container port mappings. A declared internal port does not prove that an application is listening on it.

`up --prepare-only` syncs the production source checkouts, including the reverse proxy, and prepares app `.env` files from their tracked examples without running Compose. Use it to provision private first-deploy `.env.production` files before the first start.

The first `up` prepares missing checkouts from `apps.tsv` and the reverse proxy, creates `.env` only from a repository's `.env.example`, copies `README.workspace.md` to the workspace root, and then starts the selected Compose services. Missing or placeholder settings stop startup for the affected app.

Compose and repository inventory are initial migration choices based on `current-infra/services-infra`. Review service-specific database variables, health checks, secrets, proxy routes, and data migration before production use. The legacy stack combines application configuration in one root `.env`; this orchestrator deliberately does not carry that file forward.


## Production log rotation

Production container stdout/stderr uses `json-file`, with ten files of
100,000,000 bytes each (1 GB per service container), configured in
`compose.logging.yaml`. Docker removes the oldest file on rotation. HTTP access
logs written separately by Caddy retain their existing policy.

After committing and pushing Olympus, apply the policy to existing running
services with `olymctl prod --remote up --logging-only`. This recreates running
services one at a time using their exact current image IDs, without building,
pulling application code/images, starting stopped services, or running setup
jobs. It refuses unrelated Compose configuration drift before changing services,
and waits for previously healthy containers to become healthy again. Stopped
services receive the policy on their next normal deployment. Existing container
logs disappear on recreation; preserve any diagnostic history needed beforehand.
If an old running image is unavailable locally, that service is deferred while
available services are rotated. After explicitly reviewing and approving image
changes, add `--allow-current-images` to use the configured local images for
those services; this option still never builds or pulls images.

## Recovering stopped production services

Use `olymctl prod --remote up --recover-stopped` after fixing a shared dependency
or disk issue. It recreates only failed/stopped continuous containers whose
restart policy is `always` or `unless-stopped`, using installed images and the
current Compose configuration (including log rotation). It never builds/pulls
images, starts dependencies, recreates running containers, or reruns one-shot
initializers. Successful `*-setup` and `*-model-setup` containers should remain
exited with code 0. Check application health after the command returns.

## Escuta project rename

Escuta now uses `git@github.com:suportefafar/escuta.git`, the `escuta/` checkout,
and the `escuta` Compose service. `up escuta` (including remote production)
migrates an existing clean `escuta-website/` checkout before preparing the app,
preserving its private env files, configuration and attachments. Python 3 is
required for this one-time transition. The command refuses conflicting paths,
uncommitted legacy changes, unexpected origins or duplicate override services.

The same supported workflow updates the service and checkout paths in a private
production override and keeps a mode-0600 backup. External legacy storage paths
and database names remain intact. Rollback lookup also recognizes historical
deployment records under the old service name. The cleanup overlay keeps the
retired service names disabled. Deploy the app, Olympus and reverse-proxy
revisions together through `olymctl prod --remote up escuta`.

## Current checkout readiness

The verified app repositories are checked out beside Olympus. Rails serves `intranet.farmacia.local` and `intranet-stage.farmacia.local` in development, and the matching `.ufmg.br` hosts in production. WordPress serves the legacy `intranet-legacy.farmacia.local` and `intranet-legacy.farmacia.ufmg.br` hosts. The app manifest supports an optional environment scope for applications that are not deployed everywhere. No deployable institutional repository origin was found in the supplied inventory. The institutional and Intranet WordPress sites are provided by the Compose overlays using operator-supplied content paths and database credentials.

To refresh either production WordPress container, use `olymctl prod --remote up institutional-website` or `olymctl prod --remote up intranet-website` after committing and pushing the Olympus change. The production image combines the official WordPress Apache image with the PHP 8.3.36 CLI, Apache module and OPcache from the official patched PHP image. Both bases are pinned by digest. PHP 8.3.36 fixes CVE-2026-109618 and CVE-2026-109619. The image also disables session upload progress in PHP configuration before request parsing as the upstream mitigation for CVE-2026-115560 until a fixed PHP release is available. The command builds and validates the image before recreating the service, then checks the running container's PHP version and upload progress setting. WordPress files remain on their configured bind mounts; these services have no separate Git checkout.

Every runnable app has a root `.env.example`, a local ignored `.env`, and build-context exclusions for env files and private key material. Replace `__REQUIRED__` entries with operator-provided values. Commit the reviewed templates and ignore rules in each application before a normal pull-enabled `up`; use `--no-pull` to run the local configuration while it remains uncommitted. Do not use the legacy WordPress database volume with the new stack until its backup and migration are planned.

## Production server overrides

The separate Nextcloud host is updated with `./olymctl prod --remote up nextcloud`.
Its versioned [server layout and operations guide](../cloud/README.md) is the
source for paths, persistent volumes, local-only configuration and checks.
This command uses the pushed `cloud` repository to build a PHP 8.5.12 image,
then applies its versioned Compose overlay to the existing Nextcloud stack.
It transfers the reviewed commit to a separate Git checkout over SSH because
the Nextcloud host has no GitHub credentials.
It leaves the production Cloud checkout and its local changes untouched and
checks the app health and PHP version after the update.

`olymctl prod` also loads `compose.prod.local.yaml` when present. This file is ignored by Git and may contain server-specific paths, imported runtime configuration and database image versions. Keep it mode 0600 and back it up with the server secrets. The `production/` directory is also private to the server.

Olympus is an orchestrator and has no container of its own. It brings together the application, database, and reverse-proxy services. The Caddy Compose fragments, Docker build, routes, TLS settings, and access logs live in the sibling `reverse-proxy/` repository. `olymctl` includes that repository's `compose.olympus.yaml` and environment overlay in the same Compose project so Caddy can reach application containers over the shared `edge` network. The proxy repository owns its TLS certificate path in `reverse-proxy/.env`.

For a migration, restore logical dumps into fresh database storage before starting apps. Keep the source database major versions for the initial restore (`MYSQL_IMAGE` can select the existing MySQL version). Preserve Rails secrets and Hermes encryption keys associated with the imported data. A VM running MongoDB must expose AVX CPU instructions.

Migration status and server-specific operational notes: [production migration](docs/PRODUCTION-MIGRATION.md). Laras images and PDFs are not tracked by Git; restore its `images/` and `docs/` before building production.

Development and production routes and Caddy configuration live in `reverse-proxy/web-server/Caddyfile.olympus.dev` and `Caddyfile.olympus.prod`. Olympus still prepares development host entries in `/etc/hosts`; that is part of setting up the local environment, not proxy configuration. Dev uses only `*.farmacia.local`; production `*.farmacia.ufmg.br` names use normal DNS. See [local development setup](docs/DEV-ENVIRONMENT.md); proxy details are documented in the [reverse-proxy integration guide](https://github.com/suportefafar/reverse-proxy/blob/main/docs/OLYMPUS-INTEGRATION.md).

The dev override publishes Dike on `127.0.0.1:3002` and PostgreSQL/MySQL/MongoDB on `127.0.0.1:5432`, `:3306`, and `:27017`. It serves Nodus at `nodus.farmacia.local` and Ciclum at `ciclum.farmacia.local`; both use the shared `postgres-db`, with separate databases. Production also serves both through the shared reverse proxy and uses the same shared PostgreSQL service. Nodus has separate primary/cache/queue/cable databases; Ciclum uses `ciclum_production`. App storage volumes hold uploaded files.

## Nodus web search

Nodus includes a private `nodus-search` SearXNG service, built from
`nodus/deploy/search/`. Its image is pinned by digest in the Nodus repository.
The API receives `WEB_SEARCH_URL=http://nodus-search:8080/search` in both
environments. The service has a separate outbound network and shares the backend
network with Rails; it publishes no ports and has no reverse-proxy route. The
`nodus` deployment group includes the search service, and Rails waits for its
health check. Deploy the reviewed Nodus and Olympus revisions together using
`olymctl prod --remote up nodus`; no search credentials are needed.

## Preparing Nodus and Ciclum for production

The production definitions are present, but the services have not been deployed. Before the first production `up`, create `nodus/.env.production` from its example, set `SECRET_KEY_BASE` and a provider API key. Create `ciclum/.env.production` from its example and set `RAILS_MASTER_KEY` from the Ciclum credentials key. Both services use `POSTGRES_USER` and `POSTGRES_PASSWORD` from the private `olympus/.env`. Do not commit the app production files.

Confirm DNS for both domains points to the production proxy and that the installed TLS certificate covers both names. Review whether Nodus has existing data to migrate into its databases on the shared PostgreSQL server. Back up the shared `postgres-data` volume, `nodus-storage`, and `ciclum-storage` with the other production data.

## Athenas

O app `athenas` está registrado em desenvolvimento e produção, nos domínios `athenas.farmacia.local` e `athenas.farmacia.ufmg.br`. Use `olymctl dev up athenas --no-pull` para iniciar localmente e `olymctl prod --remote up athenas` para publicar. O grupo inclui web/worker/Ollama e inicializadores idempotentes de banco/modelo. Ele compartilha `postgres-db` com banco separado e storage persistente; os overlays instalam pgvector no PostgreSQL 17. Antes do primeiro deploy, configure `athenas/.env` no servidor a partir de `.env.production.example`, incluindo segredo Rails, administrador inicial e SMTP. Consulte [preparação local](docs/DEV-ENVIRONMENT.md#athenas), o [README do Athenas](../athenas/README.md) e o [guia de migração de produção](docs/PRODUCTION-MIGRATION.md).

## Intranet Rails and WordPress bridge

`olymctl prod --remote up intranet` deploys Rails at
`https://intranet.farmacia.ufmg.br` and
`https://intranet-stage.farmacia.ufmg.br`, its Solid Queue worker, the temporary
WordPress reader, database setup and antivirus definitions updater. WordPress
stays available at `https://intranet-legacy.farmacia.ufmg.br`.

The production stage worker enables `config/recurring_stage.yml` explicitly:
birthday posts run daily at 07:00 America/Sao_Paulo; equipment loan and auditorium
reminders run daily at 08:00. Pending delivery recovery runs every five minutes,
and finished queue jobs are cleared hourly. This overrides the former private
`SOLID_QUEUE_SKIP_RECURRING=true` setting.

The production WordPress reader sets `WP_SYNC_INVENTORY_ENABLED=false`: IPs,
equipment and disks are managed in Rails, and their existing records and import
mappings are preserved. Loans and the other modules continue syncing.

The optional seventh `apps.tsv` field overrides the Compose service list in
production; development keeps the regular third-field list. Intranet deploys
prepare the matching reverse-proxy checkout and recreate Caddy before reloading.

Before the first startup, use `up intranet --prepare-only`, provision the private
`intranet/.env` from `.env.production.example`, then deploy through `olymctl`.
The versioned Olympus preflight creates a MySQL user with SELECT access only to
the three source tables through the legacy server local socket. The setup
service creates four dedicated PostgreSQL databases and never resets databases.
The sync source is configured in the private env (production: `intranet_wp`);
polling runs 600 seconds after the previous complete scan. Runtime uploads,
profile photos and antivirus signatures share the `intranet-storage` volume.
The production WordPress mounts the restoration pause hook from the intranet
checkout; that checkout must be prepared before deploying WordPress.

### Institutional WordPress components

Before starting the institutional WordPress service, create `institutional-website/.env` outside its `html` document root. Set `CEMED_NOTIFICATION_EMAILS` to the comma-separated addresses notified about new questions and `CEMED_CONTACT_EMAIL` to the contact address shown in confirmations. Both dev and production Compose services load this file. For `institutional-theme`, also preserve production `INTRANET_DB_NAME`, `INTRANET_AUDITORIUM_RESERVATION_URL` and any active CENEX delegation (`CENEX_DELEGATED_USER_ID`, `CENEX_TARGET_USER_ID`, `CENEX_DELEGATION_EXPIRES_AT`) here. Existing private WordPress constants continue supplying Hermes credentials; never place credentials in a component release. The Cemed form records but does not send email in dev; production requires the site's existing mail transport to deliver messages.

Production mounts the custom CF7 CRUD plugin and the standalone `institutional-theme` read-only from pinned Git commits in `wordpress/institutional-components.tsv`. The legacy `institutional-astra-child-theme` is no longer mounted or retained in the production WordPress files. Update and push the component repository first, update the manifest pin in Olympus, then commit/push Olympus and deploy with `olymctl prod --remote up institutional-website`. Deployment never changes WordPress `template` or `stylesheet` options. Activation is a separate manual action. The operator's original content, uploads and development checkouts are preserved underneath these mounts. Local WordPress development keeps its existing workflow.

`olymctl` prepares Git caches outside the web root and exports immutable releases under ignored `wordpress/releases/`; exports contain no Git history, environment files, tests or dependencies. The first deployment requires network access; `--no-pull` requires the pinned release or repository already cached. Keep old release directories while containers may still mount them. Deployment-managed Apache and MU-plugin safeguards protect private metadata, prevent script execution in uploads and route backup downloads through WordPress authentication with `manage_options` authorization. The administrator download supports HEAD and byte ranges. Do not restore quarantined incident backups without first cleaning their database contents.

The 2026-10-29.2 institutional security release runs recovery once at `wp_loaded`: the historical weak-password account receives an unrecorded random password (the user must use password recovery), previous WordPress sessions are invalidated, and the verified installed Wordfence plugin is activated. Completion flags are stored in the non-autoloaded `fafar_security_recovery_20261029` option. No recovery email is sent by this routine. `FAFAR_SECURITY_RELEASE` forces service recreation when the mounted security scripts change.

Release 2026-10-29.3 also enables Wordfence's previously disabled WAF using its own configuration API once the installed rule set is available. The result is recorded in `fafar_security_firewall_20261029`; subsequent administrator policy changes are preserved.

## MMLab

A landing page usa um projeto Compose dedicado e oferece deploy automático do
`index.html` da `main`, com análise de CVEs e verificação por HTTPS.
Veja o [fluxo do MMLab](mmlab/README.md).
