import { PrimaryButton } from "../components/PrimaryButton";

interface ClosureViewProps {
  onDone: () => void;
}

export function ClosureView({ onDone }: ClosureViewProps) {
  return (
    <main className="app-shell app-shell--center stage-enter">
      <p className="time-mark">23:40</p>
      <p className="closure-line">今天到这里就好。</p>
      <PrimaryButton onClick={onDone}>今天收工</PrimaryButton>
    </main>
  );
}
