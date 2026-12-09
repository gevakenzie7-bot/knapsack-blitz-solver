import os
from bisect import bisect_right


def _mitm(items, C):
    half = len(items) // 2
    left = items[:half]
    right = items[half:]

    def gen(part):
        states = [(0, 0)]
        for w, v in part:
            new = [(sw + w, sv + v) for sw, sv in states if sw + w <= C]
            states = states + new
        states.sort()
        pruned = []
        best = -1
        for w, v in states:
            if v > best:
                pruned.append((w, v))
                best = v
        return pruned

    L = gen(left)
    R = gen(right)
    r_w = [w for w, _ in R]
    r_v = [v for _, v in R]
    best = 0
    for w, v in L:
        rem = C - w
        idx = bisect_right(r_w, rem) - 1
        if idx >= 0:
            total = v + r_v[idx]
            if total > best:
                best = total
    return best


def _dp_by_value(items, C, sum_v):
    INF = 10 ** 30
    dp = [INF] * (sum_v + 1)
    dp[0] = 0
    cur_max = 0
    for w, v in items:
        cand = [x + w if x != INF else INF for x in dp[:cur_max + 1]]
        old_slice = dp[v:cur_max + v + 1]
        dp[v:cur_max + v + 1] = [a if a < b else b for a, b in zip(old_slice, cand)]
        cur_max += v
        if cur_max > sum_v:
            cur_max = sum_v
    for val in range(sum_v, -1, -1):
        if dp[val] <= C:
            return val
    return 0


def _dp_by_weight(items, C):
    dp = [-1] * (C + 1)
    dp[0] = 0
    for w, v in items:
        old = dp
        tail = [a if a >= b + v or b < 0 else b + v
                for a, b in zip(old[w:], old[:C + 1 - w])]
        dp[w:] = tail
    best = 0
    for x in dp:
        if x > best:
            best = x
    return best


def _sparse_dp(items, C):
    fw = [0]
    fv = [0]
    for w, v in items:
        new_w = []
        new_v = []
        for a, b in zip(fw, fv):
            nw = a + w
            if nw <= C:
                new_w.append(nw)
                new_v.append(b + v)
        if not new_w:
            continue
        merged_w = []
        merged_v = []
        i = 0
        j = 0
        len_f = len(fw)
        len_n = len(new_w)
        while i < len_f and j < len_n:
            if fw[i] <= new_w[j]:
                merged_w.append(fw[i])
                merged_v.append(fv[i])
                i += 1
            else:
                merged_w.append(new_w[j])
                merged_v.append(new_v[j])
                j += 1
        if i < len_f:
            merged_w.extend(fw[i:])
            merged_v.extend(fv[i:])
        if j < len_n:
            merged_w.extend(new_w[j:])
            merged_v.extend(new_v[j:])
        pruned_w = []
        pruned_v = []
        best = -1
        idx = 0
        m = len(merged_w)
        while idx < m:
            wgt = merged_w[idx]
            maxv = merged_v[idx]
            idx += 1
            while idx < m and merged_w[idx] == wgt:
                if merged_v[idx] > maxv:
                    maxv = merged_v[idx]
                idx += 1
            if maxv > best:
                pruned_w.append(wgt)
                pruned_v.append(maxv)
                best = maxv
        fw = pruned_w
        fv = pruned_v
    return fv[-1] if fv else 0


def _compress_identical(items):
    counts = {}
    for w, v in items:
        key = (w, v)
        counts[key] = counts.get(key, 0) + 1
    if len(counts) == len(items):
        return items
    out = []
    for (w, v), k in counts.items():
        if k == 1:
            out.append((w, v))
        else:
            power = 1
            remaining = k
            while remaining > 0:
                take = power if power < remaining else remaining
                out.append((w * take, v * take))
                remaining -= take
                power <<= 1
    return out


def solve_one(C, items):
    if C == 0:
        total = 0
        for w, v in items:
            if w == 0 and v > 0:
                total += v
        return total
    zero_val = 0
    filtered = []
    for w, v in items:
        if v <= 0:
            continue
        if w == 0:
            zero_val += v
            continue
        if w > C:
            continue
        filtered.append((w, v))
    if not filtered:
        return zero_val
    total_w = 0
    total_v = zero_val
    for w, v in filtered:
        total_w += w
        total_v += v
    if total_w <= C:
        return total_v
    filtered = _compress_identical(filtered)
    m = len(filtered)
    sum_v = 0
    for _, v in filtered:
        sum_v += v
    # Per-case dispatch using the four bounds in RULES.txt.
    # Every case meets at least one bound, so the chosen method is fast.
    # When both DP bounds apply, pick the cheaper DP instead of
    # always preferring DP by weight: e.g. C=20000, sum_v=100, m=100
    # costs 2,000,000 cells by weight but only 10,000 by value.
    cost_w = m * C if m * C <= 2000000 else None
    cost_v = m * sum_v if m * sum_v <= 2000000 else None
    if m <= 30:
        mitm_cost = 1 << (m // 2 + 1)
        cheapest_dp = None
        if cost_w is not None:
            cheapest_dp = cost_w
        if cost_v is not None and (cheapest_dp is None or cost_v < cheapest_dp):
            cheapest_dp = cost_v
        if cheapest_dp is not None and cheapest_dp < mitm_cost:
            if cost_v is not None and cost_v <= (cost_w if cost_w is not None else cost_v):
                return zero_val + _dp_by_value(filtered, C, sum_v)
            return zero_val + _dp_by_weight(filtered, C)
        return zero_val + _mitm(filtered, C)
    if cost_w is not None and (cost_v is None or cost_w <= cost_v):
        return zero_val + _dp_by_weight(filtered, C)
    if cost_v is not None:
        return zero_val + _dp_by_value(filtered, C, sum_v)
    # Fallback (should not happen under the RULES guarantee):
    # total weight fits was already checked, so use sparse DP.
    return zero_val + _sparse_dp(filtered, C)


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    # Find the single .in file in /input
    in_files = []
    try:
        in_files = [f for f in os.listdir(input_dir) if f.endswith(".in")]
    except FileNotFoundError:
        in_files = []
    if not in_files:
        return
    in_files.sort()
    in_name = in_files[0]
    case_id = in_name[:-3] if in_name.endswith(".in") else in_name
    with open(os.path.join(input_dir, in_name), "rb") as f:
        data = f.read()
    if not data:
        answers = []
    else:
        nums = list(map(int, data.split()))
        pos = 0
        t = nums[pos]
        pos += 1
        answers = []
        for _ in range(t):
            if pos + 1 >= len(nums):
                break
            n = nums[pos]
            C = nums[pos + 1]
            pos += 2
            items = []
            for _i in range(n):
                w = nums[pos]
                v = nums[pos + 1]
                pos += 2
                items.append((w, v))
            answers.append(solve_one(C, items))
    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, case_id + ".out")
    with open(out_path, "w") as f:
        if answers:
            f.write("\n".join(str(x) for x in answers))
            f.write("\n")


if __name__ == "__main__":
    main()
