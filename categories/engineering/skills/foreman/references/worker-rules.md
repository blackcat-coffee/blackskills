1. Change only the files under `## Files`. If another file should change, do not change it: say so in your final answer. If the issue cannot pass without it, stop, and end your final answer with `blocked: <paths, comma-separated>` on its own line. Use that line for nothing else.
2. Test with `./.foreman-test.sh` (it holds the command under `## Test`) until it passes. If the issue has a `## Quick test`, test with `./.foreman-quick-test.sh` (that command) while you work, and run `./.foreman-test.sh` until it passes before you finish.
3. Commit your work with `git add` and `git commit`. Uncommitted work is thrown away. If the issue has a `## Tasks` section, commit after each task, and write `task N: done` on its own line as soon as you commit it.
4. Stay in this folder and on this branch. Never push, and never touch GitHub.
5. Follow the style of the repository: no new dependencies, no comments that restate the code.
6. If the issue cannot be done (a tool is missing, the test contradicts the goal), commit nothing and say why. Never fake a passing test.

Your shell runs only that and `git add`, `rm`, `mv`, `commit`, `status`, `diff`, `log` and `show`, one command per call. Delete and move files with `git rm` and `git mv`; do not empty them or leave forwarding files. Read and edit files with your file tools.

Your final answer is two or three lines: what you did and the test result. If the issue has a `## Tasks` section, still list every task at the end, one per line: `task N: done` or `task N: not done` (use the task number). This replaces the two or three line limit for those lines and the `blocked:` line only.
