--bad insert
INSERT INTO nfl.player_season_stat
VALUES (
    2024,
    'REG',
    'FAKEPLAYER',
    'KC',
    17,
    0, 0, 0, 0, 0, 0, 0
);

--delete valid
DELETE FROM nfl.player
WHERE player_id = '00-0034844';