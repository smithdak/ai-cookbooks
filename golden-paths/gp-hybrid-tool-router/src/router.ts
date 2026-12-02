export interface ToolSpec {
  name: string;
  description: string;
  domain?: string;
  tags?: string[];
  estimatedTokens?: number;
  pinned?: boolean;
}

export type SemanticScorer = (
  query: string,
  tools: readonly ToolSpec[],
) => Promise<Map<string, number>>;

export interface RouteOptions {
  topK?: number;
  maxSchemaTokens?: number;
  semanticScorer?: SemanticScorer;
}

export interface RouteResult {
  tools: ToolSpec[];
  estimatedSchemaTokens: number;
  droppedByBudget: number;
  scores: Record<string, number>;
}

const DEFAULT_TOOL_TOKENS = 125;
const TOKEN_RE = /[a-z0-9]+/g;

function tokenize(text: string): string[] {
  return text.toLowerCase().match(TOKEN_RE) ?? [];
}

function buildTrigrams(text: string): Map<string, number> {
  const normalized = text.toLowerCase().replace(/\s+/g, " ").trim();
  const map = new Map<string, number>();
  if (normalized.length < 3) {
    if (normalized.length > 0) map.set(normalized, 1);
    return map;
  }
  for (let i = 0; i <= normalized.length - 3; i += 1) {
    const gram = normalized.slice(i, i + 3);
    map.set(gram, (map.get(gram) ?? 0) + 1);
  }
  return map;
}

function cosineSim(a: Map<string, number>, b: Map<string, number>): number {
  if (a.size === 0 || b.size === 0) return 0;
  let dot = 0;
  let normA = 0;
  let normB = 0;
  for (const [k, v] of a) {
    normA += v * v;
    const bv = b.get(k);
    if (bv !== undefined) dot += v * bv;
  }
  if (dot === 0) return 0;
  for (const v of b.values()) normB += v * v;
  return dot / (Math.sqrt(normA) * Math.sqrt(normB));
}

function toolDocText(tool: ToolSpec): string {
  return [
    tool.name.replaceAll("_", " "),
    tool.domain ?? "",
    tool.description,
    ...(tool.tags ?? []),
  ].join(" ");
}

export class HybridToolRouter {
  private readonly tools: ToolSpec[];
  private readonly docTokens: string[][];
  private readonly docTf: Map<string, number>[];
  private readonly idf: Map<string, number>;
  private readonly avgLen: number;
  private readonly docTrigrams: Map<string, number>[];

  constructor(tools: readonly ToolSpec[]) {
    this.tools = [...tools];
    this.docTokens = this.tools.map((t) => tokenize(toolDocText(t)));
    this.docTf = this.docTokens.map((toks) => {
      const tf = new Map<string, number>();
      for (const tok of toks) tf.set(tok, (tf.get(tok) ?? 0) + 1);
      return tf;
    });
    const totalLen = this.docTokens.reduce((sum, toks) => sum + toks.length, 0);
    this.avgLen = totalLen / Math.max(this.docTokens.length, 1);

    const df = new Map<string, number>();
    for (const tf of this.docTf) {
      for (const term of tf.keys()) df.set(term, (df.get(term) ?? 0) + 1);
    }
    const n = this.tools.length;
    this.idf = new Map<string, number>();
    for (const [term, freq] of df) {
      this.idf.set(term, Math.log(1 + (n - freq + 0.5) / (freq + 0.5)));
    }
    this.docTrigrams = this.tools.map((t) => buildTrigrams(toolDocText(t)));
  }

  private scoreBm25(query: string): number[] {
    const terms = tokenize(query);
    const k1 = 1.5;
    const b = 0.75;
    return this.docTokens.map((toks, i) => {
      const tf = this.docTf[i];
      let score = 0;
      for (const term of terms) {
        const freq = tf.get(term);
        if (freq === undefined) continue;
        const idf = this.idf.get(term) ?? 0;
        const denom = freq + k1 * (1 - b + b * (toks.length / this.avgLen));
        score += idf * ((freq * (k1 + 1)) / denom);
      }
      return score;
    });
  }

  async route(query: string, options: RouteOptions = {}): Promise<RouteResult> {
    const topK = options.topK ?? 10;
    const maxSchemaTokens = options.maxSchemaTokens ?? 2_000;

    const bm25 = this.scoreBm25(query);
    const qTri = buildTrigrams(query);
    const tri = this.docTrigrams.map((dt) => cosineSim(qTri, dt));

    const toRankMap = (vals: number[]): Map<number, number> => {
      const order = vals.map((v, i) => ({ v, i })).sort((a, b) => b.v - a.v);
      const ranks = new Map<number, number>();
      order.forEach((entry, rankIdx) => ranks.set(entry.i, rankIdx + 1));
      return ranks;
    };

    const bm25Ranks = toRankMap(bm25);
    const triRanks = toRankMap(tri);

    let semanticRanks: Map<number, number> | null = null;
    if (options.semanticScorer) {
      const semanticMap = await options.semanticScorer(query, this.tools);
      const semVals = this.tools.map((t) => semanticMap.get(t.name) ?? 0);
      semanticRanks = toRankMap(semVals);
    }

    const rrfScores = new Map<number, number>();
    for (let i = 0; i < this.tools.length; i += 1) {
      let score = 1.2 / (20 + (bm25Ranks.get(i) ?? 999)) + 1.0 / (20 + (triRanks.get(i) ?? 999));
      if (semanticRanks) {
        score += 1.4 / (20 + (semanticRanks.get(i) ?? 999));
      }
      rrfScores.set(i, score);
    }

    const pinned = this.tools.filter((t) => t.pinned);
    const nonPinnedRanked = this.tools
      .map((tool, index) => ({ tool, score: rrfScores.get(index) ?? 0 }))
      .filter((entry) => !entry.tool.pinned)
      .sort((a, b) => b.score - a.score)
      .slice(0, topK);

    const selected: ToolSpec[] = [];
    const scores: Record<string, number> = {};
    let usedTokens = 0;
    let droppedByBudget = 0;

    for (const tool of pinned) {
      const cost = tool.estimatedTokens ?? DEFAULT_TOOL_TOKENS;
      selected.push(tool);
      usedTokens += cost;
      scores[tool.name] = Number.POSITIVE_INFINITY;
    }

    for (const { tool, score } of nonPinnedRanked) {
      const cost = tool.estimatedTokens ?? DEFAULT_TOOL_TOKENS;
      if (usedTokens + cost > maxSchemaTokens) {
        droppedByBudget += 1;
        continue;
      }
      selected.push(tool);
      usedTokens += cost;
      scores[tool.name] = Number(score.toFixed(5));
    }

    return {
      tools: selected,
      estimatedSchemaTokens: usedTokens,
      droppedByBudget,
      scores,
    };
  }
}
