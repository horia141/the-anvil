#!/usr/bin/env bash

#MISE description="Run the unit tests, with coverage. Arguments go to pytest, and leave the report out"

set -e -o pipefail

if [[ $# -gt 0 ]]; then
    exec pytest "$@"
fi

status=0
pytest --cov --cov-report=term-missing --cov-report=html || status=$?

# Every source file is to have a test file next to it: `foo.py` and `foo.test.py`. What
# stands in for something in several tests needs none.
while IFS= read -r file; do
    [[ -f "$file" ]] || continue  # Deleted, but not yet in git.
    case "$file" in
        */__init__.py | */conftest.py | */fakes.py) ;;
        *.test.py) [[ -f "${file%.test.py}.py" ]] || echo "No source file for $file" ;;
        *) [[ -f "${file%.py}.test.py" ]] || echo "No test file for $file" ;;
    esac
done < <(git ls-files --cached --others --exclude-standard -- 'src/*.py')

exit "$status"
