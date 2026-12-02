"""Validate and bound SymPy, keeping model credentials out of its child process."""
import asyncio
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import sys
import time
from weakref import WeakKeyDictionary

from pydantic import ValidationError

from math_verification.models import MODELS

WALL_TIMEOUT_SECONDS = 8
MAX_CONCURRENT_CHECKS = 4
_LIMITS = WeakKeyDictionary()
ROOT = Path(__file__).resolve().parents[1]
SCOPE = (
    'Checks only the supplied mathematical specification and answer; '
    'not word-problem interpretation, reasoning steps, units, mastery or learning gains.'
)


def ungraded(status, message):
    return {'status': status, 'graded': False, 'correct': None, 'message': message}


async def _execute(payload):
    process = None
    try:
        process = await asyncio.create_subprocess_exec(
            sys.executable, '-m', 'math_verification.worker', cwd=ROOT,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            env={
                'PATH': os.defpath, 'LANG': 'C', 'PYTHONIOENCODING': 'utf-8',
                'PYTHONDONTWRITEBYTECODE': '1',
            },
        )
        stdout, _ = await asyncio.wait_for(
            process.communicate(payload), timeout=WALL_TIMEOUT_SECONDS,
        )
        if process.returncode != 0:
            return ungraded('inconclusive', 'The isolated verifier stopped; no grade was assigned.')
        if len(stdout) > 32768:
            return ungraded('inconclusive', 'Verifier output exceeded its limit; no grade was assigned.')
        result = json.loads(stdout)
        if not isinstance(result, dict) or 'status' not in result:
            return ungraded('inconclusive', 'Verifier returned an invalid response.')
        return result
    except TimeoutError:
        return ungraded('timeout', 'Verification exceeded its wall-clock limit; no grade was assigned.')
    except (OSError, ValueError):
        return ungraded('inconclusive', 'The isolated verifier was unavailable; no grade was assigned.')
    finally:
        # Cancellation and timeout must not leave background calculations alive.
        if process is not None and process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            await process.wait()


async def verify(kind, spec):
    started = time.monotonic()
    try:
        model = MODELS[kind].model_validate(spec)
    except (KeyError, ValidationError):
        return {
            **ungraded('invalid_problem', 'Check the tool fields, types, allowed operation and input lengths.'),
            'verification_scope': SCOPE,
        }
    try:
        installed = version('sympy')
    except PackageNotFoundError:
        return {
            **ungraded('unavailable', 'Install requirements.txt to enable the pinned SymPy verifier.'),
            'verification_scope': SCOPE,
        }
    payload = json.dumps({'kind': kind, 'spec': model.model_dump()}).encode('utf-8')
    if len(payload) > 16384:
        return {
            **ungraded('invalid_problem', 'Combined input exceeds the 16 KiB limit.'),
            'verification_scope': SCOPE,
        }
    loop = asyncio.get_running_loop()
    if loop not in _LIMITS:
        _LIMITS[loop] = asyncio.Semaphore(MAX_CONCURRENT_CHECKS)
    limit = _LIMITS[loop]
    try:
        await asyncio.wait_for(limit.acquire(), timeout=WALL_TIMEOUT_SECONDS)
    except TimeoutError:
        result = ungraded('timeout', 'The verification queue was busy; no grade was assigned.')
    else:
        try:
            result = await _execute(payload)
        finally:
            limit.release()
    return {
        **result, 'verifier': 'sympy', 'verifier_version': installed, 'kind': kind,
        'problem': model.model_dump(exclude={'answer'}),
        'submitted_answer': model.answer, 'verification_scope': SCOPE,
        'elapsed_ms': round((time.monotonic() - started) * 1000, 2),
    }
