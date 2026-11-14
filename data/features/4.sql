--show last 3 week ids
SELECT week_id, season_no, season_type, week_no
FROM nfl.week
ORDER BY week_id DESC
LIMIT 3;

--show not existing
SELECT *
FROM nfl.week
WHERE season_no = 2024
AND week_no = 99;

--not providing week_id
INSERT INTO nfl.week
    (season_no, season_type, week_no)
VALUES
    (2024, 'REG', 99)
RETURNING week_id;

--generated week_id
SELECT *
FROM nfl.week
WHERE season_no = 2024
AND week_no = 99;

--show last 3 week ids
SELECT week_id, season_no, season_type, week_no
FROM nfl.week
ORDER BY week_id DESC
LIMIT 3;