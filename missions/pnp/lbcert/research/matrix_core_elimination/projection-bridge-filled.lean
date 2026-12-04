-- Unelaborated research prototype. Every lemma must pass the managed
-- checker before a generated exact-value source can be used.
def project (m w : TT) : TT :=
  (w &&& m) ||| (if w.getLsbD projectionAnchor then ~~~m else zeroTT)

lemma project_bit (m w : TT) (i : ℕ) (hi : i < 36) :
    (project m w).getLsbD i =
      (if m.getLsbD i then w.getLsbD i else w.getLsbD projectionAnchor) := by
  cases h : m.getLsbD i <;> cases ha : w.getLsbD projectionAnchor <;>
    cases hw : w.getLsbD i <;>
    simp [project, BitVec.getLsbD_or, BitVec.getLsbD_and, BitVec.getLsbD_not,
      zeroTT, hi, h, ha, hw]

def projectProper (m w : TT) : Bool :=
  (project m w != zeroTT) && (project m w != oneTT)

def projectSet (m : TT) (S : Finset TT) : Finset TT :=
  (S.filter fun w => projectProper m w = true).image (project m)

def constantCount (m : TT) (S : Finset TT) : ℕ :=
  (S.filter fun w => projectProper m w = false).card

lemma project_bin (m a x : TT) (isOr : Bool) :
    project m (if isOr then a ||| x else a &&& x) =
      (if isOr then project m a ||| project m x else project m a &&& project m x) := by
  cases isOr <;> apply BitVec.eq_of_getLsbD_eq <;> intro i hi <;>
    simp only [Bool.false_eq_true, ↓reduceIte, project_bit _ _ i hi,
      BitVec.getLsbD_and, BitVec.getLsbD_or] <;> cases m.getLsbD i <;> rfl

lemma project_constant (m a : TT) (h : projectProper m a = false) :
    project m a = zeroTT ∨ project m a = oneTT := by
  by_cases hz : project m a = zeroTT
  · exact Or.inl hz
  · right
    by_contra hm
    simp [projectProper, hz, hm] at h

lemma project_global_proper (m a : TT) (_hm : m ≠ oneTT)
    (h : projectProper m a = true) : isProper (project m a) = true := by
  exact h

lemma project_const_left (m a x : TT) (isOr : Bool)
    (ha : projectProper m a = false) :
    let c := if isOr then a ||| x else a &&& x
    project m c = zeroTT ∨ project m c = oneTT ∨ project m c = project m x := by
  dsimp
  rw [project_bin]
  rcases project_constant m a ha with hz | hm
  · rw [hz]
    cases isOr
    · left
      apply BitVec.eq_of_getLsbD_eq
      intro i hi
      simp [zeroTT, BitVec.getLsbD_and]
    · right; right
      apply BitVec.eq_of_getLsbD_eq
      intro i hi
      simp [zeroTT, BitVec.getLsbD_or]
  · rw [hm]
    cases isOr
    · right; right
      apply BitVec.eq_of_getLsbD_eq
      intro i hi
      simp [oneTT, BitVec.getLsbD_and, BitVec.getLsbD_allOnes, hi]
    · right; left
      apply BitVec.eq_of_getLsbD_eq
      intro i hi
      simp [oneTT, BitVec.getLsbD_or, BitVec.getLsbD_allOnes, hi]

lemma project_comm (a x : TT) (isOr : Bool) :
    (if isOr then a ||| x else a &&& x) = (if isOr then x ||| a else x &&& a) := by
  cases isOr <;> apply BitVec.eq_of_getLsbD_eq <;> intro i hi <;>
    simp only [Bool.false_eq_true, ↓reduceIte, BitVec.getLsbD_and, BitVec.getLsbD_or] <;>
    cases a.getLsbD i <;> cases x.getLsbD i <;> rfl

lemma project_mem (m : TT) (S : Finset TT) (a : TT) (ha : a ∈ S)
    (hp : projectProper m a = true) : project m a ∈ projectSet m S := by
  exact Finset.mem_image.mpr ⟨a, Finset.mem_filter.mpr ⟨ha, hp⟩, rfl⟩

lemma project_member_nonconstant (m : TT) (S : Finset TT) (v : TT)
    (h : v ∈ projectSet m S) : v ≠ zeroTT ∧ v ≠ oneTT := by
  obtain ⟨a, ha, rfl⟩ := Finset.mem_image.mp h
  have hp := (Finset.mem_filter.mp ha).2
  simpa [projectProper, Bool.and_eq_true, bne_iff_ne] using hp

lemma project_fresh_operands (m : TT) (S : Finset TT) (a x : TT)
    (isOr : Bool) (ha : a ∈ S) (hx : x ∈ S)
    (hpc : projectProper m (if isOr then a ||| x else a &&& x) = true)
    (hnew : project m (if isOr then a ||| x else a &&& x) ∉ projectSet m S) :
    projectProper m a = true ∧ projectProper m x = true ∧ project m a ≠ project m x := by
  let c := if isOr then a ||| x else a &&& x
  have hp : project m c ≠ zeroTT ∧ project m c ≠ oneTT := by
    simpa [projectProper, Bool.and_eq_true, bne_iff_ne, c] using hpc
  have hpa : projectProper m a = true := by
    cases he : projectProper m a
    · exfalso
      rcases project_const_left m a x isOr he with h | h | h
      · exact hp.1 h
      · exact hp.2 h
      · have hh : projectProper m x = true := by
          simp [projectProper, ← h, hp.1, hp.2]
        exact hnew (h.symm ▸ project_mem m S x hx hh)
    · rfl
  have hpx : projectProper m x = true := by
    cases he : projectProper m x
    · exfalso
      have h := project_const_left m x a isOr he
      rw [← project_comm a x isOr] at h
      rcases h with h | h | h
      · exact hp.1 h
      · exact hp.2 h
      · exact hnew (h.symm ▸ project_mem m S a ha hpa)
    · rfl
  refine ⟨hpa, hpx, ?_⟩
  intro heq
  have hc : project m c = project m a := by
    unfold c
    rw [project_bin, ← heq]
    cases isOr <;> apply BitVec.eq_of_getLsbD_eq <;> intro i hi <;>
      simp only [Bool.false_eq_true, ↓reduceIte, BitVec.getLsbD_and, BitVec.getLsbD_or] <;>
      cases (project m a).getLsbD i <;> rfl
  exact hnew (hc.symm ▸ project_mem m S a ha hpa)

lemma drop1_subset (d : Bool) (a : TT) (S : Finset TT) : drop1 d a S ⊆ S := by
  cases d
  · exact Finset.Subset.refl _
  · exact Finset.erase_subset _ _

lemma drop2_subset (da db : Bool) (a x : TT) (S : Finset TT) : drop2 da db a x S ⊆ S :=
  (drop1_subset db x _).trans (drop1_subset da a S)

lemma count_drop1 (m : TT) (d : Bool) (a : TT) (S : Finset TT) :
    constantCount m S ≤ constantCount m (drop1 d a S) +
      (if projectProper m a then 0 else 1) := by
  cases d
  · simp [drop1]
  · cases hp : projectProper m a
    · have hs : (S.filter fun w => projectProper m w = false) ⊆
          insert a ((S.erase a).filter fun w => projectProper m w = false) := by
        intro w hw
        obtain ⟨hwS, hwc⟩ := Finset.mem_filter.mp hw
        by_cases he : w = a
        · simp [he]
        · exact Finset.mem_insert_of_mem (Finset.mem_filter.mpr ⟨Finset.mem_erase.mpr ⟨he, hwS⟩, hwc⟩)
      have h := (Finset.card_le_card hs).trans (Finset.card_insert_le _ _)
      simpa [constantCount, drop1, hp] using h
    · have hs : (S.filter fun w => projectProper m w = false) ⊆
          (S.erase a).filter fun w => projectProper m w = false := by
        intro w hw
        obtain ⟨hwS, hwc⟩ := Finset.mem_filter.mp hw
        have hne : w ≠ a := by intro he; subst w; simp [hp] at hwc
        exact Finset.mem_filter.mpr ⟨Finset.mem_erase.mpr ⟨hne, hwS⟩, hwc⟩
      simpa [constantCount, drop1, hp] using Finset.card_le_card hs

lemma count_insert (m c : TT) (S : Finset TT) (hc : c ∉ S) :
    constantCount m (insert c S) = constantCount m S +
      (if projectProper m c then 0 else 1) := by
  cases hp : projectProper m c
  · have he : ((insert c S).filter fun w => projectProper m w = false) =
          insert c (S.filter fun w => projectProper m w = false) := by
        ext w
        by_cases hw : w = c
        · subst w; simp [hp]
        · simp [hw]
    have hn : c ∉ S.filter (fun w => projectProper m w = false) := by
      intro h; exact hc (Finset.mem_filter.mp h).1
    simp [constantCount, he, Finset.card_insert_of_notMem hn, hp]
  · have he : ((insert c S).filter fun w => projectProper m w = false) =
          S.filter (fun w => projectProper m w = false) := by
        ext w
        by_cases hw : w = c
        · subst w; simp [hp]
        · simp [hw]
    simp [constantCount, he, hp]

lemma count_step (m : TT) (S : Finset TT) (a x : TT)
    (isOr da db : Bool) (hc : (if isOr then a ||| x else a &&& x) ∉ S) :
    let c := if isOr then a ||| x else a &&& x
    let S' := insert c (drop2 da db a x S)
    constantCount m S ≤ constantCount m S' + 1 := by
  dsimp
  have h1 := count_drop1 m da a S
  have h2 := count_drop1 m db x (drop1 da a S)
  have hn : (if isOr then a ||| x else a &&& x) ∉ drop2 da db a x S :=
    fun h => hc (drop2_subset da db a x S h)
  have h3 := count_insert m _ _ hn
  unfold drop2 at h3 ⊢
  cases ha : projectProper m a <;> cases hx : projectProper m x
  · have hb := project_const_left m a x isOr ha
    have hp : projectProper m (if isOr then a ||| x else a &&& x) = false := by
      rcases hb with hz | hm | he
      · simp [projectProper, hz]
      · simp [projectProper, hm]
      · simpa [projectProper, he] using hx
    simp [ha, hx, hp] at h1 h2 h3
    omega
  · simp [ha, hx] at h1 h2; split at h3 <;> omega
  · simp [ha, hx] at h1 h2; split at h3 <;> omega
  · simp [ha, hx] at h1 h2; split at h3 <;> omega

lemma count_step_fresh (m : TT) (S : Finset TT) (a x : TT)
    (isOr da db : Bool) (ha : projectProper m a = true)
    (hx : projectProper m x = true) (hc : (if isOr then a ||| x else a &&& x) ∉ S) :
    constantCount m S ≤ constantCount m (insert (if isOr then a ||| x else a &&& x) (drop2 da db a x S)) := by
  have h1 := count_drop1 m da a S
  have h2 := count_drop1 m db x (drop1 da a S)
  have hn : (if isOr then a ||| x else a &&& x) ∉ drop2 da db a x S :=
    fun h => hc (drop2_subset da db a x S h)
  have h3 := count_insert m _ _ hn
  unfold drop2 at h3 ⊢
  simp [ha, hx] at h1 h2
  split at h3 <;> omega

lemma project_next_subset (m : TT) (S : Finset TT) (a x c : TT) (da db : Bool) :
    projectSet m (insert c (drop2 da db a x S)) ⊆ insert (project m c) (projectSet m S) := by
  intro v hv
  obtain ⟨w, hw, rfl⟩ := Finset.mem_image.mp hv
  obtain ⟨hw, hp⟩ := Finset.mem_filter.mp hw
  rcases Finset.mem_insert.mp hw with he | hw
  · subst w; simp
  · exact Finset.mem_insert_of_mem (project_mem m S w (drop2_subset da db a x S hw) hp)

lemma reach_project (target m : TT) (hm : m ≠ oneTT)
    (ht : projectProper m target = true) {b u : ℕ} {S : Finset TT}
    (hR : Reach target b u S) :
    u = 0 → ∃ b' T, b' + constantCount m S ≤ b ∧
      T ⊆ projectSet m S ∧ Reach (project m target) b' 0 T := by
  induction hR with
  | done =>
    intro _
    refine ⟨0, {project m target}, ?_, ?_, Reach.done⟩
    · simp [constantCount, ht]
    · intro w hw
      simp only [Finset.mem_singleton] at hw
      subst w
      exact project_mem m _ target (by simp) ht
  | @step_not b u S a da ha hp hn hnext ih =>
    intro hu; omega
  | @step_bin b u S a x isOr da db ha hx hax hpc hnc hnext ih =>
    intro hu
    let c := if isOr then a ||| x else a &&& x
    let S' := insert c (drop2 da db a x S)
    obtain ⟨k,T,hk,hT,hRT⟩ := ih hu
    have hs := project_next_subset m S a x c da db
    have hc : c ∉ S := hnc
    by_cases hnew : projectProper m c = true ∧ project m c ∉ projectSet m S ∧ project m c ∈ T
    · obtain ⟨hpc',hfresh,hct⟩ := hnew
      obtain ⟨hpa,hpx,hneq⟩ := project_fresh_operands m S a x isOr ha hx hpc' hfresh
      have hca := project_mem m S a ha hpa
      have hcx := project_mem m S x hx hpx
      let B := T.erase (project m c)
      let V := insert (project m a) (insert (project m x) B)
      have hB : B ⊆ projectSet m S := by
        intro w hw
        obtain ⟨hne,hmT⟩ := Finset.mem_erase.mp hw
        exact (Finset.mem_insert.mp (hs (hT hmT))).resolve_left hne
      have hV : V ⊆ projectSet m S := by
        intro w hw
        simp only [V, Finset.mem_insert] at hw
        rcases hw with rfl | rfl | hw
        · exact hca
        · exact hcx
        · exact hB hw
      let da' : Bool := decide (project m a ∉ B)
      let db' : Bool := decide (project m x ∉ B)
      have hcV : project m c ∉ V := fun h => hfresh (hV h)
      have heq : insert (project m c) (drop2 da' db' (project m a) (project m x) V) = T := by
        have hca' : project m c ≠ project m a := fun e => hfresh (e.symm ▸ hca)
        have hcx' : project m c ≠ project m x := fun e => hfresh (e.symm ▸ hcx)
        ext w
        by_cases hwc : w = project m c
        · subst w; simp [hct]
        · by_cases hwa : w = project m a
          · subst w
            by_cases ham : project m a ∈ B <;>
              simp [drop2, drop1, V, B, da', db', hneq, hneq.symm, hca', hca'.symm,
                hcx', hcx'.symm, Finset.mem_erase] at ham ⊢
          · by_cases hwx : w = project m x
            · subst w
              by_cases hxm : project m x ∈ B <;>
                simp [drop2, drop1, V, B, da', db', hneq, hneq.symm, hca', hca'.symm,
                  hcx', hcx'.symm, Finset.mem_erase] at hxm ⊢
            · by_cases ham : project m a ∈ B <;> by_cases hxm : project m x ∈ B <;>
                simp [drop2, drop1, V, B, da', db', ham, hxm, hwc, hwa, hwx, Finset.mem_erase]
      have hbudget := count_step_fresh m S a x isOr da db hpa hpx hc
      refine ⟨k+1,V,by dsimp [S',c] at *; omega,hV,?_⟩
      apply Reach.step_bin (a := project m a) (x := project m x) isOr da' db'
      · simp [V]
      · simp [V]
      · exact hneq
      · rw [← project_bin]; exact project_global_proper m c hm hpc'
      · rw [← project_bin]; exact hcV
      · rw [← project_bin, heq]; exact hRT
    · have hsub : T ⊆ projectSet m S := by
        intro w hw
        rcases Finset.mem_insert.mp (hs (hT hw)) with he | hh
        · subst w
          have hp := project_member_nonconstant m S' (project m c) (hT hw)
          have hproper : projectProper m c = true := by
            simp [projectProper, hp.1, hp.2]
          by_contra hn
          exact hnew ⟨hproper,hn,hw⟩
        · exact hh
      have hbudget := count_step m S a x isOr da db hc
      exact ⟨k,T,by dsimp [S',c] at *; omega,hsub,hRT⟩
