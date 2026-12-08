#!/usr/bin/env python3
"""Independent observational instruments: outcome telemetry and Judiciary reports.
Neither command grants authority to govern, enact or close obligations.
"""
import collections
import gzip
import hashlib
import shutil
import sys
import json
import os
import re
from pathlib import Path
import subprocess
import tempfile
import time

TOWN=Path(os.getenv('VICHE_TOWN_ROOT','/var/lib/lubko/wd/viche'))
STATE=Path(os.getenv('VICHE_STATE_ROOT','/var/lib/lubko/wd/viche-state'))
CLI=os.getenv('VICHE_METRICS_ANTONINA','antonina')
WINDOW=86400

def shell(args, timeout=35):
    p=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=timeout)
    if p.returncode:raise RuntimeError(p.stderr[-180:] or 'nonzero exit')
    return p.stdout

def js(path):
    try:return json.loads(Path(path).read_text())
    except (ValueError,OSError):return None

def project_label(title):
    """Derive a label from the task title; do not hard-code assigned work."""
    head = (title or "").strip().split(":", 1)[0].split(" ", 1)[0]
    return head if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", head) else "other"


def agents():
    rows=[]
    for page in range(1,9):
        d=json.loads(shell([CLI,'agent','list','--finished','--page',page,
                            '--limit',500,'--json'],65))
        if d.get('unreadable'):raise ValueError('incomplete agent inventory')
        a=d['agents']
        rows.extend(a)
        if len(a)<500:break
        if a and all(float(x.get('finished_at') or 0)<NOW-WINDOW for x in a):break
    else:raise RuntimeError('inventory exceeds bounded observation window')
    recent=[x for x in rows if isinstance(x.get('finished_at'),(float,int))
            and NOW-WINDOW<=x['finished_at']<=NOW+5]
    projects=collections.Counter()
    outcomes=collections.Counter()
    for x in recent:
        title=x.get('title') or ''
        projects[project_label(title)]+=1
        outcomes[x.get('state','unknown')]+=1
    return dict(window_seconds=WINDOW,total=len(recent),by_project=dict(projects),
                by_process_outcome=dict(outcomes),
                caveat='process success does NOT prove work delivery or verification')

def git_delivery():
    lines=shell(['git','-C',TOWN,'log','--first-parent',
                 '--since='+str(NOW-WINDOW),'--format=%ct%x09%H%x09%s'])
    recent=[]
    for line in lines.splitlines():
        fields=line.split('\t',2)
        if len(fields)==3 and fields[0].isdigit() and int(fields[0])<=NOW:
            recent.append(fields)
    return dict(main_head=shell(['git','-C',TOWN,'rev-parse','HEAD']).strip(),
                main_commits=len(recent),
                main_merge_commits=sum('Merge pull request' in x[2] for x in recent),
                most_recent=recent[0] if recent else None,
                caveat='merged history is not proof of independently verified impact')

def branches():
    result={}
    for b in ('legislature','executive','judiciary'):
        x=js(STATE/'branches'/f'{b}.json')
        result[b]=dict(telemetry='available' if isinstance(x,dict) else 'missing',
                       readiness=x.get('readiness') if isinstance(x,dict) else None,
                       age_seconds=max(0,NOW-int(x['observed_at']))
                       if isinstance(x,dict) and isinstance(x.get('observed_at'),(float,int))
                       else None)
    laws=(TOWN/'government/LAWS.md').read_text() if (TOWN/'government/LAWS.md').exists() else ''
    import re
    moved=bool(re.search(r'^## Act \d+ — Executive Innovation Office Act \((re-)?enacted ',laws,re.M))
    path=('executive/innovation-office/health.json' if moved else 'legislature/innovation-centre/health.json')
    ic=js(STATE/path)
    result['innovation_centre']=dict(telemetry='available' if isinstance(ic,dict) else 'missing',
                                    readiness=ic.get('readiness') if isinstance(ic,dict) else None,
                                    age_seconds=max(0,NOW-int(ic['observed_at']))
                                    if isinstance(ic,dict) and isinstance(ic.get('observed_at'),(float,int))
                                    else None)
    return result

def research():
    """Optional mission observations, one file per task, no special-cases."""
    data={}
    for path in sorted((STATE/'missions').glob('*/status.json')):
        if not re.fullmatch(r'[a-z0-9-]+', path.parent.name):
            continue
        item=js(path)
        if isinstance(item,dict):
            data[path.parent.name]=item
    return dict(telemetry='available' if data else 'unavailable',
                missions=data, caveat='mission status is not verified delivery')


def board():
    entries=json.loads(shell([CLI,'board','list','--state','open',
                              '--page','1','--json'],45))
    if not isinstance(entries,list):raise ValueError('invalid board inventory')
    return dict(open_first_page=len(entries),
                open_by_project=dict(collections.Counter(
                    project_label(x.get('title','')) for x in entries)),
                caveat='first page only; do not infer issues missing on this page were closed')

def measure():
    result={'observed_at':NOW,'role':'descriptive evidence for independent branch review',
            'delivery_verified_by_this_probe':False,
            'no_prescriptive_quota':True}
    for key,fn in [('agents',agents),('git',git_delivery),
                   ('branches',branches),('research',research),('board',board)]:
        try:result[key]=fn()
        except (ValueError,RuntimeError,KeyError,TypeError,subprocess.TimeoutExpired) as e:
            result[key]={'telemetry':'unavailable','error':str(e)[-180:]}
    alerts=[]
    if any(v['telemetry']!='available' or v['readiness']=='unhealthy'
           for v in result.get('branches',{}).values()):
        alerts.append('branch_readiness_review')
    if any(result[k].get('telemetry')=='unavailable' for k in ('agents','git','board')):
        alerts.append('outcome_measurement_incomplete')
    result['signals_for_inquiry_not_verdicts']=alerts
    return result

def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.outcomes-',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def outcome_main():
    global NOW
    NOW=int(os.getenv("VICHE_METRICS_NOW",time.time()))
    obj=measure()
    root=STATE/'institutional-outcomes'
    atomic(root/'latest.json',json.dumps(obj,indent=2,sort_keys=True)+'\n')
    marker=js(root/'last-history-minute.json')
    if not isinstance(marker,dict) or marker.get('minute')!=NOW//60:
        with (root/'history.jsonl').open('a') as f:
            f.write(json.dumps(obj,sort_keys=True)+'\n')
        atomic(root/'last-history-minute.json',json.dumps({'minute':NOW//60})+'\n')
    print('Viche outcome evidence:',json.dumps({
        'agent_exits':obj['agents'].get('total'),
        'main_commits':obj['git'].get('main_commits'),
        'signals':obj['signals_for_inquiry_not_verdicts']}))

# Judiciary-only lenses; no automatic execution during an outcome probe.
def board_trail():
    """Act 18 §5 board-trail completeness lens (facts only; no proposals)."""
    cycle=int(os.environ.get('VICHE_BOARD_TRAIL_CYCLE','86400'))
    script=town/'government/board-trail.sh'
    mapping=town/'records/board-trail/originating.tsv'
    index=root/'board-trail/index.json'
    if not index.exists():
        index=town/'records/board-trail/index.json'
    out={'authority':'Act 18 §5','criteria':'records/PREREGISTERED-CRITERIA-2026-10-19.md (W2)',
         'status':'not_measured','executive_index_present':index.exists(),
         'measurement_reliability':'not_established',
         'caveat':'same-model procedural check; classification is a deterministic heuristic, not proof'}
    if os.environ.get('VICHE_BOARD_TRAIL_CHECKS','1')=='0':
        out['reason']='disabled by VICHE_BOARD_TRAIL_CHECKS=0'; return out
    if not script.exists():
        out['reason']='cross-check script absent'; return out
    if not mapping.exists():
        out['reason']='no Git cross-check mapping (records/board-trail/originating.tsv)'; return out
    if shutil.which('antonina') is None:
        out['reason']='antonina CLI unavailable'; return out
    try:
        # The scan paginates every originating issue, so its cost grows with
        # board history. It independently completed in 103 s on 2026-11-25
        # (8 origins, all board_readable=true), but the former 60 s default
        # made the Act 18 §5 lens chronically "not_measured" even though the
        # check itself succeeds. Keep the env override and ValueError fallback;
        # raise the default so the mandated lens actually runs. This changes
        # only the runtime budget, never the classification criteria/verdicts.
        try:
            timeout=max(1,int(os.environ.get('VICHE_BOARD_TRAIL_TIMEOUT','180')))
        except ValueError:
            timeout=180
        done=subprocess.run(['/bin/sh',str(script),'check'],capture_output=True,text=True,timeout=timeout)
    except (subprocess.TimeoutExpired,OSError) as err:
        out['reason']='cross-check unavailable: '+str(err)[:160]; return out
    if done.returncode!=0:
        out['reason']='cross-check failed: '+done.stderr.strip()[-160:]; return out
    rows=[]
    for line in done.stdout.splitlines():
        line=line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    completed=[r for r in rows if int(r.get('enacted_epoch',0))>0 and r.get('type') in ('law','task')]
    # Act 18 §2/§7: a failed board call is unreadable, never evidence of a gap.
    # Exclude unreadable issues from the gap/rate computation and report them
    # separately, so a transient board error cannot fabricate a Git-only gap.
    unreadable=[r for r in completed if r.get('board_readable') is False]
    readable=[r for r in completed if r.get('board_readable') is not False]
    terminal=[r for r in readable if r.get('terminal')==1]
    gaps=[r for r in readable if int(r.get('post_completion') or 0)==0]
    no_stage=[r for r in readable if not r.get('stage_markers')]
    dangling=[r for r in readable if r.get('terminal')!=1 and now-int(r['enacted_epoch'])>cycle]
    ages=[now-int(r['enacted_epoch']) for r in readable if r.get('terminal')!=1]
    out.update({
        'status':'measured',
        'originating_total':len(rows),
        'completed_total':len(completed),
        'readable_total':len(readable),
        'terminal_reached':len(terminal),
        'fraction_terminal':(round(len(terminal)/len(readable),4) if readable else None),
        'git_only_gaps':[{'issue':r['issue'],'work':r['work'],'act':r.get('act')} for r in gaps],
        'board_unreadable':[{'issue':r['issue'],'work':r['work']} for r in unreadable],
        'stage_marker_missing':[{'issue':r['issue'],'work':r['work']} for r in no_stage],
        'dangling_trails':len(dangling),
        'oldest_gap_age_seconds':(max(ages) if ages else 0),
        'content_standard_failures':sum(int(r.get('chatter') or 0) for r in rows),
        'cycle_seconds':cycle,
        'per_issue':rows,
    })
    return out


def suite_compliance():
    """Bounded exact-commit suite audit with a stable schema.

    Always emits `wall_seconds` (a real number, measured around the check,
    including timeout/error paths) and `details_ref`/`details_sha256`
    (None when no detail record was written). Downstream readers must not
    assume a detail file exists; a missing detail with an unreadable
    status is a clean signal, never a KeyError.
    """
    script=town/'government/suite-compliance-check.sh'
    if not script.exists():
        return {'status':'unreadable','reason':'suite compliance check absent',
                'wall_seconds':0.0,'details_ref':None,'details_sha256':None}
    start=time.monotonic()
    try:
        done=subprocess.run(['/bin/sh',str(script),str(town)],capture_output=True,text=True,timeout=60)
        wall=time.monotonic()-start
        data=json.loads(done.stdout)
        if done.returncode:
            data={'status':'unreadable','reason':done.stderr.strip()[-200:]}
        # The full per-change audit can be large. Preserve it as a durable,
        # separately addressable detail record; keep this prompt-facing summary
        # bounded so the Clerk's next boot dispatch remains within argv limits.
        per_change=data.pop('per_change',None)
        if per_change is not None:
            red_changes=data.pop('changes_reaching_main_red',[])
            red_unknown=data.pop('red_chronology_unresolved_changes',[])
            detail=root/'branches'/('suite-compliance-%d.json.gz' % now)
            full={'observed_at':now,'summary':data,
                  'changes_reaching_main_red':red_changes,
                  'red_chronology_unresolved_changes':red_unknown,
                  'per_change':per_change}
            blob=(json.dumps(full,
                             sort_keys=True,indent=2)+'\n').encode()
            detail.parent.mkdir(parents=True,exist_ok=True)
            # Preserve the exact historical JSON, but store it compressed.
            # A unique temporary file and fsync avoid partial evidence.
            packed=gzip.compress(blob,compresslevel=3,mtime=0)
            fd,tmp=tempfile.mkstemp(prefix='.suite-compliance-',dir=detail.parent)
            try:
                with os.fdopen(fd,'wb') as out:
                    out.write(packed)
                    out.flush()
                    os.fsync(out.fileno())
                os.replace(tmp,detail)
                dfd=os.open(detail.parent,os.O_DIRECTORY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
            finally:
                if os.path.exists(tmp):
                    os.unlink(tmp)
            data['per_change_count']=len(per_change)
            data['red_change_count']=len(red_changes)
            data['red_chronology_unresolved_count']=len(red_unknown)
            data['details_ref']=str(detail)
            data['details_sha256']=hashlib.sha256(packed).hexdigest()
            data['details_encoding']='gzip'
            data['details_content_sha256']=hashlib.sha256(blob).hexdigest()
        else:
            data['details_ref']=None
            data['details_sha256']=None
        data['wall_seconds']=wall
        return data
    except (subprocess.TimeoutExpired,OSError,ValueError) as err:
        wall=time.monotonic()-start
        return {'status':'unreadable','reason':str(err)[:200],
                'wall_seconds':wall,'details_ref':None,'details_sha256':None}



def judiciary_main():
    global root,town,now
    root=STATE
    town=TOWN
    now=int(os.environ.get('VICHE_BRANCH_NOW',time.time()))
    a=root/'oversight/random'
    cases=list((a/'cases').glob('*.json')) if (a/'cases').exists() else []
    counts={'sampled':len(cases),'reported':0,'unreported':0,'finding':0,'unreadable':0}
    for p in cases:
        try:
            x=json.loads((a/'outcomes'/p.name).read_text())
            counts['reported']+=1
            counts['finding']+=int(x.get('verdict')=='finding')
        except FileNotFoundError:
            counts['unreported']+=1
        except (ValueError,TypeError):
            counts['unreadable']+=1


    try:
        institutional_outcomes=json.loads(
            (root/'institutional-outcomes/latest.json').read_text())
    except (OSError,ValueError,TypeError):
        institutional_outcomes={'telemetry':'unavailable','not_a_clean_result':True}

    payload={'observed_at':now,'destination':'Legislature', 'kind':'Judiciary measurement, not legislation', 'counts':counts, 'false_positive_rate':None,'false_negative_rate':None,'measurement_reliability':'not_established','judiciary_independence':'non-voting independent measurement office (Act 15, enacted 2026-10-17)', 'no_proposals':True, 'institutional_outcomes':institutional_outcomes, 'board_trail':board_trail(), 'suite_compliance':suite_compliance()}
    p=root/'branches/judiciary-measurements.json'
    p.parent.mkdir(parents=True,exist_ok=True)
    atomic(p,json.dumps(payload,sort_keys=True,indent=2)+'\n')
    print('Judiciary measurement report:',counts)


def sitting_sample(sitting_id):
    """The legacy 15-column sitting sample, counting legislative records
    rather than files after ledger consolidation. No dispatch or mutation."""
    import bills
    def optional(args, default=""):
        try:
            result=subprocess.run(args,capture_output=True,text=True,timeout=30)
            return result.stdout.strip() or default
        except (OSError,subprocess.SubprocessError):
            return default
    def cgroup(name, default="0"):
        try:
            return (Path("/sys/fs/cgroup") / name).read_text().strip() or default
        except OSError:
            return default
    mem=next(line.split() for line in shell(["free","-m"]).splitlines() if line.startswith("Mem:"))
    load=optional(["uptime"]).split("load average: ")[-1]
    running=optional(["pgrep","-c","opencode"],"0")
    if not running.isdecimal():
        running="0"
    rss=0
    for line in optional(["ps","-eo","rss,comm"]).splitlines():
        fields=line.split(None,1)
        if len(fields)==2 and fields[0].isdecimal() and "opencode" in fields[1]:
            rss+=int(fields[0])
    ids=bills.bill_ids()
    ballots=sum(len((bills.ballot_text(ident) or b"").splitlines()) for ident in ids)
    events=dict(line.split() for line in cgroup("memory.events","").splitlines())
    values=[sitting_id,time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),mem[1],mem[2],
        load,running,str(round(rss/1024)),optional(["nproc"],"0"),str(ballots),str(len(ids)),
        str(len(optional(["git","-C",str(TOWN),"log","--oneline","--since=24 hours ago"]).splitlines())),
        cgroup("memory.current"),cgroup("memory.max"),events.get("max","0"),events.get("oom_kill","0")]
    if any("\t" in value or "\n" in value for value in values):
        raise ValueError("sample contains invalid TSV field")
    print("sitting_id\tts\tram_total_mb\tram_used_mb\tload\tseat_agents\tseat_rss_mb\tcpus\tballots_on_main\tbills_on_main\tdeliverables_24h\tcgroup_mem_current\tcgroup_mem_max\tcgroup_max_hits\tcgroup_oom_kill")
    print("\t".join(values))


# Independent model-outage observation and notification.
OUTPUT_TYPES = {"text", "tool_use", "reasoning"}
ATTEMPT_TYPES = {"step_start", "error"}
TAIL_BYTES = 256 * 1024


def outage_env(name, default):
    return os.environ.get(name) or default


def outage_scan(agents_dir, now, window):
    """Return attempts, outputs, agents trying and the commonest errors."""
    attempts = outputs = 0
    trying = set()
    errors = {}
    try:
        names = os.listdir(agents_dir)
    except OSError:
        return None
    for name in names:
        log = os.path.join(agents_dir, name, "output.log")
        try:
            st = os.stat(log)
        except OSError:
            continue
        if now - st.st_mtime > window:
            continue
        with open(log, "rb") as f:
            f.seek(max(0, st.st_size - TAIL_BYTES))
            data = f.read().decode("utf-8", "replace")
        for line in data.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            ts = event.get("timestamp")
            if not isinstance(ts, (int, float)) or now - ts / 1000.0 > window:
                continue
            kind = event.get("type")
            if kind in OUTPUT_TYPES:
                outputs += 1
            elif kind in ATTEMPT_TYPES:
                attempts += 1
                trying.add(name)
                if kind == "error":
                    err = event.get("error") or {}
                    msg = str(err.get("message") or err.get("type") or "unknown")[:160]
                    errors[msg] = errors.get(msg, 0) + 1
    common = sorted(errors.items(), key=lambda kv: -kv[1])[:5]
    return {"attempts": attempts, "outputs": outputs,
            "agents": len(trying), "errors": common}


def outage_utc(t):
    return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(t))


def outage_board(*args):
    r = subprocess.run(["antonina", "board"] + list(args),
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300])
    return r.stdout


def outage_save(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, path)


def outage_main():
    now = float(outage_env("VICHE_MODEL_WATCH_NOW", str(time.time())))
    window = float(outage_env("VICHE_MODEL_WATCH_WINDOW", "1800"))
    agents_dir = outage_env("ANTONINA_AGENTS_DIR", os.path.expanduser(
        "~/.local/state/antonina/agents"))
    root = os.path.join(outage_env("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"),
                        "model-watch")
    os.makedirs(root, exist_ok=True)
    state_file = os.path.join(root, "state.json")
    try:
        state = json.load(open(state_file))
    except (OSError, ValueError):
        state = {"status": "up"}

    seen = outage_scan(agents_dir, now, window)
    if seen is None:
        print("model-watch: Antonina agents directory unreadable: " + agents_dir,
              file=sys.stderr)
        return 1
    if seen["outputs"] > 0:
        observed = "up"
    elif seen["attempts"] >= 3:
        observed = "down"
    else:
        observed = state.get("status", "up")  # idle town: no evidence either way
    print("model-watch: %s attempts=%d outputs=%d agents=%d" % (
        observed, seen["attempts"], seen["outputs"], seen["agents"]), file=sys.stderr)

    if observed == "down":
        if state.get("status") != "down":
            state = {"status": "down", "since": now - window, "evidence": seen}
        if not state.get("issue"):
            errs = "\n".join("- %d x %s" % (n, m) for m, n in seen["errors"]) or "- (none logged)"
            body = (
                "No AI model has answered any Viche agent since at least %s. In the last %d "
                "minutes %d agents made %d attempts and got no model output at all, so every "
                "office is stalled and the town cannot repair this itself.\n\n"
                "Most common errors:\n%s\n\n"
                "Posted automatically by government/measurements.py model-outage, which needs no "
                "model. It comments and closes this issue when models work again. "
                "Outages are recorded in model-watch/outages.jsonl under the state root."
                % (outage_utc(state["since"]), window // 60, seen["agents"],
                   seen["attempts"], errs))
            try:
                out = outage_board("create", "--json", "--title",
                            "Viche: no working AI models (detected %s), the town is stalled"
                            % outage_utc(now), "--body", body)
                made = json.loads(out)
                state["issue"] = made.get("id") or made.get("number")
            except (RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
                print("model-watch: could not open the Founder issue, retrying next run: %s"
                      % e, file=sys.stderr)
        outage_save(state_file, state)
        return 0

    if observed == "up" and state.get("status") == "down":
        minutes = int((now - state["since"]) // 60)
        record = {"since": state["since"], "until": now, "minutes": minutes,
                  "evidence": state.get("evidence"), "issue": state.get("issue")}
        with open(os.path.join(root, "outages.jsonl"), "a") as f:
            f.write(json.dumps(record) + "\n")
        issue = state.get("issue")
        if issue:
            try:
                outage_board("comment", "--id", issue, "--author", "Viche model watch", "--body",
                      "Models are working again as of %s. The outage lasted about %d h %d min."
                      % (outage_utc(now), minutes // 60, minutes % 60))
                outage_board("close", "--id", issue)
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                print("model-watch: could not close %s, retrying next run: %s"
                      % (issue, e), file=sys.stderr)
                outage_save(state_file, state)
                return 0
        state = {"status": "up", "since": now}
    elif observed == "up":
        state.setdefault("since", now)
        state["status"] = "up"
    outage_save(state_file, state)
    return 0



if __name__ == "__main__":
    if sys.argv[1:] == ["model-outage"]:
        sys.exit(outage_main())
    elif sys.argv[1:] == ["outcomes"]:
        outcome_main()
    elif sys.argv[1:] == ["judiciary"]:
        judiciary_main()
    elif len(sys.argv)==3 and sys.argv[1]=="sample":
        sitting_sample(sys.argv[2])
    else:
        raise SystemExit("usage: measurements.py outcomes|judiciary|model-outage|sample SITTING_ID")
