import type { ClosureItem } from "../types/closure";

interface NeedsAttentionProps {
  item: ClosureItem | null;
}

export function NeedsAttention({ item }: NeedsAttentionProps) {
  if (!item) {
    return null;
  }

  return (
    <section className="plan-section needs-attention-section" aria-labelledby="needs-attention-title">
      <p className="section-kicker" id="needs-attention-title">
        这个，今晚不能假装收好
      </p>
      <div className="needs-attention">
        <strong>{item.title}</strong>
        <span>{item.reason}</span>
      </div>
    </section>
  );
}
