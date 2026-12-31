import json, os, subprocess, sys
from creator_agent import CreatorAgent
from news_fetcher import fetch_news_for_date
from player_agent import play_puzzle

TRAIN_DATES = [
    "2026-12-23",
    "2026-12-24",
    "2026-12-25",
    "2026-12-26",
    "2026-12-27",
]

FINAL_DATES = [
    ("final-1", "2026-12-28"),
    ("final-2", "2026-12-29"),
    ("final-3", "2026-12-30"),  # day before submission
]


def main():
    os.makedirs("outputs", exist_ok=True)
    if os.path.exists("policy.json"):
        os.remove("policy.json")  # clean start for full reproducible loop

    creator = CreatorAgent("policy.json")
    log = []

    print("=== Running 5 Self-Improvement Rounds ===")
    for i, d in enumerate(TRAIN_DATES, start=1):
        articles = fetch_news_for_date(d)
        puzzle = creator.create_puzzle(f"train-{i}", d, articles, seed=100 + i)
        puzzle["plays"] = play_puzzle(puzzle, clue_difficulty=creator.policy["clue_difficulty"])
        entry = creator.learn_from_round(i, puzzle)
        log.append(entry)
        print(f"Round {i} ({d}): {entry['scores']} | Changes: {entry['changes']}")

    with open("outputs/improvement_log.json", "w", encoding="utf-8") as f:
        json.dump(log, f, indent=2)

    print("\n=== Running Final 3 Unseen Days ===")
    final_files = []
    for pid, d in FINAL_DATES:
        articles = fetch_news_for_date(d)
        puzzle = creator.create_puzzle(pid, d, articles, seed=200 + int(pid[-1]))
        puzzle["plays"] = play_puzzle(puzzle, clue_difficulty=creator.policy["clue_difficulty"])
        out_path = f"outputs/{pid}.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(puzzle, f, indent=2)
        final_files.append(out_path)
        scores = {p["persona"]: p["words_solved"] for p in puzzle["plays"]}
        print(f"{pid} ({d}): {scores} -> saved {out_path}")

    print("\n=== Validating with check_puzzle.py ===")
    res = subprocess.run([sys.executable, "check_puzzle.py", *final_files])
    sys.exit(res.returncode)


if __name__ == "__main__":
    main()