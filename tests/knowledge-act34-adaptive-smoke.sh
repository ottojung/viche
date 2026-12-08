#!/bin/sh
# Full broad Act34 adaptive launch, never self-authorization from JSON strings.
# Exercise existing institutional board/agent/appointment corroboration, real
# Executive permit source commit, Economy provider tier control and 48h stop.
# Everything lives inside an isolated /tmp Git fixture, never the live town.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
town="$d/town"; state="$d/state"
mkdir -p "$d/global/antonina" "$town/government" "$town/records/economy/evidence" "$town/records/knowledge/permits" \
  "$town/records/knowledge/pilot-reviews" "$state/economy" \
  "$state/appointments" "$state/board" "$d/bin"
for f in knowledge-act34-gate.py knowledge-phase-verifier.py \
  knowledge-activation-verify.sh knowledge-budget.conf \
  knowledge-free-dispatch.sh knowledge-zero-billed.py \
  knowledge-zero-billed.py knowledge-zero-billed-policy.json \
  knowledge-office-cycle.sh; do
 cp "$repo/government/$f" "$town/government/"
done
mkdir -p "$town/records/economy/evidence"
for name in 2026-11-24-provider-models.json 2026-11-24-go-provider-models.json; do
  python3 "$repo/government/history.py" --root "$repo" read "records/economy/evidence/$name" > "$town/records/economy/evidence/$name"
done
# Follow the committed policy's referenced snapshots so evidence refreshes do not
# break this fixture; keep the 2026-11-24 snapshots as the synthetic control base.
python3 - "$repo" "$town" <<'CPEV'
import json, shutil, sys, subprocess
from pathlib import Path
repo, town = Path(sys.argv[1]), Path(sys.argv[2])
policy = json.loads((town/'government/knowledge-zero-billed-policy.json').read_text())
refs = [policy.get('snapshot_ref')]
for key in ('source','go_source'):
    refs.append((policy.get(key) or {}).get('snapshot_ref'))
for ref in refs:
    if ref:
        src = repo/ref
        dst = town/ref
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.exists():
            shutil.copy2(src, dst)
        else:
            dst.write_bytes(subprocess.check_output(['python3',str(repo/'government/history.py'),'--root',str(repo),'read',ref]))
for key in ('source','go_source'):
    (policy.get(key) or {}).pop('snapshot_commit',None)
(town/'government/knowledge-zero-billed-policy.json').write_text(json.dumps(policy))
CPEV
cp "$repo/tests/knowledge-free-dispatch-smoke.sh" "$town/tests-placeholder"
mkdir -p "$town/tests"
mv "$town/tests-placeholder" "$town/tests/knowledge-free-dispatch-smoke.sh"
cat > "$town/government/LAWS.md" <<'EOF'
## Act 32 — Institutional Knowledge and Communications Act (enacted 2026-11-20)
## Act 34 — Rapid Full Institutional Activation and Continuous Improvement Act (enacted 2026-11-23 by real ballot)
EOF
cat > "$town/government/branch-officers.tsv" <<'EOF'
executive	c1e00002	Executive
economy	c1e00012	Ministry of Economy
judiciary	c1e00008	Judiciary
EOF
cat > "$state/appointments/appointments.tsv" <<'EOF'
executive	exec-agent
economy	econ-agent
judiciary	jud-agent
EOF
cat > "$state/economy/model-policy.json" <<'EOF'
{"prefer":["opencode-go/hy4-flash-free","opencode/hy4-flash-free"]}
EOF
cat > "$d/global/antonina/config.json" <<'EOF'
{"models":[{"model":"opencode-go/hy4-flash-free","comment":"fixture","variant":"low"},{"model":"opencode/hy4-flash-free","comment":"fixture","variant":"low"}]}
EOF
cat > "$state/appointments/appointments.log" <<'EOF'
2026-11-22T00:00:00Z	executive	-	exec-agent
2026-11-22T00:00:00Z	economy	-	econ-agent
2026-11-22T00:00:00Z	judiciary	-	jud-agent
EOF
cat > "$state/economy/catalogue.json" <<'EOF'
{"models":{"opencode-go/hy4-flash-free":{"tier":"free"},"opencode/hy4-flash-free":{"tier":"free"},
 "provider/paid-free":{"tier":"free"}}}
EOF
# Fake read-only Antonina coordination surface. The source verifier itself is
# real, and validates the board review, own-officer comment and live appointment.
cat > "$d/bin/antonina" <<'EOF'
#!/bin/sh
set -eu
case "$1 $2" in
  'board show')
    shift 2
    [ "$1" = --id ] || exit 2
    cat "$VICHE_STATE_ROOT/board/$2.json"
    ;;
  'agent status')
    shift 2
    [ "$1" = --id ] || exit 2
    printf '{"id":"%s","state":"idle"}\n' "$2"
    ;;
  *) exit 2;;
esac
EOF
chmod +x "$d/bin/antonina"
cat > "$town/records/economy/2026-11-24-act34-fresh-verification.md" <<'EOF'
Economy exact-path zero-cost control verification fixture.
EOF
python3 - "$town" <<'PY'
import hashlib,importlib.util,json,sys,time
from pathlib import Path
root=Path(sys.argv[1]);now=int(time.time())
# Only this isolated test town gets a synthetic evidence validity window.
# Production policy bytes and runtime expiry checks are never altered.
import datetime
policy_path=root/"government/knowledge-zero-billed-policy.json"
policy=json.loads(policy_path.read_text())
stamp=lambda t: datetime.datetime.fromtimestamp(t,datetime.timezone.utc).isoformat()
policy["source"]["retrieved_at"]=stamp(now-60)
if "go_source" in policy:policy["go_source"]["retrieved_at"]=stamp(now-60)
policy["review_after"]=stamp(now+86400)
policy_path.write_text(json.dumps(policy))
spec=importlib.util.spec_from_file_location("zb",root/"government/knowledge-zero-billed.py")
zb=importlib.util.module_from_spec(spec);spec.loader.exec_module(zb)
policy_ref = policy.get("snapshot_ref") or (policy.get("source") or {}).get("snapshot_ref") or "records/economy/evidence/2026-11-24-provider-models.json"
control_paths={
 "wrapper":root/"government/knowledge-free-dispatch.sh",
 "zero_billed_policy":root/"government/knowledge-zero-billed-policy.json",
 "bounds":root/"government/knowledge-zero-billed.py",
 "negative_test":root/"tests/knowledge-free-dispatch-smoke.sh",
 "verifier":root/"government/knowledge-zero-billed.py",
 "gate":root/"government/knowledge-act34-gate.py",
 "cycle":root/"government/knowledge-office-cycle.sh",
 "provider_snapshot":root/policy_ref}
control_hashes={key+"_sha256":hashlib.sha256(path.read_bytes()).hexdigest()
 for key,path in control_paths.items() if key!="gate"}
control_hashes["zero_billed_verifier_sha256"]=control_hashes.pop("verifier_sha256")
control_hashes["gate_sha256"]=hashlib.sha256(control_paths["gate"].read_bytes()).hexdigest()
control_hashes["provider_snapshot_sha256"]=hashlib.sha256(control_paths["provider_snapshot"].read_bytes()).hexdigest()
negative_digest=zb.negative_acceptance_digest(control_paths)
cfgpath=root/"government/knowledge-budget.conf"
cfg=json.loads(cfgpath.read_text())
offices=("statistics","foresight","strategy","spying")
for office in offices:cfg["offices"][office]["enabled"]=True
cfgpath.write_text(json.dumps(cfg))
digest=hashlib.sha256(cfgpath.read_bytes()).hexdigest()
rows={}
for office in offices:
 row={
  "schema":"viche-act34-operating-permit-v1",
  "office":office,"signer":"c1e00002",
  "authorized_by":"act:34:"+office,
  "not_before":now-25,"expires_at":now+86400*14,
  "budget_sha256":digest,"caps":cfg["offices"][office]["caps"],
  "per_run_caps":cfg["offices"][office].get("per_run_caps",cfg["offices"][office]["caps"]),
  "provider_budget_mode":"zero-billed-runtime-allowlist",
  "provider_tier":"free_only","signature_status":"signed",
  "inflight_overrun_risk_disclosed":True,
  "enforcement_evidence":dict(control_hashes,negative_acceptance_digest=negative_digest),
  "negative_acceptance_digest":negative_digest,
  "cancellation":"stop-agent-and-hold-budget",
  "reboot_recovery":"reconcile-held-liability",
 }
 path=root/"records/knowledge/permits"/(office+".json")
 path.write_text(json.dumps(row))
 rows[office]={
    "enabled":True,"authorized_by":"act:34:"+office,
    "trial_mode":"adaptive-v1","signer":"c1e00002",
    "not_before":row["not_before"],"expires_at":row["expires_at"],
    "permit_ref":"records/knowledge/permits/"+office+".json",
    "permit_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
 }
(root/"records/knowledge/spying-source-scope.json").write_text('{"fixture":"exact-author source scope"}')
(root/"records/knowledge/activation.json").write_text(json.dumps({
  "schema":"viche-knowledge-activation-v1","offices":rows}))
PY
git -C "$town" init -q
git -C "$town" config user.name 'Act34 institutional integration fixture'
git -C "$town" config user.email 'fixture@example.invalid'
git -C "$town" add .
git -C "$town" commit -qm 'Original Executive permits and independently tested Economy control'
origin=$(git -C "$town" rev-parse HEAD)
# Authority attested AFTER original source commit, not via a self-authored
# source-commit hash embedded in the same file (that would be circular).
python3 - "$town" "$state" "$origin" <<'PY'
import hashlib,json,sys,time
from pathlib import Path
root, state, commit=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
act=root/"records/knowledge/activation.json"
data=json.loads(act.read_text()); offices=("statistics","foresight","strategy","spying")
def att(role,agent,issue):
 return {"issue_id":issue,"expected_reviewer":role,"officer_agent_id":agent}
permit=json.loads((root/"records/knowledge/permits/statistics.json").read_text())
evidence={"artifact_commit":commit,
 "report_ref":"records/economy/2026-11-24-act34-fresh-verification.md",
 "report_sha256":hashlib.sha256(
  (root/"records/economy/2026-11-24-act34-fresh-verification.md").read_bytes()).hexdigest(),
 **permit["enforcement_evidence"],
 "attestation":att("c1e00012","econ-agent","economy-test-issue")}
data["economy_free_tier_evidence"]=evidence
for office in offices:
 row=data["offices"][office]
 row["permit_origin_commit"]=commit
 row["permit_attestation"]=att("c1e00002","exec-agent","executive-test-issue")
act.write_text(json.dumps(data))
def issue(reviewer, gate_ids):
 return {"review":{"commit":commit,"verdict":"approve","reviewer":reviewer,
  "recordedAt":"2026-11-23T08:00:00Z"},
  "messages":[{"author":reviewer,"body":g+" "+commit[:12]+" reviewed",
               "createdAt":"2026-11-23T08:00:01Z"}
              for g in gate_ids]}
(state/"board/executive-test-issue.json").write_text(json.dumps(
 issue("c1e00002",["act34-executive-"+x for x in offices])))
(state/"board/economy-test-issue.json").write_text(json.dumps(
 issue("c1e00012",["act34-economy-free-provider-control"])))
PY
git -C "$town" add .
git -C "$town" commit -qm 'Second commitment: independently corroborated officer actions'
export VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$state" PATH="$d/bin:$PATH"
export XDG_CONFIG_HOME="$d/global"
for office in statistics foresight strategy spying; do
 /bin/sh "$town/government/knowledge-activation-verify.sh" "$office"
done
echo 'PASS: FOUR broad adaptive offices, independent Exec+Economy board review/comment, Git source and agent appointment proof'
# The signing officers rotate and old agents may disappear. Board approvals
# remain attributable to the officer at their action times.
printf '%s\n' '2026-11-23T09:00:00Z	executive	exec-agent	exec-successor' \
 '2026-11-23T09:00:00Z	economy	econ-agent	econ-successor' >> "$state/appointments/appointments.log"
printf 'executive\texec-successor\neconomy\tecon-successor\njudiciary\tjud-agent\n' > "$state/appointments/appointments.tsv"
rm "$state/economy/catalogue.json" "$state/economy/model-policy.json"
for office in statistics foresight strategy spying; do
 /bin/sh "$town/government/knowledge-activation-verify.sh" "$office"
done
echo 'PASS: rotation and unavailable discovery cannot revoke recorded authorization'
# A later appointee cannot appropriate an earlier agent's approval.
cp "$town/records/knowledge/activation.json" "$d/original-activation.json"
python3 - "$town/records/knowledge/activation.json" <<'PYROTATE'
from pathlib import Path
import json,sys
p=Path(sys.argv[1]);d=json.loads(p.read_text())
d["offices"]["statistics"]["permit_attestation"]["officer_agent_id"]="exec-successor"
p.write_text(json.dumps(d))
PYROTATE
git -C "$town" add records/knowledge/activation.json
git -C "$town" commit -qm 'Negative fixture: later appointee claims earlier approval'
if /bin/sh "$town/government/knowledge-activation-verify.sh" statistics >/dev/null 2>&1; then
 echo 'FAIL: wrong historical appointee accepted' >&2;exit 1
fi
cp "$d/original-activation.json" "$town/records/knowledge/activation.json"
git -C "$town" add records/knowledge/activation.json
git -C "$town" commit -qm 'Restore real historical attribution'

# Act 36 repealed enforcement_evidence and negative_acceptance_digest as
# dispatch conditions. Mutating a source-committed permit still breaks the
# Executive permit attestation (a preserved authority control), so the gate
# must refuse for that reason, not for the removed fields.
cp "$town/records/knowledge/permits/statistics.json" "$d/permit-good.json"
python3 - "$town/records/knowledge/permits/statistics.json" "$town/records/knowledge/activation.json" <<'PY'
from pathlib import Path
import hashlib,json,sys
permit,activation=map(Path,sys.argv[1:])
p=json.loads(permit.read_text());p.pop("enforcement_evidence",None);p.pop("negative_acceptance_digest",None)
permit.write_text(json.dumps(p))
a=json.loads(activation.read_text());a["offices"]["statistics"]["permit_sha256"]=hashlib.sha256(permit.read_bytes()).hexdigest();activation.write_text(json.dumps(a))
PY
git -C "$town" add records/knowledge/permits/statistics.json records/knowledge/activation.json
git -C "$town" commit -qm 'Negative fixture: permit lacks required enforcement evidence'
if /bin/sh "$town/government/knowledge-activation-verify.sh" statistics >/dev/null 2>&1; then
 echo 'FAIL: mutated permit with broken Executive attestation accepted' >&2;exit 1
fi
cp "$d/permit-good.json" "$town/records/knowledge/permits/statistics.json"
git -C "$town" checkout HEAD^ -- records/knowledge/activation.json
git -C "$town" add records/knowledge/permits/statistics.json records/knowledge/activation.json
git -C "$town" commit -qm 'Restore valid permit fixture'
# A signer string in a valid Git JSON without the Board review is NOT enough.
cp "$state/board/executive-test-issue.json" "$d/review-good.json"
python3 - "$state/board/executive-test-issue.json" <<'PY'
from pathlib import Path
import json,sys
p=Path(sys.argv[1]);d=json.loads(p.read_text())
d["review"]["verdict"]="reject"
p.write_text(json.dumps(d))
PY
if /bin/sh "$town/government/knowledge-activation-verify.sh" statistics >/dev/null 2>&1; then
 echo 'FAIL: bogus Executive signed label passed without independent approval' >&2;exit 1
fi
cp "$d/review-good.json" "$state/board/executive-test-issue.json"
# A bogus paid provider whose model id ENDS in -free is NEVER free.
cp "$d/global/antonina/config.json" "$d/policy-good.json"
echo '{"models":[{"model":"provider/paid-free","comment":"fixture","variant":"low"}]}' > "$d/global/antonina/config.json"
if /bin/sh "$town/government/knowledge-activation-verify.sh" statistics >/dev/null 2>&1; then
 echo 'FAIL: billable provider with -free-looking id accepted' >&2;exit 1
fi
cp "$d/policy-good.json" "$d/global/antonina/config.json"
# Mutated uncommitted activation cannot grant authority.
python3 - "$town/records/knowledge/activation.json" <<'PY'
from pathlib import Path
import json,sys
p=Path(sys.argv[1]);d=json.loads(p.read_text())
d["offices"]["statistics"]["expires_at"]+=3600
p.write_text(json.dumps(d))
PY
if /bin/sh "$town/government/knowledge-activation-verify.sh" statistics >/dev/null 2>&1; then
 echo 'FAIL: unreviewed permit bytes accepted' >&2;exit 1
fi
git -C "$town" checkout -- records/knowledge/activation.json
# At T+48h a missing authentic Judiciary decision must BLOCK renewed dispatch.
# First verify that an adverse source-committed disposition is immediately
# binding (even before 48h); no self-attested legal authority exists.
python3 - "$town" <<'PY'
from pathlib import Path
import json,sys,time
root=Path(sys.argv[1]);activation=json.loads((root/"records/knowledge/activation.json").read_text())
row=activation["offices"]["statistics"]
p=root/"records/knowledge/pilot-reviews/statistics.json"
p.write_text(json.dumps({"schema":"viche-act34-judiciary-review-v1",
 "office":"statistics","reviewer":"c1e00008",
 "permit_sha256":row["permit_sha256"],
 "decision":"hold","reviewed_at":int(time.time())}))
PY
git -C "$town" add records/knowledge/pilot-reviews/statistics.json
git -C "$town" commit -qm 'Judiciary adverse review fixture'
if /bin/sh "$town/government/knowledge-activation-verify.sh" statistics >/dev/null 2>&1; then
 echo 'FAIL: uncorroborated/negative Judiciary verdict accepted' >&2;exit 1
fi
echo 'PASS: spoofed Exec review, deceptive paid-free model, forged permit, and uncorroborated Judiciary HOLD denied'
