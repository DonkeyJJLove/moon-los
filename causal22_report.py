"""Advisory projection only; no authentication or production activation."""
from datetime import datetime,timezone
def observation_report(results=None):
    if results is None: results={}
    if not isinstance(results,dict) or len(results)>4096 or any(v not in ("BOUND","RECOVERED","HOLD") for v in results.values()):
        raise ValueError("invalid results")
    return {"schema":"moon-observation-r22/1","authority":"advisory_only","origin":"experimental_unverified","updated":datetime.now(timezone.utc).isoformat(),"bound":sum(v=="BOUND" for v in results.values()),"recovered":sum(v=="RECOVERED" for v in results.values()),"hold":sum(v=="HOLD" for v in results.values())}
