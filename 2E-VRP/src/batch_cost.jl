# Written to results/batch_cost_julia.csv:   julia -t 2,0 batch_cost.jl
# cost of the parallel runs alone (twin of batch_cost.py) and share of
# the time that BRLH* with 1 s spends in garbage collection
include("brlh.jl"); using .BRLH
const S = [load_instance(joinpath(@__DIR__, "..", "data", "sb$(lpad(k, 2, '0')).txt")) for k in 1:60 if mod(k - 1, 5) in (1, 3, 4)]

function parallel_ms()
    total = 0
    for i in S
        s = BRLH.Solver(i, 64, 2)
        for k in 0:199
            t = time_ns()
            Threads.@threads :static for c in 0:1
                BRLH.run_chunk!(s, c, 5001, 64k, false)
            end
            total += time_ns() - t
        end
    end
    total / 1e6 / 200 / length(S)
end

function gc_share()
    gc = 0; total = 0
    for i in S
        g = Base.gc_num(); t = time_ns()
        solve_time(i, 1.0; seed=5001, nthreads=2)
        total += time_ns() - t
        gc += Base.GC_Diff(Base.gc_num(), g).total_time
    end
    gc / total
end

foreach(i -> solve_time(i, 0.01; nthreads=2), S)
open(joinpath(@__DIR__, "..", "results", "batch_cost_julia.csv"), "w") do io
    println(io, "rep,parallel_ms_per_batch,gc_share")
    for rep in 1:3
        println(io, "$rep,$(parallel_ms()),$(gc_share())")
    end
end
