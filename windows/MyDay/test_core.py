import unittest, datetime as dt, copy
from unittest.mock import patch
import core

NOW=dt.datetime(2026,12,23,7,0,tzinfo=core.TZ)
def state():return {'tasks':[],'notes':[],'meals':[],'focusLogs':[],'schoolCheck':True,'workStart':'07:00','workEnd':'23:00','unknown':{'keep':True}}
def add(name='Edit video',time='09:00',duration=80):return {'type':'add','name':name,'date':'2026-12-23','time':time,'duration':duration,'cat':'Edit video','reminder':10}
class Tests(unittest.TestCase):
    def setUp(self):self.p=patch('core.now',return_value=NOW);self.p.start();self.s=state()
    def tearDown(self):self.p.stop()
    def test_add(self):
        core.apply_actions(self.s,[add()]);self.assertEqual(self.s['tasks'][0]['name'],'Edit video');self.assertTrue(self.s['unknown']['keep'])
    def test_overlap(self):
        core.apply_actions(self.s,[add()]);self.assertRaises(ValueError,core.apply_actions,self.s,[add('Gaming','10:00')])
    def test_school(self):self.assertRaises(ValueError,core.apply_actions,self.s,[add('Meeting','22:00',15)])
    def test_past(self):self.assertRaises(ValueError,core.apply_actions,self.s,[add('Past','06:30',30)])
    def test_end(self):self.assertRaises(ValueError,core.apply_actions,self.s,[add('Late','22:45',30)])
    def test_move(self):
        core.apply_actions(self.s,[add()]);t=self.s['tasks'][0];core.apply_actions(self.s,[{'type':'move','id':t['id'],'time':'11:00'}]);self.assertEqual(t['time'],'11:00')
    def test_complete(self):
        core.apply_actions(self.s,[add()]);t=self.s['tasks'][0];core.apply_actions(self.s,[{'type':'complete','id':t['id']}]);self.assertTrue(t['done'])
    def test_fixed(self):
        core.apply_actions(self.s,[dict(add(),fixed=True)]);self.assertRaises(ValueError,core.apply_actions,self.s,[{'type':'move','id':self.s['tasks'][0]['id'],'time':'11:00'}])
    def test_remind(self):
        core.apply_actions(self.s,[add()]);items=core.due(self.s,NOW.replace(hour=8,minute=50));self.assertEqual(len(items),1);self.assertIn('Sắp đến giờ',items[0][1])
    def test_start(self):
        core.apply_actions(self.s,[add()]);items=core.due(self.s,NOW.replace(hour=9));self.assertEqual(len(items),1);self.assertIn('Đến giờ',items[0][1])
    def test_retry(self):
        c=core.Cloud('x'*32); original=state(); alternate=state(); alternate['notes']=[{'name':'keep'}]; snapshots=[{'exists':True,'etag':'a','state':copy.deepcopy(original)},{'exists':True,'etag':'b','state':alternate}]; writes=[]
        def call(method='GET',body=None):
            if method=='GET':return snapshots.pop(0)
            writes.append(body)
            if len(writes)==1:raise RuntimeError('HTTP 409: changed')
            return {'etag':'c'}
        with patch.object(c,'call',side_effect=call):c.transaction(lambda s:core.apply_actions(s,[add()]))
        self.assertEqual(writes[1]['etag'],'b');self.assertEqual(writes[1]['state']['notes'],[{'name':'keep'}]);self.assertEqual(len(writes[1]['state']['tasks']),1)
    def test_bad_batch_no_write(self):
        c=core.Cloud('x'*32)
        with patch.object(c,'call',return_value={'exists':True,'etag':'a','state':self.s}) as call:
            self.assertRaises(ValueError,c.transaction,lambda s:core.apply_actions(s,[add(),add('conflict')]))
            self.assertEqual(call.call_count,1)
    def test_no_cloud(self):
        c=core.Cloud('x'*32)
        with patch.object(c,'call',return_value={'exists':False}):self.assertRaises(RuntimeError,c.read)
if __name__=='__main__':unittest.main()
