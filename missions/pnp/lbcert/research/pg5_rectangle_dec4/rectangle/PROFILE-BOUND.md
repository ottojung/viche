# Conditional exclusion: largest rectangle area <=50, 17-cover of PG(2,5)

Research-only exact arithmetic argument. No Lean receipt or complete L-meta-10008 proof.
Use checked predecessor L_meta_10006.lean, especially area_lower and sum_loss_ge.
Suppose <=17 all-zero rectangles cover the 31x31 nonincidence matrix.
Discard empty rectangles, close the nonempty rectangles and pad by duplicates
to exactly17. For this conditional claim assume their areas *after closure*
are all <=50 (so it concerns the maximal-rectangle cover). The prior checked
area inequality gives sum of areas >=930-5*17=845. Thus sum of deficits
50-a*b <=5. Each rectangle has smaller side <=8 (a 9x9 would give 54
incidences into <=22 columns, sum of squared incidences 126, contradicting
54^2<=22*126). The checked side caps are 25,20,16,13,11,10,8,7.
For a smaller side a, union of its incident line sets has at most
6+5*(a-1) elements, because each extra point shares a line with the first.
So closure gives b>=30-5*a. Nonempty closed rectangle area>=25:
a<=5 follows from a(30-5a)>=25, and a>=6 follows from b>=a.
The verifier uses a superset of possible shapes (including 5x6).
For any row or column vertex let widths be the sizes of opposite sides
of incident rectangles. Their sum is 25+d, where d>=0, and there
are n<=17 of them. Each width w costs at least min_{shape containing w}
(50-area), so the sum of these local minimum deficits is <=5.
Also d<=17*50-775, since total extra over either side is at most75.
The verifier enumerates every multiset of widths satisfying these necessary
conditions. For a zero cell, extra multiplicity e is between0 and n-1.
Given sum e=d, sum e^2 is at most u=q(n-1)^2+r^2 where d=q(n-1)+r,
0<=r<n-1 (convex concentration). n=1 forces d=0.
The prior projection inequality says sum over each side of loss>=31-17=14,
loss=(125*u_actual-5*d^2)/((25+d)^2+125*u_actual-5*d^2).
It is increasing in u_actual. Our exact certificate upper bounds loss by
(base+sum width charges)/10^6 for every allowed profile.
For each allowed rectangle shape(a,b) the sum of its charges across both
sides, a*c_b+b*c_a, is <=shape_base-beta*a*b, beta>=0.
Summing over all62 vertices gives total loss <=
(62*base+17*shape_base-845*beta)/10^6, strictly less than28.
The arithmetic certificate is replayable using profile_verify.py and JSON.
Only covers whose maximal rectangles all have area<=50 are excluded.
Larger anchor orbits remain unresolved.
