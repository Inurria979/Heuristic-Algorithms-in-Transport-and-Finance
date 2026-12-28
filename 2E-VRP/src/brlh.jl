# LH / BRLH (Martins, Hirsch & Juan, 2021) in Julia.
# Line-by-line twin of brlh.py: same random generator, same floating-point operations, so
# a given seed builds the SAME solutions. Only Base is used, there is nothing to install.
module BRLH

using Base.Threads
export load_instance, solve, solve_time, check

const GOLDEN = 0x9E3779B97F4A7C15
const BETA_LO, BETA_HI = 0.45, 0.75                 # range used in the paper
const BATCH = 64                                    # runs per batch in time-limited mode

struct Instance
    name::String
    R::Int; C::Int; P::Int
    Q::Float64; L::Float64; serv::Float64
    x::Vector{Float64}; y::Vector{Float64}
    dem::Vector{Float64}; prod::Vector{Int}         # product 1..P, 0 if none
    inv::Matrix{Int}                                # inv[product, store]
end

function load_instance(path)
    f = readlines(path)
    h = split(f[1])
    R, C, P = parse.(Int, h[1:3]); Q, L, serv = parse.(Float64, h[4:6])
    n = 1 + R + C
    a = [parse.(Float64, split(f[1+k])) for k in 1:n]
    inv = zeros(Int, P, R)
    for r in 1:R
        inv[:, r] = parse.(Int, split(f[1+n+r]))
    end
    Instance(splitext(basename(path))[1], R, C, P, Q, L, serv, getindex.(a, 1), getindex.(a, 2),
             getindex.(a, 3), Int.(getindex.(a, 4)) .+ 1, inv)
end

# ---------------------------------------------------------------- random numbers
@inline function mix64(z::UInt64)
    z = (z ⊻ (z >> 30)) * 0xBF58476D1CE4E5B9
    z = (z ⊻ (z >> 27)) * 0x94D049BB133111EB
    z ⊻ (z >> 31)
end

mutable struct Rng; s::UInt64; end
@inline function rand01(st::Rng)
    st.s += GOLDEN
    Float64(mix64(st.s) >> 11) * 1.1102230246251565e-16
end

"0-based position: P(X = x) = beta (1-beta)^x. beta >= 1 means greedy."
@inline function geometric(st, beta)
    beta >= 1.0 && return 0
    u = rand01(st); q = 1.0 - beta; x = 0; t = q
    while u < t
        t *= q; x += 1
    end
    x
end

# ---------------------------------------------------------------- preprocessing
# Nodes: 1 = depot, 2..R+1 = stores (PL), R+2..n = customers (FAL).
function preprocess(x, y, R, C)
    n = 1 + R + C
    d = [sqrt((x[i] - x[j])^2 + (y[i] - y[j])^2) for i in 1:n, j in 1:n]
    function build(lo, hi)
        m = (n - 1) * (hi - lo + 1) - (hi - lo + 1)
        key = Vector{Float64}(undef, m)
        a = Vector{Int32}(undef, m); b = Vector{Int32}(undef, m)
        k = 0
        @inbounds for i in 2:n, j in lo:hi
            if i != j
                k += 1
                key[k] = 0.0 - (d[1, i] + d[1, j] - d[i, j])
                a[k] = i; b[k] = j
            end
        end
        o = sortperm(key)                           # stable
        a[o], b[o]
    end
    fi, fj = build(R + 2, n)                        # edges (i, customer), stage 2
    gi, gj = build(2, R + 1)                        # edges (i, store), stage 3
    d, fi, fj, gi, gj
end

# ---------------------------------------------------------------- one run
"Working arrays of one thread, reused by all its runs."
struct Work
    nxt::Vector{Int32}; route::Vector{Int32}; tail::Vector{Int32}
    dur::Vector{Float64}; load::Vector{Float64}; alive::Vector{Bool}
    inv::Matrix{Int}; lf::Vector{Int32}; lg::Vector{Int32}
    pos::Vector{Int32}; s::Vector{Int32}
end
Work(R, C, P, mf, mg) = (n = 1 + R + C;
    Work(zeros(n), zeros(n), zeros(R + 1), zeros(R + 1), zeros(R + 1), zeros(Bool, R + 1),
         zeros(P, R), zeros(mf), zeros(mg), zeros(n), zeros(n + 2)))

"""One LH (beta >= 1) or BRLH run. Writes column k of the output arrays and returns the
number of routes, or 0 if some customer could not be served."""
function construct(d, fi, fj, gi, gj, ins, beta, st, w, k0, seqs, sups, rlens, rcosts)
    R, C, Q, L, serv = ins.R, ins.C, ins.Q, ins.L, ins.serv
    dem, prod = ins.dem, ins.prod
    (; nxt, route, tail, dur, load, alive, inv, pos, s) = w
    n = 1 + R + C
    @inbounds begin
    fill!(nxt, 0); fill!(route, 0); copyto!(inv, ins.inv)
    for v in 1:n; sups[v, k0] = 0; end
    # Stage 1: dummy routes. Route r (= node of its store) is depot - store - depot.
    for r in 2:R+1
        route[r] = r; tail[r] = r; alive[r] = true
        dur[r] = d[1, r] + d[r, 1] + serv
        load[r] = dem[r]
    end

    # Stage 2: give every customer a supplier.
    ln = w.lf; m = length(fi)
    for e in 1:m; ln[e] = e + 1; end                # linked list over the sorted edges
    head = 1; pending = C
    while pending > 0
        x = geometric(st, beta)
        prev = 0; e = 0; i = 0; j = 0; ri = 0
        while true                                  # find the x-th eligible edge
            prev = 0; e = head; cnt = 0
            while e <= m
                i = Int(fi[e]); j = Int(fj[e]); ri = Int(route[i])
                if route[j] != 0 || (ri != 0 && (tail[ri] != i || inv[prod[j], ri-1] < 1))
                    prev == 0 ? (head = Int(ln[e])) : (ln[prev] = ln[e])   # drop it for good
                    e = Int(ln[e])
                    continue
                end
                if ri != 0                          # eligible
                    cnt == x && break
                    cnt += 1
                end
                prev = e; e = Int(ln[e])
            end
            (e <= m || cnt == 0) && break
            x = x % cnt                             # fell beyond the list: wrap around
        end
        e > m && break
        prev == 0 ? (head = Int(ln[e])) : (ln[prev] = ln[e])
        new = dur[ri] - d[i, 1] + d[i, j] + d[j, 1] + serv
        if new <= L
            nxt[i] = j; tail[ri] = j; route[j] = ri; dur[ri] = new
            sups[j, k0] = ri; inv[prod[j], ri-1] -= 1
            pending -= 1
        end
    end
    # Repair (not in the paper): cheapest feasible insertion of customers left over.
    if pending > 0
        for j in R+2:n
            route[j] != 0 && continue
            best = Inf; bi = 0
            for r in 2:R+1
                inv[prod[j], r-1] < 1 && continue
                i = r
                while i != 0
                    k = Int(nxt[i]); kk = k == 0 ? 1 : k
                    delta = d[i, j] + d[j, kk] - d[i, kk]
                    if delta < best && dur[r] + delta + serv <= L
                        best = delta; bi = i
                    end
                    i = k
                end
            end
            bi == 0 && return 0
            r = Int(route[bi])
            nxt[j] = nxt[bi]; nxt[bi] = j
            tail[r] == bi && (tail[r] = j)
            route[j] = r; sups[j, k0] = r; dur[r] += best + serv
            inv[prod[j], r-1] -= 1
        end
    end

    # Stage 3: merge whole routes.
    ln = w.lg; m = length(gi)
    for e in 1:m; ln[e] = e + 1; end
    head = 1
    while true
        x = geometric(st, beta)
        prev = 0; e = 0; i = 0; j = 0; ri = 0; rj = 0
        while true
            prev = 0; e = head; cnt = 0
            while e <= m
                i = Int(gi[e]); j = Int(gj[e]); ri = Int(route[i]); rj = Int(route[j])
                if tail[ri] != i || !alive[j] || ri == rj
                    prev == 0 ? (head = Int(ln[e])) : (ln[prev] = ln[e])
                    e = Int(ln[e])
                    continue
                end
                cnt == x && break
                cnt += 1
                prev = e; e = Int(ln[e])
            end
            (e <= m || cnt == 0) && break
            x = x % cnt
        end
        e > m && break
        prev == 0 ? (head = Int(ln[e])) : (ln[prev] = ln[e])
        new = dur[ri] - d[i, 1] + d[i, j] + dur[rj] - d[1, j]
        if new <= L && load[ri] + load[rj] <= Q
            nxt[i] = j; tail[ri] = tail[rj]; alive[rj] = false
            dur[ri] = new; load[ri] += load[rj]
            k = j
            while k != 0
                route[k] = ri; k = Int(nxt[k])
            end
        end
    end

    # Stage 4: 2-opt inside each route, never placing a customer before its supplier.
    nr = 0; off = 0                                 # s[1] and s[len+2] are the depot
    for r in 2:R+1
        alive[r] || continue
        len = 0; k = r; s[1] = 1
        while k != 0
            len += 1
            s[len+1] = k; pos[k] = len + 1
            k = Int(nxt[k])
        end
        s[len+2] = 1
        two_opt!(d, s, pos, sups, k0, len)
        c = d[1, s[2]]
        for k in 2:len+1
            c += d[s[k], s[k+1]]
            seqs[off+k-1, k0] = s[k]
        end
        nr += 1; off += len
        rlens[nr, k0] = len; rcosts[nr, k0] = c
    end
    end
    nr
end

function two_opt!(d, s, pos, sups, k0, m)
    improved = true
    @inbounds while improved
        improved = false
        for a in 2:m, _ in 1:1
            for b in a+1:m+1
                # reversing s[a..b] is invalid if it contains a customer and its supplier
                v = sups[s[b], k0]
                v != 0 && pos[v] >= a && break
                if d[s[a-1], s[b]] + d[s[a], s[b+1]] - d[s[a-1], s[a]] - d[s[b], s[b+1]] < -1e-9
                    reverse!(s, a, b)
                    for k in a:b; pos[s[k]] = k; end
                    improved = true
                    break
                end
            end
        end
    end
end

# ---------------------------------------------------------------- parallel layer
"Buffers and hash map for one instance."
mutable struct Solver
    ins::Instance
    nruns::Int; nthreads::Int
    pre::Tuple{Matrix{Float64},Vector{Int32},Vector{Int32},Vector{Int32},Vector{Int32}}
    seqs::Matrix{Int32}; sups::Matrix{Int32}; rlens::Matrix{Int32}
    rcosts::Matrix{Float64}; nrs::Vector{Int32}
    keys::Vector{UInt64}; tcost::Vector{Float64}; toff::Vector{Int}
    pool::Vector{Int32}; psup::Vector{Int32}; used::Int; pused::Int
    best::Float64; best_nr::Int
    best_seq::Vector{Int32}; best_sup::Vector{Int32}; best_len::Vector{Int32}
end

function Solver(ins, nruns, nthreads)
    R, C = ins.R, ins.C; n = 1 + R + C
    pre = preprocess(ins.x, ins.y, R, C)
    bits = ceil(Int, log2(2 * nruns * R + 2))       # room for one batch
    pool = nruns * (n - 1)
    Solver(ins, nruns, nthreads, pre, zeros(Int32, n - 1, nruns), zeros(Int32, n, nruns),
           zeros(Int32, R, nruns), zeros(R, nruns), zeros(Int32, nruns),
           zeros(UInt64, 1 << bits), Vector{Float64}(undef, 1 << bits), Vector{Int}(undef, 1 << bits),
           Vector{Int32}(undef, pool), Vector{Int32}(undef, pool), 0, 0,
           Inf, 0, zeros(Int32, n - 1), zeros(Int32, n), zeros(Int32, R))
end

function run_chunk!(s::Solver, t, seed, first, det)
    w = Work(s.ins.R, s.ins.C, s.ins.P, length(s.pre[2]), length(s.pre[4]))
    st = Rng(0)
    for k in t:s.nthreads:s.nruns-1                 # k is 0-based, as in Python
        st.s = mix64(UInt64(seed) * GOLDEN + UInt64(first + k))
        beta = det ? 1.0 : BETA_LO + (BETA_HI - BETA_LO) * rand01(st)
        s.nrs[k+1] = construct(s.pre..., s.ins, beta, st, w, k + 1,
                               s.seqs, s.sups, s.rlens, s.rcosts)
    end
end

"""Independent runs first..first+nruns-1, each with its own seed: the outcome does not
depend on the number of threads."""
function batch!(s::Solver, seed, first; det=false)
    if s.nthreads == 1
        run_chunk!(s, 0, seed, first, det)
    else
        @threads :static for t in 0:s.nthreads-1
            run_chunk!(s, t, seed, first, det)
        end
    end
    nodes = s.ins.R + s.ins.C
    while s.used + s.nruns * s.ins.R > length(s.keys) ÷ 2 || s.pused + s.nruns * nodes > length(s.pool)
        grow!(s)
    end
    share_routes!(s)
end

"Copy the hash map into one of twice the size."
function grow!(s::Solver)
    size = 2 * length(s.keys); mask = UInt64(size - 1)
    k2 = zeros(UInt64, size); c2 = Vector{Float64}(undef, size); o2 = Vector{Int}(undef, size)
    @inbounds for q in eachindex(s.keys)
        h = s.keys[q]
        h == 0 && continue
        p = h & mask
        while k2[p+1] != 0
            p = (p + 1) & mask
        end
        k2[p+1] = h; c2[p+1] = s.tcost[q]; o2[p+1] = s.toff[q]
    end
    s.keys, s.tcost, s.toff = k2, c2, o2
    resize!(s.pool, 2 * length(s.pool)); resize!(s.psup, 2 * length(s.psup))
end

"""Hash map {set of nodes -> best sequence}, filled when all the runs of the batch are
finished (a barrier), hence deterministic. Every solution is then re-priced with the best
known sequence of each of its routes."""
function share_routes!(s::Solver)
    (; seqs, sups, rlens, rcosts, nrs, keys, tcost, toff, pool, psup) = s
    mask = UInt64(length(keys) - 1)
    slots = zeros(Int, size(rlens))
    @inbounds for k in 1:s.nruns
        off = 0
        for r in 1:nrs[k]
            m = Int(rlens[r, k])
            h = UInt64(0)
            for q in off+1:off+m                    # node numbers as in Python (0-based)
                h ⊻= mix64(UInt64(seqs[q, k] - 1) * GOLDEN)
            end
            h == 0 && (h = UInt64(1))
            p = h & mask
            while keys[p+1] != 0 && keys[p+1] != h
                p = (p + 1) & mask
            end
            p = Int(p) + 1
            if keys[p] == h
                new = rcosts[r, k] < tcost[p]
            else
                new = true
                keys[p] = h; toff[p] = s.pused
                s.used += 1; s.pused += m
            end
            if new
                tcost[p] = rcosts[r, k]
                for q in 1:m
                    v = seqs[off+q, k]
                    pool[toff[p]+q] = v; psup[toff[p]+q] = sups[v, k]
                end
            end
            slots[r, k] = p
            off += m
        end
    end
    kb = 0
    @inbounds for k in 1:s.nruns
        nrs[k] == 0 && continue
        c = 0.0
        for r in 1:nrs[k]
            c += tcost[slots[r, k]]
        end
        if c < s.best
            s.best = c; kb = k
        end
    end
    if kb > 0
        s.best_nr = nrs[kb]; off = 0
        for r in 1:nrs[kb]
            m = Int(rlens[r, kb]); p = slots[r, kb]
            s.best_len[r] = m
            for q in 1:m
                v = pool[toff[p]+q]
                s.best_seq[off+q] = v
                s.best_sup[v] = psup[toff[p]+q]
            end
            off += m
        end
    end
    nothing
end

function solution(s::Solver)
    routes = Vector{Int}[]; off = 0
    for r in 1:s.best_nr
        push!(routes, Int.(s.best_seq[off+1:off+s.best_len[r]])); off += s.best_len[r]
    end
    s.best, routes, copy(s.best_sup)
end

"BRLH with a fixed number of runs; det=true gives LH. Returns (cost, routes, suppliers)."
function solve(ins; nruns=64, seed=1, nthreads=1, det=false)
    s = Solver(ins, det ? 1 : nruns, nthreads)
    batch!(s, seed, 0; det)
    solution(s)
end

"BRLH*: batches of 64 runs until `budget` seconds. Returns (cost, routes, suppliers, runs)."
function solve_time(ins, budget; seed=1, nthreads=1)
    t0 = time_ns()
    s = Solver(ins, BATCH, nthreads)
    k = 0
    while true
        batch!(s, seed, k)
        k += BATCH
        (time_ns() - t0) / 1e9 >= budget && return (solution(s)..., k)
    end
end

"Verifies every constraint of Section 3 from scratch."
function check(ins, cost, routes, sup; tol=1e-6)
    d(a, b) = hypot(ins.x[a] - ins.x[b], ins.y[a] - ins.y[b])
    @assert sort(reduce(vcat, routes)) == 2:1+ins.R+ins.C
    stock = copy(ins.inv); total = 0.0
    for r in routes
        p = [1; r; 1]
        c = sum(d(p[k], p[k+1]) for k in 1:length(p)-1); total += c
        @assert c + ins.serv * length(r) <= ins.L + tol
        @assert sum(ins.dem[r]) <= ins.Q + tol
        for (k, v) in enumerate(r)
            if v > ins.R + 1
                @assert sup[v] in r[1:k-1]
                stock[ins.prod[v], sup[v]-1] -= 1
            end
        end
    end
    @assert all(stock .>= 0) && abs(total - cost) < tol
    true
end

end # module
