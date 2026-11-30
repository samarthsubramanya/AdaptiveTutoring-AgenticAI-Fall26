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
