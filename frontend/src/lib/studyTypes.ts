export type StudyProblem = {
  id: string;
  skill: string;
  topic: string;
  topic_label: string;
  prompt: string;
  answer_format: string;
  unavailable?: boolean;
};
export type StudyCatalog = {
  items: StudyProblem[];
  total: number;
  topics: { id: string; label: string; skill: string; count: number }[];
  skills: string[];
};
export type CollectionInput = {
  title: string;
  description: string;
  tags: string[];
  item_ids: string[];
};
export type Collection = CollectionInput & {
  id: string;
  items: StudyProblem[];
  archived: boolean;
  revision: number;
  created: string;
  updated: string;
};
export type StudyRun = <T>(operation: () => Promise<T>) => Promise<T | null>;

export type QuizScore = {
  correct: number;
  incorrect: number;
  unanswered: number;
  percent: number;
};
export type QuizSummary = {
  id: string;
  collection_id: string;
  title: string;
  status: "active" | "completed" | "expired" | "abandoned";
  revision: number;
  total: number;
  answered: number;
  created: string;
  ended: string | null;
  deadline: string | null;
  server_time: string;
  remaining_seconds: number | null;
  score?: QuizScore;
  scope: string;
};
export type QuizItem = StudyProblem & {
  answer: string;
  answered: boolean;
  verification?: {
    status: string;
    message?: string;
    solution?: string;
    feedback?: string;
  } | null;
};
export type StudyQuiz = QuizSummary & {
  items: QuizItem[];
  topics?: {
    topic: string;
    total: number;
    correct: number;
    unanswered: number;
  }[];
};

export type StudyTask = {
  id: string;
  collection_id: string;
  collection_title: string;
  collection_archived: boolean;
  day: number;
  date: string;
  minutes: number;
  note: string;
  completed: boolean;
  completed_at: string | null;
  completion_source: "self_report" | "quiz" | null;
  quiz_id: string | null;
};
export type TaskInput = {
  collection_id: string;
  day: number;
  minutes: number;
  note: string;
};
export type StudyPlan = {
  id: string;
  title: string;
  week_start: string;
  revision: number;
  tasks: StudyTask[];
  summary: {
    tasks: number;
    completed: number;
    planned_minutes: number;
    completed_planned_minutes: number;
    remaining_planned_minutes: number;
    active_days: number;
  };
  days: {
    day: number;
    date: string;
    tasks: number;
    completed: number;
    planned_minutes: number;
  }[];
  scope: string;
};

export type StudyOverview = {
  collections: { active: number; archived: number };
  quizzes: {
    active: number;
    completed: number;
    expired: number;
    abandoned: number;
  };
  planning: {
    weeks: number;
    sessions: number;
    completed_sessions: number;
    planned_minutes: number;
    completed_target_minutes: number;
  };
  performance: {
    window_limit: number;
    quizzes: number;
    questions: number;
    correct: number;
    percent: number | null;
    topics: {
      topic: string;
      total: number;
      correct: number;
      unanswered: number;
    }[];
  };
  trend: {
    id: string;
    title: string;
    ended: string;
    status: string;
    percent: number;
  }[];
  scope: string;
};
