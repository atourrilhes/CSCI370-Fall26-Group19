--join
SELECT
    p.player_name,
    p.height_inches,
    ps.rushing_yards,
    ps.total_tds
FROM nfl.player_season_stat ps
JOIN nfl.player p
    ON ps.player_id = p.player_id
WHERE ps.season_no = 2024
  AND ps.season_type = 'REG'
ORDER BY ps.rushing_yards DESC
LIMIT 10;

--aggregate
SELECT
    team_id,
    ROUND(AVG(passing_yards), 1) AS avg_player_passing_yards,
    SUM(total_tds) AS total_player_tds
FROM nfl.player_season_stat
WHERE season_no = 2024
  AND season_type = 'REG'
GROUP BY team_id
ORDER BY avg_player_passing_yards DESC
LIMIT 10;