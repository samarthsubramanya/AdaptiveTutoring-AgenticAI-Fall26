"""Exact supported-subject checks executed only in the bounded child process."""
import re
import sympy as sp
from math_verification.parser import expression, rational, expanded_form, MathInputError, UnsupportedMath

class InconclusiveMath(Exception):
    pass
GEOMETRY_PARAMS = {'rectangle_area': ('width', 'height'), 'rectangle_perimeter': ('width', 'height'), 'triangle_area': ('base', 'height'), 'circle_area': ('radius',), 'circle_circumference': ('radius',), 'pythagoras_hypotenuse': ('a', 'b'), 'pythagoras_leg': ('hypotenuse', 'leg'), 'triangle_angle': ('angle_a', 'angle_b'), 'distance': ('x1', 'y1', 'x2', 'y2'), 'midpoint': ('x1', 'y1', 'x2', 'y2'), 'slope': ('x1', 'y1', 'x2', 'y2')}
EMPTY = {'empty', 'none', 'no real solutions', 'no real solution', '{}', '∅', 'no solution', 'no solutions'}
ALL_REAL = {'r', 'reals', 'all real numbers', '(-inf, inf)', '(-inf,inf)'}

def verdict(status, message, **evidence):
    return {'status': status, 'graded': status in {'correct', 'incorrect', 'needs_form'}, 'correct': status == 'correct' if status in {'correct', 'incorrect', 'needs_form'} else None, 'message': message, **evidence}

def numeric_match(answer, expected, places=None):
    given = expression(answer, numeric=True)
    difference = sp.simplify(given - expected)
    if difference == 0:
        return (True, {'normalized_answer': str(given), 'comparison': 'exact', 'residual': '0'})
    if places is not None:
        tolerance = sp.Rational(1, 2 * 10 ** places)
        within = sp.Abs(difference) <= tolerance
        if within not in (sp.S.true, sp.S.false):
            raise InconclusiveMath('Decimal comparison was inconclusive.')
        return (bool(within), {'normalized_answer': str(given), 'comparison': 'absolute_decimal_tolerance', 'decimal_places': places, 'absolute_tolerance': str(tolerance), 'residual': str(difference)})
    if difference.is_zero is None:
        raise InconclusiveMath('Exact equality could not be established.')
    return (False, {'normalized_answer': str(given), 'comparison': 'exact', 'residual': str(difference)})

def number_verdict(spec, expected, **evidence):
    match, comparison = numeric_match(spec.answer, expected, spec.decimal_places)
    return verdict('correct' if match else 'incorrect', 'Answer matches the mathematical specification.' if match else 'Answer does not match the requested mathematical specification.', expected=str(expected), **comparison, **evidence)

def parse_set(answer, variable='x', *, intervals=False):
    text = answer.strip().replace('−', '-').replace('∞', 'inf')
    if text.lower() in EMPTY:
        return sp.S.EmptySet
    if text.lower() in ALL_REAL:
        return sp.S.Reals

    def endpoint(value):
        if value.strip().lower() in {'inf', '+inf'}:
            return sp.oo
        if value.strip().lower() == '-inf':
            return -sp.oo
        return expression(value, variable, numeric=True)
    if not intervals:
        if text.startswith('{') or text.endswith('}'):
            if not (text.startswith('{') and text.endswith('}')):
                raise MathInputError('Root-set braces must be paired.')
            text = text[1:-1]
        parts = text.split(',')
        if len(parts) > 2:
            raise MathInputError('Supply at most two distinct roots, separated by commas.')
        values = []
        for part in parts:
            if '=' in part:
                name, part = part.split('=', 1)
                if name.strip() != variable:
                    raise MathInputError('The answer variable does not match the problem.')
            values.append(sp.simplify(expression(part, variable, numeric=True)))
        return sp.FiniteSet(*values)
    parts = re.split('\\s+[Uu]\\s+|∪', text)
    if len(parts) > 3:
        raise MathInputError('Use at most three interval components.')
    result = sp.S.EmptySet
    for part in parts:
        part = part.strip()
        if part.startswith('{') and part.endswith('}'):
            points = part[1:-1].split(',')
            if len(points) > 2:
                raise MathInputError('Use at most two isolated points per component.')
            result = result.union(sp.FiniteSet(*(expression(v, variable, numeric=True) for v in points)))
            continue
        if len(part) < 5 or part[0] not in '[(' or part[-1] not in '])' or (part.count(',') != 1):
            raise MathInputError('Use interval notation, such as [-4, inf) or (-inf, 2] U [3, inf).')
        low, high = map(endpoint, part[1:-1].split(','))
        if low > high or low == sp.oo or high == -sp.oo:
            raise MathInputError('Interval endpoints must be ordered.')
        if low == -sp.oo and part[0] != '(' or (high == sp.oo and part[-1] != ')'):
            raise MathInputError('Infinity must have an open endpoint.')
        result = result.union(sp.Interval(low, high, left_open=part[0] == '(', right_open=part[-1] == ')'))
    return result

def set_text(value):
    if value == sp.S.Reals:
        return 'R'
    if value == sp.S.EmptySet:
        return 'empty'
    if isinstance(value, sp.Union):
        return ' U '.join((set_text(v) for v in value.args))
    if isinstance(value, sp.FiniteSet):
        return '{' + ', '.join((str(v) for v in sorted(value))) + '}'
    if isinstance(value, sp.Interval):
        return ('(' if value.left_open else '[') + str(value.start).replace('-oo', '-inf') + ', ' + str(value.end).replace('oo', 'inf') + (')' if value.right_open else ']')
    raise InconclusiveMath('A complete supported solution set was not obtained.')

def is_factored(value, symbol):
    for factor in sp.Mul.make_args(value):
        if factor.is_Rational:
            continue
        base, power = factor.as_base_exp()
        if not power.is_Integer or power < 1:
            return False
        poly = sp.Poly(base, symbol, domain=sp.QQ)
        content, factors = sp.factor_list(poly)
        if len(factors) != 1 or factors[0][1] != 1:
            return False
    return True

def symbolic_target(spec):
    x = sp.Symbol(spec.variable, real=True)
    left = expression(spec.expression, spec.variable)
    if spec.operation == 'solve':
        right = expression(spec.rhs, spec.variable)
        poly = sp.Poly(left - right, x, domain=sp.QQ)
        if not poly.is_zero and poly.degree() > 2:
            raise UnsupportedMath('Equation solving is limited to constant, linear and quadratic real equations.')
        expected = sp.solveset(left - right, x, domain=sp.S.Reals)
        if expected not in (sp.S.Reals, sp.S.EmptySet) and (not isinstance(expected, sp.FiniteSet)):
            raise InconclusiveMath('A complete real root set could not be established.')
        return (expected, {'left': left, 'right': right, 'variable_symbol': x})
    sp.Poly(left, x, domain=sp.QQ)
    expected = {'simplify': sp.expand, 'expand': sp.expand, 'factor': sp.factor, 'differentiate': lambda v: sp.diff(v, x)}[spec.operation](left)
    return (expected, {'variable_symbol': x})

def symbolic_answer(spec, expected, context):
    if spec.operation == 'solve':
        given = parse_set(spec.answer, spec.variable)
        correct = given == expected
        residuals = [str(sp.simplify((context['left'] - context['right']).subs(context['variable_symbol'], v))) for v in given] if isinstance(given, sp.FiniteSet) else []
        return verdict('correct' if correct else 'incorrect', 'Compared the complete real solution set.', expected=set_text(expected), normalized_answer=set_text(given), substitution_residuals=residuals, comparison='complete_set')
    given = expression(spec.answer, spec.variable)
    equivalent = sp.expand(given - expected) == 0
    if equivalent and spec.operation in {'factor', 'expand'}:
        form_ok = is_factored(given, context['variable_symbol']) if spec.operation == 'factor' else given == sp.expand(given) and expanded_form(spec.answer, spec.variable)
        if not form_ok:
            return verdict('needs_form', 'Equivalent polynomial, but not in the requested fully factored/expanded form.', expected=str(expected), equivalent=True, normalized_answer=str(given))
    return verdict('correct' if equivalent else 'incorrect', 'Compared exact polynomial coefficients over the rationals.', expected=str(expected), equivalent=equivalent, normalized_answer=str(given))

def inequality_target(spec):
    x = sp.Symbol(spec.variable, real=True)
    left = expression(spec.expression, spec.variable)
    right = expression(spec.rhs, spec.variable)
    poly = sp.Poly(left - right, x, domain=sp.QQ)
    if not poly.is_zero and poly.degree() > 2:
        raise UnsupportedMath('Inequalities are limited to constant, linear and quadratic polynomials.')
    relation = {'<': sp.Lt, '<=': sp.Le, '>': sp.Gt, '>=': sp.Ge}[spec.relation](left, right)
    result = sp.solve_univariate_inequality(relation, x, relational=False)
    set_text(result)
    return (result, {})

def statistics_target(spec):
    data = [rational(v) for v in spec.values]
    n = len(data)
    ordered = sorted(data)
    mean = sum(data) / n
    if spec.metric in {'variance', 'standard_deviation'} and spec.convention is None:
        raise MathInputError('Specify population or sample for variance and standard deviation; no convention is assumed.')
    if spec.convention == 'sample' and spec.metric in {'variance', 'standard_deviation'} and (n < 2):
        raise MathInputError('Sample variance/standard deviation requires at least two observations.')
    ss = sum(((v - mean) ** 2 for v in data))
    divisor = n - 1 if spec.convention == 'sample' else n
    expected = {'mean': mean, 'median': ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2, 'range': ordered[-1] - ordered[0]}
    if spec.metric == 'variance':
        target = ss / divisor
    elif spec.metric == 'standard_deviation':
        target = sp.sqrt(ss / divisor)
    else:
        target = expected[spec.metric]
    return (target, {'observations': n, 'metric': spec.metric, 'convention': spec.convention, 'mean': str(mean), 'sum_squared_deviations': str(ss), 'divisor': divisor if spec.metric in {'variance', 'standard_deviation'} else None})

def pair(answer):
    text = answer.strip()
    if text.startswith('('):
        if not text.endswith(')'):
            raise MathInputError('Pair parentheses must be balanced.')
        text = text[1:-1]
    parts = text.split(',')
    if len(parts) != 2:
        raise MathInputError('Give a pair as (x, y) or x=value, y=value.')
    if all(('=' in part for part in parts)):
        named = {}
        for part in parts:
            name, value = part.split('=', 1)
            if name.strip() in named:
                raise MathInputError('A coordinate was repeated.')
            named[name.strip()] = value
        if set(named) != {'x', 'y'}:
            raise MathInputError('Supply exactly x and y.')
        parts = [named['x'], named['y']]
    return tuple((expression(v, numeric=True) for v in parts))

def linear_target(spec):
    rows = [(rational(e.a), rational(e.b), rational(e.c)) for e in spec.equations]
    a = sp.Matrix([[r[0], r[1]] for r in rows])
    b = sp.Matrix([r[2] for r in rows])
    rank = a.rank()
    classification = 'none' if rank < a.row_join(b).rank() else 'unique' if rank == 2 else 'infinite'
    target = tuple(a.inv() * b) if classification == 'unique' else None
    return (target, {'rows': rows, 'classification': classification})

def linear_answer(spec, target, context):
    text = spec.answer.strip().lower()
    classification = context['classification']
    if text in EMPTY or text in {'infinite', 'infinitely many', 'infinitely many solutions'}:
        supplied = 'none' if text in EMPTY else 'infinite'
        return verdict('correct' if supplied == classification else 'incorrect', 'Checked the system classification; no parametrized-family proof is implied.', expected_classification=classification, verification_target='classification')
    x, y = pair(spec.answer)
    residuals = [sp.simplify(a * x + b * y - c) for a, b, c in context['rows']]
    satisfies = all((v == 0 for v in residuals))
    if classification == 'infinite' and satisfies:
        return verdict('incomplete', 'This pair satisfies both equations but does not describe the infinitely many solutions.', expected_classification=classification, candidate_satisfies=True, residuals=list(map(str, residuals)))
    return verdict('correct' if satisfies else 'incorrect', 'Substituted the pair into both original equations.', expected_classification=classification, expected_pair=list(map(str, target)) if target is not None else None, residuals=list(map(str, residuals)), verification_target='complete_pair' if classification == 'unique' else 'candidate_pair')

def geometry_target(spec):
    keys = GEOMETRY_PARAMS[spec.kind]
    if set(spec.params) != set(keys):
        raise MathInputError('Required geometry parameters: ' + ', '.join(keys))
    v = {key: rational(value) for key, value in spec.params.items()}
    positive = {'width', 'height', 'base', 'radius', 'a', 'b', 'hypotenuse', 'leg', 'angle_a', 'angle_b'}
    if any((v[key] <= 0 for key in v if key in positive)):
        raise MathInputError('Lengths and supplied triangle angles must be positive.')
    k = spec.kind
    if k == 'rectangle_area':
        result = v['width'] * v['height']
    elif k == 'rectangle_perimeter':
        result = 2 * (v['width'] + v['height'])
    elif k == 'triangle_area':
        result = v['base'] * v['height'] / 2
    elif k == 'circle_area':
        result = sp.pi * v['radius'] ** 2
    elif k == 'circle_circumference':
        result = 2 * sp.pi * v['radius']
    elif k == 'pythagoras_hypotenuse':
        result = sp.sqrt(v['a'] ** 2 + v['b'] ** 2)
    elif k == 'pythagoras_leg':
        if v['hypotenuse'] <= v['leg']:
            raise MathInputError('The hypotenuse must exceed the supplied leg.')
        result = sp.sqrt(v['hypotenuse'] ** 2 - v['leg'] ** 2)
    elif k == 'triangle_angle':
        result = 180 - v['angle_a'] - v['angle_b']
        if result <= 0:
            raise MathInputError('The two given angles must sum to less than 180 degrees.')
    else:
        dx, dy = (v['x2'] - v['x1'], v['y2'] - v['y1'])
        if k == 'distance':
            result = sp.sqrt(dx ** 2 + dy ** 2)
        elif k == 'midpoint':
            result = ((v['x1'] + v['x2']) / 2, (v['y1'] + v['y2']) / 2)
        else:
            if dx == 0 and dy == 0:
                raise MathInputError('Coincident points do not determine a line or its slope.')
            result = None if dx == 0 else dy / dx
    return (result, {'kind': k, 'assumptions': 'planar Euclidean geometry; supplied measurements are assumed correct'})

def geometry_answer(spec, target, context):
    if spec.kind == 'midpoint':
        values = pair(spec.answer)
        comparisons = [numeric_match(str(value), expected, spec.decimal_places) for value, expected in zip(values, target)]
        return verdict('correct' if all((v[0] for v in comparisons)) else 'incorrect', 'Compared both coordinates.', expected=list(map(str, target)), coordinate_checks=[v[1] for v in comparisons], **context)
    if target is None:
        if spec.answer.strip().lower() in {'undefined', 'vertical', 'undefined slope'}:
            return verdict('correct', 'A vertical line has undefined slope.', expected='undefined', **context)
        expression(spec.answer, numeric=True)
        return verdict('incorrect', 'A vertical line has undefined slope.', expected='undefined', **context)
    return number_verdict(spec, target, **context)

def probability_target(spec):
    if spec.favorable > spec.total:
        raise MathInputError('Favorable outcomes cannot exceed total outcomes.')
    return (sp.Rational(spec.favorable, spec.total), {'assumptions': 'Provided counts are correct and elementary outcomes are equally likely; event modeling is not verified.'})
TARGETS = {'symbolic': symbolic_target, 'inequality': inequality_target, 'statistics': statistics_target, 'linear_system': linear_target, 'geometry': geometry_target, 'probability': probability_target}

def run_check(kind, spec):
    try:
        target, context = TARGETS[kind](spec)
    except UnsupportedMath as exc:
        return verdict('unsupported', str(exc))
    except MathInputError as exc:
        return verdict('invalid_problem', str(exc))
    except (NotImplementedError, InconclusiveMath):
        return verdict('inconclusive', 'The mathematical target could not be established; no grade was assigned.')
    try:
        if kind == 'symbolic':
            return symbolic_answer(spec, target, context)
        if kind == 'inequality':
            given = parse_set(spec.answer, spec.variable, intervals=True)
            return verdict('correct' if given == target else 'incorrect', 'Compared the complete real interval set, including endpoints.', expected=set_text(target), normalized_answer=set_text(given), comparison='complete_set')
        if kind == 'linear_system':
            return linear_answer(spec, target, context)
        if kind == 'geometry':
            return geometry_answer(spec, target, context)
        return number_verdict(spec, target, **context)
    except MathInputError as exc:
        return verdict('invalid_input', str(exc))
    except (NotImplementedError, InconclusiveMath):
        return verdict('inconclusive', 'Answer comparison was inconclusive; no grade was assigned.')
