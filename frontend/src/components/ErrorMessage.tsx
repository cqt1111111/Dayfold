import { PrimaryButton } from "./PrimaryButton";

interface ErrorMessageProps {
  onRetry: () => void;
}

export function ErrorMessage({ onRetry }: ErrorMessageProps) {
  return (
    <div className="error-message" role="alert">
      <p>刚刚没有整理成功。你写下来的这些事情仍然可以留到明天。</p>
      <PrimaryButton quiet onClick={onRetry}>
        再试一次
      </PrimaryButton>
    </div>
  );
}
