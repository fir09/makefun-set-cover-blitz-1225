import os

BIT = tuple(1 << i for i in range(64))


def reduce_subsets(masks):
    unique = sorted(set(masks), key=int.bit_count, reverse=True)
    if unique and unique[-1] == 0:
        unique.pop()
    kept = []
    for s in unique:
        for b in kept:
            if (s & b) == s:
                break
        else:
            kept.append(s)
    return kept


def solve_instance(u, raw_masks):
    full = (1 << u) - 1
    or_all = 0
    for s in raw_masks:
        if s == full:
            return 1
        or_all |= s
    if or_all != full:
        return -1

    rem = full
    picked = 0
    sets = reduce_subsets(raw_masks)

    while True:
        if not sets:
            return picked if rem == 0 else -1
        if sets[0] == rem:
            return picked + 1

        occ_list = []
        forced_idx = 0
        tmp = rem
        while tmp:
            eb = tmp & -tmp
            tmp ^= eb
            om = 0
            for i, s in enumerate(sets):
                if s & eb:
                    om |= BIT[i]
            if om == 0:
                return -1
            if (om & (om - 1)) == 0:
                forced_idx |= om
            else:
                occ_list.append((om.bit_count(), eb, om))

        if forced_idx:
            cov = 0
            fm = forced_idx
            while fm:
                lb = fm & -fm
                fm ^= lb
                picked += 1
                cov |= sets[lb.bit_length() - 1]
            rem &= ~cov
            if rem == 0:
                return picked
            sets = reduce_subsets([s & rem for s in sets if s & rem])
            continue
        occ_list.sort()
        dropped = 0
        n_occ = len(occ_list)
        for i in range(n_occ):
            _, eb1, om1 = occ_list[i]
            if dropped & eb1:
                continue
            for j in range(i + 1, n_occ):
                _, eb2, om2 = occ_list[j]
                if not (dropped & eb2) and (om1 & om2) == om1:
                    dropped |= eb2
        if dropped:
            rem &= ~dropped
            sets = reduce_subsets([s & rem for s in sets if s & rem])
            continue
        break

    rem_cnt = rem.bit_count()
    m = len(sets)
    sz0 = sets[0].bit_count()
    for i in range(m):
        si = sets[i]
        if si.bit_count() + sz0 < rem_cnt:
            break
        need = rem & ~si
        nd_cnt = need.bit_count()
        for j in range(i + 1, m):
            sj = sets[j]
            if sj.bit_count() < nd_cnt:
                break
            if (sj & need) == need:
                return picked + 2

    k = len(occ_list)
    new_sets = [0] * m
    occ_lsb = {}
    for new_i, (_, orig_eb, _) in enumerate(occ_list):
        nb = BIT[new_i]
        om = 0
        for idx, s in enumerate(sets):
            if s & orig_eb:
                new_sets[idx] |= nb
                om |= BIT[idx]
        occ_lsb[nb] = om

    full_k = (1 << k) - 1
    sizes = [s.bit_count() for s in new_sets]
    max_sz = sizes[0]
    prefix_sz = [0] * (m + 1)
    acc = 0
    for i, c in enumerate(sizes, 1):
        acc += c
        prefix_sz[i] = acc

    cov_sets = {}
    reach_lsb = {}
    for e in range(k):
        eb = BIT[e]
        cs = []
        rch = 0
        for s in new_sets:
            if s & eb:
                cs.append(s)
                rch |= s
        cov_sets[eb] = tuple(cs)
        reach_lsb[eb] = rch

    scale = 10000
    slack = [scale] * m
    e_idxs = [tuple(idx for idx in range(m) if new_sets[idx] & BIT[i]) for i in range(k)]
    dual_w = [0] * k
    dual_sum = 0
    for step_div in (4, 3, 2, 1):
        for ei in range(k):
            idxs = e_idxs[ei]
            mn = min(slack[idx] for idx in idxs)
            if mn > 0:
                add = mn // step_div if step_div > 1 else mn
                if add > 0:
                    dual_w[ei] += add
                    dual_sum += add
                    for idx in idxs:
                        slack[idx] -= add
    cur = full_k
    ub1 = 0
    while cur:
        best_s = 0
        best_g = 0
        for s in new_sets:
            g = (s & cur).bit_count()
            if g > best_g:
                best_g = g
                best_s = s
        cur &= ~best_s
        ub1 += 1

    cur = full_k
    ub2 = 0
    while cur and ub2 < ub1:
        best_s = 0
        best_g = 0
        for s in cov_sets[cur & -cur]:
            g = (s & cur).bit_count()
            if g > best_g:
                best_g = g
                best_s = s
        cur &= ~best_s
        ub2 += 1

    ub = ub2 if (not cur and ub2 < ub1) else ub1

    cur = full_k
    ub3 = 0
    while cur and ub3 < ub:
        best_s = 0
        best_g = -1
        for s in cov_sets[cur & -cur]:
            ov = s & cur
            g = ov.bit_count()
            t = ov
            while t:
                lb_t = t & -t
                t ^= lb_t
                g += dual_w[lb_t.bit_length() - 1]
            if g > best_g:
                best_g = g
                best_s = s
        cur &= ~best_s
        ub3 += 1
    if not cur and ub3 < ub:
        ub = ub3

    lb = max(3, (dual_sum + scale - 1) // scale)
    while lb < ub and prefix_sz[lb] < k:
        lb += 1
    pool = full_k
    ind0 = 0
    while pool:
        lb_e = pool & -pool
        ind0 += 1
        pool &= ~reach_lsb[lb_e]
    if ind0 > lb:
        lb = ind0
    if lb >= ub:
        return picked + ub

    fail_b = {}
    f_get = fail_b.get
    two_max = 2 * max_sz

    def dfs(unc, budget):
        if f_get(unc, 0) >= budget:
            return False
        unc_cnt = unc.bit_count()
        if budget == 2:
            if unc_cnt <= two_max:
                for s1 in cov_sets[unc & -unc]:
                    need = unc & ~s1
                    if not need:
                        return True
                    if need.bit_count() <= max_sz:
                        lb2 = need & -need
                        cand2 = occ_lsb[lb2]
                        t2 = need ^ lb2
                        while t2 and cand2:
                            lb2 = t2 & -t2
                            t2 ^= lb2
                            cand2 &= occ_lsb[lb2]
                        if cand2:
                            return True
            fail_b[unc] = 2
            return False
        if unc_cnt > prefix_sz[budget]:
            fail_b[unc] = budget
            return False
        pool = unc
        ind = 0
        while pool:
            lb_e = pool & -pool
            ind += 1
            if ind > budget:
                fail_b[unc] = budget
                return False
            pool &= ~reach_lsb[lb_e]

        nxt_b = budget - 1
        for s in cov_sets[unc & -unc]:
            nxt = unc & ~s
            if not nxt or dfs(nxt, nxt_b):
                return True
        fail_b[unc] = budget
        return False

    for target in range(lb, ub):
        if dfs(full_k, target):
            return picked + target
    return picked + ub


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [f for f in os.listdir(in_dir) if not f.startswith(".")]
    in_name = next((f for f in names if f.endswith(".in")), names[0])
    stem = in_name[:-3] if in_name.endswith(".in") else in_name

    with open(os.path.join(in_dir, in_name), "rb") as fh:
        tokens = list(map(int, fh.read().split()))

    it = iter(tokens)
    t_cases = next(it)
    ans = []
    bit = BIT
    for _ in range(t_cases):
        u = next(it)
        m = next(it)
        masks = []
        for _ in range(m):
            cnt = next(it)
            mask = 0
            for _ in range(cnt):
                mask |= bit[next(it)]
            masks.append(mask)
        ans.append(str(solve_instance(u, masks)))

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, stem + ".out"), "wb") as out_fh:
        out_fh.write(("\n".join(ans) + "\n").encode("ascii"))


if __name__ == "__main__":
    main()
