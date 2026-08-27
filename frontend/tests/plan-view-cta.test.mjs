import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../src/views/planViewCta.ts", import.meta.url), "utf8");
const outputText = source
  .replace(/import type .+;\n\n/, "")
  .replace(/type DirectClosureCtaPlan = .+;\n\n/, "")
  .replace(
    /export function getDirectClosureCta\(plan: DirectClosureCtaPlan\): "我知道了" \| "今天收工" \{/,
    "function getDirectClosureCta(plan) {",
  )
  .concat("\nmodule.exports = { getDirectClosureCta };\n");
const module = { exports: {} };

vm.runInNewContext(outputText, { exports: module.exports, module });

const { getDirectClosureCta } = module.exports;

test("needs_attention without close_now acknowledges instead of closing", () => {
  assert.equal(
    getDirectClosureCta({
      close_now: null,
      needs_attention: { title: "今晚截止的论文", reason: "不是几分钟能收尾的事。" },
    }),
    "我知道了",
  );
});

test("normal direct closure still uses finish copy", () => {
  assert.equal(getDirectClosureCta({ close_now: null, needs_attention: null }), "今天收工");
});
