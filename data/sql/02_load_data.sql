-- Run this file from the repository root after 01_schema.sql.
-- psql -d <database> -f data/sql/02_load_data.sql
-- psql's \copy reads files on the teammate's computer, so no server path is required.

SET search_path TO nfl, public;
TRUNCATE raw_games, raw_practice_stats, raw_roster, raw_teams;
\copy raw_games FROM 'data/games.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy raw_practice_stats FROM 'data/nfl_sql_practice_dataset.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy raw_roster FROM 'data/roster_2025.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy raw_teams FROM 'data/teams_2025.csv' WITH (FORMAT csv, HEADER true, NULL '')

TRUNCATE conferences, divisions, team_seasons, teams, game_participants, game_scores, game_schedule, game_conditions, game_odds, game_references, game_personnel, games, stadiums, officials, roster_positions, roster_entries, player_identifiers, player_physical, player_college, player_draft, player_media, player_status, passing_stats, rushing_stats, receiving_stats, practice_player_stats, player_opponents, player_team_seasons, player_seasons, player_directory RESTART IDENTITY CASCADE;

INSERT INTO conferences SELECT DISTINCT conference FROM raw_teams WHERE conference <> '';
INSERT INTO divisions SELECT DISTINCT conference, division FROM raw_teams WHERE conference <> '' AND division <> '';
INSERT INTO teams SELECT DISTINCT team, full_name, location, nickname, conference, division FROM raw_teams;
INSERT INTO team_seasons SELECT DISTINCT season::smallint, team FROM raw_teams;
INSERT INTO stadiums SELECT stadium_id, min(NULLIF(stadium,'')) FROM raw_games WHERE stadium_id <> '' GROUP BY stadium_id;
INSERT INTO officials SELECT DISTINCT referee FROM raw_games WHERE referee <> '';
INSERT INTO games SELECT game_id, season::smallint, game_type, NULLIF(week,'')::smallint, NULLIF(gameday,'')::date, weekday, NULLIF(gametime,'')::time, location, NULLIF(result,'')::smallint, NULLIF(total,'')::smallint, (overtime='1'), NULLIF(stadium_id,'') FROM raw_games;
INSERT INTO game_participants SELECT game_id, away_team, 'away', NULLIF(away_score,'')::smallint FROM raw_games UNION ALL SELECT game_id, home_team, 'home', NULLIF(home_score,'')::smallint FROM raw_games;
INSERT INTO game_scores SELECT game_id, NULLIF(away_score,'')::smallint, NULLIF(home_score,'')::smallint FROM raw_games;
INSERT INTO game_schedule SELECT game_id, NULLIF(gameday,'')::date, weekday, NULLIF(gametime,'')::time, NULLIF(week,'')::smallint FROM raw_games;
INSERT INTO game_conditions SELECT game_id, roof, surface, NULLIF(temp,'')::smallint, NULLIF(wind,'')::smallint FROM raw_games;
INSERT INTO game_odds SELECT game_id, NULLIF(away_moneyline,'')::integer, NULLIF(home_moneyline,'')::integer, NULLIF(spread_line,'')::numeric, NULLIF(away_spread_odds,'')::integer, NULLIF(home_spread_odds,'')::integer, NULLIF(total_line,'')::numeric, NULLIF(under_odds,'')::integer, NULLIF(over_odds,'')::integer FROM raw_games;
INSERT INTO game_references SELECT game_id, old_game_id, gsis, nfl_detail_id, pfr, pff, espn, ftn, (div_game='1') FROM raw_games;
INSERT INTO game_personnel SELECT game_id, away_qb_id, home_qb_id, away_qb_name, home_qb_name, away_coach, home_coach, referee FROM raw_games;

INSERT INTO player_directory (player_key, player_name, source) SELECT DISTINCT ON (player_id) player_id, player_name, 'practice' FROM raw_practice_stats ORDER BY player_id;
INSERT INTO player_directory (player_key, player_name, source)
SELECT player_key, full_name, 'roster' FROM (SELECT DISTINCT ON (COALESCE(NULLIF(gsis_id,''), 'roster:' || roster_entry_id::text)) COALESCE(NULLIF(gsis_id,''), 'roster:' || roster_entry_id::text) AS player_key, full_name FROM (SELECT row_number() OVER () AS roster_entry_id, r.* FROM raw_roster r) x ORDER BY COALESCE(NULLIF(gsis_id,''), 'roster:' || roster_entry_id::text), full_name) x
WHERE NOT EXISTS (SELECT 1 FROM player_directory p WHERE p.player_key=x.player_key);
INSERT INTO roster_entries (season, team_code, player_key, position, depth_chart_position, week, game_type)
SELECT season::smallint, team, COALESCE(NULLIF(gsis_id,''), 'roster:' || row_number() OVER ()::text), position, depth_chart_position, NULLIF(week,'')::smallint, game_type FROM raw_roster;
INSERT INTO player_identifiers SELECT player_key, gsis_id, espn_id, sportradar_id, yahoo_id, rotowire_id, pff_id, pfr_id, fantasy_data_id, sleeper_id FROM (SELECT COALESCE(NULLIF(gsis_id,''), 'roster:' || row_number() OVER ()::text) player_key, r.* FROM raw_roster r) x ON CONFLICT (player_key) DO NOTHING;
INSERT INTO player_physical SELECT player_key, first_name, last_name, NULLIF(birth_date,'')::date, NULLIF(height,'')::smallint, NULLIF(weight,'')::smallint FROM (SELECT COALESCE(NULLIF(gsis_id,''), 'roster:' || row_number() OVER ()::text) player_key, r.* FROM raw_roster r) x ON CONFLICT (player_key) DO NOTHING;
INSERT INTO player_college SELECT player_key, NULLIF(college,'') FROM (SELECT COALESCE(NULLIF(gsis_id,''), 'roster:' || row_number() OVER ()::text) player_key, r.* FROM raw_roster r) x ON CONFLICT (player_key) DO NOTHING;
INSERT INTO player_draft SELECT player_key, NULLIF(entry_year,'')::smallint, NULLIF(rookie_year,'')::smallint, NULLIF(draft_club,''), NULLIF(draft_number,'')::smallint FROM (SELECT COALESCE(NULLIF(gsis_id,''), 'roster:' || row_number() OVER ()::text) player_key, r.* FROM raw_roster r) x ON CONFLICT (player_key) DO NOTHING;
INSERT INTO player_media SELECT player_key, NULLIF(headshot_url,''), NULLIF(ngs_position,'') FROM (SELECT COALESCE(NULLIF(gsis_id,''), 'roster:' || row_number() OVER ()::text) player_key, r.* FROM raw_roster r) x ON CONFLICT (player_key) DO NOTHING;
INSERT INTO player_status SELECT player_key, season::smallint, status, status_description_abbr FROM (SELECT COALESCE(NULLIF(gsis_id,''), 'roster:' || row_number() OVER ()::text) player_key, r.* FROM raw_roster r) x ON CONFLICT (player_key, season) DO NOTHING;
INSERT INTO roster_positions SELECT re.roster_entry_id, NULLIF(r.jersey_number,'')::smallint, r.football_name, r.esb_id, r.gsis_it_id, r.smart_id FROM roster_entries re JOIN (SELECT row_number() OVER () AS rn, r.* FROM raw_roster r) r ON re.roster_entry_id=r.rn;

INSERT INTO practice_player_stats (player_key, player_name, position, team_code, season, week, opponent) SELECT player_id, player_name, position, team, season::smallint, week::smallint, opponent FROM raw_practice_stats;
INSERT INTO passing_stats SELECT p.stat_id, NULLIF(r.passing_yards,'')::integer, NULLIF(r.passing_tds,'')::integer, NULLIF(r.interceptions,'')::integer FROM practice_player_stats p JOIN (SELECT row_number() OVER () AS rn, r.* FROM raw_practice_stats r) r ON p.stat_id=r.rn;
INSERT INTO rushing_stats SELECT p.stat_id, NULLIF(r.rushing_yards,'')::integer, NULLIF(r.rushing_tds,'')::integer FROM practice_player_stats p JOIN (SELECT row_number() OVER () AS rn, r.* FROM raw_practice_stats r) r ON p.stat_id=r.rn;
INSERT INTO receiving_stats SELECT p.stat_id, NULLIF(r.receptions,'')::integer, NULLIF(r.receiving_yards,'')::integer, NULLIF(r.receiving_tds,'')::integer FROM practice_player_stats p JOIN (SELECT row_number() OVER () AS rn, r.* FROM raw_practice_stats r) r ON p.stat_id=r.rn;
INSERT INTO player_opponents SELECT DISTINCT player_id, opponent FROM raw_practice_stats;
INSERT INTO player_team_seasons SELECT DISTINCT player_id, team, season::smallint FROM raw_practice_stats;
INSERT INTO player_seasons SELECT DISTINCT player_id, season::smallint FROM raw_practice_stats;
