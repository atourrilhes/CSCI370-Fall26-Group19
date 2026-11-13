370 NFL STATS - QUICK SETUP

I had chat generate this so setup should be faster for you guys with the new database

===========================

1. Go to the repo root

cd /path/to/370nflstats


2. Make sure Docker/PostgreSQL is running

docker ps

Find your PostgreSQL container, then check:

docker exec CONTAINER_NAME printenv POSTGRES_USER
docker exec CONTAINER_NAME printenv POSTGRES_DB

Use your own username/database in the commands below.


3. Make sure psql is installed

psql --version

If not:

sudo apt update
sudo apt install postgresql-client


4. Create the tables

Run from the repo root:

psql -h localhost -p 5432 -U YOUR_USER -d YOUR_DATABASE -f data/sql2/01_schema.sql


5. Load the data

The cleaned CSV files are already included in the repo.

Run from the repo root:

psql -h localhost -p 5432 -U YOUR_USER -d YOUR_DATABASE -f data/sql2/02_load_data.sql


6. Verify

Connect:

psql -h localhost -p 5432 -U YOUR_USER -d YOUR_DATABASE

Then:

SET search_path TO nfl, public;

SELECT COUNT(*) FROM season;
SELECT COUNT(*) FROM week;
SELECT COUNT(*) FROM team;
SELECT COUNT(*) FROM player;
SELECT COUNT(*) FROM team_season_stat;
SELECT COUNT(*) FROM team_week_stat;
SELECT COUNT(*) FROM player_season_stat;
SELECT COUNT(*) FROM player_week_stat;

Expected:

season               14
week                299
team                 32
player             2706
team_season_stat    628
team_week_stat     7658
player_season_stat 10856
player_week_stat   76287

Exit:

\q


NOTES
-----

- Run 02_load_data.sql from the repo root because it uses relative CSV paths.
- The cleaned CSVs are already included; prepare_data.py normally does not need to be run.
- Do not commit database passwords.