"""Streamlit page over the same functions as the CLI. Run: streamlit run ui.py"""
import hmac
import os

import streamlit as st

import app
import ecr
import feedback
import geometry
import memory
import parts
import proposer
import rules


def show_error(error):
    """A short message only, never a traceback."""
    st.error(str(error) if isinstance(error, memory.AppError) else f"{type(error).__name__}: {str(error)[:300]}")


def demo_mode():
    """Public deployment: password needed, nothing that writes to memory or GitHub."""
    return os.getenv("DM_DEMO", "") == "1"


def password_ok(given, expected):
    return bool(expected) and hmac.compare_digest(given.encode(), expected.encode())


def signed_in():
    if not demo_mode() or st.session_state.get("signed_in"):
        return True
    expected = os.getenv("DM_PASSWORD", "")
    if not expected:
        st.error("This demo is not configured yet: DM_PASSWORD is not set.")
        return False
    given = st.text_input("Demo password", type="password")
    if password_ok(given, expected):
        st.session_state["signed_in"] = True
        st.rerun()
    if given:
        st.error("Wrong password.")
    return False


def model_view(part, change_ids, after_title, key):
    """Current part next to the changed one. Drag to rotate."""
    st.subheader("3D view of the change")
    st.caption(
        "Schematic, not CAD: width, height and hole positions are invented. "
        "Green: changed. Orange: weld. Grey: unchanged."
    )
    before, after = st.columns(2)
    before.text("Current part")
    before.plotly_chart(geometry.figure(geometry.build(part)), key=f"{key}-before")
    after.text(after_title)
    after.plotly_chart(geometry.figure(geometry.build(part, change_ids)), key=f"{key}-after")
    unseen = [i for i in change_ids if i not in ("thickness_3_to_2", "gusset_to_bent_flange")]
    if unseen:
        st.caption(f"No visible shape change: {', '.join(unseen)}.")


def proposal_view(part, proposal):
    st.subheader("Verdicts from memory")
    st.dataframe(
        [
            {
                "change": r["candidate"],
                "saving % (toy)": r["saving_pct_toy"],
                "verdict": r["verdict"],
                "reason": r["reason"],
                "sources": ", ".join(r["sources"]),
            }
            for r in proposal["verdicts"]
        ],
        hide_index=True,
    )
    for r in proposal["verdicts"]:
        with st.expander(f"Recalled for {r['candidate']}: {r['verdict']}"):
            st.text(r["reason"])
            if not r["snippets"]:
                st.caption("No recalled text backs a source for this verdict.")
            for snippet in r["snippets"]:
                st.caption(f"dataset: {snippet['dataset']}")
                st.text(snippet["text"])

    if proposal.get("reviewer_notes"):
        st.subheader("Reviewer notes recalled from memory")
        for note in proposal["reviewer_notes"]:
            st.text(note)

    st.subheader("Proposal")
    for change in proposal["changes"]:
        review = " (needs engineer review)" if change["needs_engineer_review"] else ""
        st.text(f"{change['candidate']}: minus {change['saving_pct_toy']}% (toy){review}")
    met = "met" if proposal["target_met"] else "NOT met"
    st.text(f"Total: minus {proposal['total_saving_pct_toy']}% (toy), target {met}")
    model_view(part, [c["candidate"] for c in proposal["changes"]], "With the proposed changes", "memory")

    if not demo_mode() and st.button("Open change request"):
        try:
            st.success(ecr.open_change_request(proposal))
        except Exception as error:
            show_error(error)


def graph_view(part, proposal):
    st.subheader("Memory graph behind this answer")
    cited = sorted({s["dataset"] for r in proposal["verdicts"] for s in r["snippets"]})
    if not cited:
        st.caption("No dataset was cited.")
        return
    dataset = st.selectbox("Dataset", cited)
    if st.checkbox("Show graph (Cognee graph export)"):
        try:
            st.iframe(memory.graph_html(proposer.broad_query(part), dataset), height=600)
        except Exception as error:
            show_error(error)


def feedback_form(part):
    st.subheader("Engineer feedback")
    with st.form("feedback"):
        change = st.selectbox("Change", list(rules.BY_ID))
        decision = st.radio("Decision", list(feedback.DECISIONS), horizontal=True)
        reason = st.text_input("Reason", max_chars=feedback.MAX_REASON)
        if st.form_submit_button("Remember"):
            try:
                feedback.add(part["part_id"], change, decision, reason)
                st.session_state.pop("answer", None)
                st.success("Remembered. Propose again to see the effect.")
            except Exception as error:
                show_error(error)


def main():
    st.set_page_config(page_title="Design Memory", layout="wide")
    st.title("Design Memory")
    st.caption(f"Design-for-cost agent for sheet-metal parts. {rules.TOY_NOTE}")
    if not signed_in():
        return
    try:
        part = parts.load_part(st.selectbox("Part", parts.list_parts()))
    except Exception as error:
        show_error(error)
        return
    st.text(f"{parts.summary(part)}. Cost target: minus {part['cost_target_pct']}%.")
    st.plotly_chart(geometry.figure(geometry.build(part)), key="current-part")
    st.caption(
        "The current part, drag to rotate. Schematic, not CAD: width, height and hole positions "
        "are invented. Orange: weld."
    )
    use_memory = st.toggle("Memory on (Cognee)", value=True)

    if not use_memory:
        chosen, total = rules.pick(rules.by_saving(rules.candidates_for(part)), part["cost_target_pct"])
        st.subheader("Proposal WITHOUT memory")
        for candidate in chosen:
            st.text(f"{candidate.id}: minus {candidate.saving_pct}% (toy)")
        st.warning(f"Total: minus {total}% (toy). Past decisions were not checked.")
        model_view(part, [c.id for c in chosen], "Without memory (not checked)", "baseline")
        return

    if st.button("Propose", type="primary"):
        try:
            with st.spinner("Recalling from memory..."):
                proposal = app.make_proposal(part)
            app.save_proposal(proposal)
            st.session_state["answer"] = proposal
        except Exception as error:
            st.session_state.pop("answer", None)
            show_error(error)

    proposal = st.session_state.get("answer")
    if proposal and proposal["part_id"] == part["part_id"]:
        proposal_view(part, proposal)
        graph_view(part, proposal)
    if demo_mode():
        st.caption("Public demo: invented sample data. Feedback and change requests are turned off.")
    else:
        feedback_form(part)


main()
