import os
import streamlit as st
import psycopg
import pandas as pd
import altair as alt


# Database connection (same approach as app.py)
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


# INSERT, UPDATE and DELETE are committed when the connection closes.
def run_change(sql, params=()):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.rowcount


PLAYER_STATS = ["complete_pass", "incomplete_pass", "passing_yards",
                "receiving_yards", "rushing_yards", "total_yards", "total_tds"]
RECORD_STATS = ["wins", "losses", "ties"]
TEAM_STATS = RECORD_STATS + PLAYER_STATS[:-2] + ["team_offense_yards"] + PLAYER_STATS[-2:]

TEAM_NAMES = {
    "ARI": "Arizona Cardinals", "ATL": "Atlanta Falcons",
    "BAL": "Baltimore Ravens", "BUF": "Buffalo Bills",
    "CAR": "Carolina Panthers", "CHI": "Chicago Bears",
    "CIN": "Cincinnati Bengals", "CLE": "Cleveland Browns",
    "DAL": "Dallas Cowboys", "DEN": "Denver Broncos",
    "DET": "Detroit Lions", "GB": "Green Bay Packers",
    "HOU": "Houston Texans", "IND": "Indianapolis Colts",
    "JAX": "Jacksonville Jaguars", "KC": "Kansas City Chiefs",
    "LA": "Los Angeles Rams", "LAC": "Los Angeles Chargers",
    "LV": "Las Vegas Raiders", "MIA": "Miami Dolphins",
    "MIN": "Minnesota Vikings", "NE": "New England Patriots",
    "NO": "New Orleans Saints", "NYG": "New York Giants",
    "NYJ": "New York Jets", "PHI": "Philadelphia Eagles",
    "PIT": "Pittsburgh Steelers", "SEA": "Seattle Seahawks",
    "SF": "San Francisco 49ers", "TB": "Tampa Bay Buccaneers",
    "TEN": "Tennessee Titans", "WAS": "Washington Commanders"
}


def title_for(column):
    return {"total_tds": "Total Touchdowns", "complete_pass": "Complete Passes",
            "incomplete_pass": "Incomplete Passes", "team_id": "Team",
            "player_id": "Player ID", "week_no": "Week", "season_no": "Season",
            "season_type": "Season Type", "game_id": "Game ID"}.get(
                column, column.replace("_", " ").title())


def team_label(team):
    return f"{TEAM_NAMES.get(team, team)} ({team})"


def show_table(table):
    st.dataframe(table.rename(columns=title_for), hide_index=True,
                 use_container_width=True)


# All SQL identifiers are chosen from these fixed lists, never from typed input.
def stat_columns(kind):
    return PLAYER_STATS if kind == "Player" else TEAM_STATS


def id_column(kind):
    return "player_id" if kind == "Player" else "team_id"


def weekly_source(kind):
    if kind == "Player":
        return """SELECT s.*, w.season_no, w.season_type, w.week_no
                  FROM nfl.player_week_stat s JOIN nfl.week w USING (week_id)"""

    # Team W/L/T in Kaggle are cumulative, even across REG -> POST.
    # LAG gets the previous record before we filter to the requested weeks.
    stats = ", ".join("s." + c for c in PLAYER_STATS + ["team_offense_yards"])
    record = ", ".join(
        f"s.{c} - LAG(s.{c}, 1, 0) OVER season_order AS {c}"
        for c in RECORD_STATS
    )
    return f"""SELECT s.week_id, s.team_id, s.game_id, w.season_no,
                      w.season_type, w.week_no, {stats}, {record}
               FROM nfl.team_week_stat s JOIN nfl.week w USING (week_id)
               WINDOW season_order AS (PARTITION BY s.team_id, w.season_no
                 ORDER BY CASE WHEN w.season_type = 'REG' THEN 0 ELSE 1 END,
                          w.week_no)"""


def totals_sql(columns):
    return ", ".join(f"SUM(s.{c}) AS {c}" for c in columns)


def go(page, **values):
    st.session_state.update(values)
    st.session_state.page = page


def back(page):
    st.button("\u2190 Back", on_click=go, args=(page,))


def week_label(week_id):
    return week_labels[week_id]


def period_filter():
    cols = st.columns(2)
    start = cols[0].selectbox("From", week_ids, format_func=week_label,
                              key="from_week")
    end = cols[1].selectbox("To", week_ids, index=len(week_ids) - 1,
                            format_func=week_label, key="to_week")
    if week_ids.index(start) > week_ids.index(end):
        st.warning("The start week must come before the end week.")
        st.stop()
    # week_id is an identifier, not necessarily in chronological order.
    return week_ids[week_ids.index(start):week_ids.index(end) + 1]


def player_options(table):
    return dict(zip(table["player_id"],
                    table["player_name"] + " (" + table["player_id"] + ")"))


def entity_options(kind):
    if kind == "Player":
        return player_options(run_query(
            "SELECT player_id, player_name FROM nfl.player ORDER BY player_name, player_id"))
    return {team: team_label(team) for team in teams}


def dashboard():
    st.title("Dashboard")
    st.markdown("<div class='welcome'>Welcome to<br><b>Football Analyser <span>3000</span></b></div>",
                unsafe_allow_html=True)
    cols = st.columns(3)
    for col, label, description, page in zip(
        cols, ["Team Search", "Player Search", "Manage Data"],
        ["Analyse and compare team data", "Analyse and compare player data",
         "Add, update or delete weekly data"], ["Teams", "Players", "Data Manager"]
    ):
        with col:
            with st.container(border=True):
                st.button(label, use_container_width=True, on_click=go, args=(page,))
                st.caption(description)
    st.caption("Football statistics from the local NFL database.")


def search_page(kind):
    st.title(f"{kind} Search")
    back("Dashboard")
    weeks = period_filter()
    cols = st.columns(2)
    name = cols[0].text_input(f"Search {kind} Name", key=f"search_{kind}")
    stats = stat_columns(kind)
    default = ["total_yards", "total_tds"] if kind == "Player" else ["total_yards", "wins", "losses"]
    chosen = st.multiselect("Statistics to display", stats, default=default,
                            format_func=title_for, key=f"columns_{kind}")
    if kind == "Player":
        team = cols[1].selectbox("Team", ["All"] + teams,
                                 format_func=lambda t: t if t == "All" else team_label(t))
        sql = f"""WITH stats AS ({weekly_source(kind)})
                  SELECT p.player_name, p.player_id, p.position,
                         STRING_AGG(DISTINCT s.team_id, ', ' ORDER BY s.team_id) AS team_id,
                         {totals_sql(stats)}
                  FROM stats s JOIN nfl.player p USING (player_id)
                  WHERE p.player_name ILIKE %s AND s.week_id = ANY(%s)
                    AND (%s = 'All' OR s.team_id = %s)
                  GROUP BY p.player_name, p.player_id, p.position
                  ORDER BY p.player_name, p.player_id"""
        table = run_query(sql, (f"%{name}%", weeks, team, team))
        base = ["player_name", "player_id", "position", "team_id"]
        options = player_options(table)
    else:
        matching = [t for t in teams if name.casefold() in team_label(t).casefold()]
        sql = f"""WITH stats AS ({weekly_source(kind)})
                  SELECT s.team_id, {totals_sql(stats)}
                  FROM stats s JOIN nfl.team t USING (team_id)
                  WHERE s.team_id = ANY(%s) AND s.week_id = ANY(%s)
                  GROUP BY s.team_id ORDER BY s.team_id"""
        table = run_query(sql, (matching, weeks))
        table.insert(0, "team_name", table.team_id.map(TEAM_NAMES).fillna(table.team_id))
        base = ["team_name", "team_id"]
        options = {t: team_label(t) for t in table.team_id}
    if table.empty:
        st.info("No matching records in this time range.")
        return
    show_table(table[base + chosen])
    st.caption(f"{len(table):,} results. Click a column header to sort.")
    if kind == "Player" and team != "All":
        st.caption("Player profiles and comparisons include all teams in the selected time range.")
    selected = st.selectbox(f"Select {kind} to view", list(options), format_func=options.get)
    st.button("View Statistics", on_click=go, args=("Stats",),
              kwargs={"kind": kind, "entity": selected})
    st.divider()
    st.subheader(f"Compare {kind}s")
    cols = st.columns(2)
    first = cols[0].selectbox(f"{kind} 1", list(options), format_func=options.get)
    second = cols[1].selectbox(f"{kind} 2", list(options), index=min(1, len(options) - 1),
                              format_func=options.get)
    st.button("Compare", disabled=first == second, on_click=go, args=("Compare",),
              kwargs={"kind": kind, "compare_pair": (first, second)})


def detail_page():
    kind, entity = st.session_state.kind, st.session_state.entity
    options = entity_options(kind)
    st.title(f"{options.get(entity, entity)} - Stats")
    back(kind + "s")
    column = id_column(kind)
    if kind == "Player":
        profile = run_query("""SELECT player_name, position, birth_date,
                                      height_inches, weight_lbs
                               FROM nfl.player WHERE player_id = %s""", (entity,))
        if not profile.empty:
            p = profile.iloc[0]
            st.caption(f"{p.position} | Born {p.birth_date} | {p.height_inches} in | {p.weight_lbs} lbs")
        history = run_query("""SELECT w.season_no, s.team_id,
                                    MIN(w.week_no) AS first_week, MAX(w.week_no) AS last_week
                               FROM nfl.player_week_stat s JOIN nfl.week w USING (week_id)
                               WHERE s.player_id = %s
                               GROUP BY w.season_no, s.team_id
                               ORDER BY w.season_no, first_week""", (entity,))
        if not history.empty:
            latest = run_query("""SELECT s.team_id FROM nfl.player_week_stat s
                JOIN nfl.week w USING (week_id) WHERE s.player_id = %s
                ORDER BY w.season_no DESC,
                  CASE WHEN w.season_type = 'POST' THEN 1 ELSE 0 END DESC,
                  w.week_no DESC LIMIT 1""", (entity,))
            st.subheader("Latest recorded team: " + team_label(latest.iloc[0].team_id))
            with st.expander("Team history", expanded=True):
                show_table(history)
    else:
        st.subheader(team_label(entity))
    weeks = period_filter()
    stats = stat_columns(kind)
    chosen = st.multiselect("Statistics to display", stats, default=stats,
                            format_func=title_for, key="detail_columns")
    table = run_query(f"""WITH stats AS ({weekly_source(kind)})
        SELECT * FROM stats WHERE {column} = %s AND week_id = ANY(%s)
        ORDER BY season_no, CASE WHEN season_type = 'REG' THEN 0 ELSE 1 END, week_no""",
        (entity, weeks))
    if table.empty:
        st.info("No weekly records in this time range.")
    else:
        base = ["season_no", "season_type", "week_no"]
        if kind == "Player":
            base.append("team_id")
        show_table(table[base + chosen])
    metric = st.selectbox("Choose statistic to graph", stats, format_func=title_for)
    st.button("View Stat Over Time", on_click=go, args=("Stat Viewer",),
              kwargs={"metric": metric})
    # The separate yearly CSVs are historical snapshots, not updated by weekly edits.
    with st.expander("Original season statistics"):
        st.caption("Imported season snapshots for the selected years; not recalculated after weekly edits.")
        years = sorted({week_years[w] for w in weeks})
        table = run_query(f"""SELECT * FROM nfl.{kind.lower()}_season_stat
            WHERE {column} = %s AND season_no = ANY(%s)
            ORDER BY season_no, CASE WHEN season_type = 'REG' THEN 0 ELSE 1 END, team_id""",
            (entity, years))
        show_table(table.drop(columns=[column]))


def graph_page():
    kind, entity = st.session_state.kind, st.session_state.entity
    back("Stats")
    stats = stat_columns(kind)
    metric = st.selectbox("Statistic", stats, index=stats.index(st.session_state.metric),
                          format_func=title_for, key="graph_metric")
    st.title(f"{title_for(metric)} Over Time")
    st.caption(entity_options(kind).get(entity, entity))
    weeks = period_filter()
    table = run_query(f"""WITH stats AS ({weekly_source(kind)})
        SELECT week_id, {metric} AS value FROM stats
        WHERE {id_column(kind)} = %s AND week_id = ANY(%s)""", (entity, weeks))
    if table.empty:
        st.info("No data to graph.")
        return
    table["week"] = table.week_id.map(week_labels)
    chart = alt.Chart(table).mark_line(point=True).encode(
        x=alt.X("week:O", sort=[week_label(w) for w in weeks], title="Season / Week",
                axis=alt.Axis(labelOverlap=True)),
        y=alt.Y("value:Q", title=title_for(metric), scale=alt.Scale(zero=False)),
        tooltip=["week", alt.Tooltip("value:Q", title=title_for(metric))]
    ).properties(height=380)
    st.altair_chart(chart, use_container_width=True)


def compare_page():
    kind = st.session_state.kind
    st.title(f"Compare {kind}s")
    back(kind + "s")
    weeks = period_filter()
    options = entity_options(kind)
    ids = list(options)
    initial = st.session_state.compare_pair
    cols = st.columns(2)
    first = cols[0].selectbox(f"{kind} 1", ids, index=ids.index(initial[0]), format_func=options.get)
    second = cols[1].selectbox(f"{kind} 2", ids, index=ids.index(initial[1]), format_func=options.get)
    stats = stat_columns(kind)
    chosen = st.multiselect("Compare statistics", stats, default=stats, format_func=title_for)
    if first == second:
        st.info("Select two different records to compare.")
        return
    column = id_column(kind)
    table = run_query(f"""WITH stats AS ({weekly_source(kind)})
        SELECT s.{column}, STRING_AGG(DISTINCT s.team_id, ', ' ORDER BY s.team_id) AS teams,
               {totals_sql(stats)} FROM stats s
        WHERE s.{column} = ANY(%s) AND s.week_id = ANY(%s)
        GROUP BY s.{column}""", ([first, second], weeks)).set_index(column)
    for col, entity in zip(cols, [first, second]):
        with col:
            st.subheader(options[entity])
            if entity in table.index and kind == "Player":
                st.caption("Teams: " + table.loc[entity, "teams"])
            if entity not in table.index:
                st.info("No records in this time range.")
    for stat in chosen:
        values = [int(table.loc[e, stat]) if e in table.index else None for e in [first, second]]
        scale = max([abs(v) for v in values if v is not None] + [1])
        for col, value in zip(cols, values):
            with col:
                if value is None:
                    st.write(f"{title_for(stat)}: No data")
                else:
                    st.write(f"{title_for(stat)}: {value:,}")
                    st.progress(abs(value) / scale)
    st.caption("Bars show relative magnitude for each statistic; the numbers retain their signs.")


# Weekly data manager: all required columns from the existing schema.
def manager_columns(kind):
    if kind == "Player":
        return ["week_id", "player_id", "team_id"] + PLAYER_STATS
    return ["week_id", "team_id", "game_id"] + TEAM_STATS


def insert_sql(kind):
    columns = manager_columns(kind)
    return (f"INSERT INTO nfl.{kind.lower()}_week_stat ({', '.join(columns)}) "
            f"VALUES ({', '.join(['%s'] * len(columns))})")


def csv_import(kind):
    columns = manager_columns(kind)
    st.subheader("Import CSV")
    st.caption("Use the same column names as the cleaned weekly CSV. Existing records are not overwritten.")
    st.download_button("CSV header template", ",".join(columns) + "\n",
                       file_name=f"{kind.lower()}_week_stat_template.csv", mime="text/csv")
    upload = st.file_uploader("Import CSV", type="csv", key=f"csv_{kind}")
    if upload is None:
        return
    try:
        table = pd.read_csv(upload, dtype=str, keep_default_na=False)
        if set(table.columns) != set(columns) or len(table.columns) != len(columns):
            raise ValueError("CSV columns must match the template exactly.")
        if table.empty:
            raise ValueError("CSV contains no records.")
        for c in columns:
            table[c] = table[c].str.strip()
            if (table[c] == "").any():
                raise ValueError(f"Missing value in {c}.")
            if c not in ("player_id", "team_id", "game_id"):
                if not table[c].str.fullmatch(r"[+-]?\d+").all():
                    raise ValueError(f"{c} must contain whole integers, without decimals.")
                table[c] = table[c].map(int)
        table = table[columns]
    except (ValueError, pd.errors.ParserError) as error:
        st.error(str(error))
        return
    show_table(table.head(10))
    if st.button(f"Import {len(table):,} entries"):
        # Import all rows in one transaction, so a failed row rolls back the file.
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.executemany(insert_sql(kind), list(table.itertuples(index=False, name=None)))
        st.success(f"CSV successfully imported {len(table):,} entries.")


def record_form(kind, editing):
    action = "Manage Existing Record" if editing else "Manual Entry"
    st.subheader(action)
    prefix = f"{kind}_{editing}"
    options = entity_options(kind)
    cols = st.columns([2, 1])
    entity = cols[0].selectbox(f"Search & Select {kind}", list(options),
                               format_func=options.get, key=prefix + "entity")
    week = cols[1].selectbox("Season / Week", week_ids, format_func=week_label,
                             index=len(week_ids) - 1, key=prefix + "week")
    column = id_column(kind)
    table_name = f"nfl.{kind.lower()}_week_stat"
    existing = run_query(f"SELECT * FROM {table_name} WHERE week_id = %s AND {column} = %s",
                         (week, entity))
    if editing and existing.empty:
        st.info("No existing record for this selection.")
        return
    if not editing and not existing.empty:
        st.info("This record already exists. Use Manage Existing Record to edit it.")
        return
    old = existing.iloc[0].to_dict() if editing else {}
    form_key = f"{prefix}_{entity}_{week}"
    with st.form(form_key, clear_on_submit=not editing):
        values = {"week_id": week, column: entity}
        if kind == "Player":
            current_team = old.get("team_id", teams[0])
            values["team_id"] = st.selectbox("Team", teams, index=teams.index(current_team),
                                             format_func=team_label)
        else:
            values["game_id"] = st.text_input("Game ID", value=old.get("game_id", ""), max_chars=15)
            st.caption("Wins, losses and ties are cumulative season records in the source data.")
        grid = st.columns(3)
        for i, stat in enumerate(stat_columns(kind)):
            label = title_for(stat)
            if stat in RECORD_STATS:
                label += " (cumulative)"
            with grid[i % 3]:
                values[stat] = st.number_input(label, value=int(old.get(stat, 0)), step=1)
        if editing:
            confirm = st.checkbox("Confirm deletion of this record")
            buttons = st.columns(2)
            update = buttons[0].form_submit_button("Update Record")
            delete = buttons[1].form_submit_button("Delete Record")
        else:
            add = st.form_submit_button("Add Weekly Record")
    if kind == "Team" and any(values[c] < 0 for c in RECORD_STATS):
        st.error("Cumulative wins, losses and ties cannot be negative.")
        return
    if not editing and add:
        if kind == "Team" and not values["game_id"].strip():
            st.error("Enter a game ID.")
            return
        run_change(insert_sql(kind), tuple(values[c] for c in manager_columns(kind)))
        st.session_state.notice = "Entry successfully added."
        st.rerun()
    if editing and update:
        if kind == "Team" and not values["game_id"].strip():
            st.error("Enter a game ID.")
            return
        fields = [c for c in manager_columns(kind) if c not in ("week_id", column)]
        assignments = ", ".join(f"{c} = %s" for c in fields)
        count = run_change(f"UPDATE {table_name} SET {assignments} WHERE week_id = %s AND {column} = %s",
                           tuple(values[c] for c in fields) + (week, entity))
        st.session_state.notice = "Record successfully updated." if count else "Record no longer exists."
        st.rerun()
    if editing and delete:
        if not confirm:
            st.warning("Check the confirmation box before deleting.")
            return
        count = run_change(f"DELETE FROM {table_name} WHERE week_id = %s AND {column} = %s", (week, entity))
        st.session_state.notice = "Record successfully deleted." if count else "Record no longer exists."
        st.rerun()


def manager_page():
    st.title("Data Manager")
    back("Dashboard")
    for kind in ["Player", "Team"]:
        st.button(f"{kind} Weekly Statistics", use_container_width=True,
                  on_click=go, args=("Manage Weekly",), kwargs={"kind": kind})


def manage_weekly():
    kind = st.session_state.kind
    st.title(f"Data Manager - {kind} Weekly")
    back("Data Manager")
    st.caption("Manage existing players, teams and weeks. Changes affect the weekly tables only.")
    if kind == "Team":
        st.warning("Team records are cumulative. If editing wins/losses/ties or deleting a game, "
                   "check later weeks in the same season as well; they are not automatically recalculated.")
    if "notice" in st.session_state:
        st.success(st.session_state.pop("notice"))
    csv_import(kind)
    st.divider()
    record_form(kind, editing=False)
    st.divider()
    record_form(kind, editing=True)


# Page layout and navigation
st.set_page_config(page_title="FSA 3000", layout="wide")
st.markdown("""
<style>
.stApp {background: #141414; color: #f5f5f5;}
[data-testid="stHeader"] {background: #141414;}
[data-testid="stSidebar"] {background: #1a1a1a; border-right: 1px solid #777;}
[data-testid="stSidebar"] h1 {line-height: 1.05; font-size: 2.4rem;}
.stButton button, .stDownloadButton button, .stFormSubmitButton button {
    border: 1px solid #bdbdbd; border-radius: 5px;
}
.welcome {padding: 38px 0; text-align: center; font-size: 1.6rem;}
.welcome span {font-size: 3.5rem; font-style: italic;}
</style>
""", unsafe_allow_html=True)

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

with st.sidebar:
    st.title("FSA \u2501\u2501\n3000\u2501")
    for page in ["Dashboard", "Players", "Teams", "Data Manager"]:
        st.button(page, use_container_width=True, key="nav_" + page,
                  on_click=go, args=(page,))

try:
    week_table = run_query("""SELECT week_id, season_no, season_type, week_no FROM nfl.week
        ORDER BY season_no, CASE WHEN season_type = 'REG' THEN 0 ELSE 1 END, week_no""")
    teams = run_query("SELECT team_id FROM nfl.team ORDER BY team_id").team_id.tolist()
    week_ids = [int(w) for w in week_table.week_id]
    week_labels = {int(r.week_id): f"{r.season_no} {r.season_type} Week {r.week_no}"
                   for r in week_table.itertuples(index=False)}
    week_years = {int(r.week_id): int(r.season_no) for r in week_table.itertuples(index=False)}
    if not week_ids or not teams:
        st.error("The database is empty. Run the schema and data load scripts first.")
        st.stop()

    page = st.session_state.page
    if page == "Dashboard":
        dashboard()
    elif page in ["Players", "Teams"]:
        search_page("Player" if page == "Players" else "Team")
    elif page == "Stats":
        detail_page()
    elif page == "Stat Viewer":
        graph_page()
    elif page == "Compare":
        compare_page()
    elif page == "Data Manager":
        manager_page()
    elif page == "Manage Weekly":
        manage_weekly()
except KeyError as error:
    if error.args == ("DB_PASSWORD",):
        st.error("Set DB_PASSWORD in your terminal before starting the site.")
    else:
        raise
except psycopg.Error as error:
    st.error("Database operation failed: " + str(error))
