def bt (k : Nat) (v : Bool) : ZMod k := if v then 1 else 0

lemma mem_self {n k : Nat} (R : Finset (Fin n → Bool)) (x : Fin n → Bool) (hx : x ∈ R) :
    ∃ c : (Fin n → Bool) → ZMod k,
      (∑ p ∈ R, c p) = 1 ∧ ∀ i, (∑ p ∈ R, c p * bt k (p i)) = bt k (x i) := by
  refine ⟨fun q => if q = x then 1 else 0, ?_, ?_⟩
  · rw [Finset.sum_ite_eq' R x (fun _ => (1 : ZMod k))]
    simp [hx]
  · intro i
    simp only [ite_mul, one_mul, zero_mul]
    rw [Finset.sum_ite_eq' R x (fun q => bt k (q i))]
    simp [hx]

lemma sum_char {n k : Nat} (R : Finset (Fin n → Bool)) (x : Fin n → Bool)
    (c : (Fin n → Bool) → ZMod k) (h1 : (∑ p ∈ R, c p) = 1)
    (hi : ∀ i, (∑ p ∈ R, c p * bt k (p i)) = bt k (x i))
    (w : Fin n → ZMod k) (t : ZMod k) (hw : ∀ p ∈ R, (∑ i, w i * bt k (p i)) = t) :
    (∑ i, w i * bt k (x i)) = t := by
  have e : (∑ i, w i * bt k (x i)) = ∑ p ∈ R, c p * ∑ i, w i * bt k (p i) := by
    calc (∑ i, w i * bt k (x i)) = ∑ i, w i * ∑ p ∈ R, c p * bt k (p i) := by
          refine Finset.sum_congr rfl (fun i _ => ?_); rw [hi i]
      _ = ∑ i, ∑ p ∈ R, c p * (w i * bt k (p i)) := by
          refine Finset.sum_congr rfl (fun i _ => ?_); rw [Finset.mul_sum]
          refine Finset.sum_congr rfl (fun p _ => ?_); ring
      _ = ∑ p ∈ R, ∑ i, c p * (w i * bt k (p i)) := Finset.sum_comm
      _ = ∑ p ∈ R, c p * ∑ i, w i * bt k (p i) := by
          refine Finset.sum_congr rfl (fun p _ => ?_); rw [Finset.mul_sum]
  rw [e, Finset.sum_congr rfl (fun p hp => by rw [hw p hp]), ← Finset.sum_mul, h1, one_mul]

open Classical in
lemma not_eq {n k : Nat} (R : Finset (Fin n → Bool)) (x : Fin n → Bool) (hxR : x ∉ R)
    (c : (Fin n → Bool) → ZMod k) (h1 : (∑ p ∈ R, c p) = 1)
    (hi : ∀ i, (∑ p ∈ R, c p * bt k (p i)) = bt k (x i)) :
    @Finset.filter (Fin n → Bool)
      (fun x => ∃ c : (Fin n → Bool) → ZMod k,
        (∑ p ∈ R, c p) = 1 ∧ ∀ i, (∑ p ∈ R, c p * bt k (p i)) = bt k (x i))
      (fun x => Classical.propDecidable _) Finset.univ ≠ R := by
  intro h
  apply hxR
  rw [← h, Finset.mem_filter]
  exact ⟨Finset.mem_univ _, c, h1, hi⟩

open Classical in
lemma eq_of_forms {n k r : Nat} (R : Finset (Fin n → Bool))
    (W : Fin r → Fin n → ZMod k) (T : Fin r → ZMod k)
    (hR : ∀ (j : Fin r) (p : Fin n → Bool), p ∈ R → (∑ i, W j i * bt k (p i)) = T j)
    (hX : ∀ x : Fin n → Bool, (∀ j : Fin r, (∑ i, W j i * bt k (x i)) = T j) → x ∈ R) :
    @Finset.filter (Fin n → Bool)
      (fun x => ∃ c : (Fin n → Bool) → ZMod k,
        (∑ p ∈ R, c p) = 1 ∧ ∀ i, (∑ p ∈ R, c p * bt k (p i)) = bt k (x i))
      (fun x => Classical.propDecidable _) Finset.univ = R := by
  apply Finset.ext
  intro x
  rw [Finset.mem_filter]
  constructor
  · rintro ⟨_, c, h1, hi⟩
    apply hX
    intro j
    exact sum_char R x c h1 hi (W j) (T j) (hR j)
  · intro hx
    exact ⟨Finset.mem_univ _, mem_self R x hx⟩

abbrev Pt (n : ℕ) := Fin n → Bool

def bitval (k : ℕ) (v : Bool) : ZMod k := if v then 1 else 0

noncomputable def Hull (k : ℕ) {n : ℕ} (R : Finset (Pt n)) : Finset (Pt n) :=
  @Finset.filter (Pt n) (fun x => ∃ c : Pt n → ZMod k,
    (∑ p ∈ R, c p) = 1 ∧ ∀ i, (∑ p ∈ R, c p * bitval k (p i)) = bitval k (x i))
    (fun p => Classical.propDecidable _) Finset.univ

lemma outside (k : ℕ) {n : ℕ} (R : Finset (Pt n)) (a b d x : Pt n)
    (ha : a ∈ R) (hb : b ∈ R) (hd : d ∈ R) (hx : x ∉ R)
    (aff : ∀ i, bitval k (a i) + bitval k (b i) - bitval k (d i) = bitval k (x i)) :
    Hull k R ≠ R := by
  classical
  intro eq
  apply hx
  rw [← eq]
  apply Finset.mem_filter.mpr
  refine ⟨Finset.mem_univ _,?_⟩
  let w (t p : Pt n) : ZMod k := if p = t then 1 else 0
  have sumw (t : Pt n) (ht : t ∈ R) : (∑ p ∈ R, w t p) = 1 := by
    simp [w, ht]
  have moment (t : Pt n) (ht : t ∈ R) (i : Fin n) :
      (∑ p ∈ R, w t p * bitval k (p i)) = bitval k (t i) := by
    simp [w, ite_mul, ht]
  refine ⟨fun p => w a p + w b p - w d p, ?_, ?_⟩
  · rw [Finset.sum_sub_distrib, Finset.sum_add_distrib, sumw a ha, sumw b hb, sumw d hd]
    ring
  · intro i
    simp only [sub_mul, add_mul, Finset.sum_sub_distrib, Finset.sum_add_distrib, moment a ha i, moment b hb i, moment d hd i]
    exact aff i
