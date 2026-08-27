import type { ClosureAnalyzeResponse } from "../types/closure";

type DirectClosureCtaPlan = Pick<ClosureAnalyzeResponse, "close_now" | "needs_attention">;

export function getDirectClosureCta(plan: DirectClosureCtaPlan): "我知道了" | "今天收工" {
  return plan.needs_attention !== null && plan.close_now === null ? "我知道了" : "今天收工";
}
