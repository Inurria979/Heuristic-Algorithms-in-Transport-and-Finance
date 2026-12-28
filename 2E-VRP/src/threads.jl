# Effect of Julia's interactive thread on the parallel part of 64 runs (12 instances with 150
# customers, 15 seeds). Run it with both settings; each call writes its own file:
#   julia -t 2 threads.jl      julia -t 2,0 threads.jl
include("brlh.jl"); using .BRLH
const S = [load_instance(joinpath(@__DIR__, "..", "data", "sb$(lpad(k, 2, '0')).txt")) for k in 5:5:60]
const SETTING = Threads.nthreads(:interactive) == 0 ? "2_0" : "2"

function parallel(i, seed)
    s = BRLH.Solver(i, 64, 2)
    t = time_ns()
    Threads.@threads :static for c in 0:1
        BRLH.run_chunk!(s, c, seed, 0, false)
    end
    (time_ns() - t) / 1e6
end

foreach(i -> parallel(i, 1), S)
open(joinpath(@__DIR__, "..", "results", "threads_julia_$SETTING.csv"), "w") do io
    println(io, "instance,seed,parallel_ms")
    for i in S, seed in 1:15
        println(io, "$(i.name),$seed,$(parallel(i, seed))")
    end
end
