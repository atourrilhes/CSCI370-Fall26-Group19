import os
import streamlit as st
import psycopg
import pandas as pd


def get_connection():
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ.get("DB_NAME", "nfl_project 2"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ["DB_PASSWORD"],
        options="-c search_path=nfl,public"
    )


def run_query(sql, params=()):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
            columns = [desc.name for desc in cur.description]
    return pd.DataFrame(rows, columns=columns)


def run_change(sql, params, multiple_rows=False):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if multiple_rows:
                cur.executemany(sql, params)
            else:
                cur.execute(sql, params)
            return cur.rowcount


PLAYER_STATS = ["complete_pass", "incomplete_pass", "passing_yards",
                "receiving_yards", "rushing_yards", "total_yards", "total_tds"]
TEAM_STATS = ["wins", "losses", "ties", "team_offense_yards"] + PLAYER_STATS

TEAM_NAMES = {
    "ARI": "Arizona Cardinals", "ATL": "Atlanta Falcons", "BAL": "Baltimore Ravens",
    "BUF": "Buffalo Bills", "CAR": "Carolina Panthers", "CHI": "Chicago Bears",
    "CIN": "Cincinnati Bengals", "CLE": "Cleveland Browns", "DAL": "Dallas Cowboys",
    "DEN": "Denver Broncos", "DET": "Detroit Lions", "GB": "Green Bay Packers",
    "HOU": "Houston Texans", "IND": "Indianapolis Colts", "JAX": "Jacksonville Jaguars",
    "KC": "Kansas City Chiefs", "LA": "Los Angeles Rams", "LAC": "Los Angeles Chargers",
    "LV": "Las Vegas Raiders", "MIA": "Miami Dolphins", "MIN": "Minnesota Vikings",
    "NE": "New England Patriots", "NO": "New Orleans Saints", "NYG": "New York Giants",
    "NYJ": "New York Jets", "PHI": "Philadelphia Eagles", "PIT": "Pittsburgh Steelers",
    "SEA": "Seattle Seahawks", "SF": "San Francisco 49ers", "TB": "Tampa Bay Buccaneers",
    "TEN": "Tennessee Titans", "WAS": "Washington Commanders"
}


def get_week_range():
    # week_id is not necessarily in chronological order.
    week_ids = list(week_labels)
    left, right = st.columns(2)
    first = left.selectbox("From", week_ids, format_func=week_labels.get)
    last = right.selectbox("To", week_ids, index=len(week_ids)-1,
                           format_func=week_labels.get)
    if week_ids.index(first) > week_ids.index(last):
        st.warning("Select a valid time range.")
        st.stop()
    return week_ids[week_ids.index(first):week_ids.index(last)+1]


def weekly_sql(kind):
    if kind == "player":
        return """SELECT s.*, w.season_no, w.season_type, w.week_no
                  FROM player_week_stat s JOIN week w USING (week_id)"""

    # Wins/losses/ties in the CSV are cumulative. Subtract the previous week.
    # Do this before filtering weeks so the first selected week is accurate.
    stat_columns = ", ".join("s." + stat for stat in PLAYER_STATS)
    return f"""SELECT s.week_id, s.team_id, w.season_no, w.season_type, w.week_no,
                      s.team_offense_yards, {stat_columns},
                      s.wins - LAG(s.wins, 1, 0) OVER season_order AS wins,
                      s.losses - LAG(s.losses, 1, 0) OVER season_order AS losses,
                      s.ties - LAG(s.ties, 1, 0) OVER season_order AS ties
               FROM team_week_stat s JOIN week w USING (week_id)
               WINDOW season_order AS (PARTITION BY s.team_id, w.season_no
                  ORDER BY CASE WHEN w.season_type = 'REG' THEN 0 ELSE 1 END, w.week_no)"""


def search_page(kind):
    st.header(kind.title() + " Search")
    weeks = get_week_range()
    name = st.text_input("Search by name")
    is_player = kind == "player"
    stats = PLAYER_STATS if is_player else TEAM_STATS
    id_column = kind + "_id"
    # Only fixed column names from the lists above are added to the SQL.
    totals = ", ".join(f"SUM(s.{stat}) AS {stat}" for stat in stats)
    source = weekly_sql(kind)
    if is_player:
        team = st.selectbox("Team", ["All"] + list(teams))
        query = f"""WITH stats AS ({source})
                    SELECT p.player_id, p.player_name, p.position,
                           STRING_AGG(DISTINCT s.team_id, ', ') AS teams, {totals}
                    FROM stats s JOIN player p USING (player_id)
                    WHERE p.player_name ILIKE %s AND s.week_id = ANY(%s)
                      AND (%s = 'All' OR s.team_id = %s)
                    GROUP BY p.player_id, p.player_name, p.position
                    ORDER BY p.player_name"""
        results = run_query(query, ("%" + name + "%", weeks, team, team))
        display_columns = ["player_name", "player_id", "position", "teams"]
        labels = players
    else:
        matching_teams = [code for code in teams if name.lower() in teams[code].lower()]
        query = f"""WITH stats AS ({source})
                    SELECT s.team_id, {totals} FROM stats s
                    WHERE s.team_id = ANY(%s) AND s.week_id = ANY(%s)
                    GROUP BY s.team_id ORDER BY s.team_id"""
        results = run_query(query, (matching_teams, weeks))
        results.insert(0, "team_name", results.team_id.map(teams))
        display_columns = ["team_name", "team_id"]
        labels = teams
    if results.empty:
        st.write("No matching records.")
        return

    default_stats = ["total_yards", "total_tds"] if is_player else ["total_yards", "wins", "losses"]
    selected_stats = st.multiselect("Statistics", stats, default=default_stats)
    st.dataframe(results[display_columns + selected_stats], hide_index=True)
    view = st.radio("View", ["Statistics", "Compare"], horizontal=True)
    if is_player and team != "All":
        st.caption("Search, profiles and comparisons are filtered to the selected team.")
    if view == "Compare":
        st.subheader("Compare " + kind.title() + "s")
        # Compare any two players/teams, even if the search only shows one.
        left, right = st.columns(2)
        first = left.selectbox("First " + kind, list(labels), format_func=labels.get)
        second = right.selectbox("Second " + kind, list(labels), format_func=labels.get,
                                 index=min(1, len(labels)-1))
        if first == second:
            st.write("Select two different records.")
            return
        team_filter = " AND s.team_id = %s" if is_player and team != "All" else ""
        params = ([first, second], weeks)
        if team_filter:
            params += (team,)
        comparison = run_query(f"""WITH stats AS ({source})
            SELECT s.{id_column}, {totals} FROM stats s
            WHERE s.{id_column} = ANY(%s) AND s.week_id = ANY(%s){team_filter}
            GROUP BY s.{id_column}""", params)
        comparison = comparison.set_index(id_column).reindex([first, second])
        comparison.index = [labels[first], labels[second]]
        st.table(comparison.T)
    else:
        selected_id = st.selectbox("Select " + kind, results[id_column].tolist(),
                                   format_func=labels.get)
        st.subheader(labels[selected_id] + " - Statistics")
        if is_player:
            st.dataframe(run_query("SELECT * FROM player WHERE player_id = %s", (selected_id,)),
                         hide_index=True)
            st.write("Team history")
            st.dataframe(run_query("""SELECT DISTINCT w.season_no, s.team_id
                FROM player_week_stat s JOIN week w USING (week_id)
                WHERE s.player_id = %s ORDER BY w.season_no, s.team_id""", (selected_id,)),
                hide_index=True)
        team_filter = " AND team_id = %s" if is_player and team != "All" else ""
        params = (selected_id, weeks)
        if team_filter:
            params += (team,)
        records = run_query(f"""WITH stats AS ({source}) SELECT * FROM stats
            WHERE {id_column} = %s AND week_id = ANY(%s){team_filter}
            ORDER BY season_no, CASE WHEN season_type = 'REG' THEN 0 ELSE 1 END, week_no""", params)
        columns = ["season_no", "season_type", "week_no", "team_id"] + selected_stats
        st.dataframe(records[columns], hide_index=True)
        stat = st.selectbox("Statistic to graph", stats)
        if not records.empty:
            records["week"] = (records.season_no.astype(str) + " W"
                               + records.week_no.astype(str).str.zfill(2) + " " + records.season_type)
            st.line_chart(records, x="week", y=stat)
        with st.expander("Original season statistics"):
            st.caption("Imported full-season totals. Weekly edits do not update this table.")
            years = sorted({week_years[week_id] for week_id in weeks})
            season_params = (selected_id, years)
            if team_filter:
                season_params += (team,)
            st.dataframe(run_query(f"""SELECT * FROM {kind}_season_stat
                WHERE {id_column} = %s AND season_no = ANY(%s){team_filter}
                ORDER BY season_no, season_type, team_id""", season_params), hide_index=True)


def data_manager():
    st.header("Data Manager")
    kind = st.radio("Weekly statistics", ["player", "team"], horizontal=True)
    is_player = kind == "player"
    table_name = kind + "_week_stat"
    id_column = kind + "_id"
    stats = PLAYER_STATS if is_player else TEAM_STATS
    extra_column = "team_id" if is_player else "game_id"
    columns = ["week_id", id_column, extra_column] + stats
    placeholders = ", ".join(["%s"] * len(columns))
    insert_sql = f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({placeholders})"
    st.caption("Changes affect weekly records only. Seasons, weeks and players must already exist.")
    if not is_player:
        st.warning("Wins, losses and ties are cumulative. Check later weeks after changing them.")

    st.subheader("Import CSV")
    st.write("Required columns: " + ", ".join(columns))
    upload = st.file_uploader("Choose a weekly CSV", type="csv", key=kind)
    if upload is not None:
        csv_data = pd.read_csv(upload, dtype=str, keep_default_na=False)
        if set(csv_data.columns) != set(columns) or csv_data.empty:
            st.error("CSV must contain the required columns and at least one record.")
        elif st.button("Import records"):
            for column in columns:
                csv_data[column] = csv_data[column].str.strip()
            if (csv_data[columns] == "").any().any():
                st.error("CSV cannot contain blank values.")
            else:
                for column in ["week_id"] + stats:
                    csv_data[column] = csv_data[column].astype(int)
                rows = list(csv_data[columns].itertuples(index=False, name=None))
                count = run_change(insert_sql, rows, multiple_rows=True)
                st.success(f"Imported {count} records.")

    st.subheader("Add / Update / Delete Weekly Record")
    labels = players if is_player else teams
    selected_id = st.selectbox("Select " + kind, list(labels), format_func=labels.get)
    week_id = st.selectbox("Season / Week", list(week_labels), format_func=week_labels.get)
    existing = run_query(f"SELECT * FROM {table_name} WHERE week_id = %s AND {id_column} = %s",
                         (week_id, selected_id))
    action = st.radio("Action", ["Add", "Update", "Delete"], horizontal=True)
    if action == "Add" and not existing.empty:
        st.write("This record already exists. Choose Update or Delete.")
        return
    if action != "Add" and existing.empty:
        st.write("No existing record found. Choose Add.")
        return
    old = {} if existing.empty else existing.iloc[0].to_dict()
    if action == "Delete":
        st.dataframe(existing, hide_index=True)
        if st.checkbox("Confirm deletion") and st.button("Delete Record"):
            count = run_change(f"DELETE FROM {table_name} WHERE week_id = %s AND {id_column} = %s",
                               (week_id, selected_id))
            st.success(f"Deleted {count} record(s).")
        return

    with st.form(f"{kind}_{selected_id}_{week_id}_{action}"):
        if is_player:
            team_ids = list(teams)
            team_id = st.selectbox("Team", team_ids, index=team_ids.index(old.get("team_id", team_ids[0])),
                                   format_func=teams.get)
            extra_value = team_id
        else:
            extra_value = st.text_input("Game ID", value=old.get("game_id", ""), max_chars=15)
        values = []
        for stat in stats:
            minimum = 0 if stat in ["wins", "losses", "ties"] else None
            values.append(st.number_input(stat, value=int(old.get(stat, 0)), min_value=minimum, step=1))
        submitted = st.form_submit_button(action + " Record")
    if submitted:
        if not extra_value.strip():
            st.error("Enter a game ID or team.")
            return
        if action == "Add":
            count = run_change(insert_sql, (week_id, selected_id, extra_value, *values))
        else:
            assignments = ", ".join(column + " = %s" for column in [extra_column] + stats)
            count = run_change(f"UPDATE {table_name} SET {assignments} WHERE week_id = %s AND {id_column} = %s",
                               (extra_value, *values, week_id, selected_id))
        st.success(f"{action}: {count} record(s) affected.")


# Main page and navigation
st.set_page_config(page_title="FSA 3000", layout="wide")
st.sidebar.title("FSA 3000")
page = st.sidebar.radio("Page", ["Dashboard", "Players", "Teams", "Data Manager"])
try:
    if page == "Dashboard":
        st.title("Football Analyser 3000")
        st.write("Search and compare NFL players and teams, or manage weekly records using the sidebar.")
    else:
        week_table = run_query("""SELECT * FROM week ORDER BY season_no,
            CASE WHEN season_type = 'REG' THEN 0 ELSE 1 END, week_no""")
        week_labels = {int(row.week_id): f"{row.season_no} {row.season_type} Week {row.week_no}"
                       for row in week_table.itertuples()}
        week_years = dict(zip(week_table.week_id, week_table.season_no.astype(int)))
        team_ids = run_query("SELECT team_id FROM team ORDER BY team_id").team_id.tolist()
        teams = {code: TEAM_NAMES.get(code, code) + " (" + code + ")" for code in team_ids}
        player_table = run_query("SELECT player_id, player_name FROM player ORDER BY player_name")
        players = dict(zip(player_table.player_id, player_table.player_name + " (" + player_table.player_id + ")"))
        if not week_labels or not teams or not players:
            st.error("Load the database before using the site.")
        elif page == "Players":
            search_page("player")
        elif page == "Teams":
            search_page("team")
        else:
            data_manager()
except KeyError as error:
    if error.args == ("DB_PASSWORD",):
        st.error("Set DB_PASSWORD in your terminal before running the site.")
    else:
        raise
except (psycopg.Error, ValueError) as error:
    st.error(str(error))
