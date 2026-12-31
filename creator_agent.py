import json, os, re
from grid_builder import build_grid

DEFAULT_POLICY = {
    "round": 0,
    "clue_difficulty": 0.65,
    "max_word_len": 8,
    "topic_weights": {
        "sports": 1.0,
        "entertainment": 1.0,
        "current_affairs": 1.0,
        "other": 0.4,
    },
    "history": [],
}

STOPWORDS = {
    "THE", "AND", "FOR", "WITH", "FROM", "THAT", "THIS", "INTO", "OVER", "AFTER",
    "ABOUT", "WILL", "HAVE", "BEEN", "SAYS", "SAID", "NEW", "MORE", "THAN", "INDIA",
    "NEWS", "REPORT", "TODAY", "YEAR", "YEARS", "FIRST", "LAST", "MAKE", "MADE",
}


class CreatorAgent:
    def __init__(self, policy_path="policy.json"):
        self.policy_path = policy_path
        if os.path.exists(policy_path):
            with open(policy_path, "r", encoding="utf-8") as f:
                self.policy = json.load(f)
        else:
            self.policy = json.loads(json.dumps(DEFAULT_POLICY))

    def save_policy(self):
        with open(self.policy_path, "w", encoding="utf-8") as f:
            json.dump(self.policy, f, indent=2)

    def _extract_candidates(self, articles):
        candidates = []
        seen = set()
        weights = self.policy["topic_weights"]
        max_len = self.policy["max_word_len"]

        # Sort articles favoring higher-weighted topics
        ranked = sorted(articles, key=lambda a: weights.get(a["topic"], 0.5), reverse=True)

        for art in ranked:
            tokens = re.findall(r"[A-Za-z]{4,9}", art["title"])
            for tok in tokens:
                ans = tok.upper()
                if ans in STOPWORDS or ans in seen or len(ans) > max_len:
                    continue
                # Build clue without leaking the answer
                clue_body = re.sub(re.escape(tok), "___", art["title"], flags=re.IGNORECASE)
                if ans.lower() in re.sub(r"[^a-z]", "", clue_body.lower()):
                    continue
                # Harder policy gives slightly terser clues; easier policy adds context
                if self.policy["clue_difficulty"] < 0.45:
                    clue = f"{clue_body} ({art['topic'].replace('_', ' ')})"
                else:
                    clue = clue_body
                seen.add(ans)
                candidates.append({
                    "answer": ans,
                    "clue": clue[:110],
                    "topic": art["topic"],
                    "source": {
                        "title": art["title"],
                        "url": art["url"],
                        "published_date": art["published_date"],
                    },
                })
                break  # 1 candidate word per article for variety
        return candidates

    def create_puzzle(self, puzzle_id, news_date, articles, seed=1):
        candidates = self._extract_candidates(articles)
        grid, words = build_grid(candidates, seed=seed)
        if not grid:
            raise RuntimeError(f"Failed to build connected 9x9 grid for {puzzle_id}")
        return {
            "puzzle_id": puzzle_id,
            "news_date": news_date,
            "grid": grid,
            "words": words,
            "plays": [],
        }

    def learn_from_round(self, round_num, puzzle):
        scores = {p["persona"]: p["words_solved"] for p in puzzle["plays"]}
        avg_score = sum(scores.values()) / len(scores)
        changes = []

        # 1. Adjust clue difficulty toward target 5.5 solved words
        if avg_score < 5.0:
            old = self.policy["clue_difficulty"]
            self.policy["clue_difficulty"] = round(max(0.20, old - 0.12), 2)
            changes.append(f"Lowered clue_difficulty {old} -> {self.policy['clue_difficulty']} (avg {avg_score:.2f} < 5.0)")
        elif avg_score > 6.0:
            old = self.policy["clue_difficulty"]
            self.policy["clue_difficulty"] = round(min(0.85, old + 0.10), 2)
            changes.append(f"Raised clue_difficulty {old} -> {self.policy['clue_difficulty']} (avg {avg_score:.2f} > 6.0)")
        else:
            changes.append(f"Kept clue_difficulty at {self.policy['clue_difficulty']} (avg {avg_score:.2f} on target)")

        # 2. Rebalance topic weights per persona score
        persona_to_topic = {
            "sports_fan": "sports",
            "entertainment_fan": "entertainment",
            "current_affairs_fan": "current_affairs",
        }
        for persona, topic in persona_to_topic.items():
            s = scores[persona]
            old_w = self.policy["topic_weights"][topic]
            if s < 5:
                self.policy["topic_weights"][topic] = round(min(2.0, old_w + 0.2), 2)
                changes.append(f"Boosted {topic} weight {old_w} -> {self.policy['topic_weights'][topic]} ({persona} solved {s})")
            elif s > 6:
                self.policy["topic_weights"][topic] = round(max(0.4, old_w - 0.15), 2)
                changes.append(f"Reduced {topic} weight {old_w} -> {self.policy['topic_weights'][topic]} ({persona} solved {s})")

        self.policy["round"] = round_num
        log_entry = {
            "round": round_num,
            "news_date": puzzle["news_date"],
            "scores": scores,
            "changes": changes,
            "policy_after": {
                "clue_difficulty": self.policy["clue_difficulty"],
                "topic_weights": dict(self.policy["topic_weights"]),
            },
        }
        self.policy["history"].append(log_entry)
        self.save_policy()
        return log_entry