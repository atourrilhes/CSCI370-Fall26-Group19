from pathlib import Path
import pandas as pd

base = Path(".")
output = Path("clean")
output.mkdir(exist_ok=True)

weekly_player = pd.read_csv(base / "weekly_player_stats_trimmed.csv")
weekly_team = pd.read_csv(base / "weekly_team_stats_offense.csv")
yearly_player = pd.read_csv(base / "yearly_player_stats_offense.csv")
yearly_team = pd.read_csv(base / "yearly_team_stats_offense.csv")


# season
season = pd.concat([
    weekly_player[["season"]],
    weekly_team[["season"]],
    yearly_player[["season"]],
    yearly_team[["season"]]
])

season = season.drop_duplicates()
season = season.sort_values("season")
season = season.rename(columns={"season": "season_no"})
season["season_no"] = season["season_no"].astype(int)

season.to_csv(output / "season.csv", index=False)


# week
week = pd.concat([
    weekly_player[["season", "season_type", "week"]],
    weekly_team[["season", "season_type", "week"]]
])

week = week.drop_duplicates()
week = week.sort_values(["season", "season_type", "week"])
week = week.reset_index(drop=True)

week.insert(0, "week_id", range(1, len(week) + 1))

week = week.rename(columns={
    "season": "season_no",
    "week": "week_no"
})

week["season_no"] = week["season_no"].astype(int)
week["week_no"] = week["week_no"].astype(int)

week.to_csv(output / "week.csv", index=False)


# team
team = pd.concat([
    weekly_player[["team"]],
    weekly_team[["team"]],
    yearly_player[["team"]],
    yearly_team[["team"]]
])

team = team.drop_duplicates()
team = team.sort_values("team")
team = team.rename(columns={"team": "team_id"})

team.to_csv(output / "team.csv", index=False)


# player
player = pd.concat([
    weekly_player[
        ["player_id", "player_name", "birth_date",
         "height", "weight", "position"]
    ],
    yearly_player[
        ["player_id", "player_name", "birth_date",
         "height", "weight", "position"]
    ]
])

player = player.drop_duplicates("player_id")

player = player.rename(columns={
    "height": "height_inches",
    "weight": "weight_lbs"
})

player["height_inches"] = player["height_inches"].astype(int)
player["weight_lbs"] = player["weight_lbs"].astype(int)

player.to_csv(output / "player.csv", index=False)


team_stat_columns = [
    "wins",
    "losses",
    "ties",
    "complete_pass",
    "incomplete_pass",
    "passing_yards",
    "receiving_yards",
    "rushing_yards",
    "team_offense_yards",
    "total_yards",
    "total_tds"
]

player_stat_columns = [
    "complete_pass",
    "incomplete_pass",
    "passing_yards",
    "receiving_yards",
    "rushing_yards",
    "total_yards",
    "total_tds"
]


# team season stats
team_season = yearly_team[[
    "season",
    "season_type",
    "team",
    "wins",
    "losses",
    "ties",
    "complete_pass",
    "incomplete_pass",
    "passing_yards",
    "receiving_yards",
    "rushing_yards",
    "team_offense_yards",
    "total_yards",
    "total_tds"
]].copy()

team_season = team_season.rename(columns={
    "season": "season_no",
    "team": "team_id"
})

team_season["season_no"] = team_season["season_no"].astype(int)
team_season[team_stat_columns] = team_season[team_stat_columns].astype(int)

team_season.to_csv(
    output / "team_season_stat.csv",
    index=False
)


# team week stats
team_week = weekly_team[[
    "season",
    "season_type",
    "week",
    "team",
    "game_id",
    "wins",
    "losses",
    "ties",
    "complete_pass",
    "incomplete_pass",
    "passing_yards",
    "receiving_yards",
    "rushing_yards",
    "team_offense_yards",
    "total_yards",
    "total_tds"
]].copy()

team_week = team_week.merge(
    week,
    left_on=["season", "season_type", "week"],
    right_on=["season_no", "season_type", "week_no"]
)

team_week = team_week[[
    "week_id",
    "team",
    "game_id",
    "wins",
    "losses",
    "ties",
    "complete_pass",
    "incomplete_pass",
    "passing_yards",
    "receiving_yards",
    "rushing_yards",
    "team_offense_yards",
    "total_yards",
    "total_tds"
]]

team_week = team_week.rename(columns={
    "team": "team_id"
})

team_week[team_stat_columns] = team_week[team_stat_columns].astype(int)

team_week.to_csv(
    output / "team_week_stat.csv",
    index=False
)


# player season stats
player_season = yearly_player[[
    "season",
    "season_type",
    "player_id",
    "team",
    "games",
    "complete_pass",
    "incomplete_pass",
    "passing_yards",
    "receiving_yards",
    "rushing_yards",
    "total_yards",
    "total_tds"
]].copy()

player_season = player_season.rename(columns={
    "season": "season_no",
    "team": "team_id"
})

player_season["season_no"] = player_season["season_no"].astype(int)
player_season["games"] = player_season["games"].astype(int)
player_season[player_stat_columns] = player_season[player_stat_columns].astype(int)

player_season.to_csv(
    output / "player_season_stat.csv",
    index=False
)


# player week stats
player_week = weekly_player[[
    "season",
    "season_type",
    "week",
    "player_id",
    "team",
    "complete_pass",
    "incomplete_pass",
    "passing_yards",
    "receiving_yards",
    "rushing_yards",
    "total_yards",
    "total_tds"
]].copy()

player_week = player_week.merge(
    week,
    left_on=["season", "season_type", "week"],
    right_on=["season_no", "season_type", "week_no"]
)

player_week = player_week[[
    "week_id",
    "player_id",
    "team",
    "complete_pass",
    "incomplete_pass",
    "passing_yards",
    "receiving_yards",
    "rushing_yards",
    "total_yards",
    "total_tds"
]]

player_week = player_week.rename(columns={
    "team": "team_id"
})

player_week[player_stat_columns] = player_week[player_stat_columns].astype(int)

player_week.to_csv(
    output / "player_week_stat.csv",
    index=False
)


print("Done. Clean CSV files created in ./clean/")