import http.client
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import patch
import arena_web
class TestLocalArena(TestCase):
    def test_exact_host_and_duplicate_rejection(self):
        with TemporaryDirectory() as d:
            s=arena_web.server(Path(d))
            result=[]
            try:
                for headers,expected in [([s.address],200),(['host.docker.internal:'+str(s.server_port)],200),(['elsewhere.invalid'],400),([s.address,s.address],400),(['host.docker.internal:1'],400)]:
                    def client():
                        conn=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=3)
                        try:
                            conn.putrequest('GET','/health',skip_host=True)
                            for host in headers:conn.putheader('Host',host)
                            conn.endheaders();response=conn.getresponse();result.append(response.status);response.read()
                        finally:conn.close()
                    t=Thread(target=client);t.start();s.handle_request();t.join(4)
                    self.assertFalse(t.is_alive())
                    self.assertEqual(result[-1],expected)
            finally:s.db.close();s.server_close()
    def test_retry_and_bound(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'state.json';real=Path.replace
            count=[0]
            def flaky(src,dest):
                count[0]+=1
                if count[0]<3:raise PermissionError('synthetic')
                return real(src,dest)
            with patch.object(Path,'replace',flaky),patch.object(arena_web.time,'sleep'):
                arena_web.publish(p,{'x':1})
            self.assertEqual(count[0],3);self.assertEqual(p.read_text(),'{"x": 1}')
            with patch.object(Path,'replace',side_effect=PermissionError('persistent')) as exc,patch.object(arena_web.time,'sleep'):
                with self.assertRaises(PermissionError):arena_web.publish(p,{'x':2})
                self.assertEqual(exc.call_count,10)
            self.assertEqual(p.read_text(),'{"x": 1}')
