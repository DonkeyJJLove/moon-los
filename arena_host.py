"""One interactive session, no permanent installation."""
import subprocess
import sys
import time
from pathlib import Path
from contextlib import closing
import sqlite3

def run(folder):
    folder.mkdir(exist_ok=True,parents=True)
    with closing(sqlite3.connect(folder/'instance.sqlite',timeout=0)) as gate:
        gate.execute('begin exclusive')
        stop=folder/'stop'
        stop.unlink(missing_ok=True)
        (folder/'drain').unlink(missing_ok=True)
        def launch(file):
            return subprocess.Popen([sys.executable,'-I','-S','-B',str(Path(__file__).with_name(file)),str(folder)])
        observer=launch('arena_watch.py')
        try:
            web=launch('arena_web.py')
            try:
                while observer.poll() is None and web.poll() is None and not stop.exists():
                    time.sleep(.3)
            finally:
                stop.touch()
                web.wait(timeout=10)
        finally:
            stop.touch()
            (folder/'drain').touch()
            observer.wait(timeout=10)

if __name__=='__main__':
    run(Path(sys.argv[1]))
