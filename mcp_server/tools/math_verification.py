"""Structured mathematical verification through bounded, isolated SymPy checks."""
from typing import Literal
from pydantic import ConfigDict, StrictInt, create_model
from math_verification.service import verify

async def verify_symbolic_answer(operation:Literal['solve','simplify','expand','factor','differentiate'], expression:str, answer:str, rhs:str='0', variable:Literal['x','y','t']='x') -> dict:
    """Verify a proposed algebra answer against a confirmed specification over the reals.

    Polynomials have rational coefficients and degree <=8; solve supports degree <=2.
    Use explicit *, fractions and ^/**. Solve answers must contain ALL real roots,
    comma-separated (sqrt constants allowed), 'empty', or 'R'. Factor over QQ and
    expanded-form requirements are checked separately from equivalence. No code is
    evaluated. This does not verify a natural-language translation or reasoning steps.
    """
    return await verify('symbolic',locals())

async def verify_inequality_answer(expression:str, relation:Literal['<','<=','>','>='], answer:str, rhs:str='0', variable:Literal['x','y','t']='x') -> dict:
    """Verify the COMPLETE real solution set of a constant/linear/quadratic inequality.

    Use interval notation, e.g. [-4, inf), (-inf, 2] U [3, inf), {0}, empty or R.
    Rational polynomial coefficients only; endpoints, missing intervals and equality
    boundaries are checked. Invalid/unsupported/inconclusive cases remain ungraded.
    """
    return await verify('inequality',locals())

async def verify_statistics_answer(values:list[str], metric:Literal['mean','median','range','variance','standard_deviation'], answer:str, convention:Literal['population','sample']|None=None, decimal_places:StrictInt|None=None) -> dict:
    """Independently verify descriptive statistics on 1-100 rational observations.

    Population/sample convention is REQUIRED for variance and standard deviation;
    sample requires n>=2. Exact by default (fractions and sqrt accepted). Only use
    decimal_places when rounding is requested; its absolute tolerance is half a unit
    in that decimal place. The response preserves the actual convention and divisor.
    """
    return await verify('statistics',locals())

async def verify_linear_system_answer(equations:list[dict[str,str]], answer:str) -> dict:
    """Check two equations a*x+b*y=c with exact rational coefficients.

    Give exactly two dictionaries containing a,b,c numeric strings. Answer a unique
    solution as (x,y) or x=value,y=value; 'no solutions' or 'infinitely many solutions'
    checks classification only. A valid pair in a dependent system is INCOMPLETE,
    not a complete solution set. Parametrized-family answers are not supported.
    """
    return await verify('linear_system',locals())

async def verify_geometry_answer(kind:Literal['rectangle_area','rectangle_perimeter','triangle_area','circle_area','circle_circumference','pythagoras_hypotenuse','pythagoras_leg','triangle_angle','distance','midpoint','slope'], params:dict[str,str], answer:str, decimal_places:StrictInt|None=None) -> dict:
    """Verify elementary planar geometry, with exact pi and numeric square roots.

    Parameters: rectangle width,height; triangle base,height; circle radius;
    hypotenuse a,b; missing leg hypotenuse,leg; third angle angle_a,angle_b;
    coordinates x1,y1,x2,y2. Midpoint answer is (x,y). Vertical slope is 'undefined';
    coincident points do not define a slope. Confirm a right triangle before using
    Pythagoras. Explicit decimal_places permits requested rounding only; units and
    diagram assumptions are not automatically verified.
    """
    return await verify('geometry',locals())

async def verify_probability_answer(favorable:StrictInt, total:StrictInt, answer:str, decimal_places:StrictInt|None=None) -> dict:
    """Verify favorable/total for equally likely outcomes, using exact rational arithmetic.

    Requires 0<=favorable<=total and total>0, each count <=1,000,000. Confirms the
    arithmetic given the counts, not the sample-space model or independence. For
    conditional probability the caller must first establish the appropriate counts.
    Exact by default; decimal_places enables only explicitly requested rounding.
    """
    return await verify('probability',locals())

MATH_TOOLS=(verify_symbolic_answer,verify_inequality_answer,verify_statistics_answer,
            verify_linear_system_answer,verify_geometry_answer,verify_probability_answer)
MATH_TOOL_NAMES=frozenset(tool.__name__ for tool in MATH_TOOLS)


def registered_math_tools():
    """Build tool registrations with strict outer arguments as well as strict specs.

    MCP's default generated argument model drops extra fields. Configure only these
    six registrations to reject them; do not change generic tools or global policy.
    The public MCPServer(tools=...) registration seam accepts these Tool objects.
    """
    from mcp.server.mcpserver.tools import Tool

    registered = []
    for function in MATH_TOOLS:
        tool = Tool.from_function(function)
        strict_arguments = create_model(
            f'{function.__name__}StrictArguments',
            __base__=tool.fn_metadata.arg_model,
            __config__=ConfigDict(extra='forbid', strict=True),
        )
        tool.fn_metadata.arg_model = strict_arguments
        tool.parameters = strict_arguments.model_json_schema(by_alias=True)
        registered.append(tool)
    return registered
