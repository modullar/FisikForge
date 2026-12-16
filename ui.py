"""Streamlit page over the same functions as the CLI. Run: streamlit run ui.py"""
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

NAMES = {
    "thickness_3_to_2": "Thinner sheet (3 mm to 2 mm)",
    "gusset_to_bent_flange": "Bent flange instead of welded gusset",
    "material_1.4404_to_1.4301": "Cheaper stainless (1.4301)",
    "flatness_0.2_to_0.5": "Looser flatness (0.2 to 0.5 mm)",
    "laser_to_punching": "Punch the holes instead of laser cutting",
}


def show_error(error):
    """A short message only, never a traceback."""
    st.error(str(error) if isinstance(error, memory.AppError) else f"{type(error).__name__}: {str(error)[:300]}")


def demo_mode():
    """Public deployment: open to anyone, nothing that writes to memory or GitHub."""
    return os.getenv("DM_DEMO", "") == "1"


@st.cache_data(ttl=3600, show_spinner=False)
def shared_proposal(part_id):
    """Public demo: visitors share one answer per part, which bounds the LLM cost."""
    return app.make_proposal(parts.load_part(part_id))


def make_proposal(part):
    if not demo_mode():
        return app.make_proposal(part)  # feedback can change the answer, so never reuse it
    proposal = shared_proposal(part["part_id"])
    if any(r["verdict"] == "unknown" for r in proposal["verdicts"]):
        shared_proposal.clear()  # do not keep a failed verdict for an hour
    return proposal


def draw(part, change_ids=(), key="part"):
    st.plotly_chart(geometry.figure(geometry.build(part, change_ids)), key=key)


def decide(part, change_id, decision, reason, decisions):
    """Record a choice. Locally it is also remembered in Cognee for the next part."""
    reason = " ".join(reason.split()) or ("Accepted by engineer" if decision == "accept" else "")
    if not reason:
        st.warning("Say why you reject it, then press Reject again.")
        return
    if not demo_mode():
        try:
            with st.spinner("Saving to memory..."):
                feedback.add(part["part_id"], change_id, decision, reason)
        except Exception as error:
            show_error(error)
            return
    decisions[change_id] = (decision, reason)
    st.rerun()


def start_demo():
    """Clean slate: forget saved decisions (local only) and this visit's choices."""
    if not demo_mode():
        try:
            with st.spinner("Clearing saved decisions..."):
                feedback.reset()
        except Exception as error:
            show_error(error)
            return
    st.session_state.clear()
    st.success("Fresh start: no saved decisions.")


def review_card(part, change, result, decisions):
    change_id = change["candidate"]
    with st.container(border=True):
        st.markdown(f"**{NAMES[change_id]}** · saves {change['saving_pct_toy']}% (toy)")
        if change["needs_engineer_review"]:
            st.caption("No past decision on this. Needs your review.")
        st.text(result["reason"])
        st.caption(f"Source: {', '.join(result['sources']) or 'none'}")
        if decisions.get(change_id, ("",))[0] == "accept":
            st.success("Accepted")
            return
        reason = st.text_input("Why? (needed to reject)", key=f"why-{change_id}", max_chars=feedback.MAX_REASON)
        accept, reject, _ = st.columns([1, 1, 4])
        if accept.button("✅ Accept", key=f"accept-{change_id}"):
            decide(part, change_id, "accept", reason, decisions)
        if reject.button("❌ Reject", key=f"reject-{change_id}"):
            decide(part, change_id, "reject", reason, decisions)


def details(part, proposal):
    with st.expander("Details: what memory recalled"):
        for r in proposal["verdicts"]:
            st.markdown(f"**{NAMES[r['candidate']]}**: {r['verdict']}")
            for snippet in r["snippets"]:
                st.caption(f"dataset: {snippet['dataset']}")
                st.text(snippet["text"])
        for note in proposal.get("reviewer_notes", []):
            st.text(note)
        cited = sorted({s["dataset"] for r in proposal["verdicts"] for s in r["snippets"]})
        if cited:
            dataset = st.selectbox("Memory graph of dataset", cited)
            if st.checkbox("Show graph"):
                try:
                    st.iframe(memory.graph_html(proposer.broad_query(part), dataset), height=600)
                except Exception as error:
                    show_error(error)


def results_view(part, base):
    decisions = st.session_state.setdefault(f"decisions-{part['part_id']}", {})
    proposal = proposer.apply_decisions(part, base, decisions)
    total, target = proposal["total_saving_pct_toy"], proposal["cost_target_pct"]
    message = f"Saves {total}% (toy). Target {target}% {'met' if proposal['target_met'] else 'NOT met'}."
    (st.success if proposal["target_met"] else st.warning)(message)

    blind, blind_total = rules.pick(rules.by_saving(rules.candidates_for(part)), target)
    st.caption("Schematic, not CAD. The past records give no geometry, so the flange shape is an illustration.")
    before, after, without = st.columns(3)
    with before:
        st.markdown("**Today**")
        draw(part, key="before")
    with after:
        st.markdown("**Proposed with Cognee memory**")
        draw(part, [c["candidate"] for c in proposal["changes"]], key="after")
        for change in proposal["changes"]:
            st.text(f"{NAMES[change['candidate']]}: {change['saving_pct_toy']}% (toy)")
    with without:
        st.markdown("**Proposed without Cognee**")
        draw(part, [c.id for c in blind], key="blind")
        for candidate in blind:
            st.text(f"{NAMES[candidate.id]}: {candidate.saving_pct}% (toy)")
        failed = {r["candidate"] for r in proposal["verdicts"] if r["verdict"] == "blocked"}
        repeated = [NAMES[c.id] for c in blind if c.id in failed]
        if repeated:
            st.error(f"Looks like {blind_total}% (toy), but repeats a ruled-out change: {', '.join(repeated)}.")

    by_id = {r["candidate"]: r for r in proposal["verdicts"]}
    st.subheader("Your call: accept or reject each change")
    if demo_mode():
        st.caption("Public demo: your choices apply to this visit only and are not saved to shared memory.")
    else:
        st.caption("Your choices are saved to memory and used on the next part.")
    for change in proposal["changes"]:
        review_card(part, change, by_id[change["candidate"]], decisions)

    ruled_out = [r for r in proposal["verdicts"] if r["verdict"] == "blocked"]
    if ruled_out:
        st.subheader("Ruled out")
        for r in ruled_out:
            st.text(f"✖ {NAMES[r['candidate']]}: {r['reason']}")

    if decisions and st.button("Start over"):
        decisions.clear()
        st.rerun()
    if not demo_mode() and st.button("Open change request"):
        try:
            st.success(ecr.open_change_request(proposal))
        except Exception as error:
            show_error(error)
    details(part, proposal)


SUGGESTIONS = (
    "Why was the 2 mm version of BR-114 rejected?",
    "Can we relax the mounting face flatness?",
    "What is the minimum flange length?",
    "When is punching cheaper than laser cutting?",
)


@st.cache_data(ttl=3600, max_entries=100, show_spinner=False)
def recall_answer(question, names):
    return memory.recall(question, list(names))


def ask_view():
    st.subheader("Ask the memory")
    st.caption("Try a suggestion or type your own question.")
    for column, suggestion in zip(st.columns(len(SUGGESTIONS)), SUGGESTIONS):
        if column.button(suggestion, key=f"suggest-{suggestion}"):
            st.session_state["question"] = suggestion
    question = st.text_input("Your question", key="question", max_chars=app.MAX_QUESTION)
    if not question.strip():
        return
    names = ("ecr", "supplier") if demo_mode() else ("ecr", "supplier", "feedback")
    try:
        with st.spinner("Asking the memory..."):
            answers = recall_answer(app.clean_text(question, "Question"), names)
        for answer in answers:
            st.caption(f"From dataset: {answer['dataset']}")
            st.markdown(answer["text"].replace("$", "\\$"))
    except Exception as error:
        show_error(error)


def main():
    st.set_page_config(page_title="Design Memory", layout="wide")
    st.title("Design Memory")
    st.write("Cheaper sheet-metal parts, without repeating changes that already failed.")
    if st.button("▶ Start demo (clears saved decisions)"):
        start_demo()
    try:
        part = parts.load_part(st.selectbox("1. Pick a part", parts.list_parts()))
    except Exception as error:
        show_error(error)
        return
    st.caption(f"{parts.summary(part)}. Cost target: minus {part['cost_target_pct']}%.")

    answer = st.session_state.get("answer")
    ready = answer is not None and answer["part_id"] == part["part_id"]
    if not ready:
        draw(part)
        st.caption("Drag to rotate. Schematic, not CAD. Orange: weld.")

    if st.button("2. Suggest cost savings", type="primary"):
        try:
            with st.spinner("Checking past decisions..."):
                proposal = make_proposal(part)
            app.save_proposal(proposal)
            st.session_state["answer"] = proposal
            st.session_state[f"decisions-{part['part_id']}"] = {}
            st.rerun()
        except Exception as error:
            st.session_state.pop("answer", None)
            show_error(error)

    if ready:
        results_view(part, answer)

    ask_view()
    st.caption(rules.TOY_NOTE)


main()
