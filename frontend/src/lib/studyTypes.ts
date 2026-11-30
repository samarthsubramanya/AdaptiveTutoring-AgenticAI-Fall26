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
