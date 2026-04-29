"""Seed the launch problem (Two Sum with follow-ups) into the database.

Run from backend/ directory:
    python scripts/seed_problems.py
"""

import asyncio
import sys
from pathlib import Path

# Ensure src/ is on the path when running as a script
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from src.config.database import AsyncSessionLocal
from src.models.problem import Problem, Difficulty

TWO_SUM = {
    "slug": "two-sum",
    "title": "Two Sum",
    "difficulty": Difficulty.EASY,
    "description": """\
Given an array of integers `nums` and an integer `target`, return the **indices** of the two numbers that add up to `target`.

You may assume that each input would have **exactly one solution**, and you may not use the same element twice.

You can return the answer in any order.

---

**Follow-up questions your interviewer may ask:**
1. What if the array is sorted — can you do better than O(n)?
2. What if you needed to return *all* pairs that sum to the target (there may be duplicates)?
3. What if the input is a stream of numbers arriving one at a time?
""",
    "examples": [
        {
            "input": "nums = [2,7,11,15], target = 9",
            "output": "[0,1]",
            "explanation": "nums[0] + nums[1] == 9, so we return [0, 1].",
        },
        {
            "input": "nums = [3,2,4], target = 6",
            "output": "[1,2]",
        },
        {
            "input": "nums = [3,3], target = 6",
            "output": "[0,1]",
        },
    ],
    "constraints": (
        "2 <= nums.length <= 10^4\n"
        "-10^9 <= nums[i] <= 10^9\n"
        "-10^9 <= target <= 10^9\n"
        "Only one valid answer exists."
    ),
    "starter_code": {
        "python": (
            "from typing import List\n\n"
            "class Solution:\n"
            "    def twoSum(self, nums: List[int], target: int) -> List[int]:\n"
            "        # Your solution here\n"
            "        pass\n"
        ),
        "javascript": (
            "/**\n"
            " * @param {number[]} nums\n"
            " * @param {number} target\n"
            " * @return {number[]}\n"
            " */\n"
            "function twoSum(nums, target) {\n"
            "    // Your solution here\n"
            "};\n"
        ),
        "typescript": (
            "function twoSum(nums: number[], target: number): number[] {\n"
            "    // Your solution here\n"
            "    return [];\n"
            "};\n"
        ),
        "java": (
            "class Solution {\n"
            "    public int[] twoSum(int[] nums, int target) {\n"
            "        // Your solution here\n"
            "        return new int[]{};\n"
            "    }\n"
            "}\n"
        ),
        "cpp": (
            "#include <vector>\n"
            "#include <unordered_map>\n"
            "using namespace std;\n\n"
            "class Solution {\n"
            "public:\n"
            "    vector<int> twoSum(vector<int>& nums, int target) {\n"
            "        // Your solution here\n"
            "        return {};\n"
            "    }\n"
            "};\n"
        ),
        "go": (
            "func twoSum(nums []int, target int) []int {\n"
            "    // Your solution here\n"
            "    return nil\n"
            "}\n"
        ),
    },
    "is_active": True,
}


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        # Skip if already seeded
        existing = await db.execute(select(Problem).where(Problem.slug == TWO_SUM["slug"]))
        if existing.scalar_one_or_none():
            print(f"Problem '{TWO_SUM['slug']}' already exists — skipping.")
            return

        problem = Problem(**TWO_SUM)
        db.add(problem)
        await db.commit()
        print(f"Seeded problem: {problem.slug} ({problem.id})")


if __name__ == "__main__":
    asyncio.run(seed())
