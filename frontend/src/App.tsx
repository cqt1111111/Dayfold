import { useState } from "react";

import { analyzeClosure, completeClosure } from "./api/closure";
import { AnalyzingView } from "./views/AnalyzingView";
import { CaptureView } from "./views/CaptureView";
import { ClosureView } from "./views/ClosureView";
import { DoneView } from "./views/DoneView";
import { PlanView } from "./views/PlanView";
import type { AppStage, ClosureAnalyzeResponse } from "./types/closure";

export default function App() {
  const [stage, setStage] = useState<AppStage>("capture");
  const [brainDump, setBrainDump] = useState("");
  const [plan, setPlan] = useState<ClosureAnalyzeResponse | null>(null);
  const [completing, setCompleting] = useState(false);
  const [error, setError] = useState(false);

  async function handleAnalyze() {
    if (!brainDump.trim()) {
      return;
    }

    setError(false);
    setStage("analyzing");
    try {
      const response = await analyzeClosure(brainDump.trim());
      setPlan(response);
      setStage("plan");
    } catch {
      setStage("capture");
      setError(true);
    }
  }

  async function handleCompleteCloseNow() {
    if (!plan) {
      return;
    }

    setCompleting(true);
    try {
      await completeClosure(plan.session_id);
      setStage("closure");
    } catch {
      setError(true);
    } finally {
      setCompleting(false);
    }
  }

  function handleRestart() {
    setStage("capture");
    setBrainDump("");
    setPlan(null);
    setError(false);
  }

  if (stage === "analyzing") {
    return <AnalyzingView />;
  }

  if (stage === "plan" && plan) {
    return (
      <PlanView
        plan={plan}
        completing={completing}
        onCloseNowComplete={handleCompleteCloseNow}
        onClosure={() => setStage("closure")}
      />
    );
  }

  if (stage === "closure") {
    return <ClosureView onDone={() => setStage("done")} />;
  }

  if (stage === "done") {
    return <DoneView onRestart={handleRestart} />;
  }

  return (
    <CaptureView
      brainDump={brainDump}
      error={error}
      onBrainDumpChange={setBrainDump}
      onSubmit={handleAnalyze}
      onRetry={handleAnalyze}
    />
  );
}
