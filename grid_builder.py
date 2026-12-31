import random

SIZE = 9
TARGET_WORDS = 8


def _empty_grid():
    return [["#" for _ in range(SIZE)] for _ in range(SIZE)]


def _can_place(grid, word, r, c, direction):
    dr, dc = (0, 1) if direction == "across" else (1, 0)
    if r < 0 or c < 0 or r + dr * (len(word) - 1) >= SIZE or c + dc * (len(word) - 1) >= SIZE:
        return False, 0

    # Check cells immediately before and after word
    br, bc = r - dr, c - dc
    ar, ac = r + dr * len(word), c + dc * len(word)
    if 0 <= br < SIZE and 0 <= bc < SIZE and grid[br][bc] != "#":
        return False, 0
    if 0 <= ar < SIZE and 0 <= ac < SIZE and grid[ar][ac] != "#":
        return False, 0

    intersections = 0
    for i, ch in enumerate(word):
        nr, nc = r + dr * i, c + dc * i
        cell = grid[nr][nc]
        if cell == ch:
            intersections += 1
        elif cell != "#":
            return False, 0
        else:
            # Ensure no accidental side-by-side adjacency creating invalid 2-letter words
            for sr, sc in ((-dc, -dr), (dc, dr)):
                adj_r, adj_c = nr + sr, nc + sc
                if 0 <= adj_r < SIZE and 0 <= adj_c < SIZE and grid[adj_r][adj_c] != "#":
                    return False, 0
    return True, intersections


def _place(grid, word, r, c, direction):
    dr, dc = (0, 1) if direction == "across" else (1, 0)
    for i, ch in enumerate(word):
        grid[r + dr * i][c + dc * i] = ch


def _number_grid(grid):
    """Exact numbering logic mirroring check_puzzle.py."""
    at = lambda r, c: grid[r][c] if 0 <= r < SIZE and 0 <= c < SIZE else "#"
    runs, n = {}, 0
    for r in range(SIZE):
        for c in range(SIZE):
            if at(r, c) == "#":
                continue
            starts = []
            for d, dr, dc in (("across", 0, 1), ("down", 1, 0)):
                if at(r - dr, c - dc) == "#" and at(r + dr, c + dc) != "#":
                    w, y, x = "", r, c
                    while at(y, x) != "#":
                        w += at(y, x)
                        y += dr
                        x += dc
                    starts.append((d, w))
            if starts:
                n += 1
                for d, w in starts:
                    runs[w] = {"id": f"{n}{d[0].upper()}", "direction": d, "row": r + 1, "col": c + 1}
    return runs


def build_grid(candidates, seed=42):
    """
    candidates: list of dicts with keys: answer (A-Z, len>=3), clue, topic, source
    Returns (grid_strings, numbered_words) or (None, None) if packing fails.
    """
    rng = random.Random(seed)
    unique = {}
    for item in candidates:
        ans = item["answer"].upper()
        if 3 <= len(ans) <= SIZE and ans.isalpha() and ans not in unique:
            unique[ans] = item

    pool = sorted(unique.values(), key=lambda x: len(x["answer"]), reverse=True)

    for _ in range(80):
        grid = _empty_grid()
        rng.shuffle(pool[:15])
        chosen = []

        # Place first word near the middle
        first = pool[0]
        direction = rng.choice(["across", "down"])
        r = SIZE // 2 if direction == "across" else (SIZE - len(first["answer"])) // 2
        c = (SIZE - len(first["answer"])) // 2 if direction == "across" else SIZE // 2
        _place(grid, first["answer"], r, c, direction)
        chosen.append(first)

        for cand in pool[1:]:
            if len(chosen) == TARGET_WORDS:
                break
            best = []
            for d in ("across", "down"):
                for r in range(SIZE):
                    for c in range(SIZE):
                        ok, inter = _can_place(grid, cand["answer"], r, c, d)
                        if ok and inter >= 1:
                            best.append((inter, r, c, d))
            if best:
                best.sort(reverse=True, key=lambda x: x[0])
                _, br, bc, bd = rng.choice(best[:5])
                _place(grid, cand["answer"], br, bc, bd)
                chosen.append(cand)

        if len(chosen) == TARGET_WORDS:
            runs = _number_grid(grid)
            if len(runs) == TARGET_WORDS and all(x["answer"] in runs for x in chosen):
                words = []
                for x in chosen:
                    meta = runs[x["answer"]]
                    words.append({
                        "id": meta["id"],
                        "direction": meta["direction"],
                        "row": meta["row"],
                        "col": meta["col"],
                        "answer": x["answer"],
                        "clue": x["clue"],
                        "topic": x["topic"],
                        "source": x["source"],
                    })
                words.sort(key=lambda w: int(w["id"][:-1]))
                return ["".join(row) for row in grid], words

    return None, None