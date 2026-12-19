"""Explicit opt-in R21 source configuration.

Trust context is supplied in process by an authorized integration.
No environment secrets, automatic database discovery or implicit trust.
"""
from dataclasses import dataclass, field
from pathlib import Path
from causal_reader21 import read_episode
from causal_report21 import causal_report


@dataclass(frozen=True)
class SourceConfig:
    path: Path
    caseid: str
    generation: int
    key: bytes = field(repr=False)
    enabled: bool = False


def configured_report(config=None):
    if not isinstance(config, SourceConfig) or config.enabled is not True:
        return causal_report()
    if (not isinstance(config.path, Path) or not config.path.is_absolute()
            or not isinstance(config.caseid, str) or not config.caseid
            or type(config.generation) is not int or config.generation < 0
            or not isinstance(config.key, bytes) or len(config.key) < 32):
        report = causal_report()
        report["reason"] = "invalid trusted source configuration"
        return report
    return read_episode(config.path,caseid=config.caseid,
                        generation=config.generation,key=config.key)
