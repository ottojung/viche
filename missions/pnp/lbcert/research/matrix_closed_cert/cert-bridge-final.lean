-- Finite exclusion certificate. Decoding and searching the dictionary are
-- untrusted in the logical sense: a successful lookup additionally checks
-- the decoded Finset against the queried Finset.
inductive KeyTree where
  | leaf
  | node (left : KeyTree) (key val : ℕ) (right : KeyTree)

def treeOf : ℕ → List (ℕ × ℕ) → KeyTree
  | 0, _ => .leaf
  | fuel + 1, xs =>
    let mid := xs.length / 2
    match xs.drop mid with
    | [] => .leaf
    | (key, val) :: rest =>
      .node (treeOf fuel (xs.take mid)) key val (treeOf fuel rest)

def treeFind (key : ℕ) : KeyTree → Option ℕ
  | .leaf => none
  | .node l k v r =>
    if key = k then some v else if key < k then treeFind key l else treeFind key r

def treeKeys : KeyTree → List ℕ
  | .leaf => []
  | .node l k _ r => treeKeys l ++ (k :: treeKeys r)

lemma treeFind_mem (key : ℕ) (t : KeyTree) (v : ℕ)
    (h : treeFind key t = some v) : key ∈ treeKeys t := by
  induction t with
  | leaf => simp [treeFind] at h
  | node l k w r ihl ihr =>
    unfold treeFind at h
    split at h
    · rename_i he
      simp [treeKeys, he]
    · simp only [treeKeys, List.mem_append, List.mem_cons]
      split at h
      · exact Or.inl (ihl h)
      · exact Or.inr (Or.inr (ihr h))

def treeHas (t : KeyTree) (k : ℕ) : Bool := (treeFind k t).isSome

lemma treeHas_mem (t : KeyTree) (k : ℕ) (h : treeHas t k = true) :
    k ∈ treeKeys t := by
  unfold treeHas at h
  cases he : treeFind k t with
  | none => simp [he] at h
  | some v => exact treeFind_mem k t v he

structure CertGroup where
  b : ℕ
  u : ℕ
  n : ℕ
  tree : KeyTree

structure CertDB where
  dsize : ℕ
  byIdx : KeyTree
  byVal : KeyTree
  groups : List CertGroup

def unpackBytes (chunks : List (ℕ × ℕ)) : List ℕ :=
  chunks.flatMap fun c => (List.range c.1).map fun i =>
    ((c.2 >>> (8 * i)) &&& 255)

def undelta (bytes : List ℕ) : List ℕ :=
  let st := bytes.foldl (fun (s : List ℕ × ℕ × ℕ × ℕ) c =>
    let part := s.2.2.1 + (c % 128) * (2 ^ s.2.1)
    if c < 128 then
      let v := s.2.2.2 + part
      (v :: s.1, 0, 0, v)
    else (s.1, s.2.1 + 7, part, s.2.2.2))
    ([], 0, 0, 0)
  st.1.reverse

def makeGroup (b u n : ℕ) (chunks : List (ℕ × ℕ)) : CertGroup :=
  ⟨b, u, n, treeOf 32 ((undelta (unpackBytes chunks)).map fun k => (k, k))⟩

def makeDB (dict : List ℕ) (groups : List CertGroup) : CertDB :=
  let ix := (List.range dict.length).zip dict
  ⟨dict.length, treeOf 32 ix, treeOf 32 (ix.map fun p => (p.2, p.1)), groups⟩

def stateKey (db : CertDB) (W : List TT) : ℕ :=
  let ids := W.map fun w => (treeFind w.toNat db.byVal).getD 0
  (ids.mergeSort (fun a b => decide (a ≤ b))).foldl
    (fun x y => x * db.dsize + y) 0

def decodeState (db : CertDB) (n key : ℕ) : List TT :=
  (List.range n).map fun i =>
    BitVec.ofNat 25 ((treeFind ((key / db.dsize ^ i) % db.dsize) db.byIdx).getD 0)

abbrev CertEntry := ℕ × ℕ × List TT

def certEntries (db : CertDB) : List CertEntry :=
  db.groups.flatMap fun g => (treeKeys g.tree).map fun key =>
    (g.b, g.u, decodeState db g.n key)

def certHas (db : CertDB) (b u : ℕ) (W : List TT) : Bool :=
  let key := stateKey db W
  db.groups.any fun g =>
    decide (g.b = b ∧ g.u = u ∧ g.n = W.length) &&
      (treeHas g.tree key &&
        (decide (decodeState db g.n key).Nodup &&
         decide ((decodeState db g.n key).toFinset = W.toFinset)))

lemma certHas_sound (db : CertDB) (b u : ℕ) (W : List TT)
    (h : certHas db b u W = true) :
    ∃ V : List TT, (b, u, V) ∈ certEntries db ∧ V.Nodup ∧ V.toFinset = W.toFinset := by
  unfold certHas at h
  obtain ⟨g, hg, hc⟩ := List.any_eq_true.mp h
  simp only [Bool.and_eq_true, decide_eq_true_eq] at hc
  obtain ⟨⟨hb, hu, _⟩, hk, hnd, hs⟩ := hc
  refine ⟨decodeState db g.n (stateKey db W), ?_, hnd, hs⟩
  unfold certEntries
  apply List.mem_flatMap.mpr
  refine ⟨g, hg, ?_⟩
  apply List.mem_map.mpr
  refine ⟨stateKey db W, treeHas_mem g.tree _ hk, ?_⟩
  simp [hb, hu]

-- For a fixed positive row p, a word encodes all negative rows
-- separated from p. This replaces the quadratic pair-by-pair loop.
def rowCover (allowNot : Bool) (p : ℕ) (w : TT) : TT :=
  if w.getLsbD p then ~~~w else if allowNot then w else zeroTT

def rowSep (allowNot : Bool) (p q : ℕ) (w : TT) : Prop :=
  if allowNot then w.getLsbD p ≠ w.getLsbD q
  else w.getLsbD p = true ∧ w.getLsbD q = false

lemma rowCover_bit (allowNot : Bool) (p q : ℕ) (w : TT) (hq : q < 25) :
    (rowCover allowNot p w).getLsbD q = true ↔ rowSep allowNot p q w := by
  cases hp : w.getLsbD p <;> cases hq' : w.getLsbD q <;> cases allowNot <;>
    simp [rowCover, rowSep, hp, hq', BitVec.getLsbD_not, hq, zeroTT]

def coverRow (allowNot : Bool) (p : ℕ) (W : List TT) : TT :=
  W.foldr (fun w acc => rowCover allowNot p w ||| acc) zeroTT

lemma coverRow_bit (allowNot : Bool) (p q : ℕ) (W : List TT) (hq : q < 25) :
    (coverRow allowNot p W).getLsbD q = true ↔ ∃ w ∈ W, rowSep allowNot p q w := by
  induction W with
  | nil => simp [coverRow, zeroTT]
  | cons w ws ih =>
    change (rowCover allowNot p w ||| coverRow allowNot p ws).getLsbD q = true ↔ _
    rw [BitVec.getLsbD_or, Bool.or_eq_true, rowCover_bit allowNot p q w hq, ih]
    simp only [List.mem_cons, exists_eq_or_imp]

def certCovered (target : TT) (u : ℕ) (W : List TT) : Bool :=
  (List.range 25).all fun p =>
    if target.getLsbD p then
      decide (coverRow (decide (0 < u)) p W &&& ~~~target = ~~~target)
    else true

lemma certCovered_reach (target : TT) {b u : ℕ} {S : Finset TT}
    (hR : Reach target b u S) (W : List TT) (hW : W.toFinset = S) :
    certCovered target u W = true := by
  unfold certCovered
  apply List.all_eq_true.mpr
  intro p hp
  have hp25 : p < 25 := List.mem_range.mp hp
  cases htp : target.getLsbD p with
  | false => simp [htp]
  | true =>
    simp only [htp, ↓reduceIte, decide_eq_true_eq]
    apply BitVec.eq_of_getLsbD_eq
    intro q hq
    rw [BitVec.getLsbD_and, BitVec.getLsbD_not]
    cases htq : target.getLsbD q with
    | true => simp [htq, hq]
    | false =>
      have hs := reach_sep hR p q hp25 hq htp htq
      have he : ∃ w ∈ W, rowSep (decide (0 < u)) p q w := by
        by_cases hu : u = 0
        · subst u
          simp only [↓reduceIte] at hs
          obtain ⟨w, hw, hwp, hwq⟩ := hs
          exact ⟨w, by rwa [← List.mem_toFinset, hW], by simp [rowSep, hwp, hwq]⟩
        · have hpos : 0 < u := Nat.pos_of_ne_zero hu
          simp only [hu, ↓reduceIte] at hs
          obtain ⟨w, hw, hne⟩ := hs
          exact ⟨w, by rwa [← List.mem_toFinset, hW], by simp [rowSep, hpos, hne]⟩
      have hc := (coverRow_bit (decide (0 < u)) p q W hq).mpr he
      simp [hc, htq, hq]

def certReject (target : TT) (pairs : List (ℕ × ℕ)) (db : CertDB)
    (b u : ℕ) (W : List TT) : Bool :=
  if W.length > b + 1 then true
  else if W.contains target then false
  else if b + u = 0 then true
  else if !certCovered target u W then true
  else certHas db b u W

def certUnary (target : TT) (pairs : List (ℕ × ℕ)) (db : CertDB) :
    ℕ → ℕ → List TT → Bool
  | _, 0, _ => true
  | b, u + 1, W =>
    W.all fun a =>
      if isProper (~~~a) && !W.contains (~~~a) then
        [false, true].all fun da =>
          certReject target pairs db b u (~~~a :: dropL da a W)
      else true

def certBinary (target : TT) (pairs : List (ℕ × ℕ)) (db : CertDB) :
    ℕ → ℕ → List TT → Bool
  | 0, _, _ => true
  | b + 1, u, W =>
    W.all fun a => W.all fun x =>
      if a = x then true else
        [false, true].all fun isOr =>
          let c := if isOr then a ||| x else a &&& x
          if isProper c && !W.contains c then
            [false, true].all fun da => [false, true].all fun dbit =>
              certReject target pairs db b u (c :: dropL2 da dbit a x W)
          else true

def certEntryOK (target : TT) (pairs : List (ℕ × ℕ)) (db : CertDB)
    (e : CertEntry) : Bool :=
  let W := e.2.2
  !W.contains target &&
    (certUnary target pairs db e.1 e.2.1 W &&
     certBinary target pairs db e.1 e.2.1 W)

def certGroupOK (target : TT) (pairs : List (ℕ × ℕ)) (db : CertDB)
    (g : CertGroup) : Bool :=
  (treeKeys g.tree).all fun key =>
    certEntryOK target pairs db (g.b, g.u, decodeState db g.n key)

lemma certEntries_of_groups (target : TT) (pairs : List (ℕ × ℕ)) (db : CertDB)
    (h : db.groups.all (certGroupOK target pairs db) = true) :
    (certEntries db).all (certEntryOK target pairs db) = true := by
  apply List.all_eq_true.mpr
  intro e he
  unfold certEntries at he
  obtain ⟨g, hg, he⟩ := List.mem_flatMap.mp he
  obtain ⟨key, hk, heq⟩ := List.mem_map.mp he
  rw [← heq]
  have hgroup := List.all_eq_true.mp h g hg
  exact List.all_eq_true.mp hgroup key hk

lemma covered_of_reach (target : TT) (pairs : List (ℕ × ℕ))
    (hpairs : ∀ pq ∈ pairs, pq.1 < 25 ∧ pq.2 < 25 ∧
      target.getLsbD pq.1 = true ∧ target.getLsbD pq.2 = false)
    {b u : ℕ} {S : Finset TT} (hR : Reach target b u S)
    (W : List TT) (hW : W.toFinset = S) :
    allCovered pairs (decide (0 < u)) W = true := by
  simp only [allCovered, List.all_eq_true, List.any_eq_true]
  intro pq hpq
  obtain ⟨hp25, hq25, hp, hq⟩ := hpairs pq hpq
  have hs := reach_sep hR pq.1 pq.2 hp25 hq25 hp hq
  by_cases hu : u = 0
  · subst u
    simp only [↓reduceIte] at hs
    obtain ⟨w, hw, hwp, hwq⟩ := hs
    refine ⟨w, by rwa [← List.mem_toFinset, hW], ?_⟩
    simp [covPair, hwp, hwq]
  · have hpos : 0 < u := Nat.pos_of_ne_zero hu
    simp only [hu, ↓reduceIte] at hs
    obtain ⟨w, hw, hne⟩ := hs
    refine ⟨w, by rwa [← List.mem_toFinset, hW], ?_⟩
    simp [covPair, hpos, hne]

lemma reject_has_of_reach (target : TT) (pairs : List (ℕ × ℕ)) (db : CertDB)
    (hpairs : ∀ pq ∈ pairs, pq.1 < 25 ∧ pq.2 < 25 ∧
      target.getLsbD pq.1 = true ∧ target.getLsbD pq.2 = false)
    {b u : ℕ} {S : Finset TT} (hR : Reach target b u S) (hpos : 0 < b + u)
    (W : List TT) (hnd : W.Nodup) (hW : W.toFinset = S)
    (hr : certReject target pairs db b u W = true) :
    certHas db b u W = true := by
  have hcard := reach_card_le hR
  have hlen : W.length ≤ b + 1 := by
    rw [← List.toFinset_card_of_nodup hnd, hW]
    exact hcard
  have hc := certCovered_reach target hR W hW
  have hcard' : ¬ W.length > b + 1 := by omega
  have hpos' : b + u ≠ 0 := by omega
  unfold certReject at hr
  cases ht : W.contains target with
  | true => simp [hcard', ht] at hr
  | false => simpa [hcard', ht, hpos', hc] using hr

lemma fresh_cons_drop (W : List TT) (hnd : W.Nodup) (c a : TT) (d : Bool)
    (hc : c ∉ W) : (c :: dropL d a W).Nodup := by
  rw [List.nodup_cons]
  refine ⟨?_, nodup_dropL d a W hnd⟩
  intro hm
  cases d
  · exact hc hm
  · exact hc (List.mem_of_mem_erase hm)

lemma fresh_cons_drop2 (W : List TT) (hnd : W.Nodup) (c a x : TT)
    (da dbit : Bool) (hc : c ∉ W) :
    (c :: dropL2 da dbit a x W).Nodup := by
  rw [List.nodup_cons]
  refine ⟨?_, nodup_dropL dbit x _ (nodup_dropL da a W hnd)⟩
  intro hm
  have h1 : c ∈ dropL da a W := by
    cases dbit
    · exact hm
    · exact List.mem_of_mem_erase hm
  cases da
  · exact hc h1
  · exact hc (List.mem_of_mem_erase h1)

set_option maxRecDepth 100000 in
set_option maxHeartbeats 0 in
lemma certReject_false (target : TT) (pairs : List (ℕ × ℕ)) (db : CertDB)
    (hpairs : ∀ pq ∈ pairs, pq.1 < 25 ∧ pq.2 < 25 ∧
      target.getLsbD pq.1 = true ∧ target.getLsbD pq.2 = false)
    (hcheck : (certEntries db).all (certEntryOK target pairs db) = true)
    {b u : ℕ} {S : Finset TT} (hR : Reach target b u S) :
    ∀ W : List TT, W.Nodup → W.toFinset = S →
      certReject target pairs db b u W = false := by
  induction hR with
  | done =>
    intro W hnd hW
    have hlen : W.length = 1 := by
      rw [← List.toFinset_card_of_nodup hnd, hW]; simp
    have hm : target ∈ W := by rw [← List.mem_toFinset, hW]; simp
    have hc : W.contains target = true := List.contains_iff_mem.mpr hm
    simp [certReject, hlen, hc]
  | @step_not b u S a da ha hpc hnc hnext ih =>
    intro W hnd hW
    cases hr : certReject target pairs db b (u + 1) W with
    | false => rfl
    | true =>
      exfalso
      have hR' := Reach.step_not da ha hpc hnc hnext
      have hh := reject_has_of_reach target pairs db hpairs hR' (by omega) W hnd hW hr
      obtain ⟨V, hV, hndV, hVs⟩ := certHas_sound db b (u + 1) W hh
      have hVfs : V.toFinset = S := hVs.trans hW
      have he := List.all_eq_true.mp hcheck (b, u + 1, V) hV
      have hu : certUnary target pairs db b (u + 1) V = true := by
        simp only [certEntryOK, Bool.and_eq_true] at he
        exact he.2.1
      rw [certUnary] at hu
      have h := List.all_eq_true.mp hu a (by rwa [← List.mem_toFinset, hVfs])
      have hn : ~~~a ∉ V := by rwa [← List.mem_toFinset, hVfs]
      have hf : V.contains (~~~a) = false :=
        Bool.eq_false_iff.mpr fun hm => hn (List.contains_iff_mem.mp hm)
      simp only [hpc, hf, Bool.not_false, Bool.and_self, ↓reduceIte] at h
      have hd := List.all_eq_true.mp h da (by cases da <;> simp)
      have hs' : (~~~a :: dropL da a V).toFinset = insert (~~~a) (drop1 da a S) := by
        rw [List.toFinset_cons, toFinset_dropL da a V hndV, hVfs]
      have hi := ih _ (fresh_cons_drop V hndV (~~~a) a da hn) hs'
      rw [hi] at hd
      contradiction
  | @step_bin b u S a x isOr da dbit ha hx hax hpc hnc hnext ih =>
    intro W hnd hW
    cases hr : certReject target pairs db (b + 1) u W with
    | false => rfl
    | true =>
      exfalso
      have hR' := Reach.step_bin isOr da dbit ha hx hax hpc hnc hnext
      have hh := reject_has_of_reach target pairs db hpairs hR' (by omega) W hnd hW hr
      obtain ⟨V, hV, hndV, hVs⟩ := certHas_sound db (b + 1) u W hh
      have hVfs : V.toFinset = S := hVs.trans hW
      have he := List.all_eq_true.mp hcheck (b + 1, u, V) hV
      have hb : certBinary target pairs db (b + 1) u V = true := by
        simp only [certEntryOK, Bool.and_eq_true] at he
        exact he.2.2
      rw [certBinary] at hb
      have h1 := List.all_eq_true.mp hb a (by rwa [← List.mem_toFinset, hVfs])
      have h2 := List.all_eq_true.mp h1 x (by rwa [← List.mem_toFinset, hVfs])
      simp only [hax, ↓reduceIte] at h2
      have h3 := List.all_eq_true.mp h2 isOr (by cases isOr <;> simp)
      let c := if isOr then a ||| x else a &&& x
      have hn : c ∉ V := by rw [← List.mem_toFinset, hVfs]; exact hnc
      have hf : V.contains c = false :=
        Bool.eq_false_iff.mpr fun hm => hn (List.contains_iff_mem.mp hm)
      change (if isProper c && !V.contains c then
        [false, true].all (fun da => [false, true].all (fun dbit =>
          certReject target pairs db b u (c :: dropL2 da dbit a x V))) else true) = true at h3
      have hp : isProper c = true := hpc
      simp only [hp, hf, Bool.not_false, Bool.and_self, ↓reduceIte] at h3
      have h4 := List.all_eq_true.mp h3 da (by cases da <;> simp)
      have h5 := List.all_eq_true.mp h4 dbit (by cases dbit <;> simp)
      have hs' : (c :: dropL2 da dbit a x V).toFinset = insert c (drop2 da dbit a x S) := by
        rw [List.toFinset_cons, dropL2, toFinset_dropL dbit x _ (nodup_dropL da a V hndV),
          toFinset_dropL da a V hndV, hVfs]
        rfl
      have hi := ih _ (fresh_cons_drop2 V hndV c a x da dbit hn) hs'
      rw [hi] at h5
      contradiction

def certRoots (target : TT) (pairs : List (ℕ × ℕ)) (db : CertDB) (K : ℕ) : Bool :=
  (List.range (K + 1)).all fun u => (List.range (K + 1 - u)).all fun b =>
    inTTs.sublists.all fun W => certReject target pairs db b u W

lemma lb_cert (mask K : ℕ) (pairs : List (ℕ × ℕ)) (db : CertDB)
    (hprop : isProper (BitVec.ofNat 25 mask) = true)
    (hpairs : ∀ pq ∈ pairs, pq.1 < 25 ∧ pq.2 < 25 ∧
      (BitVec.ofNat 25 mask).getLsbD pq.1 = true ∧
      (BitVec.ofNat 25 mask).getLsbD pq.2 = false)
    (hcheck : (certEntries db).all (certEntryOK (BitVec.ofNat 25 mask) pairs db) = true)
    (hroots : certRoots (BitVec.ofNat 25 mask) pairs db K = true) :
    ¬ ∃ C : Circuit, FanInTwo C ∧ C.size ≤ K ∧
      Represents (fun u v : Fin 5 => mask.testBit (5 * u.val + v.val)) C := by
  rintro ⟨C, hfit, hsz, hrep⟩
  have hmem := circuit_target_mem mask C hfit hrep hprop
  obtain ⟨b, u, S, hbu, hS, hR⟩ :=
    extract_aux (BitVec.ofNat 25 mask) C.gates hfit inTTs hmem hprop
  let W := inTTs.filter (fun w => decide (w ∈ S))
  have hWnd : W.Nodup := (show inTTs.Nodup by decide).filter _
  have hWfs : W.toFinset = S := by
    ext w
    simp only [W, List.mem_toFinset, List.mem_filter, decide_eq_true_eq]
    exact ⟨fun h => h.2, fun h => ⟨(hS w h).1, h⟩⟩
  have hsz' : C.gates.length ≤ K := hsz
  have hw : W ∈ inTTs.sublists := List.mem_sublists.mpr List.filter_sublist
  unfold certRoots at hroots
  have hu := List.all_eq_true.mp hroots u (List.mem_range.mpr (by omega))
  have hb := List.all_eq_true.mp hu b (List.mem_range.mpr (by omega))
  have hr := List.all_eq_true.mp hb W hw
  rw [certReject_false _ _ _ hpairs hcheck hR W hWnd hWfs] at hr
  contradiction
