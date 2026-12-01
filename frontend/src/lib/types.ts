export type RequestRecord = {
  request_id: string;
  query: string;
  status: string;
  result: Record<string, unknown> | null;
  error: string | null;
};
export type RequestSummary = {
  request_id: string;
  query: string;
  status: string;
  activity: string;
  task_count: number;
  active_tasks: number;
  waiting_tasks: number;
  completed_tasks: number;
  failed_tasks: number;
  timing: Record<string, string | number | null>;
};
export type Activity = {
  activity: string;
  task_count: number;
  completed_tasks: number;
  active_tasks: number;
  waiting_tasks: number;
  failed_tasks: number;
  tasks: {
    task_id: string;
    description: string | null;
    status: string;
    skills: string[];
    current_tool: string | null;
  }[];
};
