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

```sh
git clone https://github.com/atourrilhes/370nflstats.git 370SQL
cd 370SQL
```

Use Docker Desktop with `docker compose` or an existing PostgreSQL 14+ installation with `psql`. Install Node.js 22.9 or later to run the browser UI. Run the commands from the repository root because `\copy` uses repository-relative paths.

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

1. Start Docker Desktop. In the repository root, create a file named `.env` with these settings. Replace `choose-a-local-password` with your own password. If port 5432 is already in use on your computer, set `POSTGRES_PORT` to a free port such as 55432.

   ```dotenv
   POSTGRES_DB=nfl_project
   POSTGRES_USER=postgres
   POSTGRES_PASSWORD=choose-a-local-password
   POSTGRES_PORT=5432
   ```

2. Start PostgreSQL and check that it is ready. These commands work in PowerShell, Bash, and Zsh.

   ```sh
   docker compose up -d postgres
   docker compose exec -T postgres pg_isready -h 127.0.0.1
   ```

   Repeat the readiness command if it reports `no response`. The port inside the container is 5432 even if you set a different `POSTGRES_PORT` on the host.

3. Create the schema, load the CSVs, and verify the row counts. If you changed the database name or username in `.env`, use the same values here.

   ```sh
   docker compose exec -T postgres psql -U postgres -d nfl_project -v ON_ERROR_STOP=1 -f data/sql/01_schema.sql
   docker compose exec -T postgres psql -U postgres -d nfl_project -v ON_ERROR_STOP=1 -f data/sql/02_load_data.sql
   docker compose exec -T postgres psql -U postgres -d nfl_project -v ON_ERROR_STOP=1 -f data/sql/03_verify.sql
   ```

The schema script recreates only the `nfl` schema. The loader truncates and rebuilds project tables, so rerunning the setup does not duplicate rows. It uses client-side `psql \copy`, not server-side `COPY`.

## NFL Query Studio

The local browser UI runs one read-only `SELECT`, `WITH ... SELECT`, or `VALUES` query at a time. Browse tables and columns, load a preview or sample query, and run it with **Ctrl+Enter** (**⌘+Enter** on macOS). View results as a paginated table, a bar chart with selectable label and value columns, or JSON. Download the displayed result set as CSV.

### Start the UI on your computer

After loading the database, run these commands from the repository root. Docker users should use `npm run db:setup -- --docker` in place of `npm run db:setup`.

```sh
npm ci
npm run db:setup
npm start
```

If PowerShell blocks `npm.ps1`, use `npm.cmd` in place of `npm` in each command. Keep the terminal running and open [NFL Query Studio](http://127.0.0.1:3000) on the computer running `npm start`. If port 3000 is in use, set `UI_PORT` in `.env`, restart the UI, and use that port in your browser.

If you use an existing PostgreSQL installation, set `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_PORT` in `.env` or in your shell to match your database. The UI defaults to PostgreSQL on `127.0.0.1`. Set `POSTGRES_HOST` if your database is on another host.

Database setup provisions a dedicated reader login and saves its generated credentials in the Git-ignored `.env.query` file. Rerun setup after recreating the schema or adding tables or views.

### Open the UI from another device on the same network

1. On the computer hosting the UI, add `UI_HOST=0.0.0.0` to `.env`. If the UI is already running, stop it with **Ctrl+C** and run `npm start` again.
2. Connect both devices to the same trusted Wi-Fi or LAN. Find the host computer's LAN IPv4 address. On Windows, run `ipconfig` and look for the IPv4 address of the active Wi-Fi or Ethernet adapter. On macOS, check **System Settings → Network** for the active connection. On Linux, run `ip -4 addr`.
3. On the other device, open `http://<host-ip>:3000` in a browser. For example, if your host's IP is `192.168.1.42`, open `http://192.168.1.42:3000`. Use your configured `UI_PORT` if you changed it. Only the host computer needs Node.js and the project files.
4. If the page opens on the host but the other device cannot connect, allow Node.js or the UI's TCP port through the host firewall for the private network. The UI has no sign-in, so share it only on a trusted LAN and leave router port forwarding disabled.

### Query results

Queries time out after five seconds and results are capped at 1,000 rows. CSV and JSON include the full returned set, regardless of the current table page. JSON preserves PostgreSQL values as text or `null`, with column names listed in query order. Charts plot the first 40 rows with usable numeric values.

## Tables and relationships

The 34 tables are: `raw_games`, `raw_practice_stats`, `raw_roster`, `raw_teams`, `conferences`, `divisions`, `teams`, `team_seasons`, `stadiums`, `officials`, `games`, `game_participants`, `game_scores`, `game_schedule`, `game_conditions`, `game_odds`, `game_references`, `game_personnel`, `player_directory`, `roster_entries`, `player_identifiers`, `player_physical`, `player_college`, `player_draft`, `player_media`, `player_status`, `roster_positions`, `practice_player_stats`, `passing_stats`, `rushing_stats`, `receiving_stats`, `player_opponents`, `player_team_seasons`, and `player_seasons`.

Relationships include teams to conferences/divisions and seasons; games to scores, schedules, conditions, odds, references, personnel, and participants; roster entries to the player directory and player-detail tables; and practice stats to passing, rushing, and receiving stats. Primary and foreign keys are defined in `data/sql/01_schema.sql`.

## Verification and assignment queries

```text
psql -U <user> -d nfl_project -f data/sql/03_verify.sql
psql -U <user> -d nfl_project -f data/sql/04_assignment_queries.sql
```

The verification file lists all tables, every column/type, and a count for every table. For Docker, use `docker compose exec -T postgres psql -U postgres -d nfl_project -f data/sql/04_assignment_queries.sql` for the assignment queries. The UPDATE example is wrapped in `BEGIN ... ROLLBACK`, changes one practice row only temporarily, and restores it automatically. If a committed UPDATE is required, replace `ROLLBACK` with `COMMIT`, record the original value, and run an inverse UPDATE afterward.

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
