-- PostgreSQL schema for the NFL project.
-- Run from the repository root with: psql -d <database> -f data/sql/01_schema.sql

DROP SCHEMA IF EXISTS nfl CASCADE;
CREATE SCHEMA nfl;
SET search_path TO nfl, public;

-- Raw staging tables mirror the CSV headers. Text staging preserves empty CSV values.
CREATE TABLE raw_games (
 game_id text, season text, game_type text, week text, gameday text, weekday text, gametime text,
 away_team text, away_score text, home_team text, home_score text, location text, result text, total text,
 overtime text, old_game_id text, gsis text, nfl_detail_id text, pfr text, pff text, espn text, ftn text,
 away_rest text, home_rest text, away_moneyline text, home_moneyline text, spread_line text,
 away_spread_odds text, home_spread_odds text, total_line text, under_odds text, over_odds text,
 div_game text, roof text, surface text, temp text, wind text, away_qb_id text, home_qb_id text,
 away_qb_name text, home_qb_name text, away_coach text, home_coach text, referee text, stadium_id text, stadium text
);
CREATE TABLE raw_practice_stats (
 player_id text, player_name text, position text, team text, season text, week text, opponent text,
 passing_yards text, passing_tds text, interceptions text, rushing_yards text, rushing_tds text,
 receptions text, receiving_yards text, receiving_tds text
);
CREATE TABLE raw_roster (
 season text, team text, position text, depth_chart_position text, jersey_number text, status text,
 full_name text, first_name text, last_name text, birth_date text, height text, weight text, college text,
 gsis_id text, espn_id text, sportradar_id text, yahoo_id text, rotowire_id text, pff_id text, pfr_id text,
 fantasy_data_id text, sleeper_id text, years_exp text, headshot_url text, ngs_position text, week text,
 game_type text, status_description_abbr text, football_name text, esb_id text, gsis_it_id text, smart_id text,
 entry_year text, rookie_year text, draft_club text, draft_number text
);
CREATE TABLE raw_teams (season text, team text, full_name text, location text, nickname text, conference text, division text);

CREATE TABLE conferences (conference_code varchar(3) PRIMARY KEY);
CREATE TABLE divisions (conference_code varchar(3) REFERENCES conferences, division_name varchar(10), PRIMARY KEY (conference_code, division_name));
CREATE TABLE teams (team_code varchar(3) PRIMARY KEY, full_name varchar(100) NOT NULL, location varchar(50), nickname varchar(50), conference_code varchar(3), division_name varchar(10), FOREIGN KEY (conference_code, division_name) REFERENCES divisions(conference_code, division_name));
CREATE TABLE team_seasons (season smallint, team_code varchar(3) REFERENCES teams, PRIMARY KEY (season, team_code));

CREATE TABLE stadiums (stadium_id varchar(20) PRIMARY KEY, stadium_name varchar(100));
CREATE TABLE officials (official_name varchar(100) PRIMARY KEY);
CREATE TABLE games (game_id varchar(30) PRIMARY KEY, season smallint NOT NULL, game_type varchar(10) NOT NULL, week smallint, gameday date, weekday varchar(10), gametime time, location varchar(10), result smallint, total smallint, overtime boolean, stadium_id varchar(20) REFERENCES stadiums);
-- Historical games contain team codes that are not present in the 2025 teams file;
-- keep the code as a relationship key without rejecting those historical rows.
CREATE TABLE game_participants (game_id varchar(30) REFERENCES games ON DELETE CASCADE, team_code varchar(3) NOT NULL, home_away char(4), score smallint, PRIMARY KEY (game_id, home_away));
CREATE TABLE game_scores (game_id varchar(30) PRIMARY KEY REFERENCES games ON DELETE CASCADE, away_score smallint, home_score smallint);
CREATE TABLE game_schedule (game_id varchar(30) PRIMARY KEY REFERENCES games ON DELETE CASCADE, gameday date, weekday varchar(10), gametime time, week smallint);
CREATE TABLE game_conditions (game_id varchar(30) PRIMARY KEY REFERENCES games ON DELETE CASCADE, roof varchar(20), surface varchar(30), temperature smallint, wind smallint);
CREATE TABLE game_odds (game_id varchar(30) PRIMARY KEY REFERENCES games ON DELETE CASCADE, away_moneyline integer, home_moneyline integer, spread_line numeric(5,1), away_spread_odds integer, home_spread_odds integer, total_line numeric(5,1), under_odds integer, over_odds integer);
CREATE TABLE game_references (game_id varchar(30) PRIMARY KEY REFERENCES games ON DELETE CASCADE, old_game_id text, gsis text, nfl_detail_id text, pfr text, pff text, espn text, ftn text, div_game boolean);
CREATE TABLE game_personnel (game_id varchar(30) PRIMARY KEY REFERENCES games ON DELETE CASCADE, away_qb_id varchar(30), home_qb_id varchar(30), away_qb_name varchar(100), home_qb_name varchar(100), away_coach varchar(100), home_coach varchar(100), referee varchar(100) REFERENCES officials);

CREATE TABLE player_directory (player_key varchar(100) PRIMARY KEY, player_name varchar(150) NOT NULL, source varchar(20) NOT NULL);
CREATE TABLE roster_entries (roster_entry_id bigserial PRIMARY KEY, season smallint, team_code varchar(3), player_key varchar(100) REFERENCES player_directory, position varchar(10), depth_chart_position varchar(10), week smallint, game_type varchar(10));
CREATE TABLE player_identifiers (player_key varchar(100) PRIMARY KEY REFERENCES player_directory, gsis_id varchar(50), espn_id varchar(50), sportradar_id varchar(100), yahoo_id varchar(50), rotowire_id varchar(50), pff_id varchar(50), pfr_id varchar(50), fantasy_data_id varchar(50), sleeper_id varchar(50));
CREATE TABLE player_physical (player_key varchar(100) PRIMARY KEY REFERENCES player_directory, first_name varchar(75), last_name varchar(75), birth_date date, height_inches smallint, weight_pounds smallint);
CREATE TABLE player_college (player_key varchar(100) PRIMARY KEY REFERENCES player_directory, college varchar(150));
CREATE TABLE player_draft (player_key varchar(100) PRIMARY KEY REFERENCES player_directory, entry_year smallint, rookie_year smallint, draft_club varchar(3), draft_number smallint);
CREATE TABLE player_media (player_key varchar(100) PRIMARY KEY REFERENCES player_directory, headshot_url text, ngs_position varchar(30));
CREATE TABLE player_status (player_key varchar(100) REFERENCES player_directory, season smallint, status varchar(10), status_description_abbr varchar(10), PRIMARY KEY (player_key, season));
CREATE TABLE roster_positions (roster_entry_id bigint PRIMARY KEY REFERENCES roster_entries, jersey_number smallint, football_name varchar(100), esb_id varchar(50), gsis_it_id varchar(50), smart_id varchar(100));

CREATE TABLE practice_player_stats (stat_id bigserial PRIMARY KEY, player_key varchar(100) REFERENCES player_directory, player_name varchar(150), position varchar(10), team_code varchar(3), season smallint, week smallint, opponent varchar(3));
CREATE TABLE passing_stats (stat_id bigint PRIMARY KEY REFERENCES practice_player_stats, passing_yards integer, passing_tds integer, interceptions integer);
CREATE TABLE rushing_stats (stat_id bigint PRIMARY KEY REFERENCES practice_player_stats, rushing_yards integer, rushing_tds integer);
CREATE TABLE receiving_stats (stat_id bigint PRIMARY KEY REFERENCES practice_player_stats, receptions integer, receiving_yards integer, receiving_tds integer);
CREATE TABLE player_opponents (player_key varchar(100) REFERENCES player_directory, opponent varchar(3), PRIMARY KEY (player_key, opponent));
CREATE TABLE player_team_seasons (player_key varchar(100) REFERENCES player_directory, team_code varchar(3), season smallint, PRIMARY KEY (player_key, team_code, season));
CREATE TABLE player_seasons (player_key varchar(100) REFERENCES player_directory, season smallint, PRIMARY KEY (player_key, season));
