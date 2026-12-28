# Julia side of the language comparison.   julia -t 2,0 experiments.jl [speed|budget]
# Use "-t 2,0": since Julia 1.12 a plain "-t 2" adds an extra interactive thread that
# competes for the cores (8.2 ms instead of 6.3 ms for the parallel part on 2 cores, see threads.jl).
include("brlh.jl")
using .BRLH
const HERE = joinpath(@__DIR__, "..")
const REPS = 10
const NT = min(2, Threads.nthreads())
const BUDGETS = [0.005, 0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 1.0]
const BUDGET_SET = ["sb" * lpad(k, 2, '0') for k in 1:60 if mod(k - 1, 5) in (1, 3, 4)]
const ALL = [["a1"]; ["sa" * lpad(k, 2, '0') for k in 2:20]; ["sb" * lpad(k, 2, '0') for k in 1:60]]
get_ins(name) = load_instance(joinpath(HERE, "data", name * ".txt"))

function warm_up()
    a = get_ins("a1")
    for nt in (1, NT)
        solve(a; nthreads=nt); solve(a; det=true, nthreads=nt); solve_time(a, 0.01; nthreads=nt)
    end
    BRLH.preprocess(a.x, a.y, a.R, a.C)
end

function speed()
    open(joinpath(HERE, "results", "speed_julia.csv"), "w") do io
        println(io, "language,instance,R,C,threads,rep,time,cost")
        for name in ALL
            ins = get_ins(name)
            for nt in (1, NT), rep in 1:REPS
                t = time_ns(); s = solve(ins; nruns=64, seed=rep, nthreads=nt); t = (time_ns() - t) / 1e9
                println(io, "julia,$name,$(ins.R),$(ins.C),$nt,$rep,$t,$(s[1])")
            end
            for rep in 1:REPS
                t = time_ns(); BRLH.preprocess(ins.x, ins.y, ins.R, ins.C); t = (time_ns() - t) / 1e9
                println(io, "julia,$name,$(ins.R),$(ins.C),0,$rep,$t,")
            end
        end
    end
end

function budget()
    open(joinpath(HERE, "results", "budget_julia.csv"), "w") do io
        println(io, "language,instance,budget,rep,cost,runs,time")
        for name in BUDGET_SET
            ins = get_ins(name)
            for b in BUDGETS, rep in 1:REPS
                t = time_ns(); s = solve_time(ins, b; seed=5000 + rep, nthreads=NT); t = (time_ns() - t) / 1e9
                println(io, "julia,$name,$b,$rep,$(s[1]),$(s[4]),$t")
            end
        end
    end
end

warm_up()
for what in (isempty(ARGS) ? ["speed", "budget"] : ARGS)
    what == "speed" ? speed() : budget()
    println("done ", what)
end
