open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity PEqualNP.Represents

abbrev TT := BitVec 25

def zeroTT : TT := 0#25
def oneTT : TT := BitVec.allOnes 25

def isProper (w : TT) : Bool := (w != zeroTT) && (w != oneTT)

def inTTs : List TT :=
  [31#25, 992#25, 31744#25, 1015808#25, 32505856#25, 1082401#25, 2164802#25, 4329604#25, 8659208#25, 17318416#25]

def gateTT (g : Gate) (ws : List TT) : TT :=
  match g.op, g.inputs with
  | .and, [] => oneTT
  | .and, [a] => ws.getD a zeroTT
  | .and, [a, b] => ws.getD a zeroTT &&& ws.getD b zeroTT
  | .or, [] => zeroTT
  | .or, [a] => ws.getD a zeroTT
  | .or, [a, b] => ws.getD a zeroTT ||| ws.getD b zeroTT
  | .not, [] => oneTT
  | .not, a :: _ => ~~~(ws.getD a zeroTT)
  | _, _ => zeroTT

def evalTT (gs : List Gate) (ws : List TT) : List TT :=
  gs.foldl (fun acc g => acc ++ [gateTT g acc]) ws

lemma inTTs_bit (u v : Fin 5) (i : ℕ) :
    (inTTs.getD i zeroTT).getLsbD (5 * u.val + v.val) = (oneEach u v).getD i false := by
  have hi : i < 10 ∨ 10 ≤ i := Nat.lt_or_ge i 10
  rcases hi with hi | hi
  · revert u v
    have : ∀ (k : Fin 10) (u v : Fin 5),
        (inTTs.getD k.val zeroTT).getLsbD (5 * u.val + v.val) = (oneEach u v).getD k.val false := by
      decide
    exact this ⟨i, hi⟩
  · have h1 : inTTs.getD i zeroTT = zeroTT := by
      simp [List.getD, List.getElem?_eq_none (show inTTs.length ≤ i by simp [inTTs]; omega)]
    have h2 : (oneEach u v).getD i false = false := by
      have hlen : (oneEach u v).length = 10 := by simp [oneEach]
      simp [List.getD, List.getElem?_eq_none (show (oneEach u v).length ≤ i by omega)]
    rw [h1, h2]
    simp [zeroTT]

lemma gateTT_bit (g : Gate) (hg : g.op ∈ ({GateOp.and, GateOp.or, GateOp.not} : Set GateOp) ∧ g.inputs.length ≤ 2)
    (ws : List TT) (bs : List Bool) (idx : ℕ) (hidx : idx < 25)
    (hmatch : ∀ i, (ws.getD i zeroTT).getLsbD idx = bs.getD i false) :
    (gateTT g ws).getLsbD idx = g.op.eval (g.inputs.map fun i => bs.getD i false) := by
  rcases hg with ⟨hop, hlen⟩
  simp only [Set.mem_insert_iff, Set.mem_singleton_iff] at hop
  rcases hop with h | h | h
  · match hin : g.inputs with
    | [] => simp only [gateTT, h, hin, oneTT, BitVec.getLsbD_allOnes, GateOp.eval, List.map_nil, List.all_nil, hidx, decide_true]
    | [a] => simp only [gateTT, h, hin, GateOp.eval, List.map_cons, List.map_nil, List.all_cons, List.all_nil, Bool.and_true, id_eq]; exact hmatch a
    | [a, b] => simp only [gateTT, h, hin, GateOp.eval, List.map_cons, List.map_nil, List.all_cons, List.all_nil, Bool.and_true, id_eq, BitVec.getLsbD_and, hmatch a, hmatch b]
    | _ :: _ :: _ :: _ => simp [hin] at hlen
  · match hin : g.inputs with
    | [] => simp [gateTT, h, hin, zeroTT, GateOp.eval]
    | [a] => simp only [gateTT, h, hin, GateOp.eval, List.map_cons, List.map_nil, List.any_cons, List.any_nil, Bool.or_false, id_eq]; exact hmatch a
    | [a, b] => simp only [gateTT, h, hin, GateOp.eval, List.map_cons, List.map_nil, List.any_cons, List.any_nil, Bool.or_false, id_eq, BitVec.getLsbD_or, hmatch a, hmatch b]
    | _ :: _ :: _ :: _ => simp [hin] at hlen
  · match hin : g.inputs with
    | [] => simp only [gateTT, h, hin, oneTT, BitVec.getLsbD_allOnes, GateOp.eval, List.map_nil, List.headD_nil, Bool.not_false, hidx, decide_true]
    | a :: _ => simp only [gateTT, h, hin, GateOp.eval, List.map_cons, List.headD_cons, BitVec.getLsbD_not, hidx, decide_true, Bool.true_and, hmatch a]

lemma evalTT_bit (gs : List Gate)
    (hgs : ∀ g ∈ gs, g.op ∈ ({GateOp.and, GateOp.or, GateOp.not} : Set GateOp) ∧ g.inputs.length ≤ 2)
    (ws : List TT) (bs : List Bool) (hlen : ws.length = bs.length) (idx : ℕ) (hidx : idx < 25)
    (hmatch : ∀ i, (ws.getD i zeroTT).getLsbD idx = bs.getD i false) :
    ∀ i, ((evalTT gs ws).getD i zeroTT).getLsbD idx =
      (gs.foldl (fun w g => w ++ [g.op.eval (g.inputs.map fun j => w.getD j false)]) bs).getD i false := by
  induction gs generalizing ws bs with
  | nil => exact hmatch
  | cons g rest ih =>
    simp only [evalTT, List.foldl_cons] at *
    apply ih (fun g' hg' => hgs g' (List.mem_cons_of_mem g hg'))
    · simp [hlen]
    · intro i
      have hg := hgs g (List.mem_cons_self ..)
      by_cases hi : i < ws.length
      · have hi' : i < bs.length := hlen ▸ hi
        simp only [List.getD, List.getElem?_append_left hi, List.getElem?_append_left hi']
        simpa [List.getD] using hmatch i
      · by_cases heq : i = ws.length
        · subst heq
          have h1 : (ws ++ [gateTT g ws]).getD ws.length zeroTT = gateTT g ws := by
            simp [List.getD]
          have h2 : (bs ++ [g.op.eval (g.inputs.map fun j => bs.getD j false)]).getD ws.length false =
              g.op.eval (g.inputs.map fun j => bs.getD j false) := by
            rw [hlen]; simp [List.getD]
          rw [h1, h2]
          exact gateTT_bit g hg ws bs idx hidx hmatch
        · have hgt : (ws ++ [gateTT g ws]).length ≤ i := by simp; omega
          have hgt' : (bs ++ [g.op.eval (g.inputs.map fun j => bs.getD j false)]).length ≤ i := by simp; omega
          have hl : (ws ++ [gateTT g ws]).getD i zeroTT = zeroTT := by
            rw [List.getD, List.getElem?_eq_none hgt]; rfl
          have hr : (bs ++ [g.op.eval (g.inputs.map fun j => bs.getD j false)]).getD i false = false := by
            rw [List.getD, List.getElem?_eq_none hgt']; rfl
          rw [hl, hr]; simp [zeroTT]

lemma circuit_target_mem (mask : ℕ) (C : Circuit) (hfit : FanInTwo C)
    (hrep : Represents (fun u v : Fin 5 => mask.testBit (5 * u.val + v.val)) C)
    (hprop : isProper (BitVec.ofNat 25 mask) = true) :
    BitVec.ofNat 25 mask ∈ evalTT C.gates inTTs := by
  have heq : (evalTT C.gates inTTs).getD C.output zeroTT = BitVec.ofNat 25 mask := by
    apply BitVec.eq_of_getLsbD_eq
    intro idx hidx
    let u : Fin 5 := ⟨idx / 5, by omega⟩
    let v : Fin 5 := ⟨idx % 5, by omega⟩
    have huv : 5 * u.val + v.val = idx := by dsimp [u, v]; omega
    rw [← huv]
    have hbit := evalTT_bit C.gates hfit inTTs (oneEach u v) (by simp [inTTs, oneEach])
      (5 * u.val + v.val) (by omega) (inTTs_bit u v) C.output
    rw [hbit]
    have hr := hrep u v
    simp only [Circuit.eval, Circuit.wires] at hr
    rw [hr, BitVec.getLsbD_ofNat]
    simp [show 5 * u.val + v.val < 25 by omega]
  by_cases hlt : C.output < (evalTT C.gates inTTs).length
  · rw [← heq]
    simp only [List.getD, List.getElem?_eq_getElem hlt, Option.getD_some]
    exact List.getElem_mem hlt
  · have hz : (evalTT C.gates inTTs).getD C.output zeroTT = zeroTT := by
      simp [List.getD, List.getElem?_eq_none (Nat.le_of_not_lt hlt)]
    rw [hz] at heq
    rw [← heq] at hprop
    simp [isProper, zeroTT] at hprop

def drop1 (d : Bool) (a : TT) (S : Finset TT) : Finset TT :=
  if d then S.erase a else S

def drop2 (da db : Bool) (a b : TT) (S : Finset TT) : Finset TT :=
  drop1 db b (drop1 da a S)

inductive Reach (target : TT) : ℕ → ℕ → Finset TT → Prop
  | done : Reach target 0 0 {target}
  | step_not {b u : ℕ} {S : Finset TT} {a : TT} (da : Bool) :
      a ∈ S → isProper (~~~a) = true → ~~~a ∉ S →
      Reach target b u (insert (~~~a) (drop1 da a S)) →
      Reach target b (u + 1) S
  | step_bin {b u : ℕ} {S : Finset TT} {a x : TT} (isOr da db : Bool) :
      a ∈ S → x ∈ S → a ≠ x →
      isProper (if isOr then a ||| x else a &&& x) = true →
      (if isOr then a ||| x else a &&& x) ∉ S →
      Reach target b u (insert (if isOr then a ||| x else a &&& x) (drop2 da db a x S)) →
      Reach target (b + 1) u S

lemma card_le_drop1_succ (d : Bool) (a : TT) (T : Finset TT) :
    T.card ≤ (drop1 d a T).card + 1 := by
  cases d
  · simp [drop1]
  · simp only [drop1, ↓reduceIte]
    by_cases ha : a ∈ T
    · rw [Finset.card_erase_of_mem ha]
      have : 1 ≤ T.card := Finset.card_pos.mpr ⟨a, ha⟩
      omega
    · rw [Finset.erase_eq_of_notMem ha]; omega

lemma reach_card_le {target : TT} {b u : ℕ} {S : Finset TT} (h : Reach target b u S) :
    S.card ≤ b + 1 := by
  induction h with
  | done => simp
  | @step_not b u S a da ha _ hna _ ih =>
    have h1 : (insert (~~~a) (drop1 da a S)).card = (drop1 da a S).card + 1 := by
      apply Finset.card_insert_of_notMem
      intro hm
      cases da
      · exact hna hm
      · exact hna (Finset.mem_erase.mp hm).2
    have h2 := card_le_drop1_succ da a S
    omega
  | @step_bin b u S a x isOr da db ha hx hax hpc hnc _ ih =>
    set c := if isOr then a ||| x else a &&& x
    have h1 : (insert c (drop2 da db a x S)).card = (drop2 da db a x S).card + 1 := by
      apply Finset.card_insert_of_notMem
      intro hm
      have : c ∈ S := by
        cases da <;> cases db <;> simp only [drop2, drop1, ↓reduceIte, Bool.false_eq_true, Finset.mem_erase] at hm
        · exact hm
        · exact hm.2
        · exact hm.2
        · exact hm.2.2
      exact hnc this
    have hd1 := card_le_drop1_succ da a S
    have hd2 := card_le_drop1_succ db x (drop1 da a S)
    dsimp only [drop2] at h1 ih
    omega

lemma extract_aux (target : TT) (gs : List Gate)
    (hgs : ∀ g ∈ gs, g.op ∈ ({GateOp.and, GateOp.or, GateOp.not} : Set GateOp) ∧ g.inputs.length ≤ 2)
    (ws : List TT) (ht : target ∈ evalTT gs ws) (htp : isProper target = true) :
    ∃ b u S, b + u ≤ gs.length ∧ (∀ w ∈ S, w ∈ ws ∧ isProper w = true) ∧ Reach target b u S := by
  induction gs generalizing ws with
  | nil =>
    refine ⟨0, 0, {target}, by simp, ?_, Reach.done⟩
    intro w hw
    simp only [Finset.mem_singleton] at hw
    subst hw
    exact ⟨ht, htp⟩
  | cons g rest ih =>
    simp only [evalTT, List.foldl_cons] at ht
    obtain ⟨b, u, S', hbu, hS', hR'⟩ :=
      ih (fun g' hg' => hgs g' (List.mem_cons_of_mem g hg')) (ws ++ [gateTT g ws]) ht
    set c := gateTT g ws
    by_cases hcS : c ∈ S'
    · by_cases hcws : c ∈ ws
      · refine ⟨b, u, S', by simp; omega, ?_, hR'⟩
        intro w hw
        obtain ⟨hm, hp⟩ := hS' w hw
        simp only [List.mem_append, List.mem_singleton] at hm
        exact ⟨hm.elim id (fun h => h ▸ hcws), hp⟩
      · have hcp : isProper c = true := (hS' c hcS).2
        have hsub : ∀ w ∈ S'.erase c, w ∈ ws ∧ isProper w = true := by
          intro w hw
          obtain ⟨hne, hmw⟩ := Finset.mem_erase.mp hw
          obtain ⟨hm, hp⟩ := hS' w hmw
          simp only [List.mem_append, List.mem_singleton] at hm
          exact ⟨hm.resolve_right hne, hp⟩
        have hg := hgs g (List.mem_cons_self ..)
        rcases hg with ⟨hop, hlen⟩
        simp only [Set.mem_insert_iff, Set.mem_singleton_iff] at hop
        have hnot_zero : c ≠ zeroTT := by
          simp only [isProper, Bool.and_eq_true, bne_iff_ne] at hcp; exact hcp.1
        have hnot_one : c ≠ oneTT := by
          simp only [isProper, Bool.and_eq_true, bne_iff_ne] at hcp; exact hcp.2
        have getD_mem_or_zero : ∀ i, ws.getD i zeroTT ∈ ws ∨ ws.getD i zeroTT = zeroTT := by
          intro i
          by_cases hlt : i < ws.length
          · left; simp only [List.getD, List.getElem?_eq_getElem hlt, Option.getD_some]; exact List.getElem_mem hlt
          · right; simp [List.getD, List.getElem?_eq_none (Nat.le_of_not_lt hlt)]
        have bin_case : ∀ (isOr : Bool) (i j : ℕ),
            c = (if isOr then ws.getD i zeroTT ||| ws.getD j zeroTT else ws.getD i zeroTT &&& ws.getD j zeroTT) →
            ∃ b' u' S, b' + u' ≤ (g :: rest).length ∧ (∀ w ∈ S, w ∈ ws ∧ isProper w = true) ∧ Reach target b' u' S := by
          intro isOr i j hceq
          set a := ws.getD i zeroTT
          set x := ws.getD j zeroTT
          have hap : isProper a = true := by
            by_contra hna
            simp only [isProper, Bool.and_eq_true, bne_iff_ne, not_and, not_not] at hna
            by_cases ha0 : a = zeroTT
            · cases isOr <;> simp only [Bool.false_eq_true, ↓reduceIte, ha0, zeroTT, BitVec.zero_and, BitVec.zero_or] at hceq
              · exact hnot_zero hceq
              · rcases getD_mem_or_zero j with hj | hj
                · exact hcws (hceq ▸ hj)
                · exact hnot_zero (hceq.trans hj)
            · have ha1 : a = oneTT := hna ha0
              cases isOr <;> simp only [Bool.false_eq_true, ↓reduceIte, ha1, oneTT, BitVec.allOnes_and, BitVec.allOnes_or] at hceq
              · rcases getD_mem_or_zero j with hj | hj
                · exact hcws (hceq ▸ hj)
                · exact hnot_zero (hceq.trans hj)
              · exact hnot_one hceq
          have hxp : isProper x = true := by
            by_contra hnx
            simp only [isProper, Bool.and_eq_true, bne_iff_ne, not_and, not_not] at hnx
            by_cases hx0 : x = zeroTT
            · cases isOr <;> simp only [Bool.false_eq_true, ↓reduceIte, hx0, zeroTT, BitVec.and_zero, BitVec.or_zero] at hceq
              · exact hnot_zero hceq
              · rcases getD_mem_or_zero i with hi | hi
                · exact hcws (hceq ▸ hi)
                · exact hnot_zero (hceq.trans hi)
            · have hx1 : x = oneTT := hnx hx0
              cases isOr <;> simp only [Bool.false_eq_true, ↓reduceIte, hx1, oneTT, BitVec.and_allOnes, BitVec.or_allOnes] at hceq
              · rcases getD_mem_or_zero i with hi | hi
                · exact hcws (hceq ▸ hi)
                · exact hnot_zero (hceq.trans hi)
              · exact hnot_one hceq
          have ha_ws : a ∈ ws := (getD_mem_or_zero i).resolve_right (by simp [isProper] at hap; exact hap.1)
          have hx_ws : x ∈ ws := (getD_mem_or_zero j).resolve_right (by simp [isProper] at hxp; exact hxp.1)
          have hax : a ≠ x := by
            intro heq
            cases isOr <;> simp [heq] at hceq <;> exact hcws (hceq ▸ hx_ws)
          let S := insert a (insert x (S'.erase c))
          have hc_not_S : c ∉ S := by
            intro hm
            simp only [S, Finset.mem_insert, Finset.mem_erase] at hm
            rcases hm with hca | hcx | ⟨hne, _⟩
            · exact hcws (hca ▸ ha_ws)
            · exact hcws (hcx ▸ hx_ws)
            · exact hne rfl
          let da : Bool := decide (a ∉ S'.erase c)
          let db : Bool := decide (x ∉ S'.erase c)
          have hS'_eq : insert c (drop2 da db a x S) = S' := by
            ext w
            simp only [Finset.mem_insert, drop2, drop1, S, da, db]
            by_cases hwc : w = c
            · subst hwc; simp [hcS]
            · simp only [hwc, false_or]
              by_cases ham : a ∈ S'.erase c <;> by_cases hxm : x ∈ S'.erase c <;>
                simp only [ham, hxm, not_true_eq_false, not_false_eq_true, decide_false, decide_true,
                  Bool.false_eq_true, ↓reduceIte, Finset.mem_erase, Finset.mem_insert]
              · constructor
                · rintro (rfl | rfl | ⟨_, hw⟩)
                  · exact (Finset.mem_erase.mp ham).2
                  · exact (Finset.mem_erase.mp hxm).2
                  · exact hw
                · intro hw; right; right; exact ⟨hwc, hw⟩
              · constructor
                · rintro ⟨hwx, (rfl | rfl | ⟨_, hw⟩)⟩
                  · exact (Finset.mem_erase.mp ham).2
                  · exact absurd rfl hwx
                  · exact hw
                · intro hw
                  refine ⟨fun hwx => hxm (Finset.mem_erase.mpr ⟨hwx ▸ hwc, hwx ▸ hw⟩), ?_⟩
                  right; right; exact ⟨hwc, hw⟩
              · constructor
                · rintro ⟨hwa, (rfl | rfl | ⟨_, hw⟩)⟩
                  · exact absurd rfl hwa
                  · exact (Finset.mem_erase.mp hxm).2
                  · exact hw
                · intro hw
                  refine ⟨fun hwa => ham (Finset.mem_erase.mpr ⟨hwa ▸ hwc, hwa ▸ hw⟩), ?_⟩
                  right; right; exact ⟨hwc, hw⟩
              · constructor
                · rintro ⟨hwx, hwa, (rfl | rfl | ⟨_, hw⟩)⟩
                  · exact absurd rfl hwa
                  · exact absurd rfl hwx
                  · exact hw
                · intro hw
                  refine ⟨fun hwx => hxm (Finset.mem_erase.mpr ⟨hwx ▸ hwc, hwx ▸ hw⟩),
                    fun hwa => ham (Finset.mem_erase.mpr ⟨hwa ▸ hwc, hwa ▸ hw⟩), ?_⟩
                  right; right; exact ⟨hwc, hw⟩
          refine ⟨b + 1, u, S, by simp; omega, ?_, ?_⟩
          · intro w hw
            simp only [S, Finset.mem_insert] at hw
            rcases hw with rfl | rfl | hm
            · exact ⟨ha_ws, hap⟩
            · exact ⟨hx_ws, hxp⟩
            · exact hsub w hm
          · apply Reach.step_bin (a := a) (x := x) isOr da db
            · simp [S]
            · simp [S]
            · exact hax
            · rw [← hceq]; exact hcp
            · rw [← hceq]; exact hc_not_S
            · rw [← hceq, hS'_eq]; exact hR'
        rcases hop with h | h | h
        · match hin : g.inputs with
          | [] => exfalso; exact hnot_one (by simp [c, gateTT, h, hin])
          | [i] =>
            exfalso
            have hci : c = ws.getD i zeroTT := by simp [c, gateTT, h, hin]
            rcases getD_mem_or_zero i with hi | hi
            · exact hcws (hci ▸ hi)
            · exact hnot_zero (hci.trans hi)
          | [i, j] => exact bin_case false i j (by simp [c, gateTT, h, hin])
          | _ :: _ :: _ :: _ => simp [hin] at hlen
        · match hin : g.inputs with
          | [] => exfalso; exact hnot_zero (by simp [c, gateTT, h, hin])
          | [i] =>
            exfalso
            have hci : c = ws.getD i zeroTT := by simp [c, gateTT, h, hin]
            rcases getD_mem_or_zero i with hi | hi
            · exact hcws (hci ▸ hi)
            · exact hnot_zero (hci.trans hi)
          | [i, j] => exact bin_case true i j (by simp [c, gateTT, h, hin])
          | _ :: _ :: _ :: _ => simp [hin] at hlen
        · match hin : g.inputs with
          | [] => exfalso; exact hnot_one (by simp [c, gateTT, h, hin])
          | i :: _ =>
            have hceq : c = ~~~(ws.getD i zeroTT) := by simp [c, gateTT, h, hin]
            set a := ws.getD i zeroTT
            have hap : isProper a = true := by
              by_contra hna
              simp only [isProper, Bool.and_eq_true, bne_iff_ne, not_and, not_not] at hna
              by_cases ha0 : a = zeroTT
              · exact hnot_one (by rw [hceq, ha0]; rfl)
              · exact hnot_zero (by rw [hceq, hna ha0]; rfl)
            have ha_ws : a ∈ ws := (getD_mem_or_zero i).resolve_right (by simp [isProper] at hap; exact hap.1)
            let S := insert a (S'.erase c)
            have hc_not_S : c ∉ S := by
              intro hm
              simp only [S, Finset.mem_insert, Finset.mem_erase] at hm
              rcases hm with hca | ⟨hne, _⟩
              · exact hcws (hca ▸ ha_ws)
              · exact hne rfl
            let da : Bool := decide (a ∉ S'.erase c)
            have hS'_eq : insert c (drop1 da a S) = S' := by
              ext w
              simp only [Finset.mem_insert, drop1, S, da]
              by_cases hwc : w = c
              · subst hwc; simp [hcS]
              · simp only [hwc, false_or]
                by_cases hwa : w = a
                · subst hwa
                  by_cases ham : a ∈ S'.erase c
                  · simp [ham, (Finset.mem_erase.mp ham).2]
                  · have : a ∉ S' := fun hm => ham (Finset.mem_erase.mpr ⟨hwc, hm⟩)
                    simp [ham, this]
                · by_cases ham : a ∈ S'.erase c <;> simp [ham, hwa, Finset.mem_erase, hwc]
            refine ⟨b, u + 1, S, by simp; omega, ?_, ?_⟩
            · intro w hw
              simp only [S, Finset.mem_insert] at hw
              rcases hw with rfl | hm
              · exact ⟨ha_ws, hap⟩
              · exact hsub w hm
            · apply Reach.step_not (a := a) da
              · simp [S]
              · rw [← hceq]; exact hcp
              · rw [← hceq]; exact hc_not_S
              · rw [← hceq, hS'_eq]; exact hR'
    · refine ⟨b, u, S', by simp; omega, ?_, hR'⟩
      intro w hw
      obtain ⟨hm, hp⟩ := hS' w hw
      simp only [List.mem_append, List.mem_singleton] at hm
      exact ⟨hm.resolve_right (fun h => hcS (h ▸ hw)), hp⟩

lemma reach_sep {target : TT} {b u : ℕ} {S : Finset TT} (h : Reach target b u S)
    (p q : ℕ) (hp16 : p < 25) (hq16 : q < 25)
    (hp : target.getLsbD p = true) (hq : target.getLsbD q = false) :
    if u = 0 then (∃ w ∈ S, w.getLsbD p = true ∧ w.getLsbD q = false)
    else (∃ w ∈ S, w.getLsbD p ≠ w.getLsbD q) := by
  induction h with
  | done =>
    simp only [↓reduceIte, Finset.mem_singleton]
    exact ⟨target, rfl, hp, hq⟩
  | @step_not b u S a da ha _ _ _ ih =>
    simp only [Nat.add_eq_zero_iff, one_ne_zero, and_false, ↓reduceIte]
    have hdiff : ∃ w ∈ insert (~~~a) (drop1 da a S), w.getLsbD p ≠ w.getLsbD q := by
      by_cases hu : u = 0
      · simp only [hu, ↓reduceIte] at ih
        obtain ⟨w, hw, hwp, hwq⟩ := ih
        exact ⟨w, hw, by rw [hwp, hwq]; decide⟩
      · simp only [hu, ↓reduceIte] at ih
        exact ih
    obtain ⟨w, hw, hne⟩ := hdiff
    simp only [Finset.mem_insert] at hw
    rcases hw with rfl | hw
    · refine ⟨a, ha, ?_⟩
      intro heq
      apply hne
      simp only [BitVec.getLsbD_not, hp16, hq16, decide_true, Bool.true_and, heq]
    · have : w ∈ S := by
        cases da <;> simp [drop1] at hw
        · exact hw
        · exact hw.2
      exact ⟨w, this, hne⟩
  | @step_bin b u S a x isOr da db ha hx _ _ _ _ ih =>
    by_cases hu : u = 0
    · simp only [hu, ↓reduceIte] at ih ⊢
      obtain ⟨w, hw, hwp, hwq⟩ := ih
      simp only [Finset.mem_insert] at hw
      rcases hw with rfl | hw
      · cases isOr
        · simp only [Bool.false_eq_true, ↓reduceIte, BitVec.getLsbD_and, Bool.and_eq_true,
            Bool.and_eq_false_iff] at hwp hwq
          rcases hwq with hqa | hqx
          · exact ⟨a, ha, hwp.1, hqa⟩
          · exact ⟨x, hx, hwp.2, hqx⟩
        · simp only [↓reduceIte, BitVec.getLsbD_or, Bool.or_eq_true, Bool.or_eq_false_iff] at hwp hwq
          rcases hwp with hpa | hpx
          · exact ⟨a, ha, hpa, hwq.1⟩
          · exact ⟨x, hx, hpx, hwq.2⟩
      · have : w ∈ S := by
          cases da <;> cases db <;> simp [drop2, drop1] at hw
          · exact hw
          · exact hw.2
          · exact hw.2
          · exact hw.2.2
        exact ⟨w, this, hwp, hwq⟩
    · simp only [hu, ↓reduceIte] at ih ⊢
      obtain ⟨w, hw, hne⟩ := ih
      simp only [Finset.mem_insert] at hw
      rcases hw with rfl | hw
      · by_cases hae : a.getLsbD p ≠ a.getLsbD q
        · exact ⟨a, ha, hae⟩
        · push Not at hae
          refine ⟨x, hx, ?_⟩
          intro hxe
          apply hne
          cases isOr <;> simp [BitVec.getLsbD_and, BitVec.getLsbD_or, hae, hxe]
      · have : w ∈ S := by
          cases da <;> cases db <;> simp [drop2, drop1] at hw
          · exact hw
          · exact hw.2
          · exact hw.2
          · exact hw.2.2
        exact ⟨w, this, hne⟩

def covPair (allowNot : Bool) (w : TT) (pq : ℕ × ℕ) : Bool :=
  if allowNot then (w.getLsbD pq.1 != w.getLsbD pq.2)
  else (w.getLsbD pq.1 && !w.getLsbD pq.2)

def allCovered (pairs : List (ℕ × ℕ)) (allowNot : Bool) (W : List TT) : Bool :=
  pairs.all (fun pq => W.any (fun w => covPair allowNot w pq))

def dropL (d : Bool) (a : TT) (W : List TT) : List TT :=
  if d then W.erase a else W

def dropL2 (da db : Bool) (a x : TT) (W : List TT) : List TT :=
  dropL db x (dropL da a W)
lemma toFinset_dropL (d : Bool) (a : TT) (W : List TT) (hnd : W.Nodup) :
    (dropL d a W).toFinset = drop1 d a W.toFinset := by
  cases d
  · rfl
  · ext z
    simp only [dropL, drop1, ↓reduceIte, List.mem_toFinset, Finset.mem_erase,
      hnd.mem_erase_iff]

lemma nodup_dropL (d : Bool) (a : TT) (W : List TT) (hnd : W.Nodup) :
    (dropL d a W).Nodup := by
  cases d
  · exact hnd
  · exact hnd.erase a
