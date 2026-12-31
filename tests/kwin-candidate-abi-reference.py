#!/usr/bin/env python3
"""Local reference self-test: does not validate a CI candidate or run ARM64 code."""
import importlib.util, pathlib, sys, unittest.mock
here=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('gate',here.parent/'tools'/'kwin-candidate-abi.py')
gate=importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)
root=pathlib.Path(sys.argv[1]).resolve()
try:
    gate.validate(root,root)
except ValueError as error:
    if 'opt-in patch absent' not in str(error): raise
else:
    raise AssertionError('unpatched baseline must be rejected')
# Only exercise closure resolution on a known-good pair, never accept this as patched.
with unittest.mock.patch.object(gate,'MARKER',b'libc.so.6'):
    print('REFERENCE_CLOSURE_ONLY',gate.validate(root,root)['dependency_closure'])
print('PASS baseline is rejected as a candidate; reference dynamic closure resolves')
