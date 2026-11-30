import json,unittest
from pathlib import Path
from engine import verify,emit

class Tests(unittest.TestCase):
    def test_recorded_candidates(self):
        d=Path(__file__).resolve().parent
        inputs={r['gid']:r for r in json.loads((d.parent/'functional_decomp/value-input.json').read_text())['rows']}
        rows=json.loads((d/'results.json').read_text())['rows']
        selected=[r for r in rows if r['screen']=='rejected']
        self.assertEqual(len(selected),9)
        for r in selected:
            q=inputs[r['id']]
            _,f,w=verify(q,r['witness'])
            self.assertEqual(len(w),r['upper'])
            data,digest=emit(q,r['witness'])
            self.assertEqual(digest,r['sha256'])
            self.assertEqual(len(data),r['bytes'])
    def test_wrong_witness(self):
        d=Path(__file__).resolve().parent
        q=json.loads((d.parent/'functional_decomp/value-input.json').read_text())['rows'][0]
        with self.assertRaises(ValueError):verify(q,([('and',[0,1])],7))

if __name__=='__main__':unittest.main()
