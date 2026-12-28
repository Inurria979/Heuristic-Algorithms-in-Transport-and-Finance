# Are Julia's occasional delays caused by garbage collection?   julia -t 2,0 gc_pauses.jl
# Time over the budget of BRLH*, and the part of the call spent in the collector.
include("brlh.jl"); using .BRLH
const S = [load_instance(joinpath(@__DIR__, "..", "data", "sb$(lpad(k, 2, '0')).txt")) for k in 1:60 if mod(k - 1, 5) in (1, 3, 4)]
foreach(i -> solve_time(i, 0.01; nthreads=2), S)
open(joinpath(@__DIR__, "..", "results", "gc_pauses.csv"), "w") do io
    println(io, "instance,budget,rep,over_ms,gc_ms")
    for b in (0.02, 0.1), i in S, r in 1:10
        g = Base.gc_num(); t = time_ns()
        solve_time(i, b; seed=5000 + r, nthreads=2)
        t = (time_ns() - t) / 1e6; gc = Base.GC_Diff(Base.gc_num(), g).total_time / 1e6
        println(io, "$(i.name),$b,$r,$(t - 1e3b),$gc")
    end
end
