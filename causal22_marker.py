"""Research-only Windows marker acquisition; session-local clock scope."""
import os
import time
import hashlib
import secrets
from causal22_candidate import Marker

class MarkerSession:
    def __init__(self,generation):
        if not isinstance(generation,str) or not generation:
            raise ValueError("generation required")
        self.generation=generation
        self.domain=secrets.token_hex(16)
        self.sequence=0
    def observe(self,path):
        # Single caller only. Same open handle for identity and digest.
        with open(path,'rb') as f:
            a=os.fstat(f.fileno())
            if not a.st_ino or a.st_size>2*1024*1024:
                raise ValueError("unsupported identity or size")
            data=f.read(2*1024*1024+1)
            b=os.fstat(f.fileno())
            if len(data)!=a.st_size or (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns)!=(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns):
                raise ValueError("unstable observation")
            tick=time.perf_counter_ns()
        self.sequence+=1
        return Marker(self.generation,f"{a.st_dev}:{a.st_ino}",hashlib.sha256(data).hexdigest(),self.domain,self.sequence,tick)
