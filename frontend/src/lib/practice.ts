/** Generate practice inputs only. Grades always come from the server checker. */
export type InequalityKind = "mixed" | "linear" | "quadratic";
const integer = (min: number, max: number) => {
  const draw = crypto.getRandomValues(new Uint32Array(1))[0] / 2 ** 32;
  return min + Math.floor(draw * (max - min + 1));
};

export function nextStatistics(previous: string): string {
  const old = previous
    .split(/[\s,;]+/)
    .filter(Boolean)
    .join(", ");
  for (;;) {
    const values = Array.from({ length: integer(4, 9) }, () =>
      integer(-12, 30),
    );
    const next = values.join(", ");
    if (next !== old && new Set(values).size > 1) return next;
  }
}

export function nextInequality(
  previous: { expression: string; relation: string; rhs: string },
  kind: InequalityKind,
) {
  for (;;) {
    const relation = ["<", "<=", ">", ">="][integer(0, 3)];
    const quadratic =
      kind === "quadratic" || (kind === "mixed" && integer(0, 1) === 1);
    let expression: string;
    let rhs: string;
    if (quadratic) {
      // Distinct integer roots give clear bounded/unbounded interval practice.
      const left = integer(-10, 6);
      const right = left + integer(1, 8);
      const a = integer(1, 4) * (integer(0, 1) ? 1 : -1);
      expression = `${a}*x^2 + ${-a * (left + right)}*x + ${a * left * right}`;
      rhs = "0";
    } else {
      const a = integer(1, 9) * (integer(0, 1) ? 1 : -1);
      const b = integer(-15, 15);
      expression = `${a}*x + ${b}`;
      rhs = String(a * integer(-10, 10) + b);
    }
    expression = expression.replace(/\+ -/g, "- ");
    const next = { expression, relation, rhs };
    if (JSON.stringify(next) !== JSON.stringify(previous)) return next;
  }
}
