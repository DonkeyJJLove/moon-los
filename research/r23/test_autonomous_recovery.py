import unittest,tempfile,sqlite3
from pathlib import Path
from autonomous_recovery import recover,digest

class Recovery(unittest.TestCase):
    def test_controls(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'journal.sqlite'
            rows=[(i,'g1',str(i)) for i in range(1,5)]
            db=sqlite3.connect(p)
            db.execute('create table evidence(seq integer,generation text,payload text)')
            db.executemany('insert into evidence values(?,?,?)',rows)
            db.commit()
            original={'status':'DENIED'}
            a={'generation':'g1','cursor':1,'digest':digest(rows[0])}
            b={'generation':'g1','cursor':4,'digest':digest(rows[-1]),'range_digest':digest(rows)}
            try:
                self.assertEqual(recover(p,original,a,b)['count'],3)
                self.assertEqual(recover(p,original,a,dict(b,generation='g2'))['status'],'HOLD')
                self.assertEqual(recover(p,original,a,dict(b,range_digest='bad'))['status'],'HOLD')
                self.assertEqual(recover(p,original,{},b)['status'],'HOLD')
                db.execute("update evidence set payload='changed' where seq=2");db.commit()
                self.assertEqual(recover(p,original,a,b)['status'],'HOLD')
                db.execute('delete from evidence where seq=2');db.commit()
                self.assertEqual(recover(p,original,a,b)['status'],'HOLD')
                self.assertEqual(original,{'status':'DENIED'})
            finally: db.close()
if __name__=='__main__':unittest.main()
