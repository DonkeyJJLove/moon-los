"""Explicit caller-supplied research input; no automatic producer or action."""
from reconstruction27 import GuardedKernel, Frame
def reconstruction_report(kernel=None,frame=None):
    report=dict(schema='moon-reconstruction-r27/1',authority='advisory_only',
                origin='experimental_unverified',status='HOLD',reason='NO_EXPLICIT_RESEARCH_INPUT',
                frame_digest=None,ranks=None)
    if type(kernel) is GuardedKernel and type(frame) is Frame:
        result=kernel.query(frame)
        report.update(status=result.status,reason=result.reason,frame_digest=result.frame_digest,ranks=result.ranks)
    return report
