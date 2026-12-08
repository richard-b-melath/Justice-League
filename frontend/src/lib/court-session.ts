import type { ExtractCaseResponse, RoundResult, RunRoundResponse, Transcript } from "./api";

const EXTRACTION_KEY = "justiceLeague.extraction";
const SIMULATION_ID_KEY = "justiceLeague.simulationId";
const LAST_ROUND_KEY = "justiceLeague.lastRound";
const TRANSCRIPT_KEY = "justiceLeague.transcript";

export function saveExtraction(extraction: ExtractCaseResponse) {
  if (!canUseSessionStorage()) return;
  sessionStorage.setItem(EXTRACTION_KEY, JSON.stringify(extraction));
}

export function loadExtraction(): ExtractCaseResponse | null {
  return readJson<ExtractCaseResponse>(EXTRACTION_KEY);
}

export function saveSimulationId(simulationId: string) {
  if (!canUseSessionStorage()) return;
  sessionStorage.setItem(SIMULATION_ID_KEY, simulationId);
}

export function loadSimulationId(): string | null {
  if (!canUseSessionStorage()) return null;
  return sessionStorage.getItem(SIMULATION_ID_KEY);
}

export function clearSimulationId() {
  if (!canUseSessionStorage()) return;
  sessionStorage.removeItem(SIMULATION_ID_KEY);
}

export function saveLastRound(response: RunRoundResponse) {
  if (!canUseSessionStorage()) return;
  sessionStorage.setItem(LAST_ROUND_KEY, JSON.stringify(response));
}

export function loadLastRound(): RunRoundResponse | null {
  return readJson<RunRoundResponse>(LAST_ROUND_KEY);
}

export function saveTranscript(transcript: Transcript) {
  if (!canUseSessionStorage()) return;
  sessionStorage.setItem(TRANSCRIPT_KEY, JSON.stringify(transcript));
}

export function loadTranscript(): Transcript | null {
  return readJson<Transcript>(TRANSCRIPT_KEY);
}

export function lastRoundResult(): RoundResult | null {
  return loadLastRound()?.round_result ?? null;
}

export function resetCourtSession() {
  if (!canUseSessionStorage()) return;
  sessionStorage.removeItem(EXTRACTION_KEY);
  sessionStorage.removeItem(SIMULATION_ID_KEY);
  sessionStorage.removeItem(LAST_ROUND_KEY);
  sessionStorage.removeItem(TRANSCRIPT_KEY);
}

function readJson<T>(key: string): T | null {
  if (!canUseSessionStorage()) return null;
  const raw = sessionStorage.getItem(key);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as T;
  } catch {
    sessionStorage.removeItem(key);
    return null;
  }
}

function canUseSessionStorage() {
  return typeof window !== "undefined" && typeof window.sessionStorage !== "undefined";
}
