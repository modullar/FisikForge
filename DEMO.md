# Demo, 3 minutes

Before the talk: stop the Streamlit UI and run `.venv/bin/python app.py load` (about 2 minutes).
Then `SKIP_LOAD=1 scripts/demo.sh` runs everything below. Each proposal calls the LLM and takes some seconds,
so keep talking while it runs.

**1. No memory**
```sh
.venv/bin/python app.py reset-feedback
.venv/bin/python app.py propose BR-207 --no-memory
```
"Ranked by saving alone, the agent proposes thinner sheet, a change this product family already rejected."

**2. Load and restart**
```sh
.venv/bin/python app.py load    # done before the talk
.venv/bin/python app.py ask "Why was the 2 mm version of BR-114 rejected?"
```
"This is a new process, and the reason is still there: weld distortion broke the flatness limit."

**3. With memory, and the change request**
```sh
.venv/bin/python app.py propose BR-207 --open-ecr
```
"Now it proposes a bent flange plus punching, shows the source for every verdict, and drafts the GitHub issue."

**4. Live feedback, then restart on BR-310**
```sh
.venv/bin/python app.py propose BR-310
.venv/bin/python app.py feedback BR-207 material_1.4404_to_1.4301 reject "Customer spec requires 1.4404 in washdown zones"
.venv/bin/python app.py propose BR-310
```
"One engineer sentence on one part turns 'no precedent' into 'blocked' on its sibling."

**5. The Entire checkpoint**
```sh
entire checkpoint explain 01M9XXG0MFW291JKEXXDRXRCEG
```
"We tried two ways of querying memory, both scored 5 out of 5, so we kept the cheaper one."

**6. The app on its own checkpoint**
```sh
.venv/bin/python app.py ask "Why does the agent query memory the way it does, and which checkpoint shows it?"
```
"The build history is in the same memory, so the agent can cite the checkpoint behind its own design."
