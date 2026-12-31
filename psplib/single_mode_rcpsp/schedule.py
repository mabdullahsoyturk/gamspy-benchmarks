"""Find a schedule that works, though not necessarily the shortest one.

The model needs to know how many periods to consider. The end of any schedule that works
is enough, and the shorter that schedule, the smaller the model.
"""

from collections import defaultdict

import pandas as pd


def find_schedule(
    durations: pd.DataFrame,
    precedence: pd.DataFrame,
    usage: pd.DataFrame,
    capacity: pd.DataFrame,
) -> dict[int, int]:
    """Start the jobs one by one, each as early as possible. Return the start times.

    The next job is always the one with the most work after it, measured as the longest
    chain of jobs that has to follow.
    """
    duration = dict(durations.itertuples(index=False, name=None))
    needs = defaultdict(dict)
    for job, resource, amount in usage.itertuples(index=False, name=None):
        needs[job][resource] = amount
    before, after = defaultdict(list), defaultdict(list)
    for job, successor in precedence.itertuples(index=False, name=None):
        before[successor].append(job)
        after[job].append(successor)

    # Every job has a lower number than its successors.
    chain = {}
    for job in sorted(duration, reverse=True):
        chain[job] = duration[job] + max((chain[j] for j in after[job]), default=0)

    limit = dict(capacity.itertuples(index=False, name=None))
    used = defaultdict(int)  # (resource, period): amount in use
    start = {}
    while len(start) < len(duration):
        ready = [
            job
            for job in duration
            if job not in start and all(j in start for j in before[job])
        ]
        job = max(ready, key=chain.get)
        time = max((start[j] + duration[j] for j in before[job]), default=0)
        while any(
            used[resource, period] + amount > limit[resource]
            for resource, amount in needs[job].items()
            for period in range(time, time + duration[job])
        ):
            time += 1

        start[job] = time
        for resource, amount in needs[job].items():
            for period in range(time, time + duration[job]):
                used[resource, period] += amount
    return start
