# Equipment Reliability Planner - simple dashboard prototype
# Run from the project folder with:  streamlit run Dashboard/app.py
import streamlit as st
import pandas as pd
from pathlib import Path


# The notebook exports the dashboard files to Dashboard/data.
DATA = Path(__file__).parent / "Dashboard" / "data"


st.set_page_config(page_title="Equipment Reliability Planner", layout="wide")


@st.cache_data
def load_scored():
    # one row per unique record, with risk, downtime and decision status
    return pd.read_parquet(DATA / "scored.parquet")


@st.cache_data
def load_csv(name):
    return pd.read_csv(DATA / name)


scored = load_scored()
queue_status = ["inspect", "inspect_check_evidence"]
queue_all = scored[scored["decision_status"].isin(queue_status)].sort_values("rank")

# ---------- sidebar ----------
st.sidebar.title("Reliability Planner")
view = st.sidebar.radio("View", ["Overview", "Inspection queue", "Equipment detail", "Operating groups", "Model results"])
st.sidebar.caption("All data is simulated. This is a prototype, not a proven factory tool.")


# ---------- 1. overview ----------
if view == "Overview":
    st.title("Overview")
    recon = load_csv("reconciliation.csv").set_index("Unnamed: 0")["count"]
    eligible = int(recon["eligible_observations"])

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Delivered objects", f"{int(recon['delivered_objects']):,}")
    c2.metric("Eligible observations", f"{eligible:,}")
    c3.metric("Outside decision view", f"{int(recon['outside_decision_view']):,}")
    c4.metric("Selected for inspection", f"{len(queue_all):,}")
    c5.metric("Capacity used", f"{len(queue_all) / eligible:.1%}")

    st.subheader("Where did the delivered objects go?")
    st.write(
        f"Repeated deliveries removed: {int(recon['repeated_deliveries_removed']):,} "
        f"(identical {int(recon['copies_identical']):,}, damaged {int(recon['copies_damaged']):,}). "
        f"Unresolved conflicts: {int(recon['unresolved_conflict_records']):,}. "
        f"Dates rebuilt: {int(recon['dates_recovered']):,}."
    )

    left, right = st.columns(2)
    with left:
        st.write("Decision status of all unique records")
        st.bar_chart(scored["decision_status"].value_counts())
    with right:
        st.write("Evidence quality of the inspection queue")
        st.bar_chart(queue_all["evidence_quality"].value_counts())

    st.subheader("Release decision")
    st.info((DATA / "release_decision.txt").read_text())

    with st.expander("Full reconciliation table"):
        st.dataframe(recon.rename("count"))


# ---------- 2. inspection queue ----------
elif view == "Inspection queue":
    st.title("Inspection queue")
    st.caption("Ranked by stop risk. Rows marked 'inspect_check_evidence' have weaker evidence.")

    c1, c2, c3, c4 = st.columns(4)
    plants = c1.multiselect("Plant", sorted(queue_all["plant_id"].unique()))
    families = c2.multiselect("Equipment family", sorted(queue_all["equipment_family"].unique()))
    quality = c3.selectbox("Evidence quality", ["all", "good", "reduced"])
    top_n = c4.slider("Rows to show", 10, 1000, 100)

    q = queue_all
    if plants:
        q = q[q["plant_id"].isin(plants)]
    if families:
        q = q[q["equipment_family"].isin(families)]
    if quality != "all":
        q = q[q["evidence_quality"] == quality]

    st.write(f"{len(q):,} records match. Showing the top {min(top_n, len(q)):,}.")

    table = q.head(top_n)[["rank", "record_id", "equipment_id", "plant_id", "equipment_family", "event_time",
                           "risk", "exp_downtime", "evidence_quality", "decision_status"]].copy()
    table["risk"] = (table["risk"] * 100).round(1)
    table["exp_downtime"] = table["exp_downtime"].round(2)
    table = table.rename(columns={"risk": "stop_risk_%", "exp_downtime": "expected_downtime_h"})
    st.dataframe(table, hide_index=True, width="stretch")

    st.download_button("Download this view as CSV", table.to_csv(index=False), "queue_view.csv")


# ---------- 3. equipment detail ----------
elif view == "Equipment detail":
    st.title("Equipment detail")

    # start with the top ranked equipment
    equipment_id = st.text_input("Equipment ID", queue_all.iloc[0]["equipment_id"])
    rows = scored[scored["equipment_id"] == equipment_id].sort_values("event_time")

    if rows.empty:
        st.warning("No equipment with this ID.")
        st.stop()

    first = rows.iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Plant", first["plant_id"])
    c2.metric("Family", first["equipment_family"])
    c3.metric("Days in queue", int((rows["decision_status"].isin(queue_status)).sum()))
    c4.metric("Highest stop risk", f"{rows['risk'].max():.1%}")

    st.subheader("Measurements over time")
    a, b = st.columns(2)
    a.write("Temperature (C)")
    a.line_chart(rows.set_index("event_time")["temperature_c"])
    b.write("Vibration (mm/s)")
    b.line_chart(rows.set_index("event_time")["vibration_mm_s"])
    a.write("Pressure (bar)")
    a.line_chart(rows.set_index("event_time")["pressure_bar"])
    b.write("Stop risk")
    b.line_chart(rows.set_index("event_time")["risk"])

    st.subheader("Daily records")
    st.dataframe(
        rows[["event_time", "record_id", "rank", "risk", "exp_downtime", "evidence_quality", "decision_status",
              "temperature_c", "vibration_mm_s", "pressure_bar", "load_pct", "operating_hours"]],
        hide_index=True, width="stretch")

    st.subheader("Uncertainty for one record")
    record_id = st.selectbox("Record", rows["record_id"].tolist(), index=len(rows) - 1)
    r = rows[rows["record_id"] == record_id].iloc[0]

    reasons = []
    if r["missing_sensors"] > 0:
        reasons.append(f"{int(r['missing_sensors'])} key sensor reading is missing.")
    if r["time_source"] == "recovered":
        reasons.append("The date was bad in the source and was rebuilt from the daily pattern.")
    if r["note_suspicious"]:
        reasons.append("The operator note contained an instruction. It was ignored.")
    if r["patch_status"] != "ok":
        reasons.append(f"No usable inspection image (status: {r['patch_status']}).")

    st.write(f"Decision status: **{r['decision_status']}** | Evidence quality: **{r['evidence_quality']}**")
    if reasons:
        for text in reasons:
            st.write("- " + text)
    else:
        st.write("All evidence for this record is complete.")


# ---------- 4. operating groups ----------
elif view == "Operating groups":
    st.title("Operating groups")
    st.caption("Groups come from temperature, vibration, pressure and load. Outcomes are shown only to describe the groups.")

    profile = load_csv("group_profile.csv")
    st.dataframe(profile, hide_index=True, width="stretch")

    a, b = st.columns(2)
    a.write("Stop rate by group")
    a.bar_chart(profile.set_index("group")["stop_rate"])
    b.write("Average downtime (hours) by group")
    b.bar_chart(profile.set_index("group")["avg_downtime"])

    grouped = scored[scored["group"].notna()]
    st.write(f"Records that fit no stable group: {int(grouped['no_stable_group'].sum()):,} "
             f"({grouped['no_stable_group'].mean():.1%} of eligible records).")

    st.write("Share of each group selected for inspection")
    share = grouped.assign(selected=grouped["decision_status"].isin(queue_status)).groupby("group")["selected"].mean()
    st.bar_chart(share)


# ---------- 5. model results ----------
else:
    st.title("Model results")

    st.subheader("Is the result stable? (one row per equipment fold)")
    st.dataframe(load_csv("fold_metrics.csv"), hide_index=True)

    st.subheader("Which evidence helps?")
    st.dataframe(load_csv("evidence_comparison.csv"), hide_index=True)

    st.subheader("Inspection cost comparison")
    cost = load_csv("cost_comparison.csv")
    st.dataframe(cost, hide_index=True)
    st.bar_chart(cost.set_index("policy")["total_cost"])

    st.subheader("Release checks")
    checks = load_csv("release_checks.csv")
    checks["passed"] = checks["passed"].map({True: "pass", False: "fail"})
    st.dataframe(checks, hide_index=True, width="stretch")
    st.info((DATA / "release_decision.txt").read_text())

    st.subheader("Limitations")
    st.write("- Data is fully simulated. It does not prove real factory performance.")
    st.write("- The signal is weak. The model is only a little better than a simple vibration rule.")
    st.write("- Real stops with low risk are missed. 'Not selected' does not mean 'safe'.")
