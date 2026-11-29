export interface Evidence {
  ref: string
  source: string
  effect: string
  statement: Record<string, unknown>
}

export interface Result {
  decision: 'allow' | 'explicit_deny' | 'implicit_deny' | 'unsupported'
  rule: string
  matches: Evidence[]
  issues: string[]
  graph: {
    nodes: { id: string; label: string }[]
    edges: { source: string; target: string; label: string; evidence: string }[]
  }
}

export interface Comparison {
  requests: {
    request: { id: string; principal: string; action: string; resource: string }
    before: Result
    after: Result
  }[]
}

export interface Study {
  id: string
  title: string
  study: Record<string, string>
  provenance: { origin: string; author: string; license: string; source: string }
  input: { before: unknown; after: unknown }
  result: Comparison
}
