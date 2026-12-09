import json
import time

from app.rag.index_manager import index_manager


print("\nINITIAL INDEX STATUS")

print(
    json.dumps(
        index_manager.get_index_status(),
        indent=2
    )
)


print("\nFIRST REQUEST")

start = time.perf_counter()

retriever_one = index_manager.get_retriever()

print(
    "Initialization latency:",
    round(time.perf_counter() - start, 4),
    "seconds"
)


print("\nSECOND REQUEST")

start = time.perf_counter()

retriever_two = index_manager.get_retriever()

print(
    "Reuse latency:",
    round(time.perf_counter() - start, 6),
    "seconds"
)

print(
    "Same retriever object:",
    retriever_one is retriever_two
)


print("\nSCHEMA REFRESH TEST")

rebuilt = index_manager.refresh()

print("Indexes rebuilt:", rebuilt)

print(
    "Same retriever after refresh:",
    retriever_two is index_manager.get_retriever()
)


print("\nFINAL INDEX STATUS")

print(
    json.dumps(
        index_manager.get_index_status(),
        indent=2
    )
)
