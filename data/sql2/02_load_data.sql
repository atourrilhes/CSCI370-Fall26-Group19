SET search_path TO nfl, public;

-- uncomment if you need to reload everything after already loading once
-- TRUNCATE player_week_stat, player_season_stat, team_week_stat, team_season_stat, player, team, week, season RESTART IDENTITY CASCADE;

-- load the basic tables first since the stat tables reference them
\copy season(season_no) FROM 'data/kaggle/clean/season.csv' WITH (FORMAT csv, HEADER true);

\copy week(week_id, season_no, season_type, week_no) FROM 'data/kaggle/clean/week.csv' WITH (FORMAT csv, HEADER true);

\copy team(team_id) FROM 'data/kaggle/clean/team.csv' WITH (FORMAT csv, HEADER true);

\copy player(player_id, player_name, birth_date, height_inches, weight_lbs, position) FROM 'data/kaggle/clean/player.csv' WITH (FORMAT csv, HEADER true);


-- load team stats before player stats
\copy team_season_stat(season_no, season_type, team_id, wins, losses, ties, complete_pass, incomplete_pass, passing_yards, receiving_yards, rushing_yards, team_offense_yards, total_yards, total_tds) FROM 'data/kaggle/clean/team_season_stat.csv' WITH (FORMAT csv, HEADER true);

\copy team_week_stat(week_id, team_id, game_id, wins, losses, ties, complete_pass, incomplete_pass, passing_yards, receiving_yards, rushing_yards, team_offense_yards, total_yards, total_tds) FROM 'data/kaggle/clean/team_week_stat.csv' WITH (FORMAT csv, HEADER true);


-- player stat tables reference the player, team, season/week tables above
\copy player_season_stat(season_no, season_type, player_id, team_id, games, complete_pass, incomplete_pass, passing_yards, receiving_yards, rushing_yards, total_yards, total_tds) FROM 'data/kaggle/clean/player_season_stat.csv' WITH (FORMAT csv, HEADER true);

\copy player_week_stat(week_id, player_id, team_id, complete_pass, incomplete_pass, passing_yards, receiving_yards, rushing_yards, total_yards, total_tds) FROM 'data/kaggle/clean/player_week_stat.csv' WITH (FORMAT csv, HEADER true);


-- week_id values came from the CSV, so move the identity sequence past the highest one
SELECT setval(
    pg_get_serial_sequence('nfl.week', 'week_id'),
    (SELECT MAX(week_id) FROM week),
    true
);
