#!/bin/bash
# Runs inside /app (repo at base_commit). Writes the Harbor reward.
mkdir -p /logs/verifier
cd /app
cp /tests/test_group_command_aliases.py tests/test_group_command_aliases.py
python -m pytest -q -p no:cacheprovider --ignore=tests/test_utils/test_echo_via_pager.py --junitxml=/tmp/junit.xml tests >/logs/verifier/pytest.log 2>&1
python /tests/grade.py /tmp/junit.xml /tests/fail_to_pass.json /tests/pass_to_pass.json > /logs/verifier/reward.txt
cat /logs/verifier/reward.txt
