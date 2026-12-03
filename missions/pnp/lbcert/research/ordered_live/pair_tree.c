/* Untrusted cost screen for the exhaustive live-set Lean certificate.
 * Adapted from ../onenot/lsearch.c and the pinned L-meta-13175 template.
 * Deliberately no memoization, no duplicate pruning and no additional
 * full-separation pruning: visit the same recursive cases as optimized.
 * A result is never evidence that Lean has checked a proof.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define MAXL 4
#define MAXS 14
typedef struct { uint64_t l[MAXL]; } W;
static int NL, P, NIN;
static W FULL, LOW, GOAL, NGOAL, ZERO;
static long long COUNT, LIMIT;

static int weq(const W *a, const W *b) { return memcmp(a, b, sizeof(W)) == 0; }
static W wand(W a, W b) { for (int i = 0; i < NL; i++) a.l[i] &= b.l[i]; return a; }
static W wor(W a, W b) { for (int i = 0; i < NL; i++) a.l[i] |= b.l[i]; return a; }
static W wnot(W a) { for (int i = 0; i < NL; i++) a.l[i] = ~a.l[i] & FULL.l[i]; return a; }
static int cut(W *S, int ns) {
    W c = ZERO;
    for (int t = 0; t < ns; t++) {
        W sh = ZERO;
        int q = P >> 6, r = P & 63;
        for (int i = 0; i < NL; i++) {
            uint64_t lo = (i + q < NL) ? S[t].l[i + q] : 0;
            uint64_t hi = (i + q + 1 < NL) ? S[t].l[i + q + 1] : 0;
            sh.l[i] = r ? ((lo >> r) | (hi << (64 - r))) : lo;
        }
        for (int i = 0; i < NL; i++) c.l[i] |= (S[t].l[i] ^ sh.l[i]);
    }
    for (int i = 0; i < NL; i++) if ((c.l[i] & LOW.l[i]) != LOW.l[i]) return 0;
    return 1;
}

static int rec(W *S, int ns, int g) {
    if (++COUNT > LIMIT) { puts("limit"); fprintf(stderr,"states=%lld\n", COUNT); exit(0); }
    if (ns == 1 && (weq(&S[0], &GOAL) || weq(&S[0], &NGOAL))) return 1;
    if (g == 0 || ns - 1 > g) return 0;
    for (int i = 0; i < ns; i++) for (int j = i + 1; j < ns; j++) {
        W a = S[i], b = S[j], na = wnot(a), nb = wnot(b);
        W rest[MAXS]; int nr = 0;
        for (int t = 0; t < ns; t++) if (t != i && t != j) rest[nr++] = S[t];
        W zs[4] = { wand(a, b), wor(a, b), wand(a, nb), wand(b, na) };
        for (int o = 0; o < 4; o++) {
            W z = zs[o];
            for (int keep = 0; keep < 4; keep++) {
                W T[MAXS]; int nt = 0;
                T[nt++] = z;
                if (keep & 1) T[nt++] = a;
                if (keep & 2) T[nt++] = b;
                for (int t = 0; t < nr; t++) T[nt++] = rest[t];
                if (nt - 1 > g - 1 || nt > MAXS) continue;
                if (cut(T,nt) && rec(T, nt, g - 1)) return 1;
            }
        }
    }
    return 0;
}
static W parsehex(const char *s) {
    W w; memset(&w, 0, sizeof w);
    int len = strlen(s), bit = 0;
    for (int p = len - 1; p >= 0; p--) {
        char ch = s[p]; int v;
        if (ch >= '0' && ch <= '9') v = ch - '0'; else if (ch >= 'a' && ch <= 'f') v = ch - 'a' + 10;
        else if (ch >= 'A' && ch <= 'F') v = ch - 'A' + 10; else continue;
        for (int b = 0; b < 4; b++, bit++) if (bit < 2 * P && ((v >> b) & 1)) w.l[bit >> 6] |= 1ULL << (bit & 63);
    }
    return w;
}

int main(void) {
    int k; char buf[4096];
    if (scanf("%d %d %d %lld", &NIN, &P, &k, &LIMIT) != 4 || NIN < 1 || NIN > 7 || P < 1 || P > 120 || k < 0 || k > 11 || LIMIT < 1 || LIMIT > 5000000) return 2;
    NL = (2 * P + 63) / 64;
    if (NL > MAXL) { puts("toolarge"); return 0; }
    memset(&FULL, 0, sizeof(W)); memset(&LOW, 0, sizeof(W)); memset(&ZERO, 0, sizeof(W));
    for (int j = 0; j < 2 * P; j++) FULL.l[j >> 6] |= 1ULL << (j & 63);
    for (int j = 0; j < P; j++) LOW.l[j >> 6] |= 1ULL << (j & 63);
    GOAL = LOW; NGOAL = wnot(LOW);
    W in[32];
    for (int i = 0; i < NIN; i++) { if (scanf("%60s", buf) != 1) return 2; in[i] = parsehex(buf); }
    for (int mask = 1; mask < (1 << NIN); mask++) {
        W S[MAXS]; int ns = 0;
        for (int i = 0; i < NIN; i++) if ((mask >> i) & 1) S[ns++] = in[i];
        if (ns - 1 > k || !cut(S, ns)) continue;
        if (rec(S, ns, k)) { puts("found"); fprintf(stderr, "states=%lld\n", COUNT); return 0; }
    }
    puts("none");
    fprintf(stderr, "states=%lld\n", COUNT);
    return 0;
}
