import type { CloseNowItem } from "../types/closure";
import { PrimaryButton } from "./PrimaryButton";

interface CloseNowCardProps {
  item: CloseNowItem;
  onComplete: () => void;
  disabled: boolean;
}

export function CloseNowCard({ item, onComplete, disabled }: CloseNowCardProps) {
  return (
    <section className="plan-section close-now-section" aria-labelledby="close-now-title">
      <p className="section-kicker" id="close-now-title">
        现在，只处理这一件
      </p>
      <div className="close-now-card">
        <h2>{item.title}</h2>
        <p className="minutes">约 {item.estimated_minutes} 分钟</p>
        <p>{item.reason}</p>
        <PrimaryButton onClick={onComplete} disabled={disabled}>
          我放好了
        </PrimaryButton>
      </div>
    </section>
  );
}
