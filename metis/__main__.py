from .decision import compare

if __name__ == "__main__":
    for label, replies in [
        ("Two commitments", {"Group": (1, 5), "Split": (5, 1)}),
        ("Add a hedge", {"Group": (1, 5), "Split": (5, 1), "Hedge": (1, 1)}),
    ]:
        print(f"SYNTHETIC | {label} | fixed vs delayed worst-case utility")
        print(compare(replies))
