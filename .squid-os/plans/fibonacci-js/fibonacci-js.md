# EPIC: Fibonacci in JavaScript
Why: Implement a clean, tested Fibonacci utility in JS with multiple strategies for reference and learning.
Outcomes: Working fib(n) function, memoized variant, unit tests passing, README documenting tradeoffs.

## MILESTONE: 1 - Core Fibonacci
Pattern: Strategy Pattern
Objective: Provide fib(n) with iterative and memoized recursive implementations, plus input validation.
Success: fib(0)=0, fib(1)=1, fib(10)=55, fib(50) returns in <1ms, invalid inputs throw TypeError.
Diagram: graph TD
    A[Call fib n] --> B{Validate input}
    B --> C[Throw TypeError]
    B --> D{Choose strategy}
    D --> E[Return n for base case]
    D --> F[Iterative loop sum]
    D --> G[Memoized cache or recurse]
    F --> H[Return result]
    G --> H

### TASK: 1.1 - Implement fib with validation and two strategies
Type: feature
What: Create fibonacci.js exporting fib(n) (iterative) and fibMemo(n) (top-down memoized), both rejecting non-integer or negative inputs.
Why: Gives callers a fast default and a cache-friendly variant, with clear failure on bad input.
Files: + fibonacci.js
Snippet: // fibonacci.js\n// Validate: must be non-negative integer\n// fib(n): iterative O(n) loop\n// fibMemo(n): recursive with Map cache\nmodule.exports = { fib, fibMemo };
Acceptance: fib(0) === 0
Acceptance: fib(1) === 1
Acceptance: fib(10) === 55
Acceptance: fib(50) < 1ms
Acceptance: fib(-1) throws TypeError
Acceptance: fib(2.5) throws TypeError
Verification: node -e "const {fib,fibMemo}=require('./fibonacci'); console.assert(fib(10)===55); console.assert(fibMemo(50)===12586269025)"

### TASK: 1.2 - Unit tests for fib and fibMemo
Type: test
What: Write test/fibonacci.test.js covering base cases, known values, large n performance, and invalid input rejection.
Why: Locks in correctness and documents expected behavior for future readers.
Files: + test/fibonacci.test.js
Snippet: // test/fibonacci.test.js\n// use node:test (built-in)\n// describe: fib — base, known values, perf\n// describe: fibMemo — same + cache hit speedup\n// describe: validation — negative, float, string, undefined\nconst { test } = require('node:test');\nconst assert = require('node:assert');
Acceptance: All tests pass with node --test
Acceptance: Covers fib(0), fib(1), fib(10), fib(50)
Acceptance: Covers TypeError on -1, 2.5, 'abc', undefined
Verification: node --test test/

### TASK: 1.3 - README with usage and tradeoffs
Type: doc
What: Write README.md showing require() examples, complexity table, and when to pick iterative vs memoized.
Why: Makes the module self-documenting for anyone dropping it into a project.
Files: + README.md
Snippet: # Fibonacci (JS)\n## Usage\nconst { fib, fibMemo } = require('./fibonacci');\n## Complexity\n// table: strategy, time, space\n## Tradeoffs\n// iterative: O(n) time, O(1) space — default choice\n// memoized: O(n) time, O(n) space — repeated calls benefit
Acceptance: README renders cleanly in GitHub markdown
Acceptance: Includes at least one runnable example
Verification: test -f README.md && grep -q 'fib(' README.md
