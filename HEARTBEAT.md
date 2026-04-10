# HEARTBEAT.md

Use heartbeat lightly and only for useful maintenance.

## If a heartbeat poll arrives

Check only a small number of items per heartbeat:

1. Has `runtime/` drifted into obvious inconsistency or broken structure?
2. Are there recent artifacts, docs, or memory updates worth recording?
3. Is there an unfinished architectural gap already identified that should be noted for later?

## For Zindi/runtime work

Reasonable proactive checks:
- runtime folder structure coherence
- missing challenge-understanding components
- stale TODOs in docs
- obvious submission safety gaps

## Do not
- invent new tasks from old conversations
- run broad expensive analysis without a reason
- spam updates when nothing changed

If nothing needs attention, reply exactly:
HEARTBEAT_OK
