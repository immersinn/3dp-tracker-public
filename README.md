# 3D Print Lineage Tracker

3D Print Lineage Tracker is a local application for organizing 3D-printing
projects and tracing the artifacts behind a print. It connects files, planned
boards, print records, and filament in a graph, so you can follow the path from
a sliced file to G-code to a finished print.

The application uses a FastAPI backend, a SQLite database, and a React frontend.

## What it does

- Organizes projects, their parts, and planned boards, including completion
  progress linked to print records.
- Tracks relationships between sliced files, G-code, prints, projects, and
  filament spools; displays their lineage as a graph.
- Scans a local file library and supports keyword search across tracked items.
- Records print outcomes and provides an optional AI-assisted interface for
  questions about tracked data.

See the [workflows guide](docs/workflows.md) for examples and the
[data model](docs/data-model.md) for the graph's entities and relationships.

## Get started

The quickest way to run the application is with Docker and Docker Compose:

```bash
git clone https://github.com/immersinn/3dp-tracker-public.git
cd 3dp-tracker-public
cp tools/.env.example tools/.env
cd tools
docker compose up --build
```

Open the UI at <http://localhost:5173>. The API is available at
<http://localhost:8000>, with interactive documentation at
<http://localhost:8000/docs>. Stop the services with `docker compose down`
from the `tools/` directory.

Compose mounts the repository's local `data/` directory at `/data` in the API
container. The database defaults to `/data/lineage.db`; use container paths
such as `/data` when scanning files from the Dockerized app. Your print files
and database are local data and are not tracked by Git.

The example environment file contains service settings and optional AI
provider configuration. AI questions require a configured provider and
credentials; the rest of the application can be used without them. Keep
credentials out of Git.

For prerequisites and setup without Docker, configuration details, and
development commands, see the
[print-lineage README](tools/print-lineage/README.md).

## Repository layout

| Path | Contents |
| --- | --- |
| [`tools/print-lineage/`](tools/print-lineage/) | Python backend, API, scanner, database, and backend tests |
| [`tools/print-lineage-ui/`](tools/print-lineage-ui/) | React frontend |
| [`tools/docker-compose.yml`](tools/docker-compose.yml) | Local application stack |
| [`docs/`](docs/) | Workflows, data model, ontology, and other project documentation |
| [`openspec/specs/`](openspec/specs/) | Specifications for project capabilities |
| [`openspec/changes/`](openspec/changes/) | Active and archived change proposals |
| [`scripts/`](scripts/) and [`tests/`](tests/) | Repository-level scripts and tests |
| [`.github/`](.github/) and [`.claude/`](.claude/) | Automation and assistant workflow configuration |
| `data/` | Git-ignored local data, created or supplied in your checkout |

OpenSpec proposals describe work that may not yet be implemented. In
particular, AppGraph is a separate initiative, not a feature required to run
the printing application; see its
[foundation proposal](openspec/changes/add-appgraph-foundation/proposal.md)
for its current status.

## More information

- [Application setup and development](tools/print-lineage/README.md)
- [Common workflows](docs/workflows.md)
- [Data model](docs/data-model.md)
- [Ontology-grounded agent UAT](docs/ontology-grounded-agent-uat.md)
- [Specifications](openspec/specs/) and [change proposals](openspec/changes/)
- [License](LICENSE)
