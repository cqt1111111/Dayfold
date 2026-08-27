import { CloseNowCard } from "../components/CloseNowCard";
import { LetGoList } from "../components/LetGoList";
import { NeedsAttention } from "../components/NeedsAttention";
import { PrimaryButton } from "../components/PrimaryButton";
import { TomorrowList } from "../components/TomorrowList";
import type { ClosureAnalyzeResponse } from "../types/closure";
import { getDirectClosureCta } from "./planViewCta";

interface PlanViewProps {
  plan: ClosureAnalyzeResponse;
  completing: boolean;
  onCloseNowComplete: () => void;
  onClosure: () => void;
}

export function PlanView({ plan, completing, onCloseNowComplete, onClosure }: PlanViewProps) {
  const canFinishDirectly = plan.close_now === null;
  const directClosureCta = getDirectClosureCta(plan);

  return (
    <main className="app-shell app-shell--plan stage-enter">
      {plan.close_now && (
        <CloseNowCard item={plan.close_now} onComplete={onCloseNowComplete} disabled={completing} />
      )}

      <NeedsAttention item={plan.needs_attention} />
      <TomorrowList items={plan.tomorrow} />
      <LetGoList items={plan.let_go} />

      <footer className="plan-footer">
        <p>{plan.closure_message || "今天到这里就好。"}</p>
        {canFinishDirectly && <PrimaryButton onClick={onClosure}>{directClosureCta}</PrimaryButton>}
      </footer>
    </main>
  );
}
