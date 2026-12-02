"""Construct allowed SymPy nodes from Python AST; never evaluate submitted code."""
import ast
import re
import sympy as sp

class MathInputError(ValueError):
    pass

class UnsupportedMath(MathInputError):
    pass

_LITERAL = re.compile(r'(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z')

def expression(text: str, variable: str = 'x', *, numeric: bool = False):
    if not isinstance(text, str) or not text.strip() or len(text) > 300:
        raise MathInputError('Use an expression of 1-300 characters.')
    source = text.strip().replace('^', '**').replace('−', '-').replace('π', 'pi')
    try:
        tree = ast.parse(source, mode='eval')
    except (SyntaxError, ValueError, RecursionError):
        raise MathInputError('Use explicit multiplication and ordinary mathematical parentheses.') from None
    nodes = list(ast.walk(tree))
    if len(nodes) > 80:
        raise MathInputError('Expression exceeds the 80-node complexity limit.')
    symbol = sp.Symbol(variable, real=True)

    def visit(node, depth=0):
        if depth > 12:
            raise MathInputError('Expression nesting exceeds the limit.')
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            literal = ast.get_source_segment(source, node)
            # Reject scientific literals before Rational can construct enormous powers of ten.
            if len(literal) > 24 or not _LITERAL.fullmatch(literal):
                raise MathInputError('Use bounded integers or decimal literals, not scientific notation.')
            value, degree = sp.Rational(literal), 0
            if abs(value) > 1_000_000:
                raise MathInputError('Numeric literals must have magnitude at most 1,000,000.')
        elif isinstance(node, ast.Name) and node.id == variable and not numeric:
            value, degree = symbol, 1
        elif isinstance(node, ast.Name) and node.id == 'pi' and numeric:
            value, degree = sp.pi, 0
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value, degree = visit(node.operand, depth+1)
            if isinstance(node.op, ast.USub): value = -value
        elif isinstance(node, ast.BinOp):
            left, dl = visit(node.left, depth+1)
            right, dr = visit(node.right, depth+1)
            if isinstance(node.op, (ast.Add, ast.Sub)):
                value = left + right if isinstance(node.op, ast.Add) else left - right
                degree = max(dl, dr)
            elif isinstance(node.op, ast.Mult):
                degree = dl + dr
                if degree > 8: raise UnsupportedMath('Polynomial degree is limited to eight.')
                value = left * right
            elif isinstance(node.op, ast.Div):
                if dr or right == 0 or (not numeric and not right.is_Rational):
                    raise MathInputError('Division requires a nonzero numeric constant denominator.')
                value, degree = left/right, dl
            elif isinstance(node.op, ast.Pow):
                if not right.is_Integer or not 0 <= right <= 6:
                    raise MathInputError('Powers must be integer constants from zero to six.')
                degree = dl*int(right)
                if degree > 8: raise UnsupportedMath('Polynomial degree is limited to eight.')
                if left.is_Rational and max(abs(int(left.p)).bit_length(),int(left.q).bit_length())*int(right)>256:
                    raise MathInputError('Power exceeds the numeric computation limit.')
                value = left**right
            else:
                raise MathInputError('Only +, -, *, / and bounded integer powers are accepted.')
        elif numeric and isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'sqrt' and len(node.args)==1 and not node.keywords:
            radicand, _ = visit(node.args[0], depth+1)
            if not radicand.is_Rational or not 0 <= radicand <= 1_000_000:
                raise MathInputError('sqrt requires a nonnegative bounded rational constant.')
            value, degree = sp.sqrt(radicand), 0
        else:
            raise MathInputError('Unsupported syntax. Functions, attributes, indexing and code execution are not accepted; numeric answers may use sqrt and pi.')
        if value.is_Rational and max(abs(int(value.p)).bit_length(),int(value.q).bit_length())>256:
            raise MathInputError('Numeric value exceeds the 256-bit limit.')
        if value.is_finite is not True or (numeric and value.is_real is not True):
            raise MathInputError('Use finite real values.')
        return value, degree
    return visit(tree.body)[0]

def rational(text):
    value = expression(text, numeric=True)
    if not value.is_Rational or abs(value)>1_000_000:
        raise MathInputError('Problem data must be bounded rational numbers.')
    return value


def expanded_form(text, variable='x'):
    """Preserve distribution evidence that SymPy's eager arithmetic can erase.

    Only inspect inputs already accepted by expression(); never execute the AST.
    Numeric coefficient arithmetic and products of monomials are permitted.
    """
    tree = ast.parse(text.strip().replace('^', '**').replace('−', '-'), mode='eval')

    def symbolic_sum(node):
        return any(
            isinstance(part, ast.BinOp)
            and isinstance(part.op, (ast.Add, ast.Sub))
            and any(isinstance(term, ast.Name) and term.id == variable for term in ast.walk(part))
            for part in ast.walk(node)
        )

    for node in ast.walk(tree):
        if not isinstance(node, ast.BinOp):
            continue
        if isinstance(node.op, ast.Mult) and (symbolic_sum(node.left) or symbolic_sum(node.right)):
            return False
        if isinstance(node.op, ast.Div) and symbolic_sum(node.left):
            return False
        if isinstance(node.op, ast.Pow) and symbolic_sum(node.left):
            exponent = expression(ast.unparse(node.right), numeric=True)
            if exponent > 1:
                return False
    return True
