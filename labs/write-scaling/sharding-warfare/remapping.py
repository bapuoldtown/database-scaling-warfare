"""Why changing the divisor in modulo routing moves existing keys."""
from consistent_hash import DRIVERS

if __name__ == "__main__":
    moved = sum(driver % 3 != driver % 4 for driver in DRIVERS)
    print(f"Total drivers: {len(DRIVERS)}")
    print(f"Remapped drivers: {moved}")
    print(f"Unchanged drivers: {len(DRIVERS) - moved}")
    print(f"Remapping: {moved / len(DRIVERS):.2%}")
