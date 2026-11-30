import PEqualNP.Defs

-- Adapted from open-goat/pequalnp-proofs (Apache-2.0), LadderDual.lean.
namespace VicheDual
open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity

def wiresFrom (gs : List Gate) (w : List Bool) : List Bool :=
  gs.foldl (fun w g => w ++ [g.op.eval (g.inputs.map fun i => w.getD i false)]) w

lemma wires_length (gs : List Gate) (w : List Bool) :
    (wiresFrom gs w).length = w.length + gs.length := by
  induction gs generalizing w with
  | nil => simp [wiresFrom]
  | cons g gs ih =>
    change (wiresFrom gs (w ++ [_])).length = _
    rw [ih]; simp; omega

def ld_dualGate (W : ℕ) (g : Gate) : Gate :=
  match g.op with
  | GateOp.and =>
      if g.inputs.all (fun i => decide (i < W)) then ⟨GateOp.or, g.inputs⟩
      else ⟨GateOp.and, []⟩
  | GateOp.or => ⟨GateOp.and, g.inputs.filter (fun i => decide (i < W))⟩
  | GateOp.not =>
      match g.inputs with
      | [] => ⟨GateOp.or, []⟩
      | i :: _ => if i < W then ⟨GateOp.not, [i]⟩ else ⟨GateOp.or, []⟩
  | _ => g

/-- The dual of a gate list whose first gate sees the wires `0 .. W - 1`. -/
def ld_dualFrom : ℕ → List Gate → List Gate
  | _, [] => []
  | W, g :: gs => ld_dualGate W g :: ld_dualFrom (W + 1) gs

/-- The De Morgan dual of a gate list on `n` inputs. -/
def ld_dual (n : ℕ) (gs : List Gate) : List Gate := ld_dualFrom n gs

theorem ld_length_dualFrom : ∀ (gs : List Gate) (W : ℕ), (ld_dualFrom W gs).length = gs.length
  | [], _ => rfl
  | _ :: gs, W => by simp [ld_dualFrom, ld_length_dualFrom gs (W + 1)]

lemma ld_dualGate_ok (W : ℕ) (g : Gate)
    (hg : (g.op = GateOp.and ∨ g.op = GateOp.or ∨ g.op = GateOp.not) ∧ g.inputs.length ≤ 2) :
    ((ld_dualGate W g).op = GateOp.and ∨ (ld_dualGate W g).op = GateOp.or ∨
      (ld_dualGate W g).op = GateOp.not) ∧ (ld_dualGate W g).inputs.length ≤ 2 := by
  obtain ⟨op, ins⟩ := g
  obtain ⟨hop, hl⟩ := hg
  simp only at hop hl
  rcases hop with rfl | rfl | rfl
  · simp only [ld_dualGate]
    split_ifs <;> simp [hl]
  · exact ⟨by simp [ld_dualGate], le_trans (List.length_filter_le _ _) hl⟩
  · cases ins with
    | nil => simp [ld_dualGate]
    | cons i is => simp only [ld_dualGate]; split_ifs <;> simp

lemma ld_dualFrom_ok : ∀ (gs : List Gate) (W : ℕ),
    (∀ g ∈ gs, (g.op = GateOp.and ∨ g.op = GateOp.or ∨ g.op = GateOp.not) ∧ g.inputs.length ≤ 2) →
    ∀ g ∈ ld_dualFrom W gs, (g.op = GateOp.and ∨ g.op = GateOp.or ∨ g.op = GateOp.not) ∧ g.inputs.length ≤ 2
  | [], _, _ => by simp [ld_dualFrom]
  | g :: gs, W, h => by
    intro g' hg'
    simp only [ld_dualFrom, List.mem_cons] at hg'
    rcases hg' with rfl | hg'
    · exact ld_dualGate_ok W g (h g (by simp))
    · exact ld_dualFrom_ok gs (W + 1) (fun g'' hg'' => h g'' (by simp [hg''])) g' hg'

theorem ld_and_present (W : ℕ) (w v : List Bool)
    (hv : ∀ i < W, v.getD i false = !w.getD i false) :
    ∀ ins : List ℕ, ins.all (fun i => decide (i < W)) = true →
      (ins.map fun i => v.getD i false).any id = !(ins.map fun i => w.getD i false).all id
  | [], _ => rfl
  | i :: ins, h => by
    simp only [List.all_cons, Bool.and_eq_true, decide_eq_true_eq] at h
    have ih := ld_and_present W w v hv ins h.2
    simp only [List.map_cons, List.any_cons, List.all_cons, id] at ih ⊢
    rw [hv i h.1, ih]
    cases w.getD i false <;> simp

/-- AND with a missing read is constant false. -/
theorem ld_and_missing (W : ℕ) (w : List Bool) (hw : w.length = W) :
    ∀ ins : List ℕ, ins.all (fun i => decide (i < W)) = false →
      (ins.map fun i => w.getD i false).all id = false
  | [], h => by simp at h
  | i :: ins, h => by
    simp only [List.all_cons, Bool.and_eq_false_iff, decide_eq_false_iff_not, not_lt] at h
    simp only [List.map_cons, List.all_cons, id, Bool.and_eq_false_iff]
    rcases h with h | h
    · left; rw [List.getD_eq_default _ _ (by omega)]
    · right; exact ld_and_missing W w hw ins h

/-- OR dualised: an AND of the dual reads that are present. -/
theorem ld_or_dual (W : ℕ) (w v : List Bool) (hw : w.length = W)
    (hv : ∀ i < W, v.getD i false = !w.getD i false) :
    ∀ ins : List ℕ,
      ((ins.filter fun i => decide (i < W)).map fun i => v.getD i false).all id
        = !(ins.map fun i => w.getD i false).any id
  | [] => rfl
  | i :: ins => by
    have ih := ld_or_dual W w v hw hv ins
    by_cases hi : i < W
    · simp only [List.filter_cons, hi, decide_true, if_true, List.map_cons, List.all_cons,
        List.any_cons, id] at ih ⊢
      rw [hv i hi, ih]
      cases w.getD i false <;> simp
    · simp only [List.filter_cons, hi, decide_false, Bool.false_eq_true, if_false,
        List.map_cons, List.any_cons, id] at ih ⊢
      rw [ih, List.getD_eq_default _ _ (by omega)]
      simp

theorem ld_dualGate_eval (W : ℕ) (g : Gate) (hop : g.op = GateOp.and ∨ g.op = GateOp.or ∨ g.op = GateOp.not)
    (w v : List Bool) (hw : w.length = W)
    (hv : ∀ i < W, v.getD i false = !w.getD i false) :
    (ld_dualGate W g).op.eval ((ld_dualGate W g).inputs.map fun i => v.getD i false)
      = !(g.op.eval (g.inputs.map fun i => w.getD i false)) := by
  obtain ⟨op, ins⟩ := g
  simp only at hop
  rcases hop with rfl | rfl | rfl
  · simp only [ld_dualGate]
    by_cases ha : ins.all (fun i => decide (i < W)) = true
    · rw [if_pos ha]
      exact ld_and_present W w v hv ins ha
    · rw [if_neg ha]
      have ha' : ins.all (fun i => decide (i < W)) = false := by simpa using ha
      simp only [GateOp.eval]
      rw [ld_and_missing W w hw ins ha']
      rfl
  · simp only [ld_dualGate, GateOp.eval]
    exact ld_or_dual W w v hw hv ins

  · cases ins with
    | nil => rfl
    | cons i is =>
      by_cases hi : i < W
      · simp [ld_dualGate, hi, GateOp.eval]
        simpa only [List.getD_eq_getElem?_getD] using hv i hi
      · have hread : w.getD i false = false := List.getD_eq_default _ _ (by omega)
        simp [ld_dualGate, hi, GateOp.eval]
        simpa only [List.getD_eq_getElem?_getD] using hread

theorem ld_wires_dual : ∀ (gs : List Gate) (W : ℕ) (w v : List Bool),
    (∀ g ∈ gs, g.op = GateOp.and ∨ g.op = GateOp.or ∨ g.op = GateOp.not) →
    w.length = W → v.length = W → (∀ i < W, v.getD i false = !w.getD i false) →
    ∀ i < W + gs.length,
      (wiresFrom (ld_dualFrom W gs) v).getD i false = !(wiresFrom gs w).getD i false
  | [], W, w, v, _, _, _, hv => by
    intro i hi
    simpa [ld_dualFrom, wiresFrom] using hv i (by simpa using hi)
  | g :: gs, W, w, v, hop, hw, hvl, hv => by
    intro i hi
    have e1 : wiresFrom (ld_dualFrom W (g :: gs)) v
        = wiresFrom (ld_dualFrom (W + 1) gs)
            (v ++ [(ld_dualGate W g).op.eval
              ((ld_dualGate W g).inputs.map fun i => v.getD i false)]) := rfl
    have e2 : wiresFrom (g :: gs) w
        = wiresFrom gs (w ++ [g.op.eval (g.inputs.map fun i => w.getD i false)]) := rfl
    rw [e1, e2]
    refine ld_wires_dual gs (W + 1) _ _ (fun g' hg' => hop g' (by simp [hg']))
      (by simp [hw]) (by simp [hvl]) ?_ i (by simp at hi; omega)
    intro j hj
    rw [ld_dualGate_eval W g (hop g (by simp)) w v hw hv]
    by_cases hjW : j < W
    · rw [List.getD_append _ _ _ _ (by omega), List.getD_append _ _ _ _ (by omega)]
      exact hv j hjW
    · have hj' : j = W := by omega
      subst hj'
      rw [List.getD_append_right _ _ _ _ (by omega), List.getD_append_right _ _ _ _ (by omega)]
      simp [hw, hvl]

def dualFn {n : ℕ} (f : (Fin n → Bool) → Bool) (x : Fin n → Bool) : Bool :=
  !(f (fun i => !x i))

lemma dualFn_invol {n : ℕ} (f : (Fin n → Bool) → Bool) : dualFn (dualFn f) = f := by
  funext x
  simp [dualFn]

lemma transfer {n s : ℕ} {f : (Fin n → Bool) → Bool}
    (ht : ∃ x, f x = true) (h : HasCircuitSize n f s) :
    HasCircuitSize n (dualFn f) s := by
  obtain ⟨⟨gs,o⟩, hok, hsize, heval⟩ := h
  have ha : ∀ g ∈ gs, (g.op = GateOp.and ∨ g.op = GateOp.or ∨ g.op = GateOp.not) ∧ g.inputs.length ≤ 2 := by
    intro g hg
    simpa [FanInTwo] using hok g hg
  have ho : o < n + gs.length := by
    obtain ⟨x,hx⟩ := ht
    have e := heval x
    change (wiresFrom gs (List.ofFn x)).getD o false = f x at e
    by_contra hn
    rw [List.getD_eq_default _ _ (by rw [wires_length]; simp; omega), hx] at e
    contradiction
  refine ⟨⟨ld_dual n gs,o⟩, ?_, ?_, ?_⟩
  · intro g hg
    simpa using ld_dualFrom_ok gs n ha g hg
  · simpa [Circuit.size, ld_dual, ld_length_dualFrom] using hsize
  · intro x
    have e := heval (fun i => !x i)
    change (wiresFrom gs (List.ofFn fun i => !x i)).getD o false = f (fun i => !x i) at e
    change (wiresFrom (ld_dualFrom n gs) (List.ofFn x)).getD o false = _
    have hv : ∀ i < n, (List.ofFn x).getD i false =
        !(List.ofFn fun j => !x j).getD i false := by
      intro i hi
      simp [List.getD_eq_getElem?_getD, hi]
    rw [ld_wires_dual gs n (List.ofFn fun i => !x i) (List.ofFn x)
      (fun g hg => (ha g hg).1) (by simp) (by simp) hv o ho, e]
    rfl

lemma dual_iff {n s : ℕ} {f : (Fin n → Bool) → Bool}
    (ht : ∃ x, f x = true) (hf : ∃ x, f x = false) :
    HasCircuitSize n (dualFn f) s ↔ HasCircuitSize n f s := by
  constructor
  · intro h
    have ht' : ∃ x, dualFn f x = true := by
      obtain ⟨x,hx⟩ := hf
      exact ⟨fun i => !x i, by simp [dualFn, hx]⟩
    simpa only [dualFn_invol] using transfer ht' h
  · exact transfer ht

end VicheDual

#print axioms VicheDual.dual_iff
