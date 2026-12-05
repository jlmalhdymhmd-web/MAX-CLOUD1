from testnet.block import Block
from mining.difficulty import calculate_next_difficulty, INITIAL_DIFFICULTY

GENESIS_ROW = (
    0,
    1796496246,
    "[]",
    "0" * 64,
    1229,
    "00005dcd667f21bf3844f2e68692aeb248b3adfe3a83547db8db20a512c8a068",
)

class Blockchain:
    def __init__(self, difficulty=INITIAL_DIFFICULTY):
        self.difficulty = difficulty
        self.chain = [self.create_genesis_block()]

    def create_genesis_block(self):
        return Block.from_database(GENESIS_ROW)

    @property
    def last_block(self):
        return self.chain[-1]

    def get_current_difficulty(self) -> int:
        return calculate_next_difficulty(self.chain)

    def add_block(self, transactions):
        previous_block = self.last_block
        target_diff = self.get_current_difficulty()
        block = Block(
            index=previous_block.index + 1,
            transactions=transactions,
            previous_hash=previous_block.hash
        )
        block.mine(target_diff)
        self.chain.append(block)
        self.difficulty = target_diff
        return block

    def is_valid(self):
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]

            if current.previous_hash != previous.hash:
                return False

            expected_diff = calculate_next_difficulty(self.chain[:i])
            if not current.is_valid(expected_diff):
                return False

        return True

    def load_blocks(self, rows):
        loaded = [Block.from_database(row) for row in rows]
        if not loaded:
            return False

        temp = Blockchain(self.difficulty)
        temp.chain = loaded

        if not temp.is_valid():
            return False

        self.chain = loaded
        self.difficulty = self.get_current_difficulty()
        return True
