import type { ClosureAnalyzeResponse } from "../types/closure";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export async function analyzeClosure(brainDump: string): Promise<ClosureAnalyzeResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/closure/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      brain_dump: brainDump,
      current_time: "23:38",
      target_sleep_time: "00:00"
    })
  });

  if (!response.ok) {
    throw new Error("analyze failed");
  }

  return response.json();
}

export async function completeClosure(sessionId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/v1/closure/${sessionId}/complete`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ completed: true })
  });

  if (!response.ok) {
    throw new Error("complete failed");
  }
}
