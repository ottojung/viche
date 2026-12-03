import PEqualNP.Defs

/- Research draft, not compiled or claimed as a kernel receipt.
   The general argument preserves conflict under replacing every old
   clause by a subset in the new database. -/
namespace Viche.RUPStrengthen

open PEqualNP.ProofComplexity PEqualNP.Search

variable {V : Type} [DecidableEq V]

def Conflict (Γ : Set (Clause V)) (A : Set (Literal V)) : Prop :=
  ∃ D ∈ Γ, ∀ l ∈ D, UPForces Γ A (negLit l)

def Covers (Γ Γ' : Set (Clause V)) : Prop :=
  ∀ D ∈ Γ, ∃ E ∈ Γ', E ⊆ D

theorem forces_of_cover {Γ Γ' : Set (Clause V)} {A : Set (Literal V)}
    (hc : Covers Γ Γ') (hn : ¬ Conflict Γ' A)
    {l : Literal V} (hl : UPForces Γ A l) : UPForces Γ' A l := by
  classical
  induction hl with
  | hyp h => exact UPForces.hyp h
  | @unit D l hD hmem hprev ih =>
    obtain ⟨E, hE, hsub⟩ := hc D hD
    by_cases he : l ∈ E
    · exact UPForces.unit hE he (fun q hq hne => ih q (hsub hq) hne)
    · exfalso
      apply hn
      refine ⟨E, hE, ?_⟩
      intro q hq
      exact ih q (hsub hq) (by intro h; exact he (h ▸ hq))

theorem conflict_of_cover {Γ Γ' : Set (Clause V)} {A : Set (Literal V)}
    (hc : Covers Γ Γ') (h : Conflict Γ A) : Conflict Γ' A := by
  classical
  by_contra hn
  obtain ⟨D, hD, hf⟩ := h
  obtain ⟨E, hE, hsub⟩ := hc D hD
  exact hn ⟨E, hE, fun l hl => forces_of_cover hc hn (hf l (hsub hl))⟩

theorem rup_of_cover {Γ Γ' : Set (Clause V)} {C : Clause V}
    (hc : Covers Γ Γ') (h : IsRUP Γ C) : IsRUP Γ' C :=
  conflict_of_cover hc h

theorem cover_replace {Γ : Set (Clause V)} {C C' : Clause V}
    (h : C' ⊆ C) : Covers (Γ ∪ {C}) (Γ ∪ {C'}) := by
  intro D hD
  rcases hD with hD | hD
  · exact ⟨D, Or.inl hD, Finset.Subset.refl D⟩
  · have hd : D = C := hD
    subst D
    exact ⟨C', Or.inr rfl, h⟩

theorem rup_replace {Γ : Set (Clause V)} {C C' D : Clause V}
    (h : C' ⊆ C) (hr : IsRUP (Γ ∪ {C}) D) :
    IsRUP (Γ ∪ {C'}) D :=
  rup_of_cover (cover_replace h) hr

end Viche.RUPStrengthen
