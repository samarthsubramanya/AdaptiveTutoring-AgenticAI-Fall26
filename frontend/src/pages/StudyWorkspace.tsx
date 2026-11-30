import { useState } from "react";
import CollectionsWorkspace from "../components/study/CollectionsWorkspace";
import QuizWorkspace from "../components/study/QuizWorkspace";

export default function StudyWorkspace({ learnerId }: { learnerId: string }) {
  const [tab, setTab] = useState<"collections" | "quizzes">("collections");
  return (
    <>
      <nav className="study-tabs" aria-label="Study workspace sections">
        <button
          className={tab === "collections" ? "active" : ""}
          aria-current={tab === "collections" ? "page" : undefined}
          onClick={() => setTab("collections")}
        >
          Collections
        </button>
        <button
          className={tab === "quizzes" ? "active" : ""}
          aria-current={tab === "quizzes" ? "page" : undefined}
          onClick={() => setTab("quizzes")}
        >
          Self-check quizzes
        </button>
      </nav>
      {tab === "collections" && <CollectionsWorkspace learnerId={learnerId} />}
      {tab === "quizzes" && <QuizWorkspace learnerId={learnerId} />}
    </>
  );
}
