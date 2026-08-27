import type { ClosureItem } from "../types/closure";

interface LetGoListProps {
  items: ClosureItem[];
}

export function LetGoList({ items }: LetGoListProps) {
  if (items.length === 0) {
    return null;
  }

  return (
    <section className="plan-section" aria-labelledby="let-go-title">
      <p className="section-kicker" id="let-go-title">
        这些，今晚可以放下
      </p>
      <ul className="quiet-list quiet-list--soft">
        {items.map((item) => (
          <li key={`${item.title}-${item.reason}`}>
            <strong>{item.title}</strong>
            <span>{item.reason}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
