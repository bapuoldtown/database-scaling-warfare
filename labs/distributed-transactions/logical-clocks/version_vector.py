# Per-record version vector: [Mumbai writes, Singapore writes].
mumbai = [0, 0]
singapore = [0, 0]
mumbai[0] += 1
print("Mumbai adds:", mumbai)
singapore = mumbai.copy()
print("Singapore receives:", singapore)
singapore[1] += 1
print("Singapore removes:", singapore)
print("Network disconnected")
mumbai[0] += 1
print("Mumbai adds again:", mumbai)
print("\nMumbai:", mumbai)
print("Singapore:", singapore)
if mumbai == singapore:
    print("EQUAL")
elif all(a <= b for a, b in zip(mumbai, singapore)):
    print("SINGAPORE DOMINATES")
elif all(a >= b for a, b in zip(mumbai, singapore)):
    print("MUMBAI DOMINATES")
else:
    print("CONCURRENT: CONFLICT DETECTED")
