from ai_court.simulation import CourtSimulation


def main() -> None:
    try:
        simulation = CourtSimulation()
        simulation.run()
    except RuntimeError as exc:
        print(f"\nConfiguration error:\n{exc}")


if __name__ == "__main__":
    main()
