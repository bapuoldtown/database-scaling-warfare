# Explicit business policies for this specific cart history.
mumbai = {"quantity": 2, "clock": 2, "vector": [2, 0]}
singapore = {"quantity": 0, "clock": 3, "vector": [1, 1]}
print("Logical timestamp wins:", max((mumbai, singapore), key=lambda x: x["clock"])["quantity"])
print("Remove wins:", singapore["quantity"])
print("Mumbai wins:", mumbai["quantity"])
# Requires the original quantity and deduplicated operation history.
print("Operation merge:", 1 + 1 - 1)
print("Manual resolution: Customer decides")
combined = [max(a, b) for a, b in zip(mumbai["vector"], singapore["vector"])]
print("\nCombined history:", combined)
resolved = combined.copy()
resolved[0] += 1  # Mumbai is the designated resolver.
print("Resolved version:", resolved)
