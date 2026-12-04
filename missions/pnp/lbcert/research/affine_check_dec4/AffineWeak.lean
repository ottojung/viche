import PEqualNP.Defs.ProofComplexityLin
import Mathlib.Data.Finset.SymmDiff
import Mathlib.Tactic.Tauto
import Mathlib.Data.Finset.Card

namespace Viche.AffineWeak
open PEqualNP.ProofComplexity
open scoped symmDiff

def parity {V : Type} (a : V → Bool) (s : Finset V) : Bool :=
  decide (Odd (s.filter (fun v => a v = true)).card)

theorem filter_symmDiff {V : Type} [DecidableEq V] (a : V → Bool)
    (s t : Finset V) :
    (s ∆ t).filter (fun v => a v = true) =
      s.filter (fun v => a v = true) ∆ t.filter (fun v => a v = true) := by
  ext v
  simp only [Finset.mem_filter, Finset.mem_symmDiff]
  tauto

theorem card_symmDiff_parity {V : Type} [DecidableEq V] (s t : Finset V) :
    Odd (s ∆ t).card ↔ (Odd s.card ↔ ¬ Odd t.card) := by
  have hd : Disjoint (s \ t) (t \ s) := by
    rw [Finset.disjoint_left]
    intro x hx hy
    exact (Finset.mem_sdiff.mp hx).2 (Finset.mem_sdiff.mp hy).1
  have h₁ := Finset.card_sdiff_add_card_inter s t
  have h₂ := Finset.card_sdiff_add_card_inter t s
  rw [Finset.inter_comm t s] at h₂
  rw [Finset.symmDiff_def, Finset.card_union_of_disjoint hd]
  simp only [Nat.odd_iff] at *
  omega

theorem parity_symmDiff {V : Type} [DecidableEq V] (a : V → Bool)
    (s t : Finset V) :
    parity a (s ∆ t) = (parity a s ^^ parity a t) := by
  unfold parity
  simp only [filter_symmDiff, card_symmDiff_parity]
  by_cases hs : Odd (s.filter (fun v => a v = true)).card <;>
    by_cases ht : Odd (t.filter (fun v => a v = true)).card <;>
    simp [hs, ht]

def combine {V : Type} [DecidableEq V] (p q : LinEq V) : LinEq V :=
  (p.1 ∆ q.1, !(p.2 ^^ q.2))

def neutral {V : Type} : LinEq V := (∅, true)

def combineList {V : Type} [DecidableEq V] : List (LinEq V) → LinEq V
  | [] => neutral
  | p :: ps => combine p (combineList ps)

theorem false_eq {V : Type} (a : V → Bool) (q : LinEq V) :
    ¬ LinEqSat a q ↔ parity a q.1 = !q.2 := by
  rcases q with ⟨s,b⟩
  cases b <;> simp [LinEqSat, parity]

theorem combine_false {V : Type} [DecidableEq V] (a : V → Bool)
    (p q : LinEq V) (hp : ¬ LinEqSat a p) (hq : ¬ LinEqSat a q) :
    ¬ LinEqSat a (combine p q) := by
  rw [false_eq] at hp hq ⊢
  simp only [combine, parity_symmDiff, hp, hq]
  cases p.2 <;> cases q.2 <;> decide

theorem combineList_false {V : Type} [DecidableEq V] (a : V → Bool)
    (L : List (LinEq V)) (h : ∀ q ∈ L, ¬ LinEqSat a q) :
    ¬ LinEqSat a (combineList L) := by
  induction L with
  | nil => simp [combineList, neutral, LinEqSat]
  | cons p ps ih =>
    exact combine_false a p (combineList ps) (h p (List.mem_cons_self ..))
      (ih (fun q hq => h q (List.mem_cons_of_mem p hq)))

theorem weak_of_combinations {V : Type} [DecidableEq V]
    (C D : LinClause V)
    (h : ∀ q ∈ C, ∃ L : List (LinEq V),
      (∀ r ∈ L, r ∈ D) ∧ combineList L = q) :
    ∀ a : V → Bool, LinClauseSat a C → LinClauseSat a D := by
  intro a hc
  by_contra hd
  obtain ⟨q,hq,hqs⟩ := hc
  obtain ⟨L,hL,heq⟩ := h q hq
  have hf : ∀ r ∈ L, ¬ LinEqSat a r := by
    intro r hr hrs
    exact hd ⟨r,hL r hr,hrs⟩
  exact combineList_false a L hf (heq ▸ hqs)

theorem taut_of_combination {V : Type} [DecidableEq V]
    (D : LinClause V) (L : List (LinEq V))
    (hL : ∀ r ∈ L, r ∈ D) (heq : combineList L = (∅, false)) :
    ∀ a : V → Bool, LinClauseSat a D := by
  intro a
  by_contra hd
  have hf : ∀ r ∈ L, ¬ LinEqSat a r := by
    intro r hr hrs
    exact hd ⟨r,hL r hr,hrs⟩
  have hh := combineList_false a L hf
  rw [heq] at hh
  simp [LinEqSat] at hh

/-- Check a list of explicit XOR combinations of falsifying equations. -/
def checkWeak {V : Type} [DecidableEq V] (C D : LinClause V)
    (rows : List (List (LinEq V))) : Bool :=
  rows.all (fun L => L.all (fun r => decide (r ∈ D))) &&
    (decide (C ⊆ (rows.map combineList).toFinset) ||
      rows.any (fun L => decide (combineList L = (∅, false))))

theorem checkWeak_sound {V : Type} [DecidableEq V] (C D : LinClause V)
    (rows : List (List (LinEq V))) (h : checkWeak C D rows = true) :
    ∀ a : V → Bool, LinClauseSat a C → LinClauseSat a D := by
  simp only [checkWeak, Bool.and_eq_true, Bool.or_eq_true, List.all_eq_true,
    List.any_eq_true, decide_eq_true_eq] at h
  obtain ⟨hm, hc | ht⟩ := h
  · apply weak_of_combinations C D
    intro q hq
    obtain ⟨L,hL,heq⟩ := List.mem_map.mp (List.mem_toFinset.mp (hc hq))
    exact ⟨L,hm L hL,heq⟩
  · obtain ⟨L,hL,heq⟩ := ht
    intro a _
    exact taut_of_combination D L (hm L hL) heq a

end Viche.AffineWeak
