export type MethodRole = "worker" | "supervisor";
export type MethodHealth = "ok" | "warning" | "error";
export type LibraryIssue = {
  role: MethodRole;
  skill: string;
  code: string;
  message: string;
  severity: "error" | "warning";
};
export type LibraryMethod = {
  id: string;
  role: MethodRole;
  domain: string;
  name: string;
  description: string;
  valid: boolean;
  status: MethodHealth;
  related: string[];
  tool_limits: Record<string, number>;
  instruction_characters: number;
  issues: LibraryIssue[];
};
export type LibraryPage = {
  items: LibraryMethod[];
  total: number;
  offset: number;
  limit: number;
  domains: string[];
  audit: {
    ok: boolean;
    complete: boolean;
    checked: number;
    valid: number;
    errors: number;
    warnings: number;
  };
};
export type MethodInspection = {
  found: boolean;
  complete: boolean;
  method: LibraryMethod | null;
  related: { id: string; name: string; available: boolean }[];
  referenced_by: string[];
  authority_changed: boolean;
};
