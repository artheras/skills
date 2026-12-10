// Apache-2.0. Declarations for the dependency-free browser assets.
type AriaTaskStatus = "queued" | "running" | "failed" | "unverified" | "verified" | "unknown";
interface AriaTaskStep { id: string; title: string; status: AriaTaskStatus; detail?: string; canRetry?: boolean; }
declare const AriaTaskProgress: {
  render(root: Element, steps: AriaTaskStep[], options?: {
    variant?: "compact" | "brief"; onRetry?: (id: string) => void; retryPending?: boolean;
  }): HTMLHeadingElement;
};
type AriaDecisionModel =
  | { state: "draft"; action: string; destination: string; consequence: string; details?: { label: string; value: string }[] }
  | { state: "stale" | "unavailable" };
declare const AriaDecisionReview: {
  render(root: Element, model: AriaDecisionModel, options?: { onEdit?: () => void }): HTMLHeadingElement;
};
type AriaEvidenceCheck =
  | { title: string; status: "passed" | "failed"; source: string; detail?: string }
  | { title: string; status: "not_run" | "unavailable"; source?: string; detail?: string };
type AriaEvidenceModel =
  | { state: "ready"; revision: string; changes: { title: string; before?: string; after?: string }[]; checks: AriaEvidenceCheck[] }
  | { state: "unavailable" };
declare const AriaChangeEvidence: {
  outcome(check: unknown): AriaEvidenceCheck["status"];
  validate(model: unknown): string[];
  render(root: Element, model: AriaEvidenceModel): HTMLHeadingElement;
};
