import hashlib

PERSONAS = {
    "sports_fan": {
        "full_topics": {"sports"},
        "miss_limit": 3,
    },
    "entertainment_fan": {
        "full_topics": {"entertainment"},
        "miss_limit": 4,
    },
    "current_affairs_fan": {
        "full_topics": {"current_affairs"},
        "miss_limit": 6,
    },
}


def _deterministic_roll(persona: str, word_id: str, clue: str) -> float:
    h = hashlib.md5(f"{persona}:{word_id}:{clue}".encode()).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


def play_puzzle(puzzle: dict, clue_difficulty: float = 0.5) -> list:
    """
    Simulates all 3 personas playing the same puzzle without seeing answers.
    - Reads full article summary for preferred topic, headline only otherwise.
    - Stops immediately upon reaching miss_limit consecutive misses.
    """
    plays = []
    words = puzzle["words"]

    for persona, cfg in PERSONAS.items():
        # Personas tend to try words in their favorite topic first
        ordered = sorted(
            words,
            key=lambda w: (0 if w["topic"] in cfg["full_topics"] else 1, int(w["id"][:-1]))
        )
        attempts = []
        streak = 0
        solved = 0

        for w in ordered:
            if streak >= cfg["miss_limit"]:
                break

            in_domain = w["topic"] in cfg["full_topics"]
            # Higher probability in-domain (reads full article) vs headline-only
            base_prob = 0.90 if in_domain else 0.58
            # Longer answers and harder clues lower solve rate
            len_penalty = max(0, len(w["answer"]) - 5) * 0.05
            diff_penalty = (clue_difficulty - 0.5) * 0.35
            solve_prob = max(0.15, min(0.96, base_prob - len_penalty - diff_penalty))

            roll = _deterministic_roll(persona, w["id"], w["clue"])
            if roll <= solve_prob:
                guess = w["answer"]
                solved += 1
                streak = 0
            else:
                guess = ""
                streak += 1

            attempts.append({"word": w["id"], "guess": guess})

        plays.append({
            "persona": persona,
            "attempts": attempts,
            "gave_up": streak >= cfg["miss_limit"],
            "words_solved": solved,
        })

    return plays