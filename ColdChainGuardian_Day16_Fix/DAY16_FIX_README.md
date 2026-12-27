# Day 16 hotfix — RecoveryPlan conversion

Replace the existing `backend/orchestration/langgraph_workflow.py` with the
file in this package. The fix recursively converts the Day 12 `RecoveryPlan`
and nested `RecoveryOption` dataclasses into dictionaries before calling the
Day 13 execution/verification function.

From the project root:

```bash
unzip -o ~/Downloads/ColdChainGuardian_Day16_Fix.zip -d .
cp ColdChainGuardian_Day16_Fix/backend/orchestration/langgraph_workflow.py backend/orchestration/
python -m pytest -q
```

Expected result: 92 passed, assuming all previous 90 passing tests remain
unchanged and the two Day 16 failures were caused by the reported
`RecoveryPlan` object/dictionary mismatch.

Then rerun the end-to-end demo from `DAY16_README.md`.
