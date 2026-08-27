import { ErrorMessage } from "../components/ErrorMessage";
import { PrimaryButton } from "../components/PrimaryButton";

interface CaptureViewProps {
  brainDump: string;
  error: boolean;
  onBrainDumpChange: (value: string) => void;
  onSubmit: () => void;
  onRetry: () => void;
}

export function CaptureView({
  brainDump,
  error,
  onBrainDumpChange,
  onSubmit,
  onRetry
}: CaptureViewProps) {
  const remaining = 500 - brainDump.length;

  return (
    <main className="app-shell stage-enter">
      <p className="time-mark">23:38</p>
      <h1>今天还有什么，让你迟迟没有下线？</h1>
      <p className="subtext">不用整理，想到什么就写什么。</p>

      <label className="brain-dump-label" htmlFor="brain-dump">
        <textarea
          id="brain-dump"
          value={brainDump}
          maxLength={500}
          onChange={(event) => onBrainDumpChange(event.target.value)}
          placeholder="比如：还有消息没回、明天有事怕忘、想再刷一会儿……"
        />
      </label>
      <p className="counter">{remaining}</p>

      {error && <ErrorMessage onRetry={onRetry} />}

      <PrimaryButton onClick={onSubmit} disabled={brainDump.trim().length === 0}>
        帮我结束今天 →
      </PrimaryButton>
    </main>
  );
}
