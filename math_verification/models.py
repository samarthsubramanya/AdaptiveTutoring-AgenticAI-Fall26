"""Closed input contracts shared by MCP and the isolated verifier process."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints

Text = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=300)]
Number = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=80)]
Variable = Literal['x', 'y', 't']

class Spec(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    answer: Text

class Symbolic(Spec):
    operation: Literal['solve', 'simplify', 'expand', 'factor', 'differentiate']
    expression: Text
    rhs: Text = '0'
    variable: Variable = 'x'

class Inequality(Spec):
    expression: Text
    relation: Literal['<', '<=', '>', '>=']
    rhs: Text = '0'
    variable: Variable = 'x'

class NumericSpec(Spec):
    # Opt-in, absolute half-unit in the last stated decimal place; exact by default.
    decimal_places: Annotated[StrictInt, Field(ge=1, le=10)] | None = None

class Statistics(NumericSpec):
    values: Annotated[list[Number], Field(min_length=1, max_length=100)]
    metric: Literal['mean', 'median', 'range', 'variance', 'standard_deviation']
    convention: Literal['population', 'sample'] | None = None

class Equation(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    a: Number
    b: Number
    c: Number

class LinearSystem(Spec):
    equations: Annotated[list[Equation], Field(min_length=2, max_length=2)]

class Geometry(NumericSpec):
    kind: Literal['rectangle_area', 'rectangle_perimeter', 'triangle_area', 'circle_area',
                  'circle_circumference', 'pythagoras_hypotenuse', 'pythagoras_leg',
                  'triangle_angle', 'distance', 'midpoint', 'slope']
    params: Annotated[dict[str, Number], Field(min_length=1, max_length=4)]

class Probability(NumericSpec):
    favorable: Annotated[StrictInt, Field(ge=0, le=1_000_000)]
    total: Annotated[StrictInt, Field(ge=1, le=1_000_000)]

MODELS = {'symbolic': Symbolic, 'inequality': Inequality, 'statistics': Statistics,
          'linear_system': LinearSystem, 'geometry': Geometry, 'probability': Probability}
