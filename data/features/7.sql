--not sure bout this
CREATE VIEW nfl.player_season_details AS
SELECT
    ps.season_no,
    ps.season_type,
    ps.player_id,
    p.player_name,
    p.position,
    ps.team_id,
    ps.games,
    ps.passing_yards,
    ps.rushing_yards,
    ps.receiving_yards,
    ps.total_yards,
    ps.total_tds
FROM nfl.player_season_stat ps
JOIN nfl.player p
    ON ps.player_id = p.player_id;

CREATE VIEW nfl.regular_season_player_stats AS
SELECT *
FROM nfl.player_season_details
WHERE season_type = 'REG';

CREATE VIEW nfl.top_player_seasons AS
SELECT *
FROM nfl.regular_season_player_stats
WHERE total_yards >= 1000;