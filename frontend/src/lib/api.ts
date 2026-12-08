const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export type ReadyStatus = "ready" | "needs_minor_clarification" | "insufficient";
export type SimulationStatus = "not_started" | "in_progress" | "paused" | "final_verdict" | "ended";
export type Speaker = "prosecution" | "defense" | "judge" | "evidence" | "client" | "witness";

export interface Party {
  name: string;
  role: string;
  description?: string;
}

export interface ChargeOrClaim {
  title: string;
  description: string;
  statute_or_law?: string;
  elements_to_prove?: string[];
}

export interface CaseInput {
  case_title: string;
  case_type: string;
  jurisdiction: string;
  state?: string;
  district_or_court_level?: string;
  facts: string;
  timeline?: string[];
  parties?: Party[];
  claims_or_charges?: ChargeOrClaim[];
  legal_issues?: unknown[];
  evidence_items?: unknown[];
  witnesses?: unknown[];
  complainant_narrative?: string | null;
  accused_narrative?: string | null;
  desired_outcome?: string;
  user_side?: string;
  key_points?: string;
  possible_opposing_arguments?: string;
  extracted_from_document?: boolean;
}

export interface CaseExtractionResult {
  case_input: CaseInput;
  extraction_confidence: number;
  missing_fields: string[];
  contradictions: string[];
  warnings: string[];
  ready_status: ReadyStatus;
}

export interface CaseSummary {
  case_title: string;
  case_type: string;
  jurisdiction: string;
  parties: string[];
  claims_or_charges: string[];
  evidence_count: number;
  witness_count: number;
  ready_status: ReadyStatus;
  extraction_confidence: number;
  missing_fields: string[];
  contradictions: string[];
  warnings: string[];
  summary_text: string;
}

export interface ExtractCaseResponse {
  extraction: CaseExtractionResult;
  summary: CaseSummary;
}

export interface RoundScore {
  round_number: number;
  prosecution_score: number;
  defense_score: number;
  evidence_score: number;
  notes: string;
}

export interface JudgeDecision {
  decision: "continue" | "final_verdict";
  round_number: number;
  prosecution_score: number;
  defense_score: number;
  evidence_score: number;
  reasoning: string;
  legal_basis: string[];
  key_contradictions: string[];
  questions_for_next_round: string[];
  warnings: string[];
  verdict: string | null;
  confidence: number;
}

export interface SpeakerSummary {
  speaker: string;
  role: string;
  summary: string;
  key_points: string[];
}

export interface RoundSummary {
  round_number: number;
  summary_line_1: string;
  summary_line_2: string;
  current_advantage: "prosecution" | "defense" | "balanced";
  key_legal_shift: string;
}

export interface SpeakerSummaries {
  round_number: number;
  summaries: SpeakerSummary[];
}

export interface AgentTurnEvent {
  event_type: "agent_turn";
  round_number: number;
  phase: string;
  agent_name: string;
  role: string;
  content: string;
  summary: string;
}

export interface JudgeDecisionEvent {
  event_type: "judge_decision";
  round_number: number;
  scores: RoundScore;
  reasoning: string;
  legal_basis: string[];
  key_contradictions: string[];
  warnings: string[];
  verdict: string | null;
  decision: "continue" | "final_verdict";
  confidence: number;
}

export interface RoundSummaryEvent {
  event_type: "round_summary";
  round_number: number;
  summary_line_1: string;
  summary_line_2: string;
  advantage: "prosecution" | "defense" | "balanced";
  should_continue: boolean;
}

export interface SpeakerSummariesEvent {
  event_type: "speaker_summaries";
  round_number: number;
  summaries: SpeakerSummary[];
}

export type SimulationEvent =
  | AgentTurnEvent
  | JudgeDecisionEvent
  | RoundSummaryEvent
  | SpeakerSummariesEvent;

export interface RoundResult {
  round_number: number;
  prosecution_argument: string;
  defense_argument: string;
  cross_examination: string;
  evidence_analysis: string;
  judge_decision: JudgeDecision;
  two_line_summary: RoundSummary;
  speaker_summaries: SpeakerSummaries;
  current_advantage: "prosecution" | "defense" | "balanced";
  should_continue: boolean;
}

export interface RoundState {
  case_input: CaseInput;
  round_number: number;
  max_rounds: number;
  transcript: {
    transcript_id: string;
    case: CaseInput;
    rounds: unknown[];
    final_verdict?: {
      verdict: string;
      reasoning: string;
      legal_basis: string[];
      confidence: number;
    } | null;
  };
  status: SimulationStatus;
}

export interface CreateSimulationResponse {
  simulation_id: string;
  state: RoundState;
}

export interface RunRoundResponse {
  simulation_id: string;
  events: SimulationEvent[];
  round_result: RoundResult | null;
  state: RoundState;
}

export interface Transcript {
  transcript_id: string;
  case: CaseInput;
  rounds: Array<{
    round_number: number;
    submissions: Array<{ speaker: string; phase: string; text: string }>;
    judge_decision?: JudgeDecision | null;
    round_summary?: RoundSummary | null;
    speaker_summaries?: SpeakerSummaries | null;
  }>;
  final_verdict?: {
    verdict: string;
    reasoning: string;
    legal_basis: string[];
    confidence: number;
  } | null;
}

export async function extractCase(text: string): Promise<ExtractCaseResponse> {
  return request("/api/cases/extract", {
    method: "POST",
    body: JSON.stringify({ text }),
  });
}

export async function createSimulation(caseInput: CaseInput): Promise<CreateSimulationResponse> {
  return request("/api/simulations", {
    method: "POST",
    body: JSON.stringify({ case_input: caseInput }),
  });
}

export async function runNextRound(simulationId: string): Promise<RunRoundResponse> {
  return request(`/api/simulations/${simulationId}/rounds/next`, { method: "POST" });
}

export async function getTranscript(simulationId: string): Promise<Transcript> {
  return request(`/api/simulations/${simulationId}/transcript`);
}

export async function endSimulation(simulationId: string): Promise<RoundState> {
  return request(`/api/simulations/${simulationId}/end`, { method: "POST" });
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init.headers,
    },
  });

  if (!response.ok) {
    let message = `API request failed with status ${response.status}`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      // Keep the generic message when the server returns non-JSON.
    }
    throw new Error(message);
  }

  return response.json();
}

export function roleToSpeaker(role: string): Speaker {
  if (role.includes("prosecution") || role.includes("plaintiff")) return "prosecution";
  if (role.includes("defense") || role.includes("accused") || role.includes("defendant")) return "defense";
  if (role.includes("judge")) return "judge";
  if (role.includes("evidence")) return "evidence";
  if (role.includes("client")) return "client";
  return "witness";
}
