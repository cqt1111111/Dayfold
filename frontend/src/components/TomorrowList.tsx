import type { ClosureItem } from "../types/closure";

interface TomorrowListProps {
  items: ClosureItem[];
}

export function TomorrowList({ items }: TomorrowListProps) {
  if (items.length === 0) {
    return null;
  }

  return (
    <section className="plan-section" aria-labelledby="tomorrow-title">
      <p className="section-kicker" id="tomorrow-title">
        留给明天
      </p>
      <ul className="quiet-list">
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
