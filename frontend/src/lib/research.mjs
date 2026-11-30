/** Terminal server states must stop polling, including after reconnecting. */
export function isTerminalStatus(status) {
  return ["completed", "failed", "cancelled"].includes(status);
}

/** A server-side cancellation is different from pausing browser polling. */
export async function cancelResearch(id, send) {
  if (typeof id !== "string" || !id)
    throw new Error("No research request is selected.");
  return send(
    "/requests/" + encodeURIComponent(id) + "/cancel",
    undefined,
    undefined,
    "POST",
  );
}
