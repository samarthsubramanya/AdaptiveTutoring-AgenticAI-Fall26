import StudySummary from "../components/study/StudySummary";
import { useState } from "react";
import CollectionsWorkspace from "../components/study/CollectionsWorkspace";
import QuizWorkspace from "../components/study/QuizWorkspace";
import PlannerWorkspace from "../components/study/PlannerWorkspace";

export default function StudyWorkspace({ learnerId }: { learnerId: string }) {
  const [tab, setTab] = useState<"collections" | "quizzes" | "planner">(
    "collections",
  );
  const [initialCollection, setInitialCollection] = useState("");
  function openQuiz(id: string) {
    setInitialCollection(id);
    setTab("quizzes");
  }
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
        <button
          className={tab === "planner" ? "active" : ""}
          aria-current={tab === "planner" ? "page" : undefined}
          onClick={() => setTab("planner")}
        >
          Weekly planner
        </button>
      </nav>
      <StudySummary learnerId={learnerId} section={tab} />
      {tab === "collections" && (
        <CollectionsWorkspace learnerId={learnerId} openQuiz={openQuiz} />
      )}
      {tab === "quizzes" && (
        <QuizWorkspace
          key={initialCollection}
          learnerId={learnerId}
          initialCollectionId={initialCollection}
        />
      )}
      {tab === "planner" && (
        <PlannerWorkspace learnerId={learnerId} openQuiz={openQuiz} />
      )}
    </>
  );
}
