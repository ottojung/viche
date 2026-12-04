"""Research-only pacing guard for future explicit maintenance.
Never run a second conversion without a newer good staffing observation.
Do not dispatch or mutate controller policy. No live test performed.
"""
import json,time
from pathlib import Path
def good_after(report,after,now,max_age=30):
    try:
        return (report['state'] in ('healthy','reconciling') and
                report['last_good_at']>after and
                report['at']>=report['last_good_at'] and
                0<=now-report['at']<=max_age and
                report['unknown']==0 and not report['alerts'])
    except (KeyError,TypeError):return False
def wait_for_controller(path,after,deadline,clock=time.time,pause=time.sleep):
    while clock()<deadline:
        try:r=json.loads(Path(path).read_text())
        except (OSError,ValueError):r={}
        if good_after(r,after,clock()):return True
        pause(min(1,max(0,deadline-clock())))
    return False
def test():
    r=dict(state='healthy',last_good_at=101,at=101,unknown=0,alerts=[])
    assert good_after(r,100,105)
    for patch in (dict(state='unknown'),dict(last_good_at=99),dict(unknown=1),
                  dict(alerts=['late']),dict(at=99),dict(state='paused')):
        assert not good_after(dict(r,**patch),100,105)
    assert not good_after(r,100,145)
    assert not good_after(r,100,100)
    assert not good_after({},100,105)
    print('9 negative and positive pacing cases passed')
if __name__=='__main__':test()
