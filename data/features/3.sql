--show before
SELECT
    conname AS constraint_name,
    contype AS constraint_type,
    pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE conrelid = 'nfl.player_season_stat'::regclass;

--add constraint
ALTER TABLE nfl.player_season_stat
ADD CONSTRAINT chk_games
CHECK (games >= 0);

--show after
SELECT
    conname AS constraint_name,
    contype AS constraint_type,
    pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE conrelid = 'nfl.player_season_stat'::regclass;

--trigger new constraint
UPDATE nfl.player_season_stat
SET games = -1
WHERE player_id = (
    SELECT player_id
    FROM nfl.player_season_stat
    LIMIT 1
);