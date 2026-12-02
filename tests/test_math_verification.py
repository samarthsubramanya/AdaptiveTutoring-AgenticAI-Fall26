"""Backend contracts: complete answers, conventions, bad inputs and process recovery.

These tests exercise mathematical tool behavior, not an Android application.
"""
import asyncio
import json

import pytest

from math_verification.engine import run_check
from math_verification.models import MODELS
from math_verification import service
from mcp_server.tools.math_verification import MATH_TOOL_NAMES, verify_statistics_answer
from tool_grants.registry import TrustedDomainGrants
from pydantic import ValidationError


def check(subject, **spec):
    return run_check(subject, MODELS[subject].model_validate(spec))


@pytest.mark.parametrize('operation,expression,answer,status', [
    ('solve', 'x^2-5*x+6', '2,3', 'correct'),
    ('solve', 'x^2-5*x+6', '2', 'incorrect'),
    ('solve', 'x^2-2', '-sqrt(2),sqrt(2)', 'correct'),
    ('solve', 'x^2+1', 'empty', 'correct'),
    ('solve', 'x-x', 'R', 'correct'),
    ('solve', '2', 'empty', 'correct'),
    ('solve', '(x-1)^2', '{1}', 'correct'),
    ('solve', 'x^3-1', '1', 'unsupported'),
    ('solve', 'x-1', '{1', 'invalid_input'),
    ('solve', '1/(x-1)', '1', 'invalid_problem'),
    ('factor', 'x^2-1', '(x-1)*(x+1)', 'correct'),
    ('factor', 'x^2-1', 'x^2-1', 'needs_form'),
    ('factor', '2*x^2-2', '2*(x-1)*(x+1)', 'correct'),
    ('factor', 'x^2+1', 'x^2+1', 'correct'),
    ('factor', '(x-1)^2', '(x-1)^2', 'correct'),
    ('expand', '(x+1)^2', 'x^2+2*x+1', 'correct'),
    ('expand', '(x+1)^2', '(x+1)^2', 'needs_form'),
    ('expand', '2*(x+1)', '2*(x+1)', 'needs_form'),
    ('expand', '2*(x+1)', '2*x+2', 'correct'),
    ('expand', '(x+1)/2', '(x+1)/2', 'needs_form'),
    ('expand', '(x+1)/2', 'x/2+1/2', 'correct'),
    ('simplify', '2*x+x', '3*x', 'correct'),
    ('simplify', 'x+1', 'x-1', 'incorrect'),
    ('differentiate', '3*x^4-2*x+7', '12*x^3-2', 'correct'),
])
def test_symbolic_completeness_and_form(operation, expression, answer, status):
    result = check('symbolic', operation=operation, expression=expression, answer=answer)
    assert result['status'] == status
    assert result['graded'] is (status in {'correct', 'incorrect', 'needs_form'})


@pytest.mark.parametrize('expression,relation,rhs,answer,status', [
    ('-2*x+3', '<=', '11', '[-4, inf)', 'correct'),
    ('-2*x+3', '<=', '11', '(-inf, -4]', 'incorrect'),
    ('-2*x+3', '<=', '11', '(-4, inf)', 'incorrect'),
    ('x^2-5*x+6', '>=', '0', '(-inf, 2] U [3, inf)', 'correct'),
    ('x^2-5*x+6', '>=', '0', '[3, inf)', 'incorrect'),
    ('(x-1)^2', '<=', '0', '{1}', 'correct'),
    ('(x-1)^2', '<', '0', 'empty', 'correct'),
    ('x-x', '<=', '0', 'R', 'correct'),
    ('0', '>', '1', 'empty', 'correct'),
    ('x', '>=', '0', '[0, inf]', 'invalid_input'),
    ('x^3', '>', '0', '(0, inf)', 'unsupported'),
])
def test_inequalities(expression, relation, rhs, answer, status):
    assert check('inequality', expression=expression, relation=relation, rhs=rhs, answer=answer)['status'] == status


@pytest.mark.parametrize('values,metric,answer,extra,status', [
    (['2','4','6'], 'variance', '4', {'convention':'sample'}, 'correct'),
    (['2','4','6'], 'variance', '8/3', {'convention':'sample'}, 'incorrect'),
    (['2','4','6'], 'variance', '8/3', {'convention':'population'}, 'correct'),
    (['2','4','6'], 'variance', '4', {}, 'invalid_problem'),
    (['2'], 'variance', '0', {'convention':'sample'}, 'invalid_problem'),
    (['2'], 'variance', '0', {'convention':'population'}, 'correct'),
    (['-2','4','4','8'], 'median', '4', {}, 'correct'),
    (['1/3','2/3'], 'mean', '1/2', {}, 'correct'),
    (['-2','4','4','8'], 'range', '10', {}, 'correct'),
    (['2','4','6'], 'standard_deviation', '2', {'convention':'sample'}, 'correct'),
    (['0','2'], 'standard_deviation', 'sqrt(2)', {'convention':'sample'}, 'correct'),
    (['1','0','0'], 'mean', '0.33', {}, 'incorrect'),
    (['1','0','0'], 'mean', '0.33', {'decimal_places':2}, 'correct'),
    (['1','0','0'], 'mean', '0.32', {'decimal_places':2}, 'incorrect'),
])
def test_statistics_conventions_and_precision(values, metric, answer, extra, status):
    assert check('statistics', values=values, metric=metric, answer=answer, **extra)['status'] == status


@pytest.mark.parametrize('kind,params,answer,status', [
    ('rectangle_area', {'width':'3','height':'4'}, '12', 'correct'),
    ('rectangle_perimeter', {'width':'3','height':'4'}, '14', 'correct'),
    ('triangle_area', {'base':'3','height':'5'}, '15/2', 'correct'),
    ('circle_area', {'radius':'3'}, '9*pi', 'correct'),
    ('circle_circumference', {'radius':'3'}, '6*pi', 'correct'),
    ('circle_area', {'radius':'-3'}, '9*pi', 'invalid_problem'),
    ('pythagoras_hypotenuse', {'a':'1','b':'1'}, 'sqrt(2)', 'correct'),
    ('pythagoras_leg', {'hypotenuse':'5','leg':'3'}, '4', 'correct'),
    ('pythagoras_leg', {'hypotenuse':'3','leg':'5'}, '4', 'invalid_problem'),
    ('triangle_angle', {'angle_a':'60','angle_b':'120'}, '0', 'invalid_problem'),
    ('triangle_angle', {'angle_a':'60','angle_b':'50'}, '70', 'correct'),
    ('distance', {'x1':'0','y1':'0','x2':'3','y2':'4'}, '5', 'correct'),
    ('midpoint', {'x1':'-1','y1':'2','x2':'4','y2':'5'}, '(3/2,7/2)', 'correct'),
    ('slope', {'x1':'1','y1':'0','x2':'1','y2':'4'}, 'undefined', 'correct'),
    ('slope', {'x1':'1','y1':'0','x2':'1','y2':'4'}, '0', 'incorrect'),
    ('slope', {'x1':'1','y1':'0','x2':'1','y2':'0'}, 'undefined', 'invalid_problem'),
    ('slope', {'x1':'0','y1':'0','x2':'2','y2':'3'}, '3/2', 'correct'),
])
def test_geometry(kind, params, answer, status):
    assert check('geometry', kind=kind, params=params, answer=answer)['status'] == status


@pytest.mark.parametrize('rows,answer,status', [
    ([('2','1','7'),('1','-1','2')], '(3,1)', 'correct'),
    ([('2','1','7'),('1','-1','2')], 'y=1,x=3', 'correct'),
    ([('2','1','7'),('1','-1','2')], '(1,3)', 'incorrect'),
    ([('2','1','7'),('1','-1','2')], '((3,1)', 'invalid_input'),
    ([('1','1','2'),('2','2','5')], 'no solutions', 'correct'),
    ([('1','1','2'),('2','2','4')], 'infinitely many solutions', 'correct'),
    ([('1','1','2'),('2','2','4')], '(1,1)', 'incomplete'),
    ([('1','1','2'),('2','2','4')], '(0,0)', 'incorrect'),
])
def test_systems(rows, answer, status):
    equations=[dict(zip(('a','b','c'), row)) for row in rows]
    assert check('linear_system', equations=equations, answer=answer)['status'] == status


@pytest.mark.parametrize('favorable,total,answer,status', [
    (3,6,'1/2','correct'),(0,6,'0','correct'),(6,6,'1','correct'),
    (7,6,'7/6','invalid_problem'),(3,6,'0.6','incorrect'),
])
def test_count_based_probability(favorable, total, answer, status):
    assert check('probability', favorable=favorable,total=total,answer=answer)['status'] == status


@pytest.mark.parametrize('payload', [
    '__import__("os").getcwd()', 'x.__class__', '[1][0]', '(lambda:1)()',
    '1e-1000000', '1000000**6**6', 'x**1000000', 'sqrt(-1)',
    'float("nan")', 'inf', '1/0', 'True', 'x/(x-1)', 'sin(x)',
    '('*20+'x'+')'*20+'**2',
])
def test_expression_input_never_executes_arbitrary_code(payload):
    result=check('symbolic', operation='simplify', expression=payload, answer='0')
    # Parentheses alone do not increase AST depth; the last case is valid bounded math.
    if payload.startswith('('*20):
        assert result['status']=='incorrect'
    else:
        assert result['graded'] is False
        assert result['correct'] is None


@pytest.mark.asyncio
async def test_isolated_roundtrip_preserves_problem_and_convention():
    result=await verify_statistics_answer(['2','4','6'],'variance','8/3','sample')
    assert result['status']=='incorrect'
    assert result['expected']=='4'
    assert result['divisor']==2
    assert result['problem']['convention']=='sample'
    assert result['submitted_answer']=='8/3'
    assert result['verifier_version']=='1.14.0'
    assert 'not word-problem interpretation' in result['verification_scope']


@pytest.mark.asyncio
@pytest.mark.parametrize('spec', [
    {'favorable':True,'total':6,'answer':'1/6'},
    {'favorable':1,'total':0,'answer':'0'},
    {'favorable':1,'total':6,'answer':'a'*301},
    {'favorable':1,'total':6,'answer':'1/6','surprise':'ignore validation'},
])
async def test_invalid_contract_does_not_start_child(monkeypatch, spec):
    async def forbidden(*_):raise AssertionError('invalid input must not execute')
    monkeypatch.setattr(service,'_execute',forbidden)
    result=await service.verify('probability',spec)
    assert result['status']=='invalid_problem'
    assert result['graded'] is False


class SleepingProcess:
    returncode=None
    killed=False
    async def communicate(self, payload):await asyncio.sleep(60)
    def kill(self):self.killed=True;self.returncode=-9
    async def wait(self):return self.returncode


@pytest.mark.asyncio
async def test_timeout_kills_process_and_does_not_leak_credentials(monkeypatch):
    process=SleepingProcess()
    async def spawn(*args,**kwargs):
        assert 'OPENAI_API_KEY' not in kwargs['env']
        assert 'DATABASE_URL' not in kwargs['env']
        return process
    monkeypatch.setenv('OPENAI_API_KEY','not-a-real-key')
    monkeypatch.setattr(service.asyncio,'create_subprocess_exec',spawn)
    monkeypatch.setattr(service,'WALL_TIMEOUT_SECONDS',0.01)
    result=await service._execute(b'{}')
    assert result['status']=='timeout' and not result['graded']
    assert process.killed


@pytest.mark.asyncio
async def test_cancellation_kills_process(monkeypatch):
    process=SleepingProcess()
    async def spawn(*args,**kwargs):return process
    monkeypatch.setattr(service.asyncio,'create_subprocess_exec',spawn)
    task=asyncio.create_task(service._execute(b'{}'))
    await asyncio.sleep(0.01)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):await task
    assert process.killed


@pytest.mark.asyncio
async def test_concurrent_checks_are_bounded(monkeypatch):
    active=peak=0
    async def execute(payload):
        nonlocal active,peak
        active+=1;peak=max(active,peak)
        await asyncio.sleep(0.01)
        active-=1
        return {'status':'correct','graded':True,'correct':True}
    monkeypatch.setattr(service,'_execute',execute)
    results=await asyncio.gather(*(service.verify('probability',{'favorable':1,'total':2,'answer':'1/2'}) for _ in range(12)))
    assert all(r['status']=='correct' for r in results)
    assert peak==service.MAX_CONCURRENT_CHECKS


def test_math_authority_is_explicit_and_teaching_only():
    grants=TrustedDomainGrants()
    assert len(MATH_TOOL_NAMES)==6
    assert MATH_TOOL_NAMES <= grants.tools_for_domain('teaching')
    for name in MATH_TOOL_NAMES:
        assert grants.domains_for_tool(name)==frozenset({'teaching'})
    for domain in ('research','data','coding','unknown'):
        assert not (MATH_TOOL_NAMES & grants.tools_for_domain(domain))


def test_mcp_registration_rejects_unknown_outer_fields():
    from mcp_server.tools.math_verification import registered_math_tools

    tools=registered_math_tools()
    assert {tool.name for tool in tools}==MATH_TOOL_NAMES
    for tool in tools:
        assert tool.parameters['additionalProperties'] is False
        with pytest.raises(ValidationError) as error:
            tool.fn_metadata.validate_arguments({'unexpected':'discarding this would be a bug'})
        assert any(e['type']=='extra_forbidden' for e in error.value.errors())


@pytest.mark.asyncio
async def test_missing_dependency_is_ungraded(monkeypatch):
    def missing(_):raise service.PackageNotFoundError('sympy')
    monkeypatch.setattr(service, 'version', missing)
    result=await service.verify('probability', {'favorable':1,'total':2,'answer':'1/2'})
    assert result['status']=='unavailable'
    assert result['correct'] is None and result['graded'] is False


@pytest.mark.asyncio
async def test_queue_wait_is_bounded_and_does_not_start_an_extra_child(monkeypatch):
    loop=asyncio.get_running_loop()
    limit=asyncio.Semaphore(0)
    service._LIMITS[loop]=limit
    async def forbidden(*_):raise AssertionError('No slot; do not start a child')
    monkeypatch.setattr(service, '_execute', forbidden)
    monkeypatch.setattr(service, 'WALL_TIMEOUT_SECONDS', 0.01)
    try:
        result=await service.verify('probability', {'favorable':1,'total':2,'answer':'1/2'})
        assert result['status']=='timeout' and result['graded'] is False
        assert 'queue' in result['message']
    finally:
        del service._LIMITS[loop]


@pytest.mark.asyncio
@pytest.mark.parametrize('output,code', [(b'not json',0), (b'{}',0), (b'[]',0), (b'x'*32769,0), (b'',1)])
async def test_broken_worker_output_is_ungraded(monkeypatch, output, code):
    class BrokenProcess:
        returncode=code
        async def communicate(self, payload):return output,b''
    async def spawn(*args,**kwargs):return BrokenProcess()
    monkeypatch.setattr(service.asyncio, 'create_subprocess_exec', spawn)
    result=await service._execute(b'{}')
    assert result['status']=='inconclusive'
    assert result['correct'] is None and result['graded'] is False
