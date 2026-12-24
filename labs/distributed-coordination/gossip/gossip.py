"""Illustrate rumor dissemination across peers, including a network partition."""
import random

N = 12
rng = random.Random(42)
informed = {0}
exchanges = 0

print("Node 0 learns: node X is suspected unavailable")
print(f"Round 0: {len(informed)}/{N} informed")

for round_no in range(1, 21):
    # First 3 rounds: two disconnected groups. Then heal the network.
    partitioned = round_no <= 3
    before = informed.copy()

    for node in range(N):
        group = range(0, 6) if node < 6 else range(6, 12)
        candidates = group if partitioned else range(N)
        peer = rng.choice([p for p in candidates if p != node])
        exchanges += 1
        # A push-pull exchange uses information at the start of the round.
        if node in before or peer in before:
            informed.update((node, peer))

    print(f"Round {round_no:2}: {len(informed):2}/{N} informed | "
          f"{'partitioned' if partitioned else 'connected':11} | "
          f"total peer exchanges={exchanges}")

    if len(informed) == N:
        print("All nodes received the same rumor.")
        break
else:
    print("Round limit reached; convergence not achieved.")

assert len(informed) == N, "Expected convergence for this seeded lab"
