TARGET_BLOCK_TIME = 15       # الزمن المستهدف بالثواني لكل بلوك
RETARGET_INTERVAL = 10       # إعادة ضبط الصعوبة كل 10 بلوكات
INITIAL_DIFFICULTY = 3
MIN_DIFFICULTY = 2
MAX_DIFFICULTY = 6

def calculate_next_difficulty(chain_blocks: list) -> int:
    height = len(chain_blocks)
    if height < RETARGET_INTERVAL:
        return INITIAL_DIFFICULTY

    # حساب الصعوبة الحالية من آخر بلوك
    last_block = chain_blocks[-1]
    current_diff = len(last_block.hash) - len(last_block.hash.lstrip("0"))
    current_diff = max(MIN_DIFFICULTY, min(MAX_DIFFICULTY, current_diff))

    # إعادة الضبط فقط عند مضاعفات RETARGET_INTERVAL
    if height % RETARGET_INTERVAL != 0:
        return current_diff

    window_start = chain_blocks[-RETARGET_INTERVAL]
    actual_time = max(1, int(last_block.timestamp) - int(window_start.timestamp))
    expected_time = TARGET_BLOCK_TIME * (RETARGET_INTERVAL - 1)

    if actual_time < expected_time // 2:
        return min(MAX_DIFFICULTY, current_diff + 1)
    elif actual_time > expected_time * 2:
        return max(MIN_DIFFICULTY, current_diff - 1)

    return current_diff
