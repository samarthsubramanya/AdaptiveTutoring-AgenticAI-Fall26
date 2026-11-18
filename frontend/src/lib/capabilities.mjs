/** URL and pagination helpers shared by the skill library and its checks. */
export function capabilityQuery({
  query = "",
  role = "",
  domain = "",
  status = "",
  offset = 0,
  limit = 12,
} = {}) {
  if (typeof query !== "string" || query.length > 200)
    throw new Error("Enter at most 200 search characters.");
  if (
    !Number.isInteger(offset) ||
    offset < 0 ||
    !Number.isInteger(limit) ||
    limit < 1 ||
    limit > 100
  )
    throw new Error("Invalid library page.");
  if (
    !["", "worker", "supervisor"].includes(role) ||
    !["", "ok", "warning", "error"].includes(status)
  )
    throw new Error("Invalid library filter.");
  if (typeof domain !== "string" || domain.length > 80)
    throw new Error("Invalid domain filter.");
  const parameters = new URLSearchParams({
    offset: String(offset),
    limit: String(limit),
  });
  if (query.trim()) parameters.set("q", query.trim());
  if (role) parameters.set("role", role);
  if (domain) parameters.set("domain", domain);
  if (status) parameters.set("status", status);
  return parameters.toString();
}

export function libraryRange(total, offset, limit) {
  const valid =
    Number.isInteger(total) &&
    total >= 0 &&
    Number.isInteger(offset) &&
    offset >= 0 &&
    Number.isInteger(limit) &&
    limit > 0;
  if (!valid) return { first: 0, last: 0, previous: false, next: false };
  return {
    first: offset < total ? offset + 1 : 0,
    last: offset < total ? Math.min(offset + limit, total) : 0,
    previous: offset > 0,
    next: offset + limit < total,
  };
}

export function methodHealthLabel(status) {
  return (
    { ok: "Checks passed", warning: "Review", error: "Needs attention" }[
      status
    ] || "Not checked"
  );
}
