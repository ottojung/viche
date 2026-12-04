lemma forced_subset (target m : TT) (forced : List (TT × ℕ × ℕ))
    (hforce : ∀ e ∈ forced, e.2.1 < 36 ∧ e.2.2 < 36 ∧
      target.getLsbD e.2.1 = true ∧ target.getLsbD e.2.2 = false ∧
      projectProper m e.1 = false ∧
      ∀ w ∈ inTTs, w.getLsbD e.2.1 = true → w.getLsbD e.2.2 = false → w = e.1)
    {b : ℕ} {S : Finset TT}
    (hS : ∀ w ∈ S, w ∈ inTTs ∧ isProper w = true)
    (hR : Reach target b 0 S) :
    (forced.map Prod.fst).toFinset ⊆ S.filter (fun w => projectProper m w = false) := by
  intro v hv
  obtain ⟨e, he, rfl⟩ := List.mem_map.mp (List.mem_toFinset.mp hv)
  obtain ⟨hp,hq,hpos,hneg,hconst,hunique⟩ := hforce e he
  have hs := reach_sep hR e.2.1 e.2.2 hp hq hpos hneg
  simp only [↓reduceIte] at hs
  obtain ⟨w, hw, hwp, hwq⟩ := hs
  have heq := hunique w (hS w hw).1 hwp hwq
  exact Finset.mem_filter.mpr ⟨heq ▸ hw,hconst⟩

lemma projected_lb (mask K d : ℕ) (m : TT) (pins : List TT)
    (forced : List (TT × ℕ × ℕ)) (pairs : List (ℕ × ℕ))
    (hm : m ≠ oneTT)
    (hprop : isProper (BitVec.ofNat 36 mask) = true)
    (hproj : projectProper m (BitVec.ofNat 36 mask) = true)
    (hforce : ∀ e ∈ forced, e.2.1 < 36 ∧ e.2.2 < 36 ∧
      (BitVec.ofNat 36 mask).getLsbD e.2.1 = true ∧
      (BitVec.ofNat 36 mask).getLsbD e.2.2 = false ∧
      projectProper m e.1 = false ∧
      ∀ w ∈ inTTs, w.getLsbD e.2.1 = true → w.getLsbD e.2.2 = false → w = e.1)
    (hcount : (forced.map Prod.fst).toFinset.card = d)
    (hpin : ∀ w ∈ inTTs, projectProper m w = true → project m w ∈ pins)
    (hnd : pins.Nodup)
    (hpairs : ∀ pq ∈ pairs, pq.1 < 36 ∧ pq.2 < 36 ∧
      (project m (BitVec.ofNat 36 mask)).getLsbD pq.1 = true ∧
      (project m (BitVec.ofNat 36 mask)).getLsbD pq.2 = false)
    (hexcl : ∀ b ≤ K-d, (pins.sublists).all (fun W =>
      !search (project m (BitVec.ofNat 36 mask)) pairs b 0 W) = true) :
    ¬ ∃ C : Circuit, Monotone2 C ∧ C.size ≤ K ∧
      Represents (fun u v : Fin 6 => mask.testBit (6*u.val+v.val)) C := by
  rintro ⟨C, hfit, hsz, hrep⟩
  have hfit' : FanInTwo C := by
    intro g hg
    obtain ⟨hop,hlen⟩ := hfit g hg
    refine ⟨?_,hlen⟩
    simp only [Set.mem_insert_iff, Set.mem_singleton_iff] at hop ⊢
    aesop
  have ht := circuit_target_mem mask C hfit' hrep hprop
  obtain ⟨b,S,hb,hS,hR⟩ := extract_mono (BitVec.ofNat 36 mask) C.gates hfit inTTs ht hprop
  have hd := Finset.card_le_card (forced_subset _ _ forced hforce hS hR)
  rw [hcount] at hd
  obtain ⟨b',T,hbudget,hT,hRT⟩ := reach_project (BitVec.ofNat 36 mask) m hm hproj hR rfl
  have hsz' : C.gates.length ≤ K := hsz
  have hbound : b' ≤ K-d := by
    change d ≤ constantCount m S at hd
    omega
  have hTin : ∀ w ∈ T, w ∈ pins := by
    intro w hw
    obtain ⟨v,hv,rfl⟩ := Finset.mem_image.mp (hT hw)
    obtain ⟨hvS,hvP⟩ := Finset.mem_filter.mp hv
    exact hpin v (hS v hvS).1 hvP
  let W := pins.filter (fun w => decide (w ∈ T))
  have hWnd : W.Nodup := hnd.filter _
  have hWfs : W.toFinset = T := by
    ext w
    simp only [W, List.mem_toFinset, List.mem_filter, decide_eq_true_eq]
    exact ⟨fun h => h.2,fun h => ⟨hTin w h,h⟩⟩
  have hWmem : W ∈ pins.sublists := List.mem_sublists.mpr List.filter_sublist
  have hbad := List.all_eq_true.mp (hexcl b' hbound) W hWmem
  have hfound := search_complete (project m (BitVec.ofNat 36 mask)) pairs hpairs hRT W hWnd hWfs
  rw [hfound] at hbad
  exact Bool.noConfusion hbad
