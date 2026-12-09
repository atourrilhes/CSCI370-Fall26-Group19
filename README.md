# NFL PostgreSQL project

This repository is a reproducible PostgreSQL project built from the four CSV datasets in `data/`:

| CSV | Source rows (excluding header) |
|---|---:|
| `games.csv` | 7,548 |
| `nfl_sql_practice_dataset.csv` | 96 |
| `roster_2025.csv` | 3,137 |
| `teams_2025.csv` | 32 |

The schema creates 34 tables. Four `raw_*` tables preserve the CSVs for repeatable loading; the other tables provide typed, related project data. Historical games contain team codes not present in the 2025 team file, so `game_participants.team_code` intentionally remains a code-based relationship and does not reject older teams.

## Reproduce from a fresh clone

```text
git clone <repository-url>
cd 370SQL
```

Prerequisites: PostgreSQL 14+ with `psql`, or Docker Desktop with `docker compose`. Keep the repository as the current directory because `\copy` uses repository-relative paths. No credentials are stored in this repository.

### Existing PostgreSQL installation

Replace the placeholders with each teammate's local values:

```text
createdb -U <postgres_user> nfl_project
psql -U <postgres_user> -d nfl_project -f data/sql/01_schema.sql
psql -U <postgres_user> -d nfl_project -f data/sql/02_load_data.sql
psql -U <postgres_user> -d nfl_project -f data/sql/03_verify.sql
```

Windows PowerShell uses the same commands if PostgreSQL's `bin` directory is on `PATH`; otherwise use full local paths to `createdb.exe` and `psql.exe`. macOS/Linux users can install PostgreSQL with their package manager. If the database already exists, omit `createdb`.

### Docker Compose

PowerShell (Windows):

```powershell
$env:POSTGRES_DB = "nfl_project"
$env:POSTGRES_USER = "postgres"
$env:POSTGRES_PASSWORD = "choose-a-local-password"
docker compose up -d
docker compose exec -T postgres psql -U $env:POSTGRES_USER -d $env:POSTGRES_DB -f - < data/sql/01_schema.sql
docker compose exec -T postgres psql -U $env:POSTGRES_USER -d $env:POSTGRES_DB -f - < data/sql/02_load_data.sql
docker compose exec -T postgres psql -U $env:POSTGRES_USER -d $env:POSTGRES_DB -f - < data/sql/03_verify.sql
```

macOS/Linux (bash/zsh):

```bash
export POSTGRES_DB=nfl_project POSTGRES_USER=postgres POSTGRES_PASSWORD='choose-a-local-password'
docker compose up -d
docker compose exec -T postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f - < data/sql/01_schema.sql
docker compose exec -T postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f - < data/sql/02_load_data.sql
docker compose exec -T postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f - < data/sql/03_verify.sql
```

The schema script recreates only the `nfl` schema. The loader truncates and rebuilds project tables, so rerunning the setup does not duplicate rows. It uses client-side `psql \copy`, not server-side `COPY`.

## NFL Query Studio

The local browser UI runs one read-only `SELECT`, `WITH ... SELECT`, or `VALUES` query at a time. Browse tables and columns, load a preview or sample query, and run it with **Ctrl+Enter** (**⌘+Enter** on macOS). View results as a paginated table, a bar chart with selectable label and value columns, or JSON. Download the displayed result set as CSV.

Use Node.js 22.9+ and a running PostgreSQL database with the NFL schema and data already loaded. The UI reads the existing `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_PORT` settings from `.env` or the shell. Set `POSTGRES_HOST` if PostgreSQL runs on a host other than `127.0.0.1`. If a native PostgreSQL service already uses port 5432 and you're using Docker, choose a free `POSTGRES_PORT` in `.env` and run `docker compose up -d postgres` to apply it before setting up the UI.

From the repository root, run:

```sh
npm ci
npm run db:setup
npm start
```

If you use Docker Compose, you can run `npm run db:setup -- --docker` for the setup step. It provisions the reader through PostgreSQL inside the container and verifies the reader connection over the published port.

Open [NFL Query Studio](http://127.0.0.1:3000). Set `UI_PORT` if port 3000 is in use. Setup uses the configured PostgreSQL account to create and grant access to a dedicated reader login. Its generated credentials are stored in the Git-ignored `.env.query` file. Rerun setup after recreating the schema or adding tables or views.

Queries time out after five seconds and results are capped at 1,000 rows. CSV and JSON include the full returned set, regardless of the current table page. JSON preserves PostgreSQL values as text or `null`, with column names listed in query order. Charts plot the first 40 rows with usable numeric values.

## Tables and relationships

The 34 tables are: `raw_games`, `raw_practice_stats`, `raw_roster`, `raw_teams`, `conferences`, `divisions`, `teams`, `team_seasons`, `stadiums`, `officials`, `games`, `game_participants`, `game_scores`, `game_schedule`, `game_conditions`, `game_odds`, `game_references`, `game_personnel`, `player_directory`, `roster_entries`, `player_identifiers`, `player_physical`, `player_college`, `player_draft`, `player_media`, `player_status`, `roster_positions`, `practice_player_stats`, `passing_stats`, `rushing_stats`, `receiving_stats`, `player_opponents`, `player_team_seasons`, and `player_seasons`.

Relationships include teams to conferences/divisions and seasons; games to scores, schedules, conditions, odds, references, personnel, and participants; roster entries to the player directory and player-detail tables; and practice stats to passing, rushing, and receiving stats. Primary and foreign keys are defined in `data/sql/01_schema.sql`.

## Verification and assignment queries

```text
psql -U <user> -d nfl_project -f data/sql/03_verify.sql
psql -U <user> -d nfl_project -f data/sql/04_assignment_queries.sql
```

The verification file lists all tables, every column/type, and a count for every table. For Docker, use `docker compose exec -T postgres psql ... -f - < data/sql/<file>` as shown above. The UPDATE example is wrapped in `BEGIN ... ROLLBACK`, changes one practice row only temporarily, and restores it automatically. If a committed UPDATE is required, replace `ROLLBACK` with `COMMIT`, record the original value, and run an inverse UPDATE afterward.

## pg_dump and pg_restore

Create a custom-format dump after loading; dump files are ignored by Git:

```text
mkdir backup
pg_dump -U <user> -d nfl_project -Fc -f backup/nfl_project.dump
createdb -U <user> nfl_project_restored
pg_restore -U <user> -d nfl_project_restored --clean --if-exists backup/nfl_project.dump
psql -U <user> -d nfl_project_restored -f data/sql/03_verify.sql
```

PowerShell equivalent for the first command is `New-Item -ItemType Directory backup`. Docker users should run dump/restore through `docker compose exec` or mount the local `backup` directory; the exact container path is local configuration. A successful restore should show the same 34 tables and source counts of 7,548, 96, 3,137, and 32.

## Assignment Screenshot Checklist

1. Run `02_load_data.sql`; capture the four `COPY` completion messages showing 7,548, 96, 3,137, and 32 rows.
2. Run the first query in `03_verify.sql`; capture the complete 34-table list.
3. Run the second query; capture the schema/column/type output (in sections if needed).
4. Run the third query; capture the count for every table, including all four raw counts.
5. Capture the SELECT result showing player, team, and passing yards.
6. Capture UPDATE `RETURNING`, the temporary value, and the final rollback.
7. Capture a readable sample of the JOIN result with season, game, team, role, and score.
8. Capture successful CREATE VIEW output plus the view query result.
9. Capture the GROUP BY team totals.
10. Capture successful `pg_dump`, `pg_restore`, and verification output from the restored database showing expected tables and counts.
