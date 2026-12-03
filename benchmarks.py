"""Reproducible, delay-free timings of APIs and lazy event generation."""
from __future__ import annotations
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import random
import statistics
import time
from console_io import configure_utf8

from task_1.algorithms import ALGORITHMS, COMPUTATIONS
from task_2.algorithms import find_occurrences, kmp_steps, minimum_right_shift
from task_3.algorithms import bracket_steps, minimum_deletions, next_smaller_right, next_smaller_steps
from task_4.algorithms import Tree, build_bst, is_balanced, one_child_keys, visualization_steps
from task_5.algorithms import (ExamInput, adjacency, dijkstra_steps, distance_matrix, floyd_steps,
                               school_location, truck_arrivals)


def milliseconds(function, repeats=3):
    samples=[]
    for _ in range(repeats):
        started=time.perf_counter()
        function()
        samples.append((time.perf_counter()-started)*1000)
    return statistics.median(samples)


def consume(iterator):
    count=0
    for _ in iterator:
        count+=1
    return count


def first_match(iterator):
    count=0
    for step in iterator:
        count+=1
        if step.kind=="match":
            break
    return count


def main():
    configure_utf8()
    rng=random.Random(801)
    values=[rng.randrange(-999,1000) for _ in range(300)]
    strings="a"*50000
    brackets="())(()"*16000
    stack_values=[rng.randrange(-1000,1000) for _ in range(100000)]
    tree_values=list(range(1,401))
    edges=[(i,i+1,1) for i in range(1,1000)]+[(1,2,100)]*9001
    exam=ExamInput(1000,1,list(range(1,1001)),edges)
    school_edges=[(u,v,abs(u-v)) for u in range(1,101) for v in range(1,101)]
    jobs=[]
    for name in ALGORITHMS:
        jobs.append((name,"300 integers, seed 801",lambda n=name:COMPUTATIONS[n](values),
                     lambda n=name:consume(ALGORITHMS[n](values))))
    jobs.extend([
        ("Поиск подстроки","S=50000, T=aa",lambda:find_occurrences(strings,"aa"),lambda:consume(kmp_steps(strings,"aa"))),
        ("Циклический сдвиг","periodic length 50000, stop at first match",lambda:minimum_right_shift("ab"*25000,"ba"*25000),lambda:first_match(kmp_steps("ba"*50000,"ab"*25000))),
        ("Получение ПСП","96000 parentheses",lambda:minimum_deletions(brackets),lambda:consume(bracket_steps(brackets))),
        ("Ближайший меньший","100000 integers, seed 801",lambda:next_smaller_right(stack_values),lambda:consume(next_smaller_steps(stack_values))),
        ("Ветки дерева","400 increasing keys incl. BST construction",lambda:one_child_keys(build_bst(tree_values)),lambda:consume(visualization_steps(Tree(),tree_values,False))),
        ("Баланс дерева","400 increasing keys incl. BST construction",lambda:is_balanced(build_bst(tree_values)),lambda:consume(visualization_steps(Tree(),tree_values,True))),
        ("ЕГЭ","N=1000 M=10000 K=1000",lambda:truck_arrivals(exam),
         lambda:consume(dijkstra_steps(adjacency(1000,edges),1,[float("inf")]*1001,[None]*1001))),
        ("Инфраструктура","N=100 M=10000",lambda:school_location(100,school_edges),
         lambda:consume(floyd_steps(distance_matrix(100,school_edges)))),
    ])
    results=[]
    for name,description,core,frames in jobs:
        results.append(dict(algorithm=name,input=description,api_ms=milliseconds(core),
                            generator_ms=milliseconds(frames),events=frames()))
    report=dict(timestamp=datetime.now(timezone.utc).isoformat(),platform=platform.platform(),
                repetitions=3,statistic="median",animation_delay_included=False,results=results,
                notes=["API and generator runs are separate measurements, not additive.",
                       "Non-sorting APIs share lazy event kernels; their API time includes event creation.",
                       "Sorting frames copy arrays; large sorting benchmarks use pure APIs.",
                       "BST construction and traversal are explicitly both included.",
                       "Rendering times are measured separately in GUI_RESULTS.json."])
    path=Path(__file__).resolve().parent/"docs/BENCHMARK_RESULTS.json"
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    for row in results:
        print(f'{row["algorithm"]}: API {row["api_ms"]:.2f} ms, frames {row["generator_ms"]:.2f} ms')


if __name__=="__main__":
    main()
