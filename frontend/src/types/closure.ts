export type AppStage = "capture" | "analyzing" | "plan" | "closure" | "done";

export interface ClosureItem {
  title: string;
  reason: string;
}

export interface CloseNowItem extends ClosureItem {
  estimated_minutes: number;
}

export interface ClosurePlan {
  summary: string;
  close_now: CloseNowItem | null;
  needs_attention: ClosureItem | null;
  tomorrow: ClosureItem[];
  let_go: ClosureItem[];
  closure_message: string;
}

export interface ClosureAnalyzeResponse extends ClosurePlan {
  session_id: string;
}
