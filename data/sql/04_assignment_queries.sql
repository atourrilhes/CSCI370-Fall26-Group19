SET search_path TO nfl, public;

-- SELECT: find 2025 practice players with at least 200 passing yards.
-- Expected: a short list including Caleb Stone and Marcus Reed. Screenshot query + result grid.
SELECT p.player_name, p.team_code, s.passing_yards FROM practice_player_stats p JOIN passing_stats s USING (stat_id) WHERE p.season=2025 AND s.passing_yards >= 200 ORDER BY s.passing_yards DESC;

-- UPDATE: safe demonstration in a transaction. It changes one row, shows it, then restores it.
-- Expected: P001 temporarily shows 209, then ROLLBACK restores 208. Screenshot the RETURNING/SELECT output.
BEGIN;
UPDATE passing_stats SET passing_yards = passing_yards + 1 WHERE stat_id = (SELECT stat_id FROM practice_player_stats WHERE player_key='P001' LIMIT 1) RETURNING stat_id, passing_yards;
SELECT p.player_name, s.passing_yards FROM practice_player_stats p JOIN passing_stats s USING (stat_id) WHERE p.player_key='P001';
ROLLBACK;

-- JOIN: combine 2024 games with participating teams and scores. Screenshot a manageable result (add LIMIT 20 if needed).
SELECT g.season, g.game_id, gp.home_away, t.full_name, gp.score FROM games g JOIN game_participants gp ON gp.game_id=g.game_id JOIN teams t ON t.team_code=gp.team_code WHERE g.season=2024 ORDER BY g.gameday, g.game_id, gp.home_away;

-- CREATE VIEW: reusable season/team win summary. Screenshot CREATE VIEW success + SELECT output.
CREATE OR REPLACE VIEW team_season_results AS SELECT g.season, gp.team_code, t.full_name, count(*) AS games_played, count(*) FILTER (WHERE (gp.home_away='home' AND g.result > 0) OR (gp.home_away='away' AND g.result < 0)) AS wins FROM games g JOIN game_participants gp USING (game_id) JOIN teams t ON t.team_code=gp.team_code GROUP BY g.season, gp.team_code, t.full_name;
SELECT * FROM team_season_results WHERE season=2024 ORDER BY wins DESC, full_name;

-- GROUP BY: aggregate practice players by team and season. Screenshot grouped result grid.
SELECT p.season, p.team_code, count(DISTINCT p.player_key) AS players, sum(r.receiving_yards) AS total_receiving_yards FROM practice_player_stats p JOIN receiving_stats r USING (stat_id) GROUP BY p.season, p.team_code ORDER BY total_receiving_yards DESC NULLS LAST;
