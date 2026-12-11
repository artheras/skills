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

interface AriaBrowseRow {
  id: string;
  code: string;
  title: string;
  subtitle: string;
  category: string;
  tone?: "" | "ready" | "review";
  description: string;
  facts: ReadonlyArray<readonly [label: string, value: string]>;
  noteLabel: string;
  note: string;
}
interface AriaBrowseModel {
  noun: string;
  placeholder: string;
  filters: readonly string[];
  firstTitle: string;
  firstHelp: string;
  rows: readonly AriaBrowseRow[];
}
declare const AriaBrowseDetail: {
  mount(container: HTMLElement, model: AriaBrowseModel, assets?: {firstUse?: string; noMatch?: string}): void;
  selectRows<Row extends AriaBrowseRow>(rows: readonly Row[], query: string, filter: string): Row[];
};

type AriaMotionState = "idle" | "working" | "complete" | "failed";
declare const AriaMotionFeedback: {
  labelFor(state: AriaMotionState): string;
  mount(container: HTMLElement): {set(state: AriaMotionState, detail?: string): void};
};

interface AriaFormField {
  id: string;
  kind: "text" | "email" | "textarea";
  label: string;
  value?: string;
  hint?: string;
  required?: boolean;
}
type AriaSaveSnapshot = Readonly<Record<string, string>>;
type AriaSaveResult = {status: "saved" | "failed"};
declare const AriaFormSave: {
  inspectFields(fields: readonly AriaFormField[]): void;
  difference(left: AriaSaveSnapshot, right: AriaSaveSnapshot): boolean;
  mount(container: HTMLElement, model: {title: string; fields: readonly AriaFormField[]}, hooks: {
    onSave(snapshot: AriaSaveSnapshot): AriaSaveResult | Promise<AriaSaveResult>;
    onDirtyChange?(dirty: boolean): void;
  }): {isDirty(): boolean; destroy(): void};
};

export type PassiveComparisonReport = {
  schema: "arthera.passive_tabletop_timestep_comparison.v1";
  engine: string;
  engine_version: string;
  scene_sha256: string;
  simulation_only: true;
  interpretation: "two_timestep_sensitivity_only";
  coarse: PassiveComparisonRun;
  fine: PassiveComparisonRun;
  common_sample_count: number;
  final_sample_time_s: number;
  absolute_first_contact_difference_s: number;
  absolute_final_height_difference_m: number;
  max_sampled_height_difference_m: number;
};
export type PassiveComparisonRun = {
  timestep_s: number;
  steps: number;
  first_contact: { step: number; time_s: number };
  final_height_m: number;
};
export type PassiveReplayBundle = {
  schema: "aria.passive-timestep-replay.v1";
  report: PassiveComparisonReport;
  samples: Array<{ time_s: number; coarse_height_m: number; fine_height_m: number }>;
};
export interface SimulationReplayView {
  load(input: unknown): boolean;
  stop(): void;
}
export interface SimulationReplayAPI {
  readonly MAX_BYTES: number;
  mount(element: HTMLElement): SimulationReplayView;
}
