import { PrimaryButton } from "../components/PrimaryButton";

interface DoneViewProps {
  onRestart: () => void;
}

export function DoneView({ onRestart }: DoneViewProps) {
  return (
    <main className="app-shell app-shell--done stage-enter">
      <p className="time-mark">23:40</p>
      <h1>今天收工了。</h1>
      <p className="done-copy">
        剩下的，
        <br />
        明天再说。
      </p>
      <p className="good-night">晚安。</p>
      <PrimaryButton quiet onClick={onRestart}>
        重新开始
      </PrimaryButton>
    </main>
  );
}
