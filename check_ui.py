from streamlit.testing.v1 import AppTest
from core import identity
app = AppTest.from_file("app.py",default_timeout=120).run()
assert not app.exception,app.exception
app.multiselect[0].set_value(["Rush parcel"]).run()
assert not app.exception,app.exception
app.chat_input[0].set_value("Plan a route to stop 3").run()
assert "stop 3" in app.session_state["temporary_chats"][app.session_state["thread"]][-1]["reply"]
app.chat_input[0].set_value("What about stop 4?").run()
thread = app.session_state["thread"]
assert app.session_state["temporary_chats"][thread][-1]["call"]=="plan_route 4"
app.button(key="new_thread").click().run()
assert app.session_state["thread"] is None
app.button(key="open_"+thread).click().run()
assert len(app.session_state["temporary_chats"][thread])==2
assert app.session_state["priority"]==0
app.chat_input[0].set_value("Deliver stop 5 first").run()
assert app.session_state["priority"]==5
assert app.session_state["temporary_chats"][thread][-1]["rows"][0]["stop"]==5
app.chat_input[0].set_value("What if it's dry?").run()
assert not app.session_state["rain"] and app.session_state["priority"]==5
app.chat_input[0].set_value("What if it starts raining?").run()
assert app.session_state["rain"] and app.session_state["priority"]==5
for prompt,expected in [
    ("Simulate day 2","simulate 2"),
    ("Reschedule after a depot outage","reschedule 2"),
    ("What is the delay risk in rain during rush hour?","query_risk 1 1"),
    ("What if it's dry instead?","query_risk 0 1"),
    ("Deliver stop 99 first",None),
    ("Explain Minimax in simple words",None),
]:
    app.chat_input[0].set_value(prompt).run()
    turn = app.session_state["temporary_chats"][thread][-1]
    assert turn.get("call")==expected and turn["reply"] and "couldn’t complete" not in turn["reply"],turn["reply"]
    if expected=="reschedule 2":
        assert turn["context"]["seed"]==2
        assert app.session_state["sim_day"]==2 and app.session_state["priority"]==0
        assert app.session_state["disruptions"]==["Rush parcel","Depot outage"]
    if expected=="query_risk 0 1":
        assert not app.session_state["rain"] and app.session_state["rush"]
    if "99" in prompt:
        assert "operations" not in turn and app.session_state["priority"]==0
assert not app.exception and not app.error,(app.exception,app.error)
print(identity,"Dashboard, disruption and dispatcher passed")
