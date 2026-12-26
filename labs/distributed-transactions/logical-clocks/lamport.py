# Educational event clock, not a wall clock.
mumbai = 0
singapore = 0
mumbai += 1
print("Mumbai adds laptop:", mumbai)
singapore = max(singapore, mumbai) + 1
print("Singapore receives update:", singapore)
singapore += 1
print("Singapore removes laptop:", singapore)
print("Network disconnected")
mumbai += 1
print("Mumbai adds another laptop:", mumbai)
print("\nFinal Mumbai clock:", mumbai)
print("Final Singapore clock:", singapore)
